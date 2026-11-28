"""
Integration Tests for CHAOS-INTEL FastAPI Server.
Tests HTTP endpoints via httpx client against the running backend server.
"""

import pytest
import httpx

BASE_URL = "http://127.0.0.1:8001"


@pytest.mark.asyncio
async def test_api_health():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=5.0) as client:
        res = await client.get("/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "healthy"
        assert data["platform"] == "CHAOS-INTEL"


@pytest.mark.asyncio
async def test_api_list_applications():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=5.0) as client:
        res = await client.get("/api/v1/applications")
        assert res.status_code == 200
        data = res.json()
        assert isinstance(data, list)
        assert len(data) >= 1


@pytest.mark.asyncio
async def test_api_analyze_and_enqueue_test():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        # 1. Analyze Demo App
        analyze_res = await client.post(
            "/api/v1/applications/analyze",
            json={
                "source_path": "examples/demo-ecommerce-app",
                "app_name": "Integration Test E-Commerce App",
            },
        )
        assert analyze_res.status_code == 201
        analysis_data = analyze_res.json()
        app_id = analysis_data["application"]["id"]
        assert app_id is not None

        # 2. Enqueue Test Run
        enqueue_res = await client.post(
            "/api/v1/test-runs",
            json={
                "application_id": app_id,
                "run_type": "API",
                "environment": "local",
                "actions": [
                    {
                        "step_id": "test_step_1",
                        "action_type": "HTTP_REQUEST",
                        "parameters": {"endpoint": "/health", "method": "GET", "expected_status": 200},
                    }
                ],
            },
        )
        assert enqueue_res.status_code == 202
        run_data = enqueue_res.json()
        assert "run_id" in run_data
        run_id = run_data["run_id"]

        # 3. Fetch Test Run Status
        get_run_res = await client.get(f"/api/v1/test-runs/{run_id}")
        assert get_run_res.status_code == 200
        run_status_data = get_run_res.json()
        assert run_status_data["id"] == run_id
        assert run_status_data["status"] in ["QUEUED", "RUNNING", "PASSED", "FAILED"]


@pytest.mark.asyncio
async def test_api_list_findings():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=5.0) as client:
        res = await client.get("/api/v1/findings")
        assert res.status_code == 200
        data = res.json()
        assert isinstance(data, list)


@pytest.mark.asyncio
async def test_api_upload_application_zip():
    import io
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("package.json", '{"name": "test-microservice", "dependencies": {"express": "^4.18.2"}}')
        z.writestr("Dockerfile", "FROM node:18\nCMD [\"node\", \"index.js\"]")
    buf.seek(0)

    files = {"file": ("demo-upload.zip", buf.getvalue(), "application/zip")}
    data = {"app_name": "Uploaded Test Microservice"}

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        res = await client.post("/api/v1/applications/upload", files=files, data=data)
        assert res.status_code == 201
        payload = res.json()
        assert payload["application"]["name"] == "Uploaded Test Microservice"
        assert "Express" in payload["application"]["technologies"]
        assert len(payload["services"]) >= 1
        assert "nodes" in payload["graph"]

