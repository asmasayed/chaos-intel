"""
Findings & Recommendations Routes for CHAOS-INTEL Backend (Person 3 + Person 4).
Exposes discovered resilience issues, root cause analyses, and prescribed remediations.
"""

from __future__ import annotations
from typing import Dict, Any, List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

try:
    from core.database import get_db
    from models.entities import Finding, Recommendation
except ImportError:
    from ...core.database import get_db
    from ...models.entities import Finding, Recommendation


router = APIRouter(prefix="/findings", tags=["Findings & Recommendations"])


@router.get("", response_model=List[Dict[str, Any]])
async def list_findings(
    application_id: Optional[UUID] = None,
    severity: Optional[str] = None,
    category: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Lists findings with optional filtering by application, severity, or category."""
    query = select(Finding).order_by(Finding.created_at.desc())
    if application_id:
        query = query.where(Finding.application_id == application_id)
    if severity:
        query = query.where(Finding.severity == severity.upper())
    if category:
        query = query.where(Finding.category == category.upper())

    result = await db.execute(query)
    findings = result.scalars().all()

    return [
        {
            "id": str(f.id),
            "application_id": str(f.application_id),
            "service_id": str(f.service_id),
            "severity": f.severity,
            "category": f.category,
            "title": f.title,
            "observed_behavior": f.observed_behavior,
            "probable_root_cause": f.probable_root_cause,
            "impact": f.impact,
            "confidence": f.confidence,
            "created_at": f.created_at.isoformat() + "Z",
        }
        for f in findings
    ]


@router.get("/{finding_id}")
async def get_finding(finding_id: UUID, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Retrieves full details of a finding including evidence links and recommendations."""
    result = await db.execute(select(Finding).where(Finding.id == finding_id))
    finding = result.scalars().first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    rec_result = await db.execute(select(Recommendation).where(Recommendation.finding_id == finding_id))
    recommendations = rec_result.scalars().all()

    return {
        "id": str(finding.id),
        "application_id": str(finding.application_id),
        "service_id": str(finding.service_id),
        "severity": finding.severity,
        "category": finding.category,
        "title": finding.title,
        "observed_behavior": finding.observed_behavior,
        "evidence": finding.evidence,
        "probable_root_cause": finding.probable_root_cause,
        "impact": finding.impact,
        "recovery": finding.recovery,
        "confidence": finding.confidence,
        "recommendations": [
            {
                "id": str(r.id),
                "action": r.action,
                "priority": r.priority,
                "rationale": r.rationale,
                "confidence": r.confidence,
                "guidance": r.implementation_guidance,
            }
            for r in recommendations
        ],
        "created_at": finding.created_at.isoformat() + "Z",
    }


@router.get("/{finding_id}/assistant")
async def get_remediation_assistant(finding_id: UUID, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """
    RAG-powered Contextual AI Remediation Assistant:
    Retrieves source code context from the target repository and generates a unified git diff
    with line-accurate patches for the finding.
    """
    from services.application_intelligence.rag.codebase_indexer import CodebaseSemanticIndexer

    res = await db.execute(select(Finding).where(Finding.id == finding_id))
    finding = res.scalars().first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    indexer = CodebaseSemanticIndexer()
    patch_result = indexer.generate_contextual_patch(
        finding_id=str(finding.id),
        finding_category=finding.category,
        service_name=str(finding.service_id),
        observed_behavior=finding.observed_behavior,
    )

    return patch_result.model_dump()
