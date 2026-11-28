"""
Failure Intelligence Subsystem for CHAOS-INTEL (Person 3).
Includes deterministic failure detectors, temporal graph RCA, prescriptive recommendations, and executive reports.
"""

from .detectors.base import BaseFailureDetector, DetectionResult
from .detectors.http_error_detector import HttpErrorSpikeDetector
from .detectors.latency_sla_detector import LatencySlaBreachDetector
from .detectors.resource_saturation_detector import ResourceSaturationDetector
from .rca_engine import TemporalGraphRCAEngine, RCAResult
from .recommendations import RecommendationPrescriber
from .report_generator import ResilienceReportGenerator

__all__ = [
    "BaseFailureDetector",
    "DetectionResult",
    "HttpErrorSpikeDetector",
    "LatencySlaBreachDetector",
    "ResourceSaturationDetector",
    "TemporalGraphRCAEngine",
    "RCAResult",
    "RecommendationPrescriber",
    "ResilienceReportGenerator",
]
