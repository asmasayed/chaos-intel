"""
End-to-End Cross-Subsystem Integration Test for Phase 6.
Validates the complete loop across all four personas:
P1 (App Intelligence) -> P3 (Platform & State) -> P2 (Test & Chaos) -> P3 (RCA & Findings) -> P1/P5 (Feedback & RAG).
"""

import pytest
from pathlib import Path
from uuid import uuid4
import networkx as nx

from services.application_intelligence.pipeline import ApplicationIntelligencePipeline
from services.testing_agents.common.actions import TestAction
from services.testing_agents.api.client import ApiTestRunner
from services.failure_intelligence.detectors.latency_sla_detector import LatencySlaBreachDetector
from services.failure_intelligence.rca_engine import TemporalGraphRCAEngine
from services.failure_intelligence.recommendations import RecommendationPrescriber
from services.failure_intelligence.report_generator import ResilienceReportGenerator
from services.application_intelligence.feedback.feedback_loop import ClosedLoopFeedbackEngine
from services.application_intelligence.rag.codebase_indexer import CodebaseSemanticIndexer


@pytest.mark.asyncio
async def test_complete_end_to_end_cross_boundary_resilience_loop():
    workspace_root = Path(__file__).resolve().parent.parent.parent
    demo_app_path = workspace_root / "examples" / "demo-ecommerce-app"

    # =========================================================================
    # Step 1: Persona 1 (AI & App Intelligence) - Ingestion & Architecture Graph
    # =========================================================================
    p1_pipeline = ApplicationIntelligencePipeline()
    analysis = p1_pipeline.analyze(str(demo_app_path), "E2E Monitored Store")

    app_data = analysis["application"]
    services_data = analysis["services"]
    graph_data = analysis["graph"]
    candidates = analysis["candidates"]

    assert app_data["name"] == "E2E Monitored Store"
    assert len(services_data) >= 3
    assert "nodes" in graph_data and "edges" in graph_data
    assert len(candidates) > 0

    # =========================================================================
    # Step 2: Persona 2 (Testing & Chaos Workers) - Safe Test Execution Setup
    # =========================================================================
    test_action = TestAction(
        step_id="step-smoke-1",
        action_type="HTTP_REQUEST",
        parameters={
            "endpoint": "/health",
            "method": "GET",
            "expected_status": 200,
            "max_latency_ms": 1000,
        },
    )
    runner = ApiTestRunner(base_url="http://mock-service:8080")
    assert runner.default_timeout == 10.0

    # =========================================================================
    # Step 3: Persona 3 (Observability & RCA) - 3-Window Anomaly Detection & RCA
    # =========================================================================
    latency_detector = LatencySlaBreachDetector()
    det = latency_detector.evaluate(
        baseline_telemetry={"metrics": {"latency_p95_ms": 40.0}},
        experiment_telemetry={"metrics": {"latency_p95_ms": 2800.0}},
    )
    assert det is not None
    assert det.severity.value in ["HIGH", "CRITICAL"]

    # Build NetworkX graph from P1 nodes and edges
    nx_graph = nx.DiGraph()
    service_names = {}
    for node in graph_data["nodes"]:
        node_id = node["id"]
        nx_graph.add_node(node_id)
        service_names[node_id] = node.get("data", {}).get("label", node_id)

    target_service_id = list(service_names.keys())[0]

    rca_engine = TemporalGraphRCAEngine(nx_graph)
    rca_results = rca_engine.analyze(
        application_id=str(uuid4()),
        detection_results=[det],
        fault_target_service_id=target_service_id,
        service_names=service_names,
    )

    assert len(rca_results) > 0
    rca = rca_results[0]
    assert rca.root_cause_service_id == target_service_id
    assert rca.confidence >= 0.85

    # =========================================================================
    # Step 4: Persona 3 - Prescriptive Recommendation & Executive Reporting
    # =========================================================================
    prescriber = RecommendationPrescriber()
    prescriptions = prescriber.prescribe(rca)
    assert len(prescriptions) > 0
    top_rec = prescriptions[0]
    assert top_rec.priority in ["HIGH", "CRITICAL"]
    assert top_rec.implementation_guidance != ""

    # Generate resilience score
    score = ResilienceReportGenerator.calculate_resilience_score(
        findings=[{"severity": det.severity.value}],
        tests_executed=1,
        tests_passed=1,
    )
    assert 0.0 <= score <= 100.0

    # =========================================================================
    # Step 5: Persona 5 (Adaptive AI & RAG) - Feedback Loop & Contextual Diff
    # =========================================================================
    feedback_engine = ClosedLoopFeedbackEngine()
    feedback = feedback_engine.analyze_feedback(
        application_id=str(uuid4()),
        services=[{"id": target_service_id, "name": service_names[target_service_id]}],
        historical_findings=[{"service_id": target_service_id, "severity": "HIGH"}],
        historical_experiments=[],
    )

    adj = feedback.service_adjustments.get(target_service_id)
    assert adj is not None
    assert adj.risk_multiplier > 1.0

    raw_candidates = [
        {"target_service_id": target_service_id, "target_service_name": service_names[target_service_id], "priority": "LOW"}
    ]
    ranked = feedback_engine.adjust_candidate_priorities(raw_candidates, feedback)
    assert len(ranked) == 1
    assert ranked[0]["feedback_multiplier"] > 1.0

    # Generate RAG Contextual Unified Git Diff
    rag_indexer = CodebaseSemanticIndexer()
    patch_res = rag_indexer.generate_contextual_patch(
        finding_id=str(uuid4()),
        finding_category="TIMEOUT_FAILURE",
        service_name="api-gateway",
        observed_behavior="504 gateway timeout under latency surge",
    )
    assert "--- a/" in patch_res.unified_diff
    assert "+++ b/" in patch_res.unified_diff
    assert "CircuitBreaker" in patch_res.remediated_code or "Timeout" in patch_res.remediated_code
