"""
Closed-Loop Feedback Engine for CHAOS-INTEL (Person 1 + Person 3).
Dynamically shifts risk weights and candidate prioritization based on historical execution outcomes.
"""

from __future__ import annotations
from typing import Dict, Any, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field

from packages.schemas.python.models import Severity, FaultType


class ServiceRiskFeedback(BaseModel):
    service_id: str
    service_name: str
    historical_critical_findings: int = 0
    historical_high_findings: int = 0
    experiments_survived: int = 0
    experiments_failed: int = 0
    risk_multiplier: float = 1.0
    adjustment_reason: str = "Baseline risk."


class FeedbackAdjustment(BaseModel):
    application_id: str
    service_adjustments: Dict[str, ServiceRiskFeedback] = Field(default_factory=dict)
    retest_recommendations: List[str] = Field(default_factory=list)
    untested_critical_services: List[str] = Field(default_factory=list)


class ClosedLoopFeedbackEngine:
    """
    Ingests historical test results, experiment rollbacks, and findings from P3's
    system of record to adaptively refine P1's risk scores and hypothesis generation.
    """

    def analyze_feedback(
        self,
        application_id: str,
        services: List[Dict[str, Any]],
        historical_findings: List[Dict[str, Any]],
        historical_experiments: List[Dict[str, Any]],
    ) -> FeedbackAdjustment:
        service_map = {str(s.get("id", "")): str(s.get("name", "unknown")) for s in services}
        name_to_id = {str(s.get("name", "")): str(s.get("id", "")) for s in services}

        adjustments: Dict[str, ServiceRiskFeedback] = {}
        for s_id, s_name in service_map.items():
            if not s_id:
                continue
            adjustments[s_id] = ServiceRiskFeedback(
                service_id=s_id,
                service_name=s_name,
            )

        # 1. Evaluate Findings History
        for f in historical_findings:
            f_svc_id = str(f.get("service_id", ""))
            # If finding mapped by name
            if f_svc_id not in adjustments and f_svc_id in name_to_id:
                f_svc_id = name_to_id[f_svc_id]

            if f_svc_id in adjustments:
                sev = str(f.get("severity", "")).upper()
                if sev == "CRITICAL":
                    adjustments[f_svc_id].historical_critical_findings += 1
                elif sev == "HIGH":
                    adjustments[f_svc_id].historical_high_findings += 1

        # 2. Evaluate Experiment Outcomes
        for exp in historical_experiments:
            exp_svc_id = str(exp.get("target_service_id", ""))
            if exp_svc_id not in adjustments and exp_svc_id in name_to_id:
                exp_svc_id = name_to_id[exp_svc_id]

            if exp_svc_id in adjustments:
                runs = exp.get("runs", [])
                for r in runs:
                    status = str(r.get("status", "")).upper()
                    if status == "COMPLETED" and not r.get("rollback_triggered"):
                        adjustments[exp_svc_id].experiments_survived += 1
                    elif status in ["FAILED", "ROLLED_BACK", "ABORTED"] or r.get("rollback_triggered"):
                        adjustments[exp_svc_id].experiments_failed += 1

        # 3. Compute Adaptive Risk Multipliers
        retest_recs: List[str] = []
        untested: List[str] = []

        for s_id, fb in adjustments.items():
            multiplier = 1.0
            reasons = []

            if fb.historical_critical_findings > 0:
                boost = fb.historical_critical_findings * 0.5
                multiplier += boost
                reasons.append(f"+{boost:.1f}x from {fb.historical_critical_findings} unresolved critical findings")
                retest_recs.append(f"Elevate chaos priority on '{fb.service_name}': repeated catastrophic failure under stress.")

            if fb.historical_high_findings > 0:
                boost = fb.historical_high_findings * 0.25
                multiplier += boost
                reasons.append(f"+{boost:.1f}x from {fb.historical_high_findings} high-severity findings")

            if fb.experiments_survived > 0 and fb.experiments_failed == 0 and fb.historical_critical_findings == 0:
                discount = min(0.4, fb.experiments_survived * 0.15)
                multiplier -= discount
                reasons.append(f"-{discount:.2f}x proven resilience ({fb.experiments_survived} survived injections)")

            if fb.experiments_survived == 0 and fb.experiments_failed == 0:
                untested.append(fb.service_name)

            fb.risk_multiplier = round(max(0.5, min(3.0, multiplier)), 2)
            fb.adjustment_reason = "; ".join(reasons) if reasons else "No historical failure feedback; nominal weight."

        return FeedbackAdjustment(
            application_id=application_id,
            service_adjustments=adjustments,
            retest_recommendations=retest_recs,
            untested_critical_services=untested,
        )

    def adjust_candidate_priorities(
        self,
        candidates: List[Dict[str, Any]],
        feedback: FeedbackAdjustment,
    ) -> List[Dict[str, Any]]:
        """
        Re-ranks experiment candidates based on historical feedback multipliers.
        """
        ranked = []
        for c in candidates:
            c_copy = dict(c)
            target_id = str(c_copy.get("target_service_id", ""))
            fb = feedback.service_adjustments.get(target_id)
            multiplier = fb.risk_multiplier if fb else 1.0

            base_confidence = float(c_copy.get("confidence", 0.8))
            adjusted_confidence = min(0.99, round(base_confidence * (multiplier ** 0.5), 2))
            c_copy["confidence"] = adjusted_confidence
            c_copy["feedback_multiplier"] = multiplier

            # Escalate priority if multiplier is high
            if multiplier >= 1.5:
                c_copy["priority"] = Severity.CRITICAL.value
            elif multiplier >= 1.2:
                c_copy["priority"] = Severity.HIGH.value

            ranked.append(c_copy)

        # Sort highest priority & confidence first
        prio_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
        ranked.sort(key=lambda x: (prio_order.get(str(x.get("priority", "MEDIUM")).upper(), 2), -float(x.get("confidence", 0))))
        return ranked
