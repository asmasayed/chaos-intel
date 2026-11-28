"""
SQLAlchemy 2.0 ORM Entities for CHAOS-INTEL (Person 3).
Defines the 13 core relational entities with UUIDv4 primary keys and indexes.
"""

from __future__ import annotations
import uuid
from datetime import datetime
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Text,
    JSON,
    Uuid,
)
from sqlalchemy.orm import relationship
try:
    from core.database import Base
except ImportError:
    from ..core.database import Base


def generate_uuid():
    return uuid.uuid4()


# ==============================================================================
# 1. Organization, User & Project
# ==============================================================================

class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    projects = relationship("Project", back_populates="organization", cascade="all, delete-orphan")


class User(Base):
    __tablename__ = "users"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    role = Column(String(50), default="engineer", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Project(Base):
    __tablename__ = "projects"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=generate_uuid)
    organization_id = Column(Uuid(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    organization = relationship("Organization", back_populates="projects")
    applications = relationship("Application", back_populates="project", cascade="all, delete-orphan")


# ==============================================================================
# 2. Application & Service Entities
# ==============================================================================

class Application(Base):
    __tablename__ = "applications"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=generate_uuid)
    project_id = Column(Uuid(as_uuid=True), ForeignKey("projects.id"), nullable=True, index=True)
    name = Column(String(255), nullable=False)
    source_reference = Column(String(512), nullable=False)
    technologies = Column(JSON, default=list, nullable=False)
    environments = Column(JSON, default=["local", "test"], nullable=False)
    entry_points = Column(JSON, default=list, nullable=False)
    criticality = Column(String(50), default="MEDIUM", nullable=False, index=True)
    risk_indicators = Column(JSON, default=list, nullable=False)
    analysis_version = Column(String(50), default="1.0.0", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    project = relationship("Project", back_populates="applications")
    services = relationship("Service", back_populates="application", cascade="all, delete-orphan")
    test_runs = relationship("TestRun", back_populates="application", cascade="all, delete-orphan")
    experiments = relationship("Experiment", back_populates="application", cascade="all, delete-orphan")
    findings = relationship("Finding", back_populates="application", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="application", cascade="all, delete-orphan")


class Service(Base):
    __tablename__ = "services"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=generate_uuid)
    application_id = Column(Uuid(as_uuid=True), ForeignKey("applications.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False)  # frontend, service, database, cache, queue
    technology = Column(String(100), nullable=False)
    source_path = Column(String(512), nullable=False)
    ports = Column(JSON, default=list, nullable=False)
    endpoints = Column(JSON, default=list, nullable=False)
    dependencies = Column(JSON, default=list, nullable=False)
    criticality = Column(String(50), default="MEDIUM", nullable=False)
    metadata_json = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    application = relationship("Application", back_populates="services")
    findings = relationship("Finding", back_populates="service", cascade="all, delete-orphan")


# ==============================================================================
# 3. TestRun & TestResult Entities
# ==============================================================================

class TestRun(Base):
    __test__ = False
    __tablename__ = "test_runs"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=generate_uuid)
    application_id = Column(Uuid(as_uuid=True), ForeignKey("applications.id"), nullable=False, index=True)
    service_id = Column(Uuid(as_uuid=True), ForeignKey("services.id"), nullable=True, index=True)
    run_type = Column(String(50), nullable=False)  # UI, API, PERFORMANCE
    status = Column(String(50), default="QUEUED", nullable=False, index=True)
    actions = Column(JSON, default=list, nullable=False)
    environment = Column(String(50), default="local", nullable=False)
    timeout_seconds = Column(Integer, default=300, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    application = relationship("Application", back_populates="test_runs")
    result = relationship("TestResult", back_populates="test_run", uselist=False, cascade="all, delete-orphan")


class TestResult(Base):
    __test__ = False
    __tablename__ = "test_results"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=generate_uuid)
    run_id = Column(Uuid(as_uuid=True), ForeignKey("test_runs.id"), unique=True, nullable=False, index=True)
    status = Column(String(50), nullable=False, index=True)
    duration_ms = Column(Integer, nullable=False)
    steps_total = Column(Integer, default=0, nullable=False)
    steps_passed = Column(Integer, default=0, nullable=False)
    steps_failed = Column(Integer, default=0, nullable=False)
    step_results = Column(JSON, default=list, nullable=False)
    metrics_summary = Column(JSON, nullable=True)
    logs_uri = Column(String(512), nullable=True)
    screenshot_uris = Column(JSON, default=list, nullable=False)
    trace_uri = Column(String(512), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    test_run = relationship("TestRun", back_populates="result")


# ==============================================================================
# 4. Chaos Experiment & ExperimentRun Entities
# ==============================================================================

class Experiment(Base):
    __tablename__ = "experiments"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=generate_uuid)
    application_id = Column(Uuid(as_uuid=True), ForeignKey("applications.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    hypothesis = Column(Text, nullable=True)
    target_service_id = Column(Uuid(as_uuid=True), ForeignKey("services.id"), nullable=False)
    fault_type = Column(String(100), nullable=False)
    parameters = Column(JSON, default=dict, nullable=False)
    duration_seconds = Column(Integer, default=30, nullable=False)
    blast_radius_percent = Column(Integer, default=33, nullable=False)
    rollback_strategy = Column(String(50), default="AUTO_WATCHDOG", nullable=False)
    environment = Column(String(50), default="local", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    application = relationship("Application", back_populates="experiments")
    runs = relationship("ExperimentRun", back_populates="experiment", cascade="all, delete-orphan")


class ExperimentRun(Base):
    __tablename__ = "experiment_runs"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=generate_uuid)
    experiment_id = Column(Uuid(as_uuid=True), ForeignKey("experiments.id"), nullable=False, index=True)
    application_id = Column(Uuid(as_uuid=True), ForeignKey("applications.id"), nullable=False, index=True)
    status = Column(String(50), default="QUEUED", nullable=False, index=True)
    requester_user_id = Column(Uuid(as_uuid=True), nullable=True)
    approver_user_id = Column(Uuid(as_uuid=True), nullable=True)
    executor_worker_id = Column(String(100), nullable=True)
    baseline_window = Column(JSON, nullable=True)
    experiment_window = Column(JSON, nullable=True)
    recovery_window = Column(JSON, nullable=True)
    rollback_triggered = Column(Boolean, default=False, nullable=False)
    rollback_reason = Column(String(512), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    experiment = relationship("Experiment", back_populates="runs")


# ==============================================================================
# 5. Finding, Recommendation, Report, Artifact Entities
# ==============================================================================

class Finding(Base):
    __tablename__ = "findings"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=generate_uuid)
    application_id = Column(Uuid(as_uuid=True), ForeignKey("applications.id"), nullable=False, index=True)
    service_id = Column(Uuid(as_uuid=True), ForeignKey("services.id"), nullable=False, index=True)
    experiment_run_id = Column(Uuid(as_uuid=True), ForeignKey("experiment_runs.id"), nullable=True, index=True)
    test_run_id = Column(Uuid(as_uuid=True), ForeignKey("test_runs.id"), nullable=True, index=True)
    severity = Column(String(50), nullable=False, index=True)
    category = Column(String(100), nullable=False)
    title = Column(String(255), nullable=False)
    observed_behavior = Column(Text, nullable=False)
    evidence = Column(JSON, default=list, nullable=False)
    probable_root_cause = Column(Text, nullable=False)
    impact = Column(Text, nullable=False)
    recovery = Column(Text, nullable=False)
    confidence = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    application = relationship("Application", back_populates="findings")
    service = relationship("Service", back_populates="findings")
    recommendations = relationship("Recommendation", back_populates="finding", cascade="all, delete-orphan")


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=generate_uuid)
    finding_id = Column(Uuid(as_uuid=True), ForeignKey("findings.id"), nullable=False, index=True)
    application_id = Column(Uuid(as_uuid=True), ForeignKey("applications.id"), nullable=False, index=True)
    action = Column(String(512), nullable=False)
    priority = Column(String(50), nullable=False, index=True)
    rationale = Column(Text, nullable=False)
    evidence = Column(JSON, default=list, nullable=False)
    confidence = Column(Float, nullable=False)
    implementation_guidance = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    finding = relationship("Finding", back_populates="recommendations")


class Report(Base):
    __tablename__ = "reports"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=generate_uuid)
    application_id = Column(Uuid(as_uuid=True), ForeignKey("applications.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    executive_summary = Column(Text, nullable=False)
    resilience_score = Column(Float, nullable=False)
    metrics = Column(JSON, default=dict, nullable=False)
    findings_count = Column(JSON, default=dict, nullable=False)
    findings_ids = Column(JSON, default=list, nullable=False)
    recommendations_ids = Column(JSON, default=list, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    application = relationship("Application", back_populates="reports")


class Artifact(Base):
    __tablename__ = "artifacts"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=generate_uuid)
    application_id = Column(Uuid(as_uuid=True), ForeignKey("applications.id"), nullable=False, index=True)
    artifact_type = Column(String(50), nullable=False)  # SCREENSHOT, TRACE, LOG, VIDEO
    s3_uri = Column(String(512), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    content_type = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
