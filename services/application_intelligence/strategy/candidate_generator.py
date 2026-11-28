"""
Strategy & Candidate Generator for CHAOS-INTEL (Person 1).
Produces ranked TestCandidate and ExperimentCandidate objects consumable by P2 and P3.
"""

from __future__ import annotations
from typing import List, Dict, Any
from uuid import UUID, uuid4
from packages.schemas.python.models import (
    ServiceModel,
    ServiceType,
    DependencyEvidence,
    DependencyType,
    FaultType,
    RollbackStrategy,
    Severity,
    TestRunType,
)
from ..risk.risk_scorer import RiskFlag


class TestCandidate:
    def __init__(
        self,
        candidate_id: UUID,
        target_service_id: UUID,
        target_service_name: str,
        test_type: TestRunType,
        action: str,
        reason: str,
        parameters: Dict[str, Any],
        priority: Severity,
        confidence: float,
    ):
        self.candidate_id = candidate_id
        self.target_service_id = target_service_id
        self.target_service_name = target_service_name
        self.test_type = test_type
        self.action = action
        self.reason = reason
        self.parameters = parameters
        self.priority = priority
        self.confidence = confidence

    def to_dict(self) -> Dict[str, Any]:
        return {
            "candidate_id": str(self.candidate_id),
            "target_service_id": str(self.target_service_id),
            "target_service_name": self.target_service_name,
            "test_type": self.test_type.value,
            "action": self.action,
            "reason": self.reason,
            "parameters": self.parameters,
            "priority": self.priority.value,
            "confidence": self.confidence,
        }


class ExperimentCandidate:
    def __init__(
        self,
        candidate_id: UUID,
        target_service_id: UUID,
        target_service_name: str,
        fault_type: FaultType,
        parameters: Dict[str, Any],
        duration_seconds: int,
        blast_radius_percent: int,
        expected_failure_mode: str,
        reason: str,
        priority: Severity,
        confidence: float,
    ):
        self.candidate_id = candidate_id
        self.target_service_id = target_service_id
        self.target_service_name = target_service_name
        self.fault_type = fault_type
        self.parameters = parameters
        self.duration_seconds = duration_seconds
        self.blast_radius_percent = blast_radius_percent
        self.expected_failure_mode = expected_failure_mode
        self.reason = reason
        self.priority = priority
        self.confidence = confidence

    def to_dict(self) -> Dict[str, Any]:
        return {
            "candidate_id": str(self.candidate_id),
            "target_service_id": str(self.target_service_id),
            "target_service_name": self.target_service_name,
            "fault_type": self.fault_type.value,
            "parameters": self.parameters,
            "duration_seconds": self.duration_seconds,
            "blast_radius_percent": self.blast_radius_percent,
            "expected_failure_mode": self.expected_failure_mode,
            "reason": self.reason,
            "priority": self.priority.value,
            "confidence": self.confidence,
        }


class CandidateGenerator:
    """Generates prioritized, ranked test workflows and chaos experiment candidates."""

    def generate(
        self,
        services: List[ServiceModel],
        dependencies: List[DependencyEvidence],
        risk_flags: List[RiskFlag],
    ) -> Dict[str, Any]:
        test_candidates: List[TestCandidate] = []
        experiment_candidates: List[ExperimentCandidate] = []

        service_map = {svc.name: svc for svc in services}

        # 1. Generate API Test Candidates for known endpoints or baseline ports
        for svc in services:
            eps = svc.endpoints[:3] if svc.endpoints else (["/health", "/"] if (svc.ports and svc.type in [ServiceType.SERVICE, ServiceType.FRONTEND]) else [])
            for ep in eps:
                test_candidates.append(
                    TestCandidate(
                        candidate_id=uuid4(),
                        target_service_id=svc.id,
                        target_service_name=svc.name,
                        test_type=TestRunType.API,
                        action="EXECUTE_HTTP_ENDPOINT_VALIDATION",
                        reason=f"Verify baseline HTTP status and response schema on exposed endpoint '{ep}'.",
                        parameters={"endpoint": ep, "method": "GET", "expected_status": 200},
                        priority=svc.criticality,
                        confidence=0.9,
                    )
                )

        # 2. Generate Chaos Candidates from identified Risk Flags
        for flag in risk_flags:
            svc = service_map.get(flag.service_name)
            if not svc:
                continue

            if flag.risk_type == "UNPROTECTED_EXTERNAL_DEPENDENCY":
                experiment_candidates.append(
                    ExperimentCandidate(
                        candidate_id=uuid4(),
                        target_service_id=svc.id,
                        target_service_name=svc.name,
                        fault_type=FaultType.NETWORK_LATENCY,
                        parameters={"latency_ms": 300, "jitter_ms": 50},
                        duration_seconds=30,
                        blast_radius_percent=33,
                        expected_failure_mode="HTTP 504 Gateway Timeout or cascading latency surge",
                        reason=flag.description,
                        priority=flag.severity,
                        confidence=0.85,
                    )
                )

            elif flag.risk_type == "DATABASE_CONNECTION_BOTTLENECK":
                experiment_candidates.append(
                    ExperimentCandidate(
                        candidate_id=uuid4(),
                        target_service_id=svc.id,
                        target_service_name=svc.name,
                        fault_type=FaultType.CONTAINER_KILL,
                        parameters={"restart_delay_seconds": 10},
                        duration_seconds=20,
                        blast_radius_percent=50,
                        expected_failure_mode="Service unavailable (503) or unhandled connection exception",
                        reason=flag.description,
                        priority=flag.severity,
                        confidence=0.9,
                    )
                )

        # 3. Sort candidates by priority (CRITICAL > HIGH > MEDIUM > LOW)
        priority_weight = {Severity.CRITICAL: 4, Severity.HIGH: 3, Severity.MEDIUM: 2, Severity.LOW: 1}
        test_candidates.sort(key=lambda c: priority_weight.get(c.priority, 1), reverse=True)
        experiment_candidates.sort(key=lambda c: priority_weight.get(c.priority, 1), reverse=True)

        return {
            "test_candidates": [t.to_dict() for t in test_candidates],
            "experiment_candidates": [e.to_dict() for e in experiment_candidates],
        }
