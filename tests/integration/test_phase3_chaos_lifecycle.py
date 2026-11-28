"""
Phase 3 Integration Tests: Chaos Lab, 3-Window Execution, Watchdog, & Safety Gate.
Verifies end-to-end chaos lifecycle from API registration to worker 3-window observation and recovery.
"""

import pytest
import httpx
import asyncio

BASE_URL = "http://127.0.0.1:8001"


@pytest.mark.asyncio
async def test_chaos_safety_validator_rejects_unsafe_registration():
    """Verify safety guardrail rejects experiment targeting production."""
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=5.0) as client:
        # Get an existing application ID
        apps_res = await client.get("/api/v1/applications")
        assert apps_res.status_code == 200
        apps = apps_res.json()
        assert len(apps) > 0
        app_id = apps[0]["id"]

        # 1. Unsafe: Production environment
        unsafe_prod_res = await client.post(
            "/api/v1/experiments",
            json={
                "application_id": app_id,
                "name": "Unsafe Production Test",
                "hypothesis": "Should be rejected",
                "target_service_id": app_id,
                "fault_type": "CONTAINER_KILL",
                "parameters": {},
                "duration_seconds": 15,
                "blast_radius_percent": 20,
                "environment": "production",
            },
        )
        assert unsafe_prod_res.status_code == 400
        assert "production" in unsafe_prod_res.json()["detail"].lower()

        # 2. Unsafe: Blast radius > 50%
        unsafe_blast_res = await client.post(
            "/api/v1/experiments",
            json={
                "application_id": app_id,
                "name": "Excessive Blast Radius",
                "hypothesis": "Should be rejected",
                "target_service_id": app_id,
                "fault_type": "CONTAINER_KILL",
                "parameters": {},
                "duration_seconds": 15,
                "blast_radius_percent": 80,
                "environment": "local",
            },
        )
        assert unsafe_blast_res.status_code == 400
        assert "blast radius" in unsafe_blast_res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_chaos_experiment_registration_and_run_lifecycle():
    """Verify end-to-end chaos execution with 3 observation windows and findings."""
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=20.0) as client:
        # 1. Get an existing application
        apps_res = await client.get("/api/v1/applications")
        assert apps_res.status_code == 200
        app_id = apps_res.json()[0]["id"]

        # 2. Register valid experiment
        exp_res = await client.post(
            "/api/v1/experiments",
            json={
                "application_id": app_id,
                "name": "Redis Network Latency Surge Experiment",
                "hypothesis": "Target service can tolerate 350ms Redis latency without 5xx cascading crash.",
                "target_service_id": app_id,
                "fault_type": "NETWORK_LATENCY",
                "parameters": {"latency_ms": 350, "jitter_ms": 40},
                "duration_seconds": 5,
                "blast_radius_percent": 30,
                "environment": "local",
            },
        )
        assert exp_res.status_code == 201
        exp_data = exp_res.json()
        exp_id = exp_data["id"]

        # 3. Trigger approval gate to enqueue run
        run_res = await client.post(f"/api/v1/experiments/{exp_id}/run")
        assert run_res.status_code == 202
        run_data = run_res.json()
        run_id = run_data["run_id"]
        assert run_data["status"] == "APPROVED"

        # 4. Wait for background worker to execute 3-window lifecycle
        completed = False
        for _ in range(12):  # up to 12s polling
            await asyncio.sleep(1.0)
            status_res = await client.get(f"/api/v1/experiments/runs/{run_id}")
            assert status_res.status_code == 200
            run_status = status_res.json()
            if run_status["status"] == "COMPLETED":
                completed = True
                break

        assert completed, "ExperimentRun must complete within observation window"
        assert run_status["baseline_window"] is not None
        assert run_status["experiment_window"] is not None
        assert run_status["recovery_window"] is not None

        # Verify 3 telemetry windows
        assert run_status["baseline_window"]["error_rate_percent"] == 0.0
        assert run_status["experiment_window"]["fault_active"] is True
        assert run_status["experiment_window"]["p50_latency_ms"] > 300.0  # Degraded
        assert run_status["recovery_window"]["steady_state_restored"] is True  # Recovered


@pytest.mark.asyncio
async def test_chaos_emergency_abort():
    """Verify emergency abort endpoint immediately marks run as ABORTED."""
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        apps_res = await client.get("/api/v1/applications")
        app_id = apps_res.json()[0]["id"]

        exp_res = await client.post(
            "/api/v1/experiments",
            json={
                "application_id": app_id,
                "name": "Abortable Container Fault",
                "hypothesis": "Test immediate manual abort",
                "target_service_id": app_id,
                "fault_type": "CONTAINER_KILL",
                "parameters": {},
                "duration_seconds": 30,
                "blast_radius_percent": 25,
                "environment": "local",
            },
        )
        assert exp_res.status_code == 201
        exp_id = exp_res.json()["id"]

        run_res = await client.post(f"/api/v1/experiments/{exp_id}/run")
        run_id = run_res.json()["run_id"]

        abort_res = await client.post(f"/api/v1/experiments/runs/{run_id}/abort")
        assert abort_res.status_code == 200
        abort_data = abort_res.json()
        assert abort_data["status"] == "ABORTED"
