"""
Asynchronous API Test Worker for CHAOS-INTEL (Person 2 + Person 3).
Polls for QUEUED TestRuns, executes HTTPX test suites, records latencies, and creates Findings on failure.
"""

import asyncio
import sys
import uuid
from datetime import datetime
from pathlib import Path
from sqlalchemy import select

# Add workspace root to sys.path
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

from apps.api.core.database import AsyncSessionLocal
from apps.api.models.entities import TestRun, TestResult, Finding, Recommendation
from services.testing_agents.api.client import ApiTestRunner
from services.testing_agents.common.actions import TestAction


async def process_test_run(run_id: uuid.UUID):
    """Executes a single test run asynchronously and updates database."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(TestRun).where(TestRun.id == run_id))
        test_run = result.scalars().first()
        if not test_run or test_run.status != "QUEUED":
            return

        print(f"[*] Worker picked up TestRun: {run_id} ({test_run.run_type})")
        test_run.status = "RUNNING"
        test_run.started_at = datetime.utcnow()
        await session.commit()

        # Parse actions
        test_actions = [
            TestAction(
                step_id=a.get("step_id", f"step_{i}"),
                action_type=a.get("action_type", "HTTP_REQUEST"),
                parameters=a.get("parameters", {}),
            )
            for i, a in enumerate(test_run.actions)
        ]

        # Execute tests via HTTPX runner
        runner = ApiTestRunner(base_url="http://localhost:8000")
        exec_output = await runner.execute_suite(test_actions)

        # Persist TestResult
        test_result = TestResult(
            id=uuid.uuid4(),
            run_id=test_run.id,
            status=exec_output["status"],
            duration_ms=exec_output["duration_ms"],
            steps_total=exec_output["steps_total"],
            steps_passed=exec_output["steps_passed"],
            steps_failed=exec_output["steps_failed"],
            step_results=exec_output["step_results"],
            metrics_summary=exec_output["metrics_summary"],
        )
        session.add(test_result)

        test_run.status = exec_output["status"]
        test_run.completed_at = datetime.utcnow()

        # If tests failed, trigger deterministic failure detector & create Finding
        if exec_output["status"] == "FAILED":
            finding_id = uuid.uuid4()
            failed_steps = [s for s in exec_output["step_results"] if s.get("status") == "FAILED"]
            error_details = failed_steps[0].get("error", "Unknown error") if failed_steps else "Assertion failed"

            finding = Finding(
                id=finding_id,
                application_id=test_run.application_id,
                service_id=test_run.service_id or uuid.uuid4(),
                test_run_id=test_run.id,
                severity="HIGH",
                category="TIMEOUT_FAILURE" if "timed out" in error_details.lower() else "UNHANDLED_EXCEPTION",
                title=f"Test Suite Failure on {test_run.run_type} workflow",
                observed_behavior=f"Workflow failed: {error_details}",
                evidence=[{"type": "LOG_SNIPPET", "description": "Worker test output", "uri": ""}],
                probable_root_cause=f"Step execution failure: {error_details}",
                impact="User workflow interrupted.",
                recovery="Retry after backend recovery.",
                confidence=0.92,
            )
            session.add(finding)

            recommendation = Recommendation(
                id=uuid.uuid4(),
                finding_id=finding_id,
                application_id=test_run.application_id,
                action="Check target service availability and configure timeout retries",
                priority="HIGH",
                rationale="Prevents repeated cascading test failures.",
                confidence=0.9,
            )
            session.add(recommendation)

        await session.commit()
        print(f"[+] TestRun {run_id} completed with status: {exec_output['status']}")


async def run_worker_loop():
    """Continuous polling loop for QUEUED jobs."""
    print("==================================================")
    print(" CHAOS-INTEL Background Test Worker Started")
    print(" Polling for QUEUED test runs...")
    print("==================================================")
    while True:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(TestRun.id).where(TestRun.status == "QUEUED").limit(5)
                )
                queued_ids = result.scalars().all()

            for q_id in queued_ids:
                await process_test_run(q_id)

        except Exception as e:
            print(f"[!] Worker polling error: {e}")

        await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(run_worker_loop())
