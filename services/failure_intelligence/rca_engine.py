"""
Temporal Graph Root Cause Analysis (RCA) Engine (Person 3).
Correlates temporal telemetry anomalies with NetworkX architecture graphs to localize root causes.
"""

from __future__ import annotations
from typing import Dict, Any, List, Optional, Tuple
from uuid import UUID
import networkx as nx
from pydantic import BaseModel, Field

from packages.schemas.python.models import (
    Severity,
    FindingCategory,
    FindingEvidence,
    EvidenceType,
    FindingModel,
)
from .detectors.base import DetectionResult


class RCAResult(BaseModel):
    """Output of the Root Cause Analysis engine."""
    root_cause_service_id: str
    root_cause_service_name: str
    probable_root_cause: str
    impact_propagation_path: List[str]
    confidence: float = Field(ge=0.0, le=1.0)
    category: FindingCategory
    severity: Severity
    title: str
    observed_behavior: str
    evidence: List[FindingEvidence] = Field(default_factory=list)
    recovery_observation: str


class TemporalGraphRCAEngine:
    """
    Analyzes telemetry signals, experiment fault parameters, and the architecture
    dependency graph to trace cascading failure propagation and identify root causes.
    """

    def __init__(self, architecture_graph: Optional[nx.DiGraph] = None):
        self.graph = architecture_graph or nx.DiGraph()

    def set_graph(self, graph: nx.DiGraph) -> None:
        self.graph = graph

    def analyze(
        self,
        application_id: str,
        detection_results: List[DetectionResult],
        fault_target_service_id: Optional[str] = None,
        service_telemetries: Optional[Dict[str, Dict[str, Any]]] = None,
        service_names: Optional[Dict[str, str]] = None,
    ) -> List[RCAResult]:
        """
        Runs topological traversal and anomaly correlation to produce localized RCA results.
        """
        if not detection_results:
            return []

        service_names = service_names or {}
        rca_outputs: List[RCAResult] = []

        for det in detection_results:
            # 1. Determine Root Cause Service
            root_service_id = fault_target_service_id
            if not root_service_id:
                # If no explicit fault target, identify the service with earliest or highest severity
                root_service_id = self._identify_anomaly_source(service_telemetries) or "api-gateway"

            root_service_name = service_names.get(root_service_id, root_service_id)

            # 2. Trace Propagation Path along Reverse Dependencies (callers of root)
            propagation_path = self._trace_propagation_path(root_service_id, service_names)

            # 3. Formulate Deterministic Explanation
            if len(propagation_path) > 1:
                path_str = " -> ".join(reversed(propagation_path))
                root_cause_text = (
                    f"Fault originated at '{root_service_name}', propagating upstream along "
                    f"architecture dependencies to {path_str}. Downstream latency or unavailability "
                    f"starved thread/connection pools in upstream consumers."
                )
            else:
                root_cause_text = (
                    f"Failure localized directly within '{root_service_name}'. "
                    f"No upstream architectural cascade detected."
                )

            rca_outputs.append(
                RCAResult(
                    root_cause_service_id=root_service_id,
                    root_cause_service_name=root_service_name,
                    probable_root_cause=root_cause_text,
                    impact_propagation_path=propagation_path,
                    confidence=det.confidence,
                    category=det.category,
                    severity=det.severity,
                    title=f"[{root_service_name}] {det.title}",
                    observed_behavior=det.observed_behavior,
                    evidence=det.evidence,
                    recovery_observation=det.recovery_observation,
                )
            )

        return rca_outputs

    def _trace_propagation_path(
        self,
        root_service_id: str,
        service_names: Dict[str, str],
    ) -> List[str]:
        """
        Finds upstream callers that depend on root_service_id.
        In the dependency graph: Caller -> Target (Caller depends on Target).
        Predecessors of root_service_id in DiGraph are the callers.
        """
        path = [service_names.get(root_service_id, root_service_id)]

        if not self.graph.has_node(root_service_id):
            return path

        try:
            # Callers of root_service_id
            callers = list(self.graph.predecessors(root_service_id))
            for caller in callers:
                c_name = service_names.get(caller, caller)
                path.append(c_name)
                # Next level callers
                grand_callers = list(self.graph.predecessors(caller))
                for gc in grand_callers:
                    gc_name = service_names.get(gc, gc)
                    if gc_name not in path:
                        path.append(gc_name)
        except Exception:
            pass

        return path

    def _identify_anomaly_source(
        self,
        service_telemetries: Optional[Dict[str, Dict[str, Any]]],
    ) -> Optional[str]:
        """Selects service with highest error rate or latency degradation."""
        if not service_telemetries:
            return None

        highest_service = None
        max_score = -1.0

        for s_id, t_data in service_telemetries.items():
            metrics = t_data.get("metrics", {})
            err = float(metrics.get("error_rate_percent", 0.0) or 0.0)
            p95 = float(metrics.get("latency_p95_ms", 0.0) or 0.0)
            score = (err * 10.0) + (p95 / 100.0)
            if score > max_score:
                max_score = score
                highest_service = s_id

        return highest_service
