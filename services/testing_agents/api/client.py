"""
HTTPX API Testing Agent for CHAOS-INTEL (Person 2).
Executes parameterized HTTP assertions, calculates step latencies, and scrubs sensitive secrets.
"""

from __future__ import annotations
import time
import re
from typing import Dict, Any, List, Optional
import httpx

from packages.schemas.python.models import (
    StepResultModel,
    StepStatus,
    TestStatus,
    MetricsSummaryModel,
)
from ..common.actions import TestAction


SECRET_PATTERNS = [
    re.compile(r"bearer\s+[a-zA-Z0-9_\-\.]+", re.IGNORECASE),
    re.compile(r"(api[_-]?key|secret|token|password)=[^&\s]+", re.IGNORECASE),
]


def sanitize_secrets(value: str) -> str:
    """Replaces detected bearer tokens, passwords, and secret keys with [REDACTED]."""
    if not value or not isinstance(value, str):
        return value
    sanitized = re.sub(r"bearer\s+[a-zA-Z0-9_\-\.]+", "Bearer [REDACTED]", value, flags=re.IGNORECASE)
    sanitized = re.sub(r"(api[_-]?key|secret|token|password)=[^&\s]+", r"\1=[REDACTED]", sanitized, flags=re.IGNORECASE)
    sanitized = re.sub(
        r'("?(?:api[_-]?key|secret|token|password)"?\s*:\s*)"[^"]+"',
        r'\1"[REDACTED]"',
        sanitized,
        flags=re.IGNORECASE,
    )
    sanitized = re.sub(r"(['\"]?authorization['\"]?\s*:\s*['\"])[^'\"]+(['\"])", r"\1[REDACTED]\2", sanitized, flags=re.IGNORECASE)
    return sanitized


class ApiTestRunner:
    """Executes declarative HTTP API tests and returns normalized step results."""

    def __init__(self, base_url: str = "http://localhost:8000", default_timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.default_timeout = default_timeout

    async def execute_suite(self, actions: List[TestAction]) -> Dict[str, Any]:
        step_results: List[StepResultModel] = []
        latencies: List[float] = []
        passed_count = 0
        failed_count = 0
        start_time = time.time()

        async with httpx.AsyncClient(timeout=self.default_timeout) as client:
            for action in actions:
                res = await self._execute_step(client, action)
                step_results.append(res)
                if res.status == StepStatus.PASSED:
                    passed_count += 1
                else:
                    failed_count += 1
                latencies.append(res.duration_ms)

        total_duration_ms = int((time.time() - start_time) * 1000)
        overall_status = TestStatus.PASSED if failed_count == 0 else TestStatus.FAILED

        # Metrics calculation
        latencies.sort()
        count = len(latencies)
        p50 = latencies[int(count * 0.50)] if count > 0 else 0.0
        p95 = latencies[int(count * 0.95)] if count > 0 else 0.0
        p99 = latencies[int(count * 0.99)] if count > 0 else 0.0

        metrics = MetricsSummaryModel(
            throughput_rps=round(count / (total_duration_ms / 1000.0), 2) if total_duration_ms > 0 else 0.0,
            latency_p50_ms=p50,
            latency_p95_ms=p95,
            latency_p99_ms=p99,
            error_rate_percent=round((failed_count / count) * 100.0, 2) if count > 0 else 0.0,
        )

        return {
            "status": overall_status.value,
            "duration_ms": total_duration_ms,
            "steps_total": len(actions),
            "steps_passed": passed_count,
            "steps_failed": failed_count,
            "step_results": [s.model_dump(mode="json") for s in step_results],
            "metrics_summary": metrics.model_dump(mode="json"),
        }

    async def _execute_step(self, client: httpx.AsyncClient, action: TestAction) -> StepResultModel:
        params = action.parameters
        method = params.get("method", "GET").upper()
        endpoint = params.get("endpoint", "/")
        headers = params.get("headers", {})
        body = params.get("json_body", None)
        expected_status = params.get("expected_status", 200)
        max_latency_ms = params.get("max_latency_ms", 3000)

        url = f"{self.base_url}{endpoint}" if endpoint.startswith("/") else endpoint
        step_start = time.time()
        error_msg: Optional[str] = None
        status = StepStatus.PASSED

        try:
            response = await client.request(
                method=method,
                url=url,
                headers=headers,
                json=body,
                timeout=action.timeout_ms / 1000.0,
            )
            step_duration_ms = int((time.time() - step_start) * 1000)

            # Assert status code
            if response.status_code != expected_status:
                status = StepStatus.FAILED
                error_msg = f"Expected HTTP {expected_status}, but got {response.status_code}. Response: {sanitize_secrets(response.text[:200])}"

            # Assert latency threshold
            elif step_duration_ms > max_latency_ms:
                status = StepStatus.FAILED
                error_msg = f"Latency SLA breach: {step_duration_ms}ms exceeded maximum threshold of {max_latency_ms}ms"

        except httpx.TimeoutException:
            step_duration_ms = int((time.time() - step_start) * 1000)
            status = StepStatus.FAILED
            error_msg = f"HTTP Request timed out after {step_duration_ms}ms on {sanitize_secrets(url)}"
        except Exception as e:
            step_duration_ms = int((time.time() - step_start) * 1000)
            status = StepStatus.FAILED
            error_msg = f"Connection error: {str(e)}"

        return StepResultModel(
            step_id=action.step_id,
            status=status,
            duration_ms=step_duration_ms,
            error=error_msg,
            evidence_uris=[],
        )
