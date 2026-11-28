"""
Prescriptive Remediation Generator for CHAOS-INTEL (Person 3).
Maps localized failure categories and root causes to concrete code and config prescriptions.
"""

from __future__ import annotations
from typing import Dict, Any, List, Optional
from uuid import uuid4
from packages.schemas.python.models import (
    Severity,
    FindingCategory,
    RecommendationModel,
)
from .rca_engine import RCAResult


class PrescriptiveRecommendation:
    def __init__(
        self,
        action: str,
        priority: Severity,
        rationale: str,
        implementation_guidance: str,
        confidence: float = 0.95,
    ):
        self.action = action
        self.priority = priority
        self.rationale = rationale
        self.implementation_guidance = implementation_guidance
        self.confidence = confidence


class RecommendationPrescriber:
    """
    Synthesizes concrete architectural and code remedies tailored to specific
    failure categories and affected service components.
    """

    CATALOG: Dict[FindingCategory, List[Dict[str, Any]]] = {
        FindingCategory.TIMEOUT_FAILURE: [
            {
                "action": "Configure client-side timeout of 2.0s with exponential backoff retry on downstream client.",
                "priority": Severity.HIGH,
                "rationale": "Prevents upstream HTTP worker threads from waiting indefinitely on stalled downstream socket connections.",
                "guidance": """# Python / HTTPX AsyncClient Example:
import httpx

limits = httpx.Limits(max_keepalive_connections=20, max_connections=100)
timeout = httpx.Timeout(connect=1.5, read=2.0, write=2.0, pool=1.0)
client = httpx.AsyncClient(limits=limits, timeout=timeout)
""",
            },
            {
                "action": "Enforce circuit breaker trip threshold when downstream latency exceeds 1.5s for 5 consecutive requests.",
                "priority": Severity.HIGH,
                "rationale": "Fails fast and serves cached or fallback responses rather than depleting caller connection pools.",
                "guidance": """# Resilience Circuit Breaker Pattern:
from pybreaker import CircuitBreaker

db_breaker = CircuitBreaker(fail_max=5, reset_timeout=30)

@db_breaker
async def query_with_breaker():
    return await downstream_call()
""",
            },
        ],
        FindingCategory.CASCADING_FAILURE: [
            {
                "action": "Implement bulkheading and rate limiting on inbound API gateway routes.",
                "priority": Severity.CRITICAL,
                "rationale": "Isolates degraded service dependencies so issues in one component cannot exhaust shared worker pools across the entire cluster.",
                "guidance": """# FastAPIRateLimiter / Concurrency Semaphore:
import asyncio
from fastapi import HTTPException

concurrency_limiter = asyncio.Semaphore(50)

async def protected_endpoint():
    if not concurrency_limiter.locked():
        async with concurrency_limiter:
            return await process_request()
    raise HTTPException(status_code=503, detail="Downstream overloaded")
""",
            },
            {
                "action": "Deploy degraded mode fallback cache with stale-while-revalidate policy.",
                "priority": Severity.HIGH,
                "rationale": "Ensures read endpoints continue serving last-known-good state during downstream outages.",
                "guidance": """# Redis Stale-While-Revalidate:
cached = await redis.get(cache_key)
if downstream_down and cached:
    return cached  # Serve stale cache during downstream outage
""",
            },
        ],
        FindingCategory.RESOURCE_EXHAUSTION: [
            {
                "action": "Tune connection pool max_size and set socket pool_timeout to 2.5s.",
                "priority": Severity.HIGH,
                "rationale": "Eliminates queue deadlocks when concurrent database requests peak under burst traffic.",
                "guidance": """# SQLAlchemy Engine Pool Configuration:
from sqlalchemy.ext.asyncio import create_async_engine

engine = create_async_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=10,
    pool_timeout=2.5,
    pool_recycle=1800,
)
""",
            },
        ],
        FindingCategory.UNHANDLED_EXCEPTION: [
            {
                "action": "Add typed response schema validation and defensive error boundary wrapping external API calls.",
                "priority": Severity.MEDIUM,
                "rationale": "Prevents unexpected 502/503 responses or missing payload keys from crashing application processes.",
                "guidance": """# Defensive Schema Validation:
try:
    data = response.json()
    return SafeModel.model_validate(data)
except (httpx.HTTPError, ValidationError):
    return DefaultFallbackModel()
""",
            },
        ],
        FindingCategory.CIRCUIT_BREAKER_ABSENT: [
            {
                "action": "Install circuit breaker with 50% error rate threshold on remote service clients.",
                "priority": Severity.HIGH,
                "rationale": "Automatically stops outbound traffic to struggling dependencies, enabling graceful degradation.",
                "guidance": """# Circuit Breaker Configuration:
# Trip after 5 consecutive 5xx errors; auto-probe recovery every 15s.
failure_threshold = 0.5
cooldown_period = 15.0
""",
            },
        ],
        FindingCategory.RECOVERY_FAILURE: [
            {
                "action": "Adjust Kubernetes/Docker readiness probe initialDelaySeconds and failureThreshold.",
                "priority": Severity.MEDIUM,
                "rationale": "Prevents orchestrator from routing live production traffic to warming containers before caches/pools are primed.",
                "guidance": """# Deployment Probe Spec:
readinessProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 10
  periodSeconds: 5
  failureThreshold: 3
""",
            },
        ],
        FindingCategory.DATA_INCONSISTENCY: [
            {
                "action": "Implement transactional outbox pattern or idempotent retry tokens on database write operations.",
                "priority": Severity.HIGH,
                "rationale": "Guarantees exactly-once processing across network retries without duplicate record insertions.",
                "guidance": """# Idempotency Key Header:
@app.post("/orders")
async def create_order(idempotency_key: str = Header(...)):
    if await is_processed(idempotency_key):
        return await get_existing_order(idempotency_key)
""",
            },
        ],
    }

    def prescribe(self, rca: RCAResult) -> List[PrescriptiveRecommendation]:
        """Generates concrete remediation prescriptions matching the RCA outcome."""
        templates = self.CATALOG.get(rca.category, self.CATALOG[FindingCategory.TIMEOUT_FAILURE])
        prescriptions: List[PrescriptiveRecommendation] = []

        for t in templates:
            prescriptions.append(
                PrescriptiveRecommendation(
                    action=t["action"],
                    priority=t.get("priority", rca.severity),
                    rationale=t["rationale"],
                    implementation_guidance=t["guidance"].strip(),
                    confidence=min(0.98, rca.confidence),
                )
            )

        return prescriptions
