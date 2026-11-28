"""
Master Application Intelligence Pipeline for CHAOS-INTEL (Person 1).
Orchestrates static scanning, technology detection, architecture graph construction,
deterministic risk scoring, and strategy candidate generation.
"""

from __future__ import annotations
from pathlib import Path
from typing import Dict, Any, List
from uuid import uuid4

from packages.schemas.python.models import (
    ApplicationModel,
    ServiceModel,
    ServiceType,
    DependencyEvidence,
    DependencyType,
    Severity,
)
from .analyzers.ingestion import IngestionScanner
from .analyzers.manifest import ManifestDiscoverer
from .detectors.tech_detector import TechDetector
from .graph.graph_builder import ArchitectureGraphBuilder
from .risk.risk_scorer import RiskScorer
from .strategy.candidate_generator import CandidateGenerator


class ApplicationIntelligencePipeline:
    """End-to-end pipeline turning source code/ZIP into a canonical machine-readable model."""

    def __init__(self):
        self.manifest_discoverer = ManifestDiscoverer()
        self.tech_detector = TechDetector()
        self.graph_builder = ArchitectureGraphBuilder()
        self.risk_scorer = RiskScorer()
        self.candidate_generator = CandidateGenerator()

    def analyze(self, source_path: str | Path, app_name: str = "Discovered Application") -> Dict[str, Any]:
        scanner = IngestionScanner(source_path)
        try:
            # 1. File Inventory
            file_entries = scanner.scan()

            # 2. Manifest & Config Discovery
            manifests = self.manifest_discoverer.discover(file_entries)

            # 3. Technology Detection
            detected_techs = self.tech_detector.detect(manifests, file_entries)
            tech_names = [t.name for t in detected_techs]

            # 4. Service Model & Dependency Synthesis
            app_id = uuid4()
            services, dependencies = self._synthesize_services_and_dependencies(app_id, manifests, detected_techs)

            # 5. Architecture Graph Generation (React Flow format)
            graph_data = self.graph_builder.build_from_services(services, dependencies)

            # 6. Risk Scoring
            risk_flags = self.risk_scorer.evaluate(services, dependencies)

            # 7. Candidate Generation
            candidates = self.candidate_generator.generate(services, dependencies, risk_flags)

            # 8. Canonical Application Model (adheres to application.schema.json)
            canonical_app = ApplicationModel(
                id=app_id,
                name=app_name,
                source_reference=str(source_path),
                technologies=tech_names,
                services=[s.id for s in services],
                dependencies=dependencies,
                environments=["local", "test"],
                entry_points=[f"http://localhost:{p}" for s in services for p in s.ports] or ["http://localhost:8000"],
                criticality=Severity.HIGH if any(s.criticality == Severity.HIGH for s in services) else Severity.MEDIUM,
                risk_indicators=[f.risk_type for f in risk_flags],
                analysis_version="1.0.0",
            )

            return {
                "application": canonical_app.model_dump(mode="json"),
                "services": [s.model_dump(mode="json") for s in services],
                "graph": graph_data,
                "risks": [r.to_dict() for r in risk_flags],
                "candidates": candidates,
                "summary": {
                    "total_files_scanned": len(file_entries),
                    "total_manifests_found": len(manifests),
                    "total_technologies_detected": len(detected_techs),
                    "total_services_modeled": len(services),
                    "total_dependencies_mapped": len(dependencies),
                },
            }
        finally:
            scanner.cleanup()

    def _synthesize_services_and_dependencies(
        self,
        app_id,
        manifests,
        detected_techs,
    ) -> tuple[List[ServiceModel], List[DependencyEvidence]]:
        services: List[ServiceModel] = []
        dependencies: List[DependencyEvidence] = []

        # Find web framework or main backend
        backend_framework = next((t.name for t in detected_techs if t.category == "framework"), "Python Service")
        ports: List[int] = []
        endpoints: List[str] = []

        for m in manifests:
            if m.metadata.get("ports"):
                ports.extend(m.metadata["ports"])
            if m.metadata.get("endpoints"):
                endpoints.extend(m.metadata["endpoints"])

        # Create Core API Service
        api_service_id = uuid4()
        api_service = ServiceModel(
            id=api_service_id,
            application_id=app_id,
            name="api-gateway",
            type=ServiceType.SERVICE,
            technology=backend_framework,
            source_path="/",
            ports=list(set(ports)) if ports else [8000],
            endpoints=endpoints[:10],
            criticality=Severity.HIGH,
        )
        services.append(api_service)

        # Detect and link Database Service if detected
        db_tech = next((t.name for t in detected_techs if t.category == "database"), None)
        if db_tech:
            db_service_id = uuid4()
            db_service = ServiceModel(
                id=db_service_id,
                application_id=app_id,
                name=f"{db_tech.lower()}-db",
                type=ServiceType.DATABASE,
                technology=db_tech,
                source_path="external/database",
                ports=[5432 if db_tech == "PostgreSQL" else 27017 if db_tech == "MongoDB" else 3306],
                criticality=Severity.HIGH,
            )
            services.append(db_service)
            dependencies.append(
                DependencyEvidence(
                    source_service="api-gateway",
                    target_service=db_service.name,
                    dependency_type=DependencyType.DATABASE,
                    confidence=0.95,
                    evidence=f"Detected {db_tech} driver in application dependencies",
                )
            )

        # Detect and link Cache Service if detected
        cache_tech = next((t.name for t in detected_techs if t.category == "cache"), None)
        if cache_tech:
            cache_service_id = uuid4()
            cache_service = ServiceModel(
                id=cache_service_id,
                application_id=app_id,
                name=f"{cache_tech.lower()}-cache",
                type=ServiceType.CACHE,
                technology=cache_tech,
                source_path="external/cache",
                ports=[6379 if cache_tech == "Redis" else 11211],
                criticality=Severity.MEDIUM,
            )
            services.append(cache_service)
            dependencies.append(
                DependencyEvidence(
                    source_service="api-gateway",
                    target_service=cache_service.name,
                    dependency_type=DependencyType.CACHE,
                    confidence=0.9,
                    evidence=f"Detected {cache_tech} client in application dependencies",
                )
            )

        # Detect and link Frontend if detected
        frontend_tech = next((t.name for t in detected_techs if t.name in ["React", "Next.js", "Vue"]), None)
        if frontend_tech:
            fe_service_id = uuid4()
            fe_service = ServiceModel(
                id=fe_service_id,
                application_id=app_id,
                name="web-frontend",
                type=ServiceType.FRONTEND,
                technology=frontend_tech,
                source_path="frontend",
                ports=[3000 if frontend_tech == "Next.js" else 5173],
                criticality=Severity.MEDIUM,
            )
            services.append(fe_service)
            dependencies.append(
                DependencyEvidence(
                    source_service="web-frontend",
                    target_service="api-gateway",
                    dependency_type=DependencyType.HTTP,
                    confidence=0.95,
                    evidence="Frontend client consumes API gateway endpoints",
                )
            )

        return services, dependencies
