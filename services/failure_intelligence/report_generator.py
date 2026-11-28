"""
Resilience Report Generator for CHAOS-INTEL (Person 3 + Person 4).
Calculates resilience posture score (0-100), summarizes discoveries, and generates executive reports.
"""

from __future__ import annotations
from typing import Dict, Any, List, Optional
from uuid import UUID, uuid4
from datetime import datetime

from packages.schemas.python.models import (
    ReportModel,
    ReportMetrics,
    FindingsCount,
    Severity,
)


class ResilienceReportGenerator:
    """Generates structured resilience evaluation reports and executive summaries."""

    @staticmethod
    def calculate_resilience_score(
        findings: List[Dict[str, Any]],
        tests_executed: int = 0,
        tests_passed: int = 0,
        experiments_executed: int = 0,
        experiments_survived: int = 0,
    ) -> float:
        """
        Calculates a deterministic 0-100 resilience posture score.
        Deductions:
          - CRITICAL finding: -20 pts each
          - HIGH finding: -10 pts each
          - MEDIUM finding: -5 pts each
          - LOW finding: -2 pts each
        Survival bonus / penalty weighted across test execution.
        """
        score = 100.0

        for f in findings:
            sev = str(f.get("severity", "LOW")).upper()
            if sev == "CRITICAL":
                score -= 20.0
            elif sev == "HIGH":
                score -= 10.0
            elif sev == "MEDIUM":
                score -= 5.0
            elif sev == "LOW":
                score -= 2.0

        if tests_executed > 0:
            pass_ratio = tests_passed / tests_executed
            score = (score * 0.7) + (pass_ratio * 100.0 * 0.3)

        if experiments_executed > 0:
            survive_ratio = experiments_survived / experiments_executed
            score = (score * 0.8) + (survive_ratio * 100.0 * 0.2)

        return max(0.0, min(100.0, round(score, 1)))

    @classmethod
    def generate_report(
        self,
        application_id: UUID,
        application_name: str,
        findings: List[Dict[str, Any]],
        recommendations: List[Dict[str, Any]],
        test_runs_count: int = 0,
        test_steps_passed: int = 0,
        experiments_count: int = 0,
        experiments_survived: int = 0,
    ) -> Dict[str, Any]:
        """Synthesizes comprehensive report data."""
        # Count findings by severity
        crit_count = sum(1 for f in findings if str(f.get("severity", "")).upper() == "CRITICAL")
        high_count = sum(1 for f in findings if str(f.get("severity", "")).upper() == "HIGH")
        med_count = sum(1 for f in findings if str(f.get("severity", "")).upper() == "MEDIUM")
        low_count = sum(1 for f in findings if str(f.get("severity", "")).upper() == "LOW")

        resilience_score = self.calculate_resilience_score(
            findings=findings,
            tests_executed=test_runs_count,
            tests_passed=test_steps_passed,
            experiments_executed=experiments_count,
            experiments_survived=experiments_survived,
        )

        # Rating tier
        if resilience_score >= 85.0:
            rating = "ROBUST"
            verdict = "System demonstrated strong fault isolation with minimal blast radius propagation."
        elif resilience_score >= 65.0:
            rating = "MODERATE"
            verdict = "System tolerates single-component degradation but exhibits cascading timeouts under peak stress."
        elif resilience_score >= 40.0:
            rating = "DEGRADED"
            verdict = "Multiple critical architectural vulnerabilities identified; downstream latency cascades upstream."
        else:
            rating = "CRITICAL_VULNERABILITY"
            verdict = "High risk of total service blackout; missing basic timeouts, bulkheads, or circuit breakers."

        executive_summary = (
            f"Automated resilience analysis evaluated '{application_name}' across {test_runs_count} test executions "
            f"and {experiments_count} controlled chaos injections. The calculated Resilience Posture Score is "
            f"{resilience_score}/100 ({rating}). Discovered {len(findings)} resilience findings "
            f"({crit_count} Critical, {high_count} High, {med_count} Medium, {low_count} Low). {verdict} "
            f"Generated {len(recommendations)} prescriptive remediations to harden dependencies against cascading outages."
        )

        return {
            "id": str(uuid4()),
            "application_id": str(application_id),
            "title": f"Resilience Evaluation Report: {application_name}",
            "resilience_score": resilience_score,
            "rating": rating,
            "executive_summary": executive_summary,
            "metrics": {
                "tests_executed": test_runs_count,
                "tests_passed": test_steps_passed,
                "experiments_executed": experiments_count,
                "experiments_survived": experiments_survived,
            },
            "findings_count": {
                "critical": crit_count,
                "high": high_count,
                "medium": med_count,
                "low": low_count,
            },
            "findings_ids": [str(f.get("id")) for f in findings if f.get("id")],
            "recommendations_ids": [str(r.get("id")) for r in recommendations if r.get("id")],
            "findings": findings,
            "recommendations": recommendations,
            "created_at": datetime.utcnow().isoformat() + "Z",
        }

    @staticmethod
    def export_to_markdown(report_data: Dict[str, Any]) -> str:
        """Renders report into a professional GitHub-flavored Markdown document."""
        md = []
        md.append(f"# {report_data.get('title', 'Resilience Report')}\n")
        md.append(f"**Date**: {report_data.get('created_at', '')} | **Score**: `{report_data.get('resilience_score')}/100` (`{report_data.get('rating')}`)\n")
        md.append("## Executive Summary\n")
        md.append(f"{report_data.get('executive_summary', '')}\n")

        # Metrics Table
        metrics = report_data.get("metrics", {})
        counts = report_data.get("findings_count", {})
        md.append("## Verification Metrics\n")
        md.append("| Metric | Count |")
        md.append("| :--- | :--- |")
        md.append(f"| Tests Executed | {metrics.get('tests_executed', 0)} |")
        md.append(f"| Tests Passed | {metrics.get('tests_passed', 0)} |")
        md.append(f"| Chaos Injections Executed | {metrics.get('experiments_executed', 0)} |")
        md.append(f"| Injections Survived | {metrics.get('experiments_survived', 0)} |")
        md.append(f"| Critical Severity Findings | {counts.get('critical', 0)} |")
        md.append(f"| High Severity Findings | {counts.get('high', 0)} |\n")

        # Findings Section
        md.append("## Discovered Architectural Vulnerabilities & RCA\n")
        findings = report_data.get("findings", [])
        if not findings:
            md.append("*No resilience findings discovered. Architecture conforms to target reliability baseline.*\n")
        else:
            for idx, f in enumerate(findings, 1):
                md.append(f"### {idx}. [{f.get('severity')}] {f.get('title')}\n")
                md.append(f"- **Category**: `{f.get('category')}`")
                md.append(f"- **Observed Behavior**: {f.get('observed_behavior') or f.get('observed')}")
                md.append(f"- **Probable Root Cause**: {f.get('probable_root_cause') or f.get('rootCause')}")
                md.append(f"- **Impact**: {f.get('impact')}")
                md.append(f"- **Confidence**: `{int(float(f.get('confidence', 0.9)) * 100)}%`\n")

        # Recommendations Section
        md.append("## Prescribed Architectural Remediations\n")
        recs = report_data.get("recommendations", [])
        if not recs:
            md.append("*No actionable remediations generated.*\n")
        else:
            for idx, r in enumerate(recs, 1):
                md.append(f"### Remediation {idx}: {r.get('action')}\n")
                md.append(f"- **Priority**: `{r.get('priority')}`")
                md.append(f"- **Rationale**: {r.get('rationale')}")
                guidance = r.get("implementation_guidance") or r.get("guidance")
                if guidance:
                    md.append("\n```python")
                    md.append(guidance)
                    md.append("```\n")

        return "\n".join(md)
