"""
Unit tests for Phase 5 Closed-Loop Feedback Loop & Contextual RAG Remediation (Person 1 + Person 4).
"""

import pytest
from uuid import uuid4
from services.application_intelligence.feedback.feedback_loop import (
    ClosedLoopFeedbackEngine,
    FeedbackAdjustment,
)
from services.application_intelligence.rag.codebase_indexer import (
    CodebaseSemanticIndexer,
    ContextualRemediationResult,
)
from packages.schemas.python.models import Severity


def test_closed_loop_feedback_engine_escalates_vulnerable_service():
    """
    Confirms that historical critical findings boost the risk multiplier and
    escalate candidates targeting the vulnerable service.
    """
    engine = ClosedLoopFeedbackEngine()
    app_id = str(uuid4())
    svc_id = str(uuid4())

    services = [{"id": svc_id, "name": "api-gateway"}]
    historical_findings = [
        {"service_id": svc_id, "severity": "CRITICAL"},
        {"service_id": svc_id, "severity": "HIGH"},
    ]
    historical_experiments = []

    feedback = engine.analyze_feedback(
        application_id=app_id,
        services=services,
        historical_findings=historical_findings,
        historical_experiments=historical_experiments,
    )

    adj = feedback.service_adjustments.get(svc_id)
    assert adj is not None
    assert adj.historical_critical_findings == 1
    assert adj.historical_high_findings == 1
    assert adj.risk_multiplier >= 1.7
    assert "critical findings" in adj.adjustment_reason

    # Test candidate priority re-ranking
    raw_candidates = [
        {
            "target_service_id": svc_id,
            "target_service_name": "api-gateway",
            "priority": "MEDIUM",
            "confidence": 0.8,
        }
    ]
    ranked = engine.adjust_candidate_priorities(raw_candidates, feedback)
    assert len(ranked) == 1
    assert ranked[0]["priority"] == Severity.CRITICAL.value
    assert ranked[0]["feedback_multiplier"] >= 1.7


def test_closed_loop_feedback_rewards_proven_resilience():
    """Confirms that clean survived experiments reduce risk multiplier."""
    engine = ClosedLoopFeedbackEngine()
    app_id = str(uuid4())
    svc_id = str(uuid4())

    services = [{"id": svc_id, "name": "cache-service"}]
    historical_findings = []
    historical_experiments = [
        {
            "target_service_id": svc_id,
            "runs": [{"status": "COMPLETED", "rollback_triggered": False}],
        }
    ]

    feedback = engine.analyze_feedback(
        application_id=app_id,
        services=services,
        historical_findings=historical_findings,
        historical_experiments=historical_experiments,
    )

    adj = feedback.service_adjustments.get(svc_id)
    assert adj is not None
    assert adj.experiments_survived == 1
    assert adj.risk_multiplier < 1.0


def test_codebase_semantic_indexer_generates_contextual_diff():
    """Confirms RAG indexer generates syntactically valid unified diffs."""
    indexer = CodebaseSemanticIndexer()
    finding_id = str(uuid4())

    # 1. Timeout / Circuit Breaker category
    res = indexer.generate_contextual_patch(
        finding_id=finding_id,
        finding_category="TIMEOUT_FAILURE",
        service_name="api-gateway",
        observed_behavior="504 gateway timeout under 150 req/s",
    )

    assert isinstance(res, ContextualRemediationResult)
    assert res.target_file == "main.py"
    assert "--- a/main.py" in res.unified_diff
    assert "+++ b/main.py" in res.unified_diff
    assert "+import httpx" in res.unified_diff
    assert "+timeout = httpx.Timeout" in res.unified_diff
    assert res.confidence >= 0.9

    # 2. Resource / Database connection pool category
    db_res = indexer.generate_contextual_patch(
        finding_id=finding_id,
        finding_category="RESOURCE_EXHAUSTION",
        service_name="postgres-db",
        observed_behavior="Connection pool saturation",
    )
    assert db_res.target_file == "database.py"
    assert "+    pool_size=25" in db_res.unified_diff
    assert "+    pool_timeout=2.5" in db_res.unified_diff
