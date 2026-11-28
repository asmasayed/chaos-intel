"""
Base detector interface and models for deterministic failure intelligence (Person 3).
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from packages.schemas.python.models import (
    Severity,
    FindingCategory,
    FindingEvidence,
    EvidenceType,
    TelemetryModel,
    TestResultModel,
)


class DetectionResult(BaseModel):
    """Encapsulates a detected resilience failure or SLA degradation."""
    detected: bool
    detector_name: str
    severity: Severity
    category: FindingCategory
    title: str
    observed_behavior: str
    evidence: List[FindingEvidence] = Field(default_factory=list)
    impact: str
    recovery_observation: str = "Service recovered after fault window."
    metrics_snapshot: Dict[str, Any] = Field(default_factory=dict)
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)


class BaseFailureDetector(ABC):
    """Abstract base class for all deterministic failure detectors."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Detector identifier."""
        pass

    @abstractmethod
    def evaluate(
        self,
        baseline_telemetry: Optional[Dict[str, Any]] = None,
        experiment_telemetry: Optional[Dict[str, Any]] = None,
        recovery_telemetry: Optional[Dict[str, Any]] = None,
        test_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Optional[DetectionResult]:
        """
        Evaluates telemetry and test executions across baseline, experiment,
        and recovery windows. Returns DetectionResult if an SLA breach or failure occurs.
        """
        pass
