"""
NetworkX Architecture Graph Builder for CHAOS-INTEL (Person 1).
Builds a directed dependency graph and serializes it into stable React Flow compatible JSON for P4.
"""

from __future__ import annotations
import math
from typing import Dict, Any, List, Optional
from uuid import UUID, uuid4
import networkx as nx

from packages.schemas.python.models import (
    ServiceModel,
    ServiceType,
    DependencyType,
    DependencyEvidence,
    Severity,
)


class ReactFlowNode:
    def __init__(self, node_id: str, label: str, node_type: str, technology: str, x: float, y: float, metadata: Dict[str, Any]):
        self.id = node_id
        self.type = node_type
        self.label = label
        self.technology = technology
        self.x = x
        self.y = y
        self.metadata = metadata

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "position": {"x": round(self.x, 1), "y": round(self.y, 1)},
            "data": {
                "label": self.label,
                "serviceType": self.type,
                "technology": self.technology,
                **self.metadata,
            },
        }


class ReactFlowEdge:
    def __init__(self, edge_id: str, source: str, target: str, dep_type: str, confidence: float, evidence: str):
        self.id = edge_id
        self.source = source
        self.target = target
        self.dep_type = dep_type
        self.confidence = confidence
        self.evidence = evidence

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source,
            "target": self.target,
            "label": self.dep_type,
            "type": "smoothstep",
            "animated": self.dep_type in ["HTTP", "MESSAGE"],
            "data": {
                "protocol": self.dep_type,
                "confidence": self.confidence,
                "evidence": self.evidence,
            },
        }


class ArchitectureGraphBuilder:
    """Builds and serializes the application architecture graph using NetworkX."""

    def __init__(self):
        self.graph = nx.DiGraph()

    def build_from_services(
        self,
        services: List[ServiceModel],
        dependencies: List[DependencyEvidence],
    ) -> Dict[str, Any]:
        """Constructs NetworkX graph and returns React Flow compliant JSON."""
        self.graph.clear()

        # 1. Add Service Nodes to NetworkX
        for svc in services:
            svc_id_str = str(svc.id)
            self.graph.add_node(
                svc_id_str,
                name=svc.name,
                type=svc.type.value if hasattr(svc.type, "value") else str(svc.type),
                technology=svc.technology,
                ports=svc.ports,
                endpoints=svc.endpoints,
                criticality=svc.criticality.value if hasattr(svc.criticality, "value") else str(svc.criticality),
                source_path=svc.source_path,
            )

        # 2. Add Edges to NetworkX
        name_to_id = {svc.name: str(svc.id) for svc in services}

        for dep in dependencies:
            src_id = name_to_id.get(dep.source_service, dep.source_service)
            tgt_id = name_to_id.get(dep.target_service, dep.target_service)

            # If target node doesn't exist (e.g. external API or external DB), create it
            if not self.graph.has_node(tgt_id):
                dep_type_val = dep.dependency_type.value if hasattr(dep.dependency_type, "value") else str(dep.dependency_type)
                inferred_type = "database" if dep_type_val == "DATABASE" else "external_api"
                self.graph.add_node(
                    tgt_id,
                    name=dep.target_service,
                    type=inferred_type,
                    technology="External",
                    ports=[],
                    endpoints=[],
                    criticality="MEDIUM",
                    source_path="external",
                )

            edge_key = f"e_{src_id}_{tgt_id}"
            dep_type_str = dep.dependency_type.value if hasattr(dep.dependency_type, "value") else str(dep.dependency_type)
            self.graph.add_edge(
                src_id,
                tgt_id,
                id=edge_key,
                dependency_type=dep_type_str,
                confidence=dep.confidence,
                evidence=dep.evidence,
            )

        # 3. Compute Deterministic Coordinates for React Flow
        react_flow_nodes = self._layout_nodes()
        react_flow_edges = self._build_edges()

        return {
            "nodes": [n.to_dict() for n in react_flow_nodes],
            "edges": [e.to_dict() for e in react_flow_edges],
            "summary": {
                "total_nodes": self.graph.number_of_nodes(),
                "total_edges": self.graph.number_of_edges(),
                "is_dag": nx.is_directed_acyclic_graph(self.graph),
            },
        }

    def _layout_nodes(self) -> List[ReactFlowNode]:
        """Arranges nodes in a tiered architectural layout (Frontend -> Services -> Datastores)."""
        nodes = list(self.graph.nodes(data=True))
        
        # Categorize by architectural tier
        tiers = {
            "frontend": [],
            "service": [],
            "queue": [],
            "cache": [],
            "database": [],
            "external_api": [],
            "other": [],
        }

        for node_id, data in nodes:
            ntype = data.get("type", "other")
            if ntype in tiers:
                tiers[ntype].append((node_id, data))
            else:
                tiers["other"].append((node_id, data))

        ordered_tier_keys = ["frontend", "service", "queue", "cache", "database", "external_api", "other"]
        flow_nodes: List[ReactFlowNode] = []

        y_spacing = 160.0
        x_spacing = 260.0
        current_y = 50.0

        for tier_key in ordered_tier_keys:
            tier_nodes = tiers[tier_key]
            if not tier_nodes:
                continue

            count = len(tier_nodes)
            start_x = 250.0 - ((count - 1) * x_spacing / 2.0)

            for idx, (node_id, data) in enumerate(tier_nodes):
                x = start_x + (idx * x_spacing)
                flow_nodes.append(
                    ReactFlowNode(
                        node_id=str(node_id),
                        label=data.get("name", str(node_id)),
                        node_type=data.get("type", "service"),
                        technology=data.get("technology", "Unknown"),
                        x=x,
                        y=current_y,
                        metadata={
                            "criticality": data.get("criticality", "MEDIUM"),
                            "ports": data.get("ports", []),
                            "endpoints": data.get("endpoints", []),
                            "source_path": data.get("source_path", ""),
                        },
                    )
                )
            current_y += y_spacing

        return flow_nodes

    def _build_edges(self) -> List[ReactFlowEdge]:
        """Extracts edges with evidence and confidence metadata."""
        edges: List[ReactFlowEdge] = []
        for u, v, data in self.graph.edges(data=True):
            edge_id = data.get("id", f"e_{u}_{v}")
            edges.append(
                ReactFlowEdge(
                    edge_id=edge_id,
                    source=str(u),
                    target=str(v),
                    dep_type=data.get("dependency_type", "HTTP"),
                    confidence=data.get("confidence", 1.0),
                    evidence=data.get("evidence", ""),
                )
            )
        return edges
