"""
Integration Tests for Phase 4 Resilience Reports API (Person 3 + Person 4).
Tests /api/v1/reports endpoints against the live backend daemon.
"""

import pytest
import httpx

BASE_URL = "http://127.0.0.1:8001"


@pytest.mark.asyncio
async def test_reports_api_generate_and_list():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        # 1. Fetch available application
        apps_res = await client.get("/api/v1/applications")
        assert apps_res.status_code == 200
        apps = apps_res.json()
        assert len(apps) > 0
        app_id = apps[0]["id"]

        # 2. Generate a new report
        gen_res = await client.post(
            "/api/v1/reports/generate",
            json={
                "application_id": app_id,
                "title": "Phase 4 Automated Resilience Audit",
            },
        )
        assert gen_res.status_code == 201
        report = gen_res.json()
        report_id = report["id"]
        assert report_id is not None
        assert "resilience_score" in report
        assert "executive_summary" in report
        assert report["title"] == "Phase 4 Automated Resilience Audit"

        # 3. List reports
        list_res = await client.get(f"/api/v1/reports?application_id={app_id}")
        assert list_res.status_code == 200
        reports_list = list_res.json()
        assert any(r["id"] == report_id for r in reports_list)

        # 4. Get specific report
        get_res = await client.get(f"/api/v1/reports/{report_id}")
        assert get_res.status_code == 200
        fetched = get_res.json()
        assert fetched["id"] == report_id
        assert fetched["application_id"] == app_id


@pytest.mark.asyncio
async def test_reports_api_export_formats():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        # Get latest report
        list_res = await client.get("/api/v1/reports")
        assert list_res.status_code == 200
        reports = list_res.json()
        if not reports:
            # Generate one if empty
            apps_res = await client.get("/api/v1/applications")
            app_id = apps_res.json()[0]["id"]
            gen_res = await client.post(
                "/api/v1/reports/generate",
                json={"application_id": app_id},
            )
            report_id = gen_res.json()["id"]
        else:
            report_id = reports[0]["id"]

        # 1. Export as Markdown
        md_res = await client.get(f"/api/v1/reports/{report_id}/export?format=markdown")
        assert md_res.status_code == 200
        assert "text/markdown" in md_res.headers.get("content-type", "")
        assert "Executive Summary" in md_res.text

        # 2. Export as JSON
        json_res = await client.get(f"/api/v1/reports/{report_id}/export?format=json")
        assert json_res.status_code == 200
        assert "application/json" in json_res.headers.get("content-type", "")
        data = json_res.json()
        assert data["id"] == report_id
        assert "resilience_score" in data
