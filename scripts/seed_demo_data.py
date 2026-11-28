"""
Comprehensive Demonstration & Environment Seeding Script for CHAOS-INTEL.
Provisions demo organization, project, application architecture, test runs,
chaos experiments, findings, recommendations, and multi-audit trend reports.
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime, timezone, timedelta
import uuid

# Add workspace root and apps/api to sys.path
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

API_ROOT = WORKSPACE_ROOT / "apps" / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from core.database import AsyncSessionLocal, init_db
from models.entities import (
    Organization,
    Project,
    Application,
    Service,
    TestRun,
    TestResult,
    Experiment,
    ExperimentRun,
    Finding,
    Recommendation,
    Report,
)
from services.application_intelligence.pipeline import ApplicationIntelligencePipeline


def now_utc():
    return datetime.now(timezone.utc)


async def seed_demo():
    print("=" * 60)
    print("CHAOS-INTEL: Seeding Demo Environment & Historical Intelligence")
    print("=" * 60)

    # 1. Initialize Tables
    print("[1/6] Initializing database schema...")
    await init_db()

    async with AsyncSessionLocal() as session:
        # 2. Seed Organization & Project
        print("[2/6] Seeding Organization and Project...")
        org = Organization(
            name="Resilience Engineering Org",
            created_at=now_utc() - timedelta(days=30),
        )
        session.add(org)
        await session.flush()

        proj = Project(
            organization_id=org.id,
            name="Cloud Native E-Commerce Modernization",
            description="High-throughput e-commerce microservices platform undergoing autonomous resilience audits.",
            created_at=now_utc() - timedelta(days=25),
        )
        session.add(proj)
        await session.flush()

        # 3. Analyze and Seed Application & Services
        print("[3/6] Ingesting Demo Application architecture (examples/demo-ecommerce-app)...")
        demo_path = WORKSPACE_ROOT / "examples" / "demo-ecommerce-app"
        pipeline = ApplicationIntelligencePipeline()
        analysis_result = pipeline.analyze(str(demo_path), "Demo E-Commerce Platform")

        app_data = analysis_result["application"]
        services_data = analysis_result["services"]

        application = Application(
            id=uuid.UUID(app_data["id"]),
            project_id=proj.id,
            name=app_data["name"],
            source_reference=app_data["source_reference"],
            technologies=app_data["technologies"],
            environments=app_data["environments"],
            entry_points=app_data["entry_points"],
            criticality=app_data["criticality"],
            risk_indicators=app_data["risk_indicators"],
            analysis_version=app_data["analysis_version"],
            created_at=now_utc() - timedelta(days=20),
        )
        session.add(application)
        await session.flush()

        # Map services
        service_map = {}
        for s_data in services_data:
            srv = Service(
                id=uuid.UUID(s_data["id"]),
                application_id=application.id,
                name=s_data["name"],
                type=s_data["type"],
                technology=s_data["technology"],
                source_path=s_data["source_path"],
                ports=s_data["ports"],
                endpoints=s_data["endpoints"],
                dependencies=s_data["dependencies"],
                criticality=s_data["criticality"],
                metadata_json=s_data["metadata"],
                created_at=now_utc() - timedelta(days=20),
            )
            session.add(srv)
            service_map[s_data["name"]] = srv
        await session.flush()

        # Ensure we have at least one service reference for findings
        target_service = list(service_map.values())[0] if service_map else None

        # 4. Seed Historical Test Runs
        print("[4/6] Seeding Historical API & UI Test Runs...")
        test_run_1 = TestRun(
            application_id=application.id,
            service_id=target_service.id if target_service else None,
            run_type="API",
            status="PASSED",
            actions=[
                {"step_id": "step-1", "action_type": "HTTP_REQUEST", "parameters": {"endpoint": "/health", "method": "GET"}},
                {"step_id": "step-2", "action_type": "HTTP_REQUEST", "parameters": {"endpoint": "/orders", "method": "GET"}},
            ],
            environment="test",
            created_at=now_utc() - timedelta(days=7),
            started_at=now_utc() - timedelta(days=7),
            completed_at=now_utc() - timedelta(days=7) + timedelta(seconds=12),
        )
        session.add(test_run_1)
        await session.flush()

        result_1 = TestResult(
            run_id=test_run_1.id,
            status="PASSED",
            duration_ms=1240,
            steps_total=2,
            steps_passed=2,
            steps_failed=0,
            step_results=[
                {"step_id": "step-1", "status": "PASSED", "duration_ms": 18, "evidence_uris": []},
                {"step_id": "step-2", "status": "PASSED", "duration_ms": 32, "evidence_uris": []},
            ],
            metrics_summary={"throughput_rps": 85.0, "latency_p50_ms": 20.0, "latency_p95_ms": 42.0, "latency_p99_ms": 65.0, "error_rate_percent": 0.0},
            created_at=now_utc() - timedelta(days=7),
        )
        session.add(result_1)

        # 5. Seed Chaos Experiment Run & Telemetry Windows
        print("[5/6] Seeding Controlled Chaos Experiment Run & 3-Window Telemetry...")
        experiment = Experiment(
            application_id=application.id,
            name="Database Network Latency Injection (350ms)",
            hypothesis="Simulating +350ms packet latency on Postgres connection pool should not cascade into HTTP 504 on API Gateway.",
            target_service_id=target_service.id if target_service else application.id,
            fault_type="NETWORK_LATENCY",
            parameters={"delay_ms": 350, "jitter_ms": 40},
            duration_seconds=30,
            blast_radius_percent=33,
            rollback_strategy="AUTO_WATCHDOG",
            environment="test",
            created_at=now_utc() - timedelta(days=5),
        )
        session.add(experiment)
        await session.flush()

        exp_run = ExperimentRun(
            experiment_id=experiment.id,
            application_id=application.id,
            status="COMPLETED",
            baseline_window={"duration_seconds": 15, "average_latency_ms": 18.2, "error_rate_percent": 0.0, "cpu_usage_percent": 12.4},
            experiment_window={"duration_seconds": 30, "average_latency_ms": 368.5, "error_rate_percent": 14.8, "cpu_usage_percent": 68.2},
            recovery_window={"duration_seconds": 15, "average_latency_ms": 21.0, "error_rate_percent": 0.0, "cpu_usage_percent": 14.1},
            rollback_triggered=False,
            created_at=now_utc() - timedelta(days=5),
        )
        session.add(exp_run)
        await session.flush()

        # 6. Seed Findings, Recommendations & Multi-Audit Reports
        print("[6/6] Seeding Findings, Recommendations, and Trend Audits...")
        finding_1 = Finding(
            application_id=application.id,
            service_id=target_service.id if target_service else application.id,
            experiment_run_id=exp_run.id,
            severity="HIGH",
            category="TIMEOUT_FAILURE",
            title="Database Connection Pool Latency Breach & 504 Gateway Spike",
            observed_behavior="Under +350ms latency fault injection, 14.8% of inbound requests breached the 3.0s SLA, triggering 504 Gateway Timeouts.",
            evidence=[
                {"metric": "p99_latency", "value": "368.5ms", "window": "experiment"},
                {"metric": "error_rate", "value": "14.8%", "window": "experiment"},
            ],
            probable_root_cause="Downstream PostgreSQL connection pool exhausted due to absence of explicit socket read timeout and circuit breaker.",
            impact="Degraded customer checkout experience and lost order transactions during regional database latency spikes.",
            recovery="System self-recovered 12 seconds after netem packet delay was rolled back by safety watchdog.",
            confidence=0.92,
            created_at=now_utc() - timedelta(days=5),
        )
        session.add(finding_1)
        await session.flush()

        rec_1 = Recommendation(
            finding_id=finding_1.id,
            application_id=application.id,
            action="Implement HTTP Client & Database Socket Timeout with Exponential Backoff",
            priority="HIGH",
            rationale="Capping socket timeouts at 1500ms prevents worker threads from blocking indefinitely, shedding load before gateway limits are exceeded.",
            evidence=[{"recommendation_rule": "R-102-TIMEOUT-GOVERNANCE"}],
            confidence=0.95,
            implementation_guidance="Set pool_timeout=2.0 and connect_timeout=1.5 in SQLAlchemy engine configuration. Wrap external calls with tenacity retry decorator.",
            created_at=now_utc() - timedelta(days=5),
        )
        session.add(rec_1)

        # Audit 1: Baseline Historical Audit (Resilience Score: 78.5)
        report_1 = Report(
            application_id=application.id,
            title="Baseline Chaos Audit - Sprint 24",
            executive_summary="Initial autonomous resilience audit completed. System displays strong baseline throughput but exhibits cascading latency vulnerability when database network latency surges.",
            resilience_score=78.5,
            metrics={"test_pass_rate_percent": 100.0, "chaos_containment_percent": 65.0, "recovery_compliance_percent": 88.0},
            findings_count={"CRITICAL": 0, "HIGH": 1, "MEDIUM": 1, "LOW": 0},
            findings_ids=[str(finding_1.id)],
            recommendations_ids=[str(rec_1.id)],
            created_at=now_utc() - timedelta(days=5),
        )
        session.add(report_1)

        # Audit 2: Verified Hardened Audit (Resilience Score: 89.2) - Demonstrating Trajectory
        report_2 = Report(
            application_id=application.id,
            title="Post-Remediation Verification Audit - Sprint 25",
            executive_summary="Secondary verification audit following circuit breaker and timeout hardening. Containment rate increased from 65% to 92%, resulting in an IMPROVING resilience trajectory.",
            resilience_score=89.2,
            metrics={"test_pass_rate_percent": 100.0, "chaos_containment_percent": 92.0, "recovery_compliance_percent": 98.0},
            findings_count={"CRITICAL": 0, "HIGH": 0, "MEDIUM": 1, "LOW": 0},
            findings_ids=[str(finding_1.id)],
            recommendations_ids=[str(rec_1.id)],
            created_at=now_utc() - timedelta(hours=2),
        )
        session.add(report_2)

        await session.commit()

    print("=" * 60)
    print("SUCCESS: Demo Environment Seeded Successfully!")
    print(f"  - Application: Demo E-Commerce Platform ({application.id})")
    print(f"  - Services: {len(service_map)} detected microservices")
    print(f"  - Historical Test Runs: 1 PASSED run")
    print(f"  - Chaos Experiments: 1 completed with 3-window metrics")
    print(f"  - Findings & Recommendations: 1 High-severity finding with AI RAG diff ready")
    print(f"  - Historical Reports: 2 audits (Score: 78.5 -> 89.2 | Trajectory: IMPROVING)")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(seed_demo())
