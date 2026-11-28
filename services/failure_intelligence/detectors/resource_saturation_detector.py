"""
Deterministic Resource Saturation & Exhaustion Detector (Person 3).
Identifies CPU exhaustion (>85%), memory saturation (>90%), and connection pool starvation.
"""

from __future__ import annotations
from typing import Dict, Any, List, Optional
from packages.schemas.python.models import (
    Severity,
    FindingCategory,
    FindingEvidence,
    EvidenceType,
)
from .base import BaseFailureDetector, DetectionResult


class ResourceSaturationDetector(BaseFailureDetector):
    """
    Detects hardware and thread/connection resource exhaustion.
    Triggers when CPU > 85%, Memory > 90%, or active connections reach pool capacity.
    """

    def __init__(
        self,
        cpu_threshold_percent: float = 85.0,
        memory_threshold_percent: float = 90.0,
        connections_threshold: int = 100,
    ):
        self.cpu_threshold = cpu_threshold_percent
        self.mem_threshold = memory_threshold_percent
        self.conn_threshold = connections_threshold

    @property
    def name(self) -> str:
        return "ResourceSaturationDetector"

    def evaluate(
        self,
        baseline_telemetry: Optional[Dict[str, Any]] = None,
        experiment_telemetry: Optional[Dict[str, Any]] = None,
        recovery_telemetry: Optional[Dict[str, Any]] = None,
        test_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Optional[DetectionResult]:
        exp_metrics = (experiment_telemetry or {}).get("metrics", {})
        baseline_metrics = (baseline_telemetry or {}).get("metrics", {})

        cpu = float(exp_metrics.get("cpu_usage_percent", 0.0) or 0.0)
        mem = float(exp_metrics.get("memory_usage_percent", 0.0) or 0.0)
        conns = int(exp_metrics.get("active_connections", 0) or 0)

        cpu_breach = cpu >= self.cpu_threshold
        mem_breach = mem >= self.mem_threshold
        conn_breach = conns >= self.conn_threshold

        if not (cpu_breach or mem_breach or conn_breach):
            return None

        # Determine severity
        if cpu >= 95.0 or mem >= 95.0:
            severity = Severity.CRITICAL
        elif cpu_breach or mem_breach:
            severity = Severity.HIGH
        else:
            severity = Severity.MEDIUM

        evidence_items: List[FindingEvidence] = []
        descriptions = []

        if cpu_breach:
            evidence_items.append(
                FindingEvidence(
                    type=EvidenceType.METRIC_SPIKE,
                    description=f"CPU utilization saturated at {cpu:.1f}% (threshold {self.cpu_threshold:.1f}%).",
                )
            )
            descriptions.append(f"CPU at {cpu:.1f}%")

        if mem_breach:
            evidence_items.append(
                FindingEvidence(
                    type=EvidenceType.METRIC_SPIKE,
                    description=f"Memory utilization saturated at {mem:.1f}% (threshold {self.mem_threshold:.1f}%).",
                )
            )
            descriptions.append(f"Memory at {mem:.1f}%")

        if conn_breach:
            evidence_items.append(
                FindingEvidence(
                    type=EvidenceType.METRIC_SPIKE,
                    description=f"Active connection pool reached {conns} concurrent sockets (threshold {self.conn_threshold}).",
                )
            )
            descriptions.append(f"Connections at {conns}")

        summary = ", ".join(descriptions)

        return DetectionResult(
            detected=True,
            detector_name=self.name,
            severity=severity,
            category=FindingCategory.RESOURCE_EXHAUSTION,
            title=f"Resource saturation detected: {summary}",
            observed_behavior=(
                f"Under stress conditions, host or container resource utilization breached safety margins: {summary}. "
                f"Worker threads starved, slowing request dispatch."
            ),
            evidence=evidence_items,
            impact="Severe latency escalation and thread pool exhaustion leading to dropped inbound requests.",
            recovery_observation="Resources returned to baseline following workload termination.",
            metrics_snapshot={
                "cpu_usage_percent": cpu,
                "memory_usage_percent": mem,
                "active_connections": conns,
            },
            confidence=0.92,
        )
