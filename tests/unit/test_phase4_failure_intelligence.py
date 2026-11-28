"""
Unit tests for Phase 4 Deterministic Failure Intelligence, RCA, and Reports (Person 3 + Person 4).
"""

import pytest
from uuid import uuid4
import networkx as nx

from services.failure_intelligence.detectors.http_error_detector import HttpErrorSpikeDetector
from services.failure_intelligence.detectors.latency_sla_detector import LatencySlaBreachDetector
from services.failure_intelligence.detectors.resource_saturation_detector import ResourceSaturationDetector
from services.failure_intelligence.rca_engine import TemporalGraphRCAEngine
from services.failure_intelligence.recommendations import RecommendationPrescriber
from services.failure_intelligence.report_generator import ResilienceReportGenerator
from packages.schemas.python.models import Severity, FindingCategory


def test_http_error_detector_under_normal_traffic():
    """Confirms detector does not trigger under healthy traffic."""
    detector = HttpErrorSpikeDetector(error_rate_threshold_percent=5.0)
    baseline = {"metrics": {"error_rate_percent": 0.0}}
    experiment = {"metrics": {"error_rate_percent": 1.2, "http_5xx_count": 0}}
    res = detector.evaluate(baseline, experiment)
    assert res is None


def test_http_error_detector_triggers_on_surge():
    """Confirms detector triggers and classifies critical severity under high error surge."""
    detector = HttpErrorSpikeDetector(error_rate_threshold_percent=5.0)
    baseline = {"metrics": {"error_rate_percent": 0.1}}
    experiment = {"metrics": {"error_rate_percent": 34.5, "http_5xx_count": 82}}
    recovery = {"metrics": {"error_rate_percent": 0.5}}

    res = detector.evaluate(baseline, experiment, recovery)
    assert res is not None
    assert res.detected is True
    assert res.severity == Severity.CRITICAL
    assert res.category == FindingCategory.CASCADING_FAILURE
    assert len(res.evidence) >= 2
    assert "34.5%" in res.title


def test_latency_sla_detector_breach():
    """Confirms detector triggers when p95 exceeds 2.5x baseline."""
    detector = LatencySlaBreachDetector(multiplier_threshold=2.5, hard_sla_ms=2000.0)
    baseline = {"metrics": {"latency_p95_ms": 100.0}}
    experiment = {"metrics": {"latency_p95_ms": 3200.0, "latency_p99_ms": 4100.0}}

    res = detector.evaluate(baseline, experiment)
    assert res is not None
    assert res.detected is True
    assert res.severity in [Severity.HIGH, Severity.CRITICAL]
    assert res.category == FindingCategory.TIMEOUT_FAILURE
    assert res.metrics_snapshot["degradation_ratio"] == 32.0


def test_resource_saturation_detector():
    """Confirms resource detector triggers on CPU/Memory exhaustion."""
    detector = ResourceSaturationDetector(cpu_threshold_percent=85.0, memory_threshold_percent=90.0)
    baseline = {"metrics": {"cpu_usage_percent": 25.0}}
    experiment = {"metrics": {"cpu_usage_percent": 96.0, "memory_usage_percent": 92.0}}

    res = detector.evaluate(baseline, experiment)
    assert res is not None
    assert res.severity == Severity.CRITICAL
    assert res.category == FindingCategory.RESOURCE_EXHAUSTION


def test_temporal_graph_rca_engine_propagation():
    """
    Confirms RCA engine traces topological propagation from database fault
    upstream through api-gateway to web-frontend.
    """
    graph = nx.DiGraph()
    # Edges: Caller -> Callee
    graph.add_edge("web-frontend", "api-gateway")
    graph.add_edge("api-gateway", "postgres-db")

    rca_engine = TemporalGraphRCAEngine(graph)

    # Simulate detected failure originating at database
    latency_detector = LatencySlaBreachDetector()
    det = latency_detector.evaluate(
        baseline_telemetry={"metrics": {"latency_p95_ms": 50.0}},
        experiment_telemetry={"metrics": {"latency_p95_ms": 2500.0}},
    )
    assert det is not None

    service_names = {
        "postgres-db": "PostgreSQL Database",
        "api-gateway": "API Gateway",
        "web-frontend": "Web Frontend",
    }

    rca_results = rca_engine.analyze(
        application_id=str(uuid4()),
        detection_results=[det],
        fault_target_service_id="postgres-db",
        service_names=service_names,
    )

    assert len(rca_results) == 1
    rca = rca_results[0]
    assert rca.root_cause_service_id == "postgres-db"
    assert "PostgreSQL Database" in rca.probable_root_cause
    # Propagation path should contain callers: Database -> API Gateway -> Web Frontend
    assert "API Gateway" in rca.impact_propagation_path
    assert "Web Frontend" in rca.impact_propagation_path


def test_recommendation_prescriber():
    """Confirms recommendation engine prescribes actionable blueprints with code."""
    prescriber = RecommendationPrescriber()
    graph = nx.DiGraph()
    rca_engine = TemporalGraphRCAEngine(graph)

    det = HttpErrorSpikeDetector().evaluate(
        baseline_telemetry={"metrics": {"error_rate_percent": 0.0}},
        experiment_telemetry={"metrics": {"error_rate_percent": 30.0}},
    )
    rca = rca_engine.analyze(
        application_id=str(uuid4()),
        detection_results=[det],
        fault_target_service_id="payment-service",
    )[0]

    prescriptions = prescriber.prescribe(rca)
    assert len(prescriptions) > 0
    assert prescriptions[0].implementation_guidance != ""
    assert "priority" in prescriptions[0].__dict__


def test_resilience_report_generator_score_calculation():
    """Confirms deterministic 0-100 resilience posture score calculation."""
    findings = [
        {"severity": "CRITICAL"},  # -20
        {"severity": "HIGH"},      # -10
    ]
    # Starting at 100, -30 = 70.0
    score = ResilienceReportGenerator.calculate_resilience_score(
        findings=findings,
        tests_executed=10,
        tests_passed=10,
        experiments_executed=2,
        experiments_survived=2,
    )
    assert 60.0 <= score <= 90.0

    # Markdown export rendering
    report_dict = ResilienceReportGenerator.generate_report(
        application_id=uuid4(),
        application_name="TestApp",
        findings=[{"severity": "CRITICAL", "title": "DB Timeout", "category": "TIMEOUT_FAILURE"}],
        recommendations=[{"action": "Add Circuit Breaker", "priority": "HIGH", "rationale": "Prevents crash"}],
        test_runs_count=5,
        test_steps_passed=4,
    )
    assert report_dict["resilience_score"] > 0
    md = ResilienceReportGenerator.export_to_markdown(report_dict)
    assert "# Resilience Evaluation Report: TestApp" in md
    assert "DB Timeout" in md
    assert "Add Circuit Breaker" in md
