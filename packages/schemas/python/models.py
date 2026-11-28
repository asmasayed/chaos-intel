"""
Canonical Pydantic v2 Models for CHAOS-INTEL.
Generated and strictly aligned with the 10 JSON Schemas in packages/schemas/.
"""

from __future__ import annotations
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, HttpUrl


# ==============================================================================
# Shared Enums
# ==============================================================================

class Severity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class DependencyType(str, Enum):
    HTTP = "HTTP"
    DATABASE = "DATABASE"
    CACHE = "CACHE"
    MESSAGE = "MESSAGE"
    FILESYSTEM = "FILESYSTEM"
    EXTERNAL = "EXTERNAL"


class ServiceType(str, Enum):
    FRONTEND = "frontend"
    SERVICE = "service"
    DATABASE = "database"
    CACHE = "cache"
    QUEUE = "queue"
    EXTERNAL_API = "external_api"
    OTHER = "other"


class TestRunType(str, Enum):
    UI = "UI"
    API = "API"
    PERFORMANCE = "PERFORMANCE"


class TestStatus(str, Enum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    PASSED = "PASSED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class StepStatus(str, Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


class FaultType(str, Enum):
    CONTAINER_KILL = "CONTAINER_KILL"
    NETWORK_LATENCY = "NETWORK_LATENCY"
    PACKET_LOSS = "PACKET_LOSS"
    CPU_STRESS = "CPU_STRESS"
    MEMORY_STRESS = "MEMORY_STRESS"
    KUBERNETES_POD_KILL = "KUBERNETES_POD_KILL"


class RollbackStrategy(str, Enum):
    AUTO_WATCHDOG = "AUTO_WATCHDOG"
    MANUAL_APPROVAL = "MANUAL_APPROVAL"
    IMMEDIATE_ON_HEALTHCHECK_BREACH = "IMMEDIATE_ON_HEALTHCHECK_BREACH"


class ExperimentStatus(str, Enum):
    QUEUED = "QUEUED"
    VALIDATING = "VALIDATING"
    APPROVED = "APPROVED"
    RUNNING = "RUNNING"
    OBSERVING = "OBSERVING"
    ANALYZING = "ANALYZING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    ROLLED_BACK = "ROLLED_BACK"


class WindowType(str, Enum):
    BASELINE = "BASELINE"
    EXPERIMENT = "EXPERIMENT"
    RECOVERY = "RECOVERY"


class FindingCategory(str, Enum):
    TIMEOUT_FAILURE = "TIMEOUT_FAILURE"
    CASCADING_FAILURE = "CASCADING_FAILURE"
    RESOURCE_EXHAUSTION = "RESOURCE_EXHAUSTION"
    UNHANDLED_EXCEPTION = "UNHANDLED_EXCEPTION"
    CIRCUIT_BREAKER_ABSENT = "CIRCUIT_BREAKER_ABSENT"
    DATA_INCONSISTENCY = "DATA_INCONSISTENCY"
    RECOVERY_FAILURE = "RECOVERY_FAILURE"


class EvidenceType(str, Enum):
    METRIC_SPIKE = "METRIC_SPIKE"
    LOG_SNIPPET = "LOG_SNIPPET"
    SCREENSHOT = "SCREENSHOT"
    TRACE = "TRACE"


# ==============================================================================
# 1. Application & Service Models (P1)
# ==============================================================================

class DependencyEvidence(BaseModel):
    source_service: str
    target_service: str
    dependency_type: DependencyType
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: str


class ServiceDependency(BaseModel):
    target_service: str
    dependency_type: DependencyType
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: Optional[str] = None


class ServiceModel(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    application_id: UUID
    name: str
    type: ServiceType
    technology: str
    source_path: str
    ports: List[int] = Field(default_factory=list)
    endpoints: List[str] = Field(default_factory=list)
    dependencies: List[ServiceDependency] = Field(default_factory=list)
    criticality: Severity = Severity.MEDIUM
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ApplicationModel(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    name: str
    source_reference: str
    technologies: List[str] = Field(default_factory=list)
    services: List[UUID] = Field(default_factory=list)
    dependencies: List[DependencyEvidence] = Field(default_factory=list)
    apis: List[Dict[str, Any]] = Field(default_factory=list)
    environments: List[str] = Field(default_factory=lambda: ["local", "test"])
    entry_points: List[str] = Field(default_factory=list)
    criticality: Severity = Severity.MEDIUM
    risk_indicators: List[str] = Field(default_factory=list)
    analysis_version: str = "1.0.0"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# ==============================================================================
# 2. Testing Models (P2)
# ==============================================================================

class TestActionModel(BaseModel):
    __test__ = False
    step_id: str
    action_type: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    expected_outcome: Optional[str] = None


class TestRunModel(BaseModel):
    __test__ = False
    id: UUID = Field(default_factory=uuid4)
    application_id: UUID
    service_id: Optional[UUID] = None
    run_type: TestRunType
    status: TestStatus = TestStatus.QUEUED
    actions: List[TestActionModel] = Field(default_factory=list)
    environment: str = "local"
    timeout_seconds: int = Field(default=300, ge=1, le=3600)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class StepResultModel(BaseModel):
    step_id: str
    status: StepStatus
    duration_ms: int = Field(ge=0)
    error: Optional[str] = None
    evidence_uris: List[str] = Field(default_factory=list)


class MetricsSummaryModel(BaseModel):
    throughput_rps: Optional[float] = None
    latency_p50_ms: Optional[float] = None
    latency_p90_ms: Optional[float] = None
    latency_p95_ms: Optional[float] = None
    latency_p99_ms: Optional[float] = None
    error_rate_percent: Optional[float] = None


class TestResultModel(BaseModel):
    __test__ = False
    id: UUID = Field(default_factory=uuid4)
    run_id: UUID
    status: TestStatus
    duration_ms: int = Field(ge=0)
    steps_total: int = 0
    steps_passed: int = 0
    steps_failed: int = 0
    step_results: List[StepResultModel] = Field(default_factory=list)
    metrics_summary: Optional[MetricsSummaryModel] = None
    logs_uri: Optional[str] = None
    screenshot_uris: List[str] = Field(default_factory=list)
    trace_uri: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ==============================================================================
# 3. Chaos Experiment Models (P2)
# ==============================================================================

class ExperimentModel(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    application_id: UUID
    name: str
    hypothesis: Optional[str] = None
    target_service_id: UUID
    fault_type: FaultType
    parameters: Dict[str, Any] = Field(default_factory=dict)
    duration_seconds: int = Field(default=30, ge=5, le=600)
    blast_radius_percent: int = Field(default=33, ge=1, le=100)
    rollback_strategy: RollbackStrategy = RollbackStrategy.AUTO_WATCHDOG
    environment: str = "local"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TimeWindow(BaseModel):
    start_time: datetime
    end_time: datetime


class ExperimentRunModel(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    experiment_id: UUID
    application_id: UUID
    status: ExperimentStatus = ExperimentStatus.QUEUED
    requester_user_id: Optional[UUID] = None
    approver_user_id: Optional[UUID] = None
    executor_worker_id: Optional[str] = None
    baseline_window: Optional[TimeWindow] = None
    experiment_window: Optional[TimeWindow] = None
    recovery_window: Optional[TimeWindow] = None
    rollback_triggered: bool = False
    rollback_reason: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# ==============================================================================
# 4. Telemetry & Failure Intelligence Models (P3)
# ==============================================================================

class TelemetryMetrics(BaseModel):
    error_rate_percent: Optional[float] = None
    http_5xx_count: Optional[int] = None
    latency_p50_ms: Optional[float] = None
    latency_p95_ms: Optional[float] = None
    latency_p99_ms: Optional[float] = None
    cpu_usage_percent: Optional[float] = None
    memory_usage_percent: Optional[float] = None
    active_connections: Optional[int] = None


class TelemetryLogSummary(BaseModel):
    total_errors: int = 0
    critical_snippets: List[str] = Field(default_factory=list)


class TelemetryModel(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    run_id: UUID
    application_id: UUID
    service_id: Optional[UUID] = None
    window_type: WindowType
    start_time: datetime
    end_time: datetime
    metrics: TelemetryMetrics = Field(default_factory=TelemetryMetrics)
    log_summary: Optional[TelemetryLogSummary] = None
    trace_ids: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class FindingEvidence(BaseModel):
    type: EvidenceType
    description: str
    uri: Optional[str] = None


class FindingModel(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    application_id: UUID
    service_id: UUID
    experiment_run_id: Optional[UUID] = None
    test_run_id: Optional[UUID] = None
    severity: Severity
    category: FindingCategory
    title: str
    observed_behavior: str
    evidence: List[FindingEvidence] = Field(default_factory=list)
    probable_root_cause: str
    impact: str
    recovery: str
    confidence: float = Field(ge=0.0, le=1.0)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class RecommendationModel(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    finding_id: UUID
    application_id: UUID
    action: str
    priority: Severity
    rationale: str
    evidence: List[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    implementation_guidance: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class FindingsCount(BaseModel):
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0


class ReportMetrics(BaseModel):
    tests_executed: int = 0
    tests_passed: int = 0
    experiments_executed: int = 0
    experiments_survived: int = 0


class ReportModel(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    application_id: UUID
    title: str
    executive_summary: str
    resilience_score: float = Field(ge=0.0, le=100.0)
    metrics: Optional[ReportMetrics] = None
    findings_count: FindingsCount = Field(default_factory=FindingsCount)
    findings_ids: List[UUID] = Field(default_factory=list)
    recommendations_ids: List[UUID] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
