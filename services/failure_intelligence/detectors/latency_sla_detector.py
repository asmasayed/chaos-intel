"""
Deterministic Latency SLA Breach & Timeout Degradation Detector (Person 3).
Identifies abnormal response time inflation where p95 latency exceeds 2.5x baseline or hard SLA limits.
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


class LatencySlaBreachDetector(BaseFailureDetector):
    """
    Detects severe latency degradation and potential cascading timeouts.
    Triggers when experiment p95 latency > 2.5x baseline p95 OR experiment p95 > 2000ms.
    """

    def __init__(self, multiplier_threshold: float = 2.5, hard_sla_ms: float = 2000.0):
        self.multiplier = multiplier_threshold
        self.hard_sla_ms = hard_sla_ms

    @property
    def name(self) -> str:
        return "LatencySlaBreachDetector"

    def evaluate(
        self,
        baseline_telemetry: Optional[Dict[str, Any]] = None,
        experiment_telemetry: Optional[Dict[str, Any]] = None,
        recovery_telemetry: Optional[Dict[str, Any]] = None,
        test_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Optional[DetectionResult]:
        baseline_metrics = (baseline_telemetry or {}).get("metrics", {})
        exp_metrics = (experiment_telemetry or {}).get("metrics", {})

        baseline_p95 = float(baseline_metrics.get("latency_p95_ms", 120.0) or 120.0)
        exp_p95 = float(exp_metrics.get("latency_p95_ms", 0.0) or 0.0)
        exp_p99 = float(exp_metrics.get("latency_p99_ms", exp_p95 * 1.2) or (exp_p95 * 1.2))

        # Check if test_results record step durations
        max_step_duration = 0
        if test_results:
            for tr in test_results:
                for step in tr.get("step_results", []):
                    dur = step.get("duration_ms", 0)
                    if dur > max_step_duration:
                        max_step_duration = dur

        if max_step_duration > exp_p95:
            exp_p95 = float(max_step_duration)

        ratio = (exp_p95 / baseline_p95) if baseline_p95 > 0 else 1.0

        if ratio < self.multiplier and exp_p95 < self.hard_sla_ms:
            return None

        # Severity classification
        if exp_p95 >= 5000.0 or ratio >= 5.0:
            severity = Severity.CRITICAL
        elif exp_p95 >= 2000.0 or ratio >= 2.5:
            severity = Severity.HIGH
        else:
            severity = Severity.MEDIUM

        evidence_items: List[FindingEvidence] = [
            FindingEvidence(
                type=EvidenceType.METRIC_SPIKE,
                description=(
                    f"p95 latency jumped from {baseline_p95:.1f}ms to {exp_p95:.1f}ms "
                    f"({ratio:.2f}x baseline elevation, exceeding {self.multiplier:.1f}x threshold)."
                ),
            )
        ]

        if exp_p99 > exp_p95:
            evidence_items.append(
                FindingEvidence(
                    type=EvidenceType.METRIC_SPIKE,
                    description=f"Tail p99 latency reached {exp_p99:.1f}ms during experiment window.",
                )
            )

        # Check recovery
        rec_metrics = (recovery_telemetry or {}).get("metrics", {})
        rec_p95 = float(rec_metrics.get("latency_p95_ms", 0.0) or 0.0)
        if rec_p95 > (baseline_p95 * 1.5):
            recovery_text = f"Slow recovery: latency lingered at {rec_p95:.1f}ms (+50% over baseline) post-fault."
        else:
            recovery_text = "Latency normalized back to baseline bounds within recovery window."

        category = (
            FindingCategory.TIMEOUT_FAILURE
            if exp_p95 >= self.hard_sla_ms
            else FindingCategory.CIRCUIT_BREAKER_ABSENT
        )

        return DetectionResult(
            detected=True,
            detector_name=self.name,
            severity=severity,
            category=category,
            title=f"Latency SLA breach: p95 response time degraded to {exp_p95:.0f}ms ({ratio:.1f}x baseline)",
            observed_behavior=(
                f"Under chaos perturbation, downstream service response time climbed from {baseline_p95:.1f}ms to "
                f"{exp_p95:.1f}ms, triggering cascading wait states in upstream callers."
            ),
            evidence=evidence_items,
            impact="Client request latency breached acceptable SLAs; threads blocked waiting on downstream replies.",
            recovery_observation=recovery_text,
            metrics_snapshot={
                "baseline_p95_ms": baseline_p95,
                "experiment_p95_ms": exp_p95,
                "degradation_ratio": ratio,
            },
            confidence=min(0.96, 0.70 + (ratio / 10.0) * 0.25),
        )
