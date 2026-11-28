"""
Deterministic HTTP 5xx Error Rate Surge Detector (Person 3).
Identifies sudden increases in HTTP server errors (500, 502, 503, 504) during chaos or load.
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


class HttpErrorSpikeDetector(BaseFailureDetector):
    """
    Detects abnormal surges in HTTP 5xx errors or failed HTTP test assertions.
    Triggers when experiment error rate exceeds the baseline by >5% or absolute error rate >5%.
    """

    def __init__(self, error_rate_threshold_percent: float = 5.0):
        self.threshold = error_rate_threshold_percent

    @property
    def name(self) -> str:
        return "HttpErrorSpikeDetector"

    def evaluate(
        self,
        baseline_telemetry: Optional[Dict[str, Any]] = None,
        experiment_telemetry: Optional[Dict[str, Any]] = None,
        recovery_telemetry: Optional[Dict[str, Any]] = None,
        test_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Optional[DetectionResult]:
        baseline_metrics = (baseline_telemetry or {}).get("metrics", {})
        exp_metrics = (experiment_telemetry or {}).get("metrics", {})

        baseline_error_rate = float(baseline_metrics.get("error_rate_percent", 0.0) or 0.0)
        exp_error_rate = float(exp_metrics.get("error_rate_percent", 0.0) or 0.0)
        http_5xx_count = int(exp_metrics.get("http_5xx_count", 0) or 0)

        # Also inspect test_results for HTTP 5xx failures if present
        failed_steps = 0
        total_steps = 0
        error_samples: List[str] = []

        if test_results:
            for tr in test_results:
                steps = tr.get("step_results", [])
                for s in steps:
                    total_steps += 1
                    if s.get("status") in ["FAILED", "ERROR", "TIMEOUT"]:
                        failed_steps += 1
                        if s.get("error"):
                            error_samples.append(str(s.get("error")))

        if total_steps > 0:
            test_error_rate = (failed_steps / total_steps) * 100.0
            if test_error_rate > exp_error_rate:
                exp_error_rate = test_error_rate

        error_surge = exp_error_rate - baseline_error_rate

        if exp_error_rate < self.threshold and http_5xx_count == 0 and failed_steps == 0:
            return None

        # Determine severity
        if exp_error_rate >= 25.0 or http_5xx_count >= 50:
            severity = Severity.CRITICAL
        elif exp_error_rate >= 10.0 or http_5xx_count >= 10:
            severity = Severity.HIGH
        else:
            severity = Severity.MEDIUM

        evidence_items: List[FindingEvidence] = [
            FindingEvidence(
                type=EvidenceType.METRIC_SPIKE,
                description=f"HTTP Error Rate surged from {baseline_error_rate:.1f}% (baseline) to {exp_error_rate:.1f}% (experiment window, surge of +{error_surge:.1f}%).",
            )
        ]

        if http_5xx_count > 0:
            evidence_items.append(
                FindingEvidence(
                    type=EvidenceType.METRIC_SPIKE,
                    description=f"Total recorded HTTP 5xx errors: {http_5xx_count}.",
                )
            )

        if error_samples:
            for snippet in error_samples[:3]:
                evidence_items.append(
                    FindingEvidence(
                        type=EvidenceType.LOG_SNIPPET,
                        description=f"Error log sample: {snippet}",
                    )
                )

        # Check recovery
        rec_metrics = (recovery_telemetry or {}).get("metrics", {})
        rec_error_rate = float(rec_metrics.get("error_rate_percent", 0.0) or 0.0)
        if rec_error_rate > 2.0:
            recovery_text = f"Degraded recovery: error rate remained elevated at {rec_error_rate:.1f}% post-fault."
        else:
            recovery_text = "Traffic normalized; error rate subsided below 2% during recovery."

        return DetectionResult(
            detected=True,
            detector_name=self.name,
            severity=severity,
            category=FindingCategory.CASCADING_FAILURE if exp_error_rate >= 25.0 else FindingCategory.UNHANDLED_EXCEPTION,
            title=f"HTTP 5xx error surge detected: {exp_error_rate:.1f}% error rate during fault window",
            observed_behavior=(
                f"Under chaos perturbation, HTTP 5xx error rate increased by +{error_surge:.1f}%, "
                f"breaching the {self.threshold:.1f}% tolerance threshold. Total failures observed: {failed_steps or http_5xx_count}."
            ),
            evidence=evidence_items,
            impact="Client requests rejected with HTTP 500/502/504 errors; user operations failed.",
            recovery_observation=recovery_text,
            metrics_snapshot={
                "baseline_error_rate": baseline_error_rate,
                "experiment_error_rate": exp_error_rate,
                "surge_percent": error_surge,
                "http_5xx_count": http_5xx_count,
            },
            confidence=min(0.98, 0.75 + (exp_error_rate / 100.0) * 0.25),
        )
