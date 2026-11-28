"""
Main FastAPI Application Entrypoint for CHAOS-INTEL Backbone (Person 3).
"""

from contextlib import asynccontextmanager
import sys
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure api root and workspace root are in sys.path
API_ROOT = Path(__file__).resolve().parent
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

WORKSPACE_ROOT = API_ROOT.parent.parent
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

try:
    from core.config import settings
    from core.database import engine, Base
    import models.entities  # Registers all 13 tables onto Base.metadata
    from api.routes import applications, test_runs, experiments, findings, reports
except ImportError:
    from .core.config import settings
    from .core.database import engine, Base
    from .models import entities
    from .api.routes import applications, test_runs, experiments, findings, reports


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initializes tables on startup if not already created."""
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception as e:
        print(f"Warning: Could not auto-initialize tables: {e}")
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Intelligent Autonomous Software Resilience & Failure Discovery Platform API Backbone.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS Configuration for Person 4 (React + Vite)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Subsystem Routers under /api/v1
app.include_router(applications.router, prefix=settings.API_V1_PREFIX)
app.include_router(test_runs.router, prefix=settings.API_V1_PREFIX)
app.include_router(experiments.router, prefix=settings.API_V1_PREFIX)
app.include_router(findings.router, prefix=settings.API_V1_PREFIX)
app.include_router(reports.router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["Health"])
async def health_check():
    """System liveness probe."""
    return {
        "status": "healthy",
        "platform": "CHAOS-INTEL",
        "environment": settings.ENVIRONMENT,
        "version": "1.0.0",
    }
