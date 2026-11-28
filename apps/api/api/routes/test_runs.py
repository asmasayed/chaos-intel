"""
Test Execution & Results Routes for CHAOS-INTEL Backend (Person 3 + Person 2).
Handles test dispatching, status checks, and normalized result ingestion.
"""

from __future__ import annotations
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

try:
    from core.database import get_db
    from models.entities import TestRun, TestResult
except ImportError:
    from ...core.database import get_db
    from ...models.entities import TestRun, TestResult
from services.testing_agents.api.client import ApiTestRunner
from services.testing_agents.common.actions import TestAction


router = APIRouter(prefix="/test-runs", tags=["Test Runs"])


class CreateTestRunRequest(BaseModel):
    application_id: UUID
    service_id: Optional[UUID] = None
    run_type: str = "API"  # UI, API, PERFORMANCE
    actions: List[Dict[str, Any]]
    environment: str = "local"
    timeout_seconds: int = 300


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def create_test_run(req: CreateTestRunRequest, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Creates a new TestRun record in QUEUED state and dispatches to background worker."""
    run_id = uuid.uuid4()
    test_run = TestRun(
        id=run_id,
        application_id=req.application_id,
        service_id=req.service_id,
        run_type=req.run_type,
        status="QUEUED",
        actions=req.actions,
        environment=req.environment,
        timeout_seconds=req.timeout_seconds,
    )
    db.add(test_run)
    await db.commit()
    await db.refresh(test_run)

    return {
        "run_id": str(run_id),
        "status": "QUEUED",
        "message": "Test run queued for background execution.",
    }


@router.get("")
async def list_test_runs(
    application_id: Optional[UUID] = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Lists test runs, ordered by most recently created."""
    query = select(TestRun).order_by(TestRun.created_at.desc()).limit(limit)
    if application_id:
        query = query.where(TestRun.application_id == application_id)
    result = await db.execute(query)
    runs = result.scalars().all()
    return [
        {
            "id": str(r.id),
            "application_id": str(r.application_id),
            "service_id": str(r.service_id) if r.service_id else None,
            "run_type": r.run_type,
            "status": r.status,
            "environment": r.environment,
            "created_at": r.created_at.isoformat() + "Z",
            "completed_at": r.completed_at.isoformat() + "Z" if r.completed_at else None,
        }
        for r in runs
    ]


@router.get("/{run_id}")
async def get_test_run(run_id: UUID, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Retrieves current status and normalized execution results of a test run."""
    result = await db.execute(select(TestRun).where(TestRun.id == run_id))
    test_run = result.scalars().first()
    if not test_run:
        raise HTTPException(status_code=404, detail="Test run not found")

    res_result = await db.execute(select(TestResult).where(TestResult.run_id == run_id))
    test_res = res_result.scalars().first()

    response: Dict[str, Any] = {
        "id": str(test_run.id),
        "application_id": str(test_run.application_id),
        "run_type": test_run.run_type,
        "status": test_run.status,
        "environment": test_run.environment,
        "created_at": test_run.created_at.isoformat() + "Z",
    }

    if test_res:
        response["result"] = {
            "status": test_res.status,
            "duration_ms": test_res.duration_ms,
            "steps_total": test_res.steps_total,
            "steps_passed": test_res.steps_passed,
            "steps_failed": test_res.steps_failed,
            "step_results": test_res.step_results,
            "metrics_summary": test_res.metrics_summary,
            "screenshot_uris": test_res.screenshot_uris,
        }

    return response
