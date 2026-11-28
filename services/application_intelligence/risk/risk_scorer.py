"""
Deterministic Risk Scorer for CHAOS-INTEL (Person 1).
Evaluates architecture dependencies and produces deterministic risk indicators.
"""

from __future__ import annotations
from typing import List, Dict, Any
from packages.schemas.python.models import (
    ServiceModel,
    DependencyEvidence,
    DependencyType,
    ServiceType,
    Severity,
)


class RiskFlag:
    def __init__(self, service_name: str, risk_type: str, severity: Severity, description: str, mitigation_candidate: str):
        self.service_name = service_name
        self.risk_type = risk_type
        self.severity = severity
        self.description = description
        self.mitigation_candidate = mitigation_candidate

    def to_dict(self) -> Dict[str, Any]:
        return {
            "service_name": self.service_name,
            "risk_type": self.risk_type,
            "severity": self.severity.value,
            "description": self.description,
            "mitigation_candidate": self.mitigation_candidate,
        }


class RiskScorer:
    """Evaluates canonical model components against deterministic resilience rules."""

    def evaluate(
        self,
        services: List[ServiceModel],
        dependencies: List[DependencyEvidence],
    ) -> List[RiskFlag]:
        flags: List[RiskFlag] = []

        # Map services by name and id
        service_map = {svc.name: svc for svc in services}

        # Rule 1: External API dependency -> timeout / failure candidate
        for dep in dependencies:
            if dep.dependency_type == DependencyType.EXTERNAL or "external" in dep.target_service.lower():
                flags.append(
                    RiskFlag(
                        service_name=dep.source_service,
                        risk_type="UNPROTECTED_EXTERNAL_DEPENDENCY",
                        severity=Severity.HIGH,
                        description=f"Service '{dep.source_service}' relies on external endpoint '{dep.target_service}'. Lack of circuit breaker will propagate third-party outages.",
                        mitigation_candidate="NETWORK_LATENCY_EXPERIMENT",
                    )
                )

        # Rule 2: Database dependency without documented fallback
        for dep in dependencies:
            if dep.dependency_type == DependencyType.DATABASE:
                flags.append(
                    RiskFlag(
                        service_name=dep.source_service,
                        risk_type="DATABASE_CONNECTION_BOTTLENECK",
                        severity=Severity.MEDIUM,
                        description=f"Direct database connection to '{dep.target_service}'. Subject to connection exhaustion or latency spikes under load.",
                        mitigation_candidate="CONTAINER_KILL_DATABASE_EXPERIMENT",
                    )
                )

        # Rule 3: Single Point of Failure (Single instance service)
        for svc in services:
            if svc.type == ServiceType.SERVICE and svc.criticality in [Severity.HIGH, Severity.CRITICAL]:
                flags.append(
                    RiskFlag(
                        service_name=svc.name,
                        risk_type="CRITICAL_SERVICE_SPOF",
                        severity=svc.criticality,
                        description=f"Critical service '{svc.name}' is an essential path in application workflows.",
                        mitigation_candidate="API_WORKFLOW_TEST",
                    )
                )

        # Rule 4: Queue / Asynchronous Backpressure
        for dep in dependencies:
            if dep.dependency_type == DependencyType.MESSAGE:
                flags.append(
                    RiskFlag(
                        service_name=dep.source_service,
                        risk_type="ASYNC_QUEUE_BACKPRESSURE",
                        severity=Severity.MEDIUM,
                        description=f"Queue dependency '{dep.target_service}' lacks dead-letter verification.",
                        mitigation_candidate="QUEUE_DELAY_EXPERIMENT",
                    )
                )

        return flags
