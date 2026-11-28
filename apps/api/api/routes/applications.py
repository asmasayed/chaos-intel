"""
Application Analysis & Catalog Routes for CHAOS-INTEL Backend (Person 3 + Person 1).
Exposes REST endpoints to analyze codebases and retrieve canonical application graphs.
"""

from __future__ import annotations
from typing import List, Dict, Any, Optional
from uuid import UUID, uuid4
import io
import zipfile
import shutil
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query, status, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

try:
    from core.database import get_db, init_db
    from models.entities import Application, Service
except ImportError:
    from ...core.database import get_db, init_db
    from ...models.entities import Application, Service

from services.application_intelligence.pipeline import ApplicationIntelligencePipeline


router = APIRouter(prefix="/applications", tags=["Applications"])
pipeline = ApplicationIntelligencePipeline()


class AnalyzeRequest(BaseModel):
    source_path: str
    app_name: str = "Discovered Application"


async def _persist_analyzed_application(analysis_result: Dict[str, Any], db: AsyncSession) -> None:
    """Persists canonical application and microservice entities into the database."""
    app_data = analysis_result["application"]
    services_data = analysis_result["services"]

    await init_db()

    new_app = Application(
        id=UUID(app_data["id"]),
        name=app_data["name"],
        source_reference=app_data["source_reference"],
        technologies=app_data["technologies"],
        environments=app_data["environments"],
        entry_points=app_data["entry_points"],
        criticality=app_data["criticality"],
        risk_indicators=app_data["risk_indicators"],
        analysis_version=app_data["analysis_version"],
    )
    db.add(new_app)

    for s_data in services_data:
        svc = Service(
            id=UUID(s_data["id"]),
            application_id=new_app.id,
            name=s_data["name"],
            type=s_data["type"],
            technology=s_data["technology"],
            source_path=s_data["source_path"],
            ports=s_data["ports"],
            endpoints=s_data["endpoints"],
            dependencies=s_data["dependencies"],
            criticality=s_data["criticality"],
            metadata_json=s_data["metadata"],
        )
        db.add(svc)

    await db.commit()
    await db.refresh(new_app)


@router.post("/analyze", status_code=status.HTTP_201_CREATED)
async def analyze_application(req: AnalyzeRequest, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Triggers static analysis pipeline (P1) on a local path and persists the canonical application model (P3)."""
    target_path = Path(req.source_path)
    if not target_path.exists():
        curr = Path(__file__).resolve()
        while curr.parent != curr:
            if (curr / "packages").exists() or (curr / "examples").exists():
                candidate = curr / req.source_path
                if candidate.exists():
                    target_path = candidate
                    break
            curr = curr.parent

    try:
        analysis_result = pipeline.analyze(str(target_path), req.app_name)
    except FileNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Analysis failure: {str(e)}")

    await _persist_analyzed_application(analysis_result, db)
    return analysis_result


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_application(
    file: UploadFile = File(...),
    app_name: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Uploads a ZIP archive of an application repository, extracts securely, and analyzes architecture (P1 -> P3)."""
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Please upload a .zip archive of your target codebase or manifests.",
        )

    upload_id = uuid4().hex[:12]
    temp_dir = Path("data/uploads") / upload_id
    temp_dir.mkdir(parents=True, exist_ok=True)

    try:
        content = await file.read()
        with zipfile.ZipFile(io.BytesIO(content)) as zip_ref:
            # Zip Slip security protection against path traversal
            for member in zip_ref.infolist():
                target_dest = (temp_dir / member.filename).resolve()
                if not str(target_dest).startswith(str(temp_dir.resolve())):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Security violation: Path traversal detected in ZIP member '{member.filename}'.",
                    )
            zip_ref.extractall(temp_dir)

        clean_name = app_name if (app_name and app_name.strip()) else Path(file.filename).stem
        analysis_result = pipeline.analyze(str(temp_dir), clean_name)
    except zipfile.BadZipFile:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Corrupted or invalid ZIP archive.")
    except Exception as e:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Analysis failed: {str(e)}")

    await _persist_analyzed_application(analysis_result, db)
    return analysis_result


@router.get("", response_model=List[Dict[str, Any]])
async def list_applications(db: AsyncSession = Depends(get_db)) -> List[Dict[str, Any]]:
    """Returns list of registered applications."""
    await init_db()
    result = await db.execute(select(Application).order_by(Application.created_at.desc()))
    apps = result.scalars().all()
    return [
        {
            "id": str(a.id),
            "name": a.name,
            "source_reference": a.source_reference,
            "technologies": a.technologies,
            "criticality": a.criticality,
            "risk_indicators": a.risk_indicators,
            "created_at": a.created_at.isoformat() + "Z",
        }
        for a in apps
    ]


@router.get("/{app_id}")
async def get_application(app_id: UUID, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Returns detailed application model and associated services."""
    result = await db.execute(select(Application).where(Application.id == app_id))
    app_obj = result.scalars().first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found")

    svc_result = await db.execute(select(Service).where(Service.application_id == app_id))
    services = svc_result.scalars().all()

    return {
        "id": str(app_obj.id),
        "name": app_obj.name,
        "source_reference": app_obj.source_reference,
        "technologies": app_obj.technologies,
        "criticality": app_obj.criticality,
        "risk_indicators": app_obj.risk_indicators,
        "services": [
            {
                "id": str(s.id),
                "name": s.name,
                "type": s.type,
                "technology": s.technology,
                "ports": s.ports,
                "endpoints": s.endpoints,
                "criticality": s.criticality,
            }
            for s in services
        ],
        "created_at": app_obj.created_at.isoformat() + "Z",
    }
