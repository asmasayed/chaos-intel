"""
Resilience Reports API Router for CHAOS-INTEL Backend (Person 3 + Person 4).
Generates, stores, queries, and exports comprehensive application resilience scorecards.
"""

from __future__ import annotations
from typing import Dict, Any, List, Optional
from uuid import UUID, uuid4
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

try:
    from core.database import get_db
    from models.entities import Report, Finding, Recommendation, Application, TestRun, ExperimentRun
    from services.failure_intelligence.report_generator import ResilienceReportGenerator
except ImportError:
    from ...core.database import get_db
    from ...models.entities import Report, Finding, Recommendation, Application, TestRun, ExperimentRun
    from services.failure_intelligence.report_generator import ResilienceReportGenerator


router = APIRouter(prefix="/reports", tags=["Resilience Reports"])


class GenerateReportRequest(BaseModel):
    application_id: UUID
    title: Optional[str] = None


@router.get("", response_model=List[Dict[str, Any]])
async def list_reports(
    application_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Lists generated resilience reports with summary metrics."""
    query = select(Report).order_by(Report.created_at.desc())
    if application_id:
        query = query.where(Report.application_id == application_id)

    result = await db.execute(query)
    reports = result.scalars().all()

    return [
        {
            "id": str(r.id),
            "application_id": str(r.application_id),
            "title": r.title,
            "executive_summary": r.executive_summary,
            "resilience_score": r.resilience_score,
            "metrics": r.metrics,
            "findings_count": r.findings_count,
            "created_at": r.created_at.isoformat() + "Z",
        }
        for r in reports
    ]


@router.get("/trends", response_model=Dict[str, Any])
async def get_resilience_trends(
    application_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Computes cross-run resilience trajectory, delta improvements, and historical score progression.
    """
    query = select(Report).order_by(Report.created_at.asc())
    if application_id:
        query = query.where(Report.application_id == application_id)

    result = await db.execute(query)
    reports = result.scalars().all()

    if not reports:
        return {
            "trajectory": "INSUFFICIENT_DATA",
            "delta_score": 0.0,
            "latest_score": 0.0,
            "data_points": [],
        }

    points = [
        {
            "report_id": str(r.id),
            "title": r.title,
            "resilience_score": r.resilience_score,
            "critical_findings": (r.findings_count or {}).get("critical", 0),
            "high_findings": (r.findings_count or {}).get("high", 0),
            "created_at": r.created_at.isoformat() + "Z",
        }
        for r in reports
    ]

    first_score = reports[0].resilience_score
    latest_score = reports[-1].resilience_score
    delta = round(latest_score - first_score, 1)

    if len(reports) == 1:
        trajectory = "BASELINE_ESTABLISHED"
    elif delta >= 3.0:
        trajectory = "IMPROVING"
    elif delta <= -3.0:
        trajectory = "DEGRADING"
    else:
        trajectory = "STABLE"

    return {
        "trajectory": trajectory,
        "delta_score": delta,
        "latest_score": latest_score,
        "total_audits": len(reports),
        "data_points": points,
    }


@router.post("/generate", response_model=Dict[str, Any], status_code=201)
async def generate_report_endpoint(
    req: GenerateReportRequest,
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Triggers deterministic resilience report generation for an application,
    synthesizing findings, recommendations, and test/chaos execution metrics.
    """
    # 1. Fetch Application
    app_res = await db.execute(select(Application).where(Application.id == req.application_id))
    app_obj = app_res.scalars().first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found")

    # 2. Fetch Findings
    findings_res = await db.execute(
        select(Finding).where(Finding.application_id == req.application_id)
    )
    findings_db = findings_res.scalars().all()
    findings_data = [
        {
            "id": str(f.id),
            "severity": f.severity,
            "category": f.category,
            "title": f.title,
            "observed_behavior": f.observed_behavior,
            "probable_root_cause": f.probable_root_cause,
            "impact": f.impact,
            "confidence": f.confidence,
        }
        for f in findings_db
    ]

    # 3. Fetch Recommendations
    recs_res = await db.execute(
        select(Recommendation).where(Recommendation.application_id == req.application_id)
    )
    recs_db = recs_res.scalars().all()
    recs_data = [
        {
            "id": str(r.id),
            "finding_id": str(r.finding_id),
            "action": r.action,
            "priority": r.priority,
            "rationale": r.rationale,
            "implementation_guidance": r.implementation_guidance,
            "confidence": r.confidence,
        }
        for r in recs_db
    ]

    # 4. Count Test Runs & Chaos Runs
    tr_count = await db.scalar(
        select(func.count(TestRun.id)).where(TestRun.application_id == req.application_id)
    ) or 0

    exp_count = await db.scalar(
        select(func.count(ExperimentRun.id)).where(ExperimentRun.application_id == req.application_id)
    ) or 0

    # 5. Generate structured report
    report_dict = ResilienceReportGenerator.generate_report(
        application_id=req.application_id,
        application_name=app_obj.name,
        findings=findings_data,
        recommendations=recs_data,
        test_runs_count=tr_count,
        test_steps_passed=max(0, tr_count - len(findings_data)),
        experiments_count=exp_count,
        experiments_survived=max(0, exp_count - len(findings_data)),
    )

    if req.title:
        report_dict["title"] = req.title

    # 6. Persist Report Entity
    report_entity = Report(
        id=UUID(report_dict["id"]),
        application_id=req.application_id,
        title=report_dict["title"],
        executive_summary=report_dict["executive_summary"],
        resilience_score=report_dict["resilience_score"],
        metrics=report_dict["metrics"],
        findings_count=report_dict["findings_count"],
        findings_ids=report_dict["findings_ids"],
        recommendations_ids=report_dict["recommendations_ids"],
    )
    db.add(report_entity)
    await db.commit()

    return report_dict


@router.get("/{report_id}")
async def get_report(report_id: UUID, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Retrieves full details of a specific resilience report."""
    res = await db.execute(select(Report).where(Report.id == report_id))
    report = res.scalars().first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    # Fetch referenced findings
    findings = []
    if report.findings_ids:
        f_uuids = [UUID(fid) for fid in report.findings_ids if fid]
        if f_uuids:
            f_res = await db.execute(select(Finding).where(Finding.id.in_(f_uuids)))
            findings = [
                {
                    "id": str(f.id),
                    "severity": f.severity,
                    "category": f.category,
                    "title": f.title,
                    "observed_behavior": f.observed_behavior,
                    "probable_root_cause": f.probable_root_cause,
                    "impact": f.impact,
                    "confidence": f.confidence,
                }
                for f in f_res.scalars().all()
            ]

    # Fetch referenced recommendations
    recommendations = []
    if report.recommendations_ids:
        r_uuids = [UUID(rid) for rid in report.recommendations_ids if rid]
        if r_uuids:
            r_res = await db.execute(select(Recommendation).where(Recommendation.id.in_(r_uuids)))
            recommendations = [
                {
                    "id": str(r.id),
                    "action": r.action,
                    "priority": r.priority,
                    "rationale": r.rationale,
                    "implementation_guidance": r.implementation_guidance,
                    "confidence": r.confidence,
                }
                for r in r_res.scalars().all()
            ]

    return {
        "id": str(report.id),
        "application_id": str(report.application_id),
        "title": report.title,
        "executive_summary": report.executive_summary,
        "resilience_score": report.resilience_score,
        "metrics": report.metrics,
        "findings_count": report.findings_count,
        "findings": findings,
        "recommendations": recommendations,
        "created_at": report.created_at.isoformat() + "Z",
    }


@router.get("/{report_id}/export")
async def export_report(
    report_id: UUID,
    format: str = Query("markdown", regex="^(markdown|json)$"),
    db: AsyncSession = Depends(get_db),
):
    """Exports a report in GitHub-flavored Markdown or JSON format."""
    report_data = await get_report(report_id, db)
    if format == "json":
        return report_data

    markdown_text = ResilienceReportGenerator.export_to_markdown(report_data)
    return PlainTextResponse(content=markdown_text, media_type="text/markdown")
