"""
Integration tests for Phase 5 Trends and AI Remediation Assistant API (Person 3 + Person 4).
"""

import pytest
import httpx

BASE_URL = "http://127.0.0.1:8001"


@pytest.mark.asyncio
async def test_api_resilience_trends_endpoint():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        # Query trends endpoint
        res = await client.get("/api/v1/reports/trends")
        assert res.status_code == 200
        data = res.json()
        assert "trajectory" in data
        assert "delta_score" in data
        assert "latest_score" in data
        assert "data_points" in data
        assert isinstance(data["data_points"], list)


@pytest.mark.asyncio
async def test_api_remediation_assistant_endpoint():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        # Get an existing finding ID
        findings_res = await client.get("/api/v1/findings")
        assert findings_res.status_code == 200
        findings = findings_res.json()

        if not findings:
            pytest.skip("No findings in database to test assistant on.")

        finding_id = findings[0]["id"]
        ast_res = await client.get(f"/api/v1/findings/{finding_id}/assistant")
        assert ast_res.status_code == 200
        data = ast_res.json()

        assert "target_file" in data
        assert "unified_diff" in data
        assert "explanation" in data
        assert "remediated_code" in data
        assert data["confidence"] >= 0.9
        assert "--- a/" in data["unified_diff"]
