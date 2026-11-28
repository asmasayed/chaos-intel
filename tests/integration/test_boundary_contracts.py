"""
Integration Boundary Contract Tests for CHAOS-INTEL.
Verifies compliance across subsystem boundaries (P1 -> P3, P3 -> P2, P2 -> P3, P3 -> P4).
"""

import pytest
import json
from uuid import uuid4
from pathlib import Path

from packages.schemas.python.models import (
    ApplicationModel,
    ServiceModel,
    ServiceType,
    DependencyEvidence,
    DependencyType,
    Severity,
    FaultType,
)
from services.application_intelligence.graph.graph_builder import ArchitectureGraphBuilder
from services.application_intelligence.risk.risk_scorer import RiskScorer
from services.application_intelligence.strategy.candidate_generator import CandidateGenerator
from services.chaos_engine.safety.guardrails import SafetyValidator
from services.testing_agents.common.actions import ChaosAction


def test_boundary_p1_to_p3_canonical_model_validation():
    """Boundary 1: Validates that P1 outputs conform strictly to P3 ApplicationModel."""
    app_id = uuid4()
    svc_id = uuid4()

    service = ServiceModel(
        id=svc_id,
        application_id=app_id,
        name="api-gateway",
        type=ServiceType.SERVICE,
        technology="FastAPI",
        source_path="/",
        ports=[8000],
        endpoints=["GET /health", "POST /api/v1/test-runs"],
        criticality=Severity.HIGH,
    )

    dep = DependencyEvidence(
        source_service="api-gateway",
        target_service="postgres-db",
        dependency_type=DependencyType.DATABASE,
        confidence=0.95,
        evidence="Found asyncpg driver in pyproject.toml",
    )

    app = ApplicationModel(
        id=app_id,
        name="Test Application",
        source_reference="https://github.com/org/test-app.git",
        technologies=["Python", "FastAPI", "PostgreSQL"],
        services=[svc_id],
        dependencies=[dep],
        environments=["local", "test"],
        entry_points=["http://localhost:8000"],
        criticality=Severity.HIGH,
        risk_indicators=["DATABASE_CONNECTION_BOTTLENECK"],
    )

    # Assert Pydantic validation and serializability
    dumped = app.model_dump(mode="json")
    assert dumped["id"] == str(app_id)
    assert dumped["technologies"] == ["Python", "FastAPI", "PostgreSQL"]
    assert len(dumped["dependencies"]) == 1
    assert dumped["dependencies"][0]["dependency_type"] == "DATABASE"


def test_boundary_p1_to_p4_react_flow_graph_serialization():
    """Boundary 2: Validates that P1 graph builder serializes stable React Flow JSON for P4."""
    app_id = uuid4()
    svc_1 = ServiceModel(
        id=uuid4(),
        application_id=app_id,
        name="web-frontend",
        type=ServiceType.FRONTEND,
        technology="React",
        source_path="frontend",
        ports=[5173],
        criticality=Severity.MEDIUM,
    )
    svc_2 = ServiceModel(
        id=uuid4(),
        application_id=app_id,
        name="api-gateway",
        type=ServiceType.SERVICE,
        technology="FastAPI",
        source_path="backend",
        ports=[8000],
        criticality=Severity.HIGH,
    )

    dep = DependencyEvidence(
        source_service="web-frontend",
        target_service="api-gateway",
        dependency_type=DependencyType.HTTP,
        confidence=0.99,
        evidence="API base URL points to localhost:8000",
    )

    builder = ArchitectureGraphBuilder()
    graph_json = builder.build_from_services([svc_1, svc_2], [dep])

    assert "nodes" in graph_json
    assert "edges" in graph_json
    assert len(graph_json["nodes"]) == 2
    assert len(graph_json["edges"]) == 1
    # Check node structure expected by React Flow
    first_node = graph_json["nodes"][0]
    assert "id" in first_node
    assert "position" in first_node
    assert "data" in first_node
    assert "x" in first_node["position"]
    assert "y" in first_node["position"]


def test_boundary_safety_validator_rejects_production_and_overflow():
    """Boundary 3: Validates that P2 SafetyValidator rejects unsafe experiments."""
    validator = SafetyValidator()

    # Case 1: Unsafe environment
    unsafe_env_action = ChaosAction(
        target_identifier="payment-db",
        fault_type=FaultType.CONTAINER_KILL,
        environment="production",
        duration_seconds=30,
        blast_radius_percent=20,
    )
    is_safe, reason = validator.validate(unsafe_env_action)
    assert is_safe is False
    assert "Target environment 'production' is not allowed" in reason

    # Case 2: Excessive duration
    long_duration_action = ChaosAction(
        target_identifier="auth-service",
        fault_type=FaultType.NETWORK_LATENCY,
        environment="local",
        duration_seconds=450,  # exceeds safety limit of 300s
        blast_radius_percent=20,
    )
    is_safe, reason = validator.validate(long_duration_action)
    assert is_safe is False
    assert "exceeds platform limit" in reason

    # Case 3: Safe action passes
    safe_action = ChaosAction(
        target_identifier="local-auth-service",
        fault_type=FaultType.NETWORK_LATENCY,
        environment="local",
        duration_seconds=30,
        blast_radius_percent=33,
    )
    is_safe, reason = validator.validate(safe_action)
    assert is_safe is True
