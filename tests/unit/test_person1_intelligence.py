"""
Unit Tests for Person 1: Application Intelligence Pipeline.
Tests static ingestion, tech detection, graph building, risk scoring, and strategy generation.
"""

import pytest
from pathlib import Path
from services.application_intelligence.pipeline import ApplicationIntelligencePipeline
from services.application_intelligence.analyzers.ingestion import IngestionScanner
from services.application_intelligence.detectors.tech_detector import TechDetector
from services.application_intelligence.risk.risk_scorer import RiskScorer
from services.application_intelligence.strategy.candidate_generator import CandidateGenerator


def test_demo_ecommerce_ingestion_and_pipeline():
    """Verify end-to-end static analysis of the demo-ecommerce-app."""
    demo_path = Path("examples/demo-ecommerce-app")
    assert demo_path.exists(), "Demo application directory must exist"

    pipeline = ApplicationIntelligencePipeline()
    result = pipeline.analyze(str(demo_path), app_name="E-Commerce Microservices")

    assert "application" in result
    assert "services" in result
    assert "graph" in result
    assert "risks" in result
    assert "candidates" in result

    # Check detected technologies
    techs = result["application"]["technologies"]
    assert "Python" in techs
    assert "FastAPI" in techs
    assert "PostgreSQL" in techs
    assert "Redis" in techs

    # Check services modeled
    service_names = [s["name"] for s in result["services"]]
    assert "api-gateway" in service_names
    assert "postgresql-db" in service_names
    assert "redis-cache" in service_names

    # Check graph nodes and edges
    nodes = result["graph"]["nodes"]
    edges = result["graph"]["edges"]
    assert len(nodes) == 3
    assert len(edges) >= 2

    # Check risk scoring & candidates
    assert len(result["risks"]) > 0
    test_candidates = result["candidates"]["test_candidates"]
    experiment_candidates = result["candidates"]["experiment_candidates"]
    assert len(test_candidates) > 0
    assert len(experiment_candidates) > 0
