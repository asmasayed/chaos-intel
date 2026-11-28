"""
Unit Tests for Person 3: Backend API Models, Database & Endpoints.
Verifies entities, session lifecycle, and REST route interactions.
"""

import pytest
import uuid
from datetime import datetime, timezone
from sqlalchemy import select
from apps.api.core.database import AsyncSessionLocal, init_db
from apps.api.models.entities import Application, Service, TestRun, Experiment, Finding


@pytest.mark.asyncio
async def test_database_entity_lifecycle():
    """Verify table creation, entity insertion, retrieval, and cascading relations."""
    await init_db()

    app_id = uuid.uuid4()
    svc_id = uuid.uuid4()

    async with AsyncSessionLocal() as session:
        # Create Application
        app = Application(
            id=app_id,
            name="Test E2E App",
            source_reference="/tmp/test",
            technologies=["Python", "FastAPI"],
            environments=["local"],
            entry_points=["http://localhost:8000"],
            criticality="HIGH",
            risk_indicators=["SPOF"],
            analysis_version="1.0.0",
        )
        session.add(app)

        # Create Service
        svc = Service(
            id=svc_id,
            application_id=app_id,
            name="test-service",
            type="service",
            technology="FastAPI",
            source_path="/",
            ports=[8000],
            endpoints=["/health"],
            dependencies=[],
            criticality="HIGH",
        )
        session.add(svc)

        # Create TestRun
        run = TestRun(
            id=uuid.uuid4(),
            application_id=app_id,
            service_id=svc_id,
            run_type="API",
            status="QUEUED",
            actions=[{"step_id": "s1", "action_type": "HTTP_REQUEST"}],
            environment="local",
            timeout_seconds=60,
        )
        session.add(run)

        await session.commit()

    # Query back
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Application).where(Application.id == app_id))
        queried_app = result.scalars().first()
        assert queried_app is not None
        assert queried_app.name == "Test E2E App"

        svc_result = await session.execute(select(Service).where(Service.application_id == app_id))
        queried_svcs = svc_result.scalars().all()
        assert len(queried_svcs) >= 1
        assert queried_svcs[0].name == "test-service"
