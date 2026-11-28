"""
Deterministic failure detectors package for CHAOS-INTEL.
"""

from .base import BaseFailureDetector, DetectionResult
from .http_error_detector import HttpErrorSpikeDetector
from .latency_sla_detector import LatencySlaBreachDetector
from .resource_saturation_detector import ResourceSaturationDetector

__all__ = [
    "BaseFailureDetector",
    "DetectionResult",
    "HttpErrorSpikeDetector",
    "LatencySlaBreachDetector",
    "ResourceSaturationDetector",
]
