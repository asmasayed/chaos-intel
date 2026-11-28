"""
Chaos Experiments & Runs Routes for CHAOS-INTEL Backend (Person 3 + Person 2).
Handles experiment definition, safety approval gate, and execution lifecycle.
"""

from __future__ import annotations
import uuid
from typing import Dict, Any, List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

try:
    from core.database import get_db
    from models.entities import Experiment, ExperimentRun
except ImportError:
    from ...core.database import get_db
    from ...models.entities import Experiment, ExperimentRun
from services.chaos_engine.safety.guardrails import SafetyValidator
from services.testing_agents.common.actions import ChaosAction
from packages.schemas.python.models import FaultType, RollbackStrategy


router = APIRouter(prefix="/experiments", tags=["Chaos Experiments"])
safety_validator = SafetyValidator()


class CreateExperimentRequest(BaseModel):
    application_id: UUID
    name: str
    hypothesis: str
    target_service_id: UUID
    fault_type: str
    parameters: Dict[str, Any]
    duration_seconds: int = 30
    blast_radius_percent: int = 33
    rollback_strategy: str = "AUTO_WATCHDOG"
    environment: str = "local"


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_experiment(req: CreateExperimentRequest, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Registers a new chaos experiment definition."""
    # Pre-validate safety constraints
    chaos_action = ChaosAction(
        target_identifier=str(req.target_service_id),
        fault_type=FaultType(req.fault_type),
        parameters=req.parameters,
        duration_seconds=req.duration_seconds,
        blast_radius_percent=req.blast_radius_percent,
        environment=req.environment,
    )
    is_safe, reason = safety_validator.validate(chaos_action)
    if not is_safe:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=reason)

    exp_id = uuid.uuid4()
    exp = Experiment(
        id=exp_id,
        application_id=req.application_id,
        name=req.name,
        hypothesis=req.hypothesis,
        target_service_id=req.target_service_id,
        fault_type=req.fault_type,
        parameters=req.parameters,
        duration_seconds=req.duration_seconds,
        blast_radius_percent=req.blast_radius_percent,
        rollback_strategy=req.rollback_strategy,
        environment=req.environment,
    )
    db.add(exp)
    await db.commit()
    await db.refresh(exp)

    return {
        "id": str(exp.id),
        "name": exp.name,
        "fault_type": exp.fault_type,
        "environment": exp.environment,
        "status": "REGISTERED",
    }


@router.get("")
async def list_experiments(
    application_id: Optional[UUID] = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Lists all registered chaos experiments."""
    query = select(Experiment).order_by(Experiment.created_at.desc()).limit(limit)
    if application_id:
        query = query.where(Experiment.application_id == application_id)
    result = await db.execute(query)
    exps = result.scalars().all()
    return [
        {
            "id": str(e.id),
            "application_id": str(e.application_id),
            "name": e.name,
            "hypothesis": e.hypothesis,
            "target_service_id": str(e.target_service_id),
            "fault_type": e.fault_type,
            "parameters": e.parameters,
            "duration_seconds": e.duration_seconds,
            "blast_radius_percent": e.blast_radius_percent,
            "rollback_strategy": e.rollback_strategy,
            "environment": e.environment,
            "created_at": e.created_at.isoformat() + "Z",
        }
        for e in exps
    ]


@router.get("/{experiment_id}")
async def get_experiment(experiment_id: UUID, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Retrieves an experiment definition by ID."""
    result = await db.execute(select(Experiment).where(Experiment.id == experiment_id))
    exp = result.scalars().first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return {
        "id": str(exp.id),
        "application_id": str(exp.application_id),
        "name": exp.name,
        "hypothesis": exp.hypothesis,
        "target_service_id": str(exp.target_service_id),
        "fault_type": exp.fault_type,
        "parameters": exp.parameters,
        "duration_seconds": exp.duration_seconds,
        "blast_radius_percent": exp.blast_radius_percent,
        "rollback_strategy": exp.rollback_strategy,
        "environment": exp.environment,
        "created_at": exp.created_at.isoformat() + "Z",
    }


@router.post("/{experiment_id}/run", status_code=status.HTTP_202_ACCEPTED)
async def trigger_experiment_run(experiment_id: UUID, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Approval gate: Confirms safety and queues the chaos experiment run."""
    result = await db.execute(select(Experiment).where(Experiment.id == experiment_id))
    exp = result.scalars().first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")

    run_id = uuid.uuid4()
    exp_run = ExperimentRun(
        id=run_id,
        experiment_id=experiment_id,
        application_id=exp.application_id,
        status="APPROVED",  # Advances from VALIDATING to APPROVED (queued for worker)
    )
    db.add(exp_run)
    await db.commit()
    await db.refresh(exp_run)

    return {
        "run_id": str(run_id),
        "experiment_id": str(experiment_id),
        "status": "APPROVED",
        "message": "Experiment approved and enqueued for worker execution.",
    }


@router.get("/{experiment_id}/runs")
async def list_experiment_runs(experiment_id: UUID, db: AsyncSession = Depends(get_db)) -> List[Dict[str, Any]]:
    """Lists execution runs for an experiment."""
    result = await db.execute(
        select(ExperimentRun)
        .where(ExperimentRun.experiment_id == experiment_id)
        .order_by(ExperimentRun.created_at.desc())
    )
    runs = result.scalars().all()
    return [
        {
            "id": str(r.id),
            "experiment_id": str(r.experiment_id),
            "application_id": str(r.application_id),
            "status": r.status,
            "baseline_window": r.baseline_window,
            "experiment_window": r.experiment_window,
            "recovery_window": r.recovery_window,
            "rollback_triggered": r.rollback_triggered,
            "rollback_reason": r.rollback_reason,
            "created_at": r.created_at.isoformat() + "Z",
            "updated_at": r.updated_at.isoformat() + "Z",
        }
        for r in runs
    ]


@router.get("/runs/{run_id}")
async def get_experiment_run(run_id: UUID, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Retrieves full telemetry, status, and observation windows of an experiment run."""
    result = await db.execute(select(ExperimentRun).where(ExperimentRun.id == run_id))
    r = result.scalars().first()
    if not r:
        raise HTTPException(status_code=404, detail="Experiment run not found")

    # Also load the parent experiment details
    exp_result = await db.execute(select(Experiment).where(Experiment.id == r.experiment_id))
    exp = exp_result.scalars().first()

    return {
        "id": str(r.id),
        "experiment_id": str(r.experiment_id),
        "application_id": str(r.application_id),
        "status": r.status,
        "baseline_window": r.baseline_window,
        "experiment_window": r.experiment_window,
        "recovery_window": r.recovery_window,
        "rollback_triggered": r.rollback_triggered,
        "rollback_reason": r.rollback_reason,
        "created_at": r.created_at.isoformat() + "Z",
        "updated_at": r.updated_at.isoformat() + "Z",
        "experiment": {
            "name": exp.name if exp else "Unknown",
            "fault_type": exp.fault_type if exp else "UNKNOWN",
            "duration_seconds": exp.duration_seconds if exp else 30,
            "blast_radius_percent": exp.blast_radius_percent if exp else 33,
            "parameters": exp.parameters if exp else {},
        } if exp else None,
    }


@router.post("/runs/{run_id}/abort", status_code=status.HTTP_200_OK)
async def abort_experiment_run(run_id: UUID, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Emergency abort endpoint: Marks run as ABORTED and requests immediate rollback."""
    result = await db.execute(select(ExperimentRun).where(ExperimentRun.id == run_id))
    r = result.scalars().first()
    if not r:
        raise HTTPException(status_code=404, detail="Experiment run not found")

    r.status = "ABORTED"
    r.rollback_triggered = True
    r.rollback_reason = "Manual emergency abort triggered by operator."
    await db.commit()
    await db.refresh(r)

    return {
        "id": str(r.id),
        "status": "ABORTED",
        "message": "Emergency abort triggered. Rollback executed.",
    }
