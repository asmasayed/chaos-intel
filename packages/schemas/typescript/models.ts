/**
 * Canonical TypeScript Interfaces for CHAOS-INTEL.
 * Generated and strictly aligned with the 10 JSON Schemas in packages/schemas/.
 */

export type UUID = string;
export type ISOTimestamp = string;

export enum Severity {
  LOW = "LOW",
  MEDIUM = "MEDIUM",
  HIGH = "HIGH",
  CRITICAL = "CRITICAL",
}

export enum DependencyType {
  HTTP = "HTTP",
  DATABASE = "DATABASE",
  CACHE = "CACHE",
  MESSAGE = "MESSAGE",
  FILESYSTEM = "FILESYSTEM",
  EXTERNAL = "EXTERNAL",
}

export enum ServiceType {
  FRONTEND = "frontend",
  SERVICE = "service",
  DATABASE = "database",
  CACHE = "cache",
  QUEUE = "queue",
  EXTERNAL_API = "external_api",
  OTHER = "other",
}

export enum TestRunType {
  UI = "UI",
  API = "API",
  PERFORMANCE = "PERFORMANCE",
}

export enum TestStatus {
  QUEUED = "QUEUED",
  RUNNING = "RUNNING",
  PASSED = "PASSED",
  FAILED = "FAILED",
  CANCELLED = "CANCELLED",
}

export enum StepStatus {
  PASSED = "PASSED",
  FAILED = "FAILED",
  SKIPPED = "SKIPPED",
}

export enum FaultType {
  CONTAINER_KILL = "CONTAINER_KILL",
  NETWORK_LATENCY = "NETWORK_LATENCY",
  PACKET_LOSS = "PACKET_LOSS",
  CPU_STRESS = "CPU_STRESS",
  MEMORY_STRESS = "MEMORY_STRESS",
  KUBERNETES_POD_KILL = "KUBERNETES_POD_KILL",
}

export enum RollbackStrategy {
  AUTO_WATCHDOG = "AUTO_WATCHDOG",
  MANUAL_APPROVAL = "MANUAL_APPROVAL",
  IMMEDIATE_ON_HEALTHCHECK_BREACH = "IMMEDIATE_ON_HEALTHCHECK_BREACH",
}

export enum ExperimentStatus {
  QUEUED = "QUEUED",
  VALIDATING = "VALIDATING",
  APPROVED = "APPROVED",
  RUNNING = "RUNNING",
  OBSERVING = "OBSERVING",
  ANALYZING = "ANALYZING",
  COMPLETED = "COMPLETED",
  FAILED = "FAILED",
  ROLLED_BACK = "ROLLED_BACK",
}

export enum WindowType {
  BASELINE = "BASELINE",
  EXPERIMENT = "EXPERIMENT",
  RECOVERY = "RECOVERY",
}

export enum FindingCategory {
  TIMEOUT_FAILURE = "TIMEOUT_FAILURE",
  CASCADING_FAILURE = "CASCADING_FAILURE",
  RESOURCE_EXHAUSTION = "RESOURCE_EXHAUSTION",
  UNHANDLED_EXCEPTION = "UNHANDLED_EXCEPTION",
  CIRCUIT_BREAKER_ABSENT = "CIRCUIT_BREAKER_ABSENT",
  DATA_INCONSISTENCY = "DATA_INCONSISTENCY",
  RECOVERY_FAILURE = "RECOVERY_FAILURE",
}

export enum EvidenceType {
  METRIC_SPIKE = "METRIC_SPIKE",
  LOG_SNIPPET = "LOG_SNIPPET",
  SCREENSHOT = "SCREENSHOT",
  TRACE = "TRACE",
}

// =============================================================================
// Application & Service (P1)
// =============================================================================

export interface DependencyEvidence {
  source_service: string;
  target_service: string;
  dependency_type: DependencyType;
  confidence: number;
  evidence: string;
}

export interface ServiceDependency {
  target_service: string;
  dependency_type: DependencyType;
  confidence: number;
  evidence?: string;
}

export interface ServiceModel {
  id: UUID;
  application_id: UUID;
  name: string;
  type: ServiceType;
  technology: string;
  source_path: string;
  ports: number[];
  endpoints: string[];
  dependencies: ServiceDependency[];
  criticality: Severity;
  metadata?: Record<string, unknown>;
  created_at: ISOTimestamp;
  updated_at: ISOTimestamp;
}

export interface ApplicationModel {
  id: UUID;
  name: string;
  source_reference: string;
  technologies: string[];
  services: UUID[];
  dependencies: DependencyEvidence[];
  apis: Array<{ path: string; method: string; service_id?: UUID }>;
  environments: string[];
  entry_points: string[];
  criticality: Severity;
  risk_indicators: string[];
  analysis_version: string;
  created_at: ISOTimestamp;
  updated_at: ISOTimestamp;
}

// =============================================================================
// Testing (P2)
// =============================================================================

export interface TestActionModel {
  step_id: string;
  action_type: string;
  parameters: Record<string, unknown>;
  expected_outcome?: string;
}

export interface TestRunModel {
  id: UUID;
  application_id: UUID;
  service_id?: UUID;
  run_type: TestRunType;
  status: TestStatus;
  actions: TestActionModel[];
  environment: string;
  timeout_seconds: number;
  created_at: ISOTimestamp;
  started_at?: ISOTimestamp;
  completed_at?: ISOTimestamp;
  updated_at: ISOTimestamp;
}

export interface StepResultModel {
  step_id: string;
  status: StepStatus;
  duration_ms: number;
  error?: string;
  evidence_uris?: string[];
}

export interface MetricsSummaryModel {
  throughput_rps?: number;
  latency_p50_ms?: number;
  latency_p90_ms?: number;
  latency_p95_ms?: number;
  latency_p99_ms?: number;
  error_rate_percent?: number;
}

export interface TestResultModel {
  id: UUID;
  run_id: UUID;
  status: TestStatus;
  duration_ms: number;
  steps_total: number;
  steps_passed: number;
  steps_failed: number;
  step_results: StepResultModel[];
  metrics_summary?: MetricsSummaryModel;
  logs_uri?: string;
  screenshot_uris: string[];
  trace_uri?: string;
  created_at: ISOTimestamp;
}

// =============================================================================
// Chaos (P2)
// =============================================================================

export interface ExperimentModel {
  id: UUID;
  application_id: UUID;
  name: string;
  hypothesis?: string;
  target_service_id: UUID;
  fault_type: FaultType;
  parameters: Record<string, unknown>;
  duration_seconds: number;
  blast_radius_percent: number;
  rollback_strategy: RollbackStrategy;
  environment: string;
  created_at: ISOTimestamp;
}

export interface TimeWindow {
  start_time: ISOTimestamp;
  end_time: ISOTimestamp;
}

export interface ExperimentRunModel {
  id: UUID;
  experiment_id: UUID;
  application_id: UUID;
  status: ExperimentStatus;
  requester_user_id?: UUID;
  approver_user_id?: UUID;
  executor_worker_id?: string;
  baseline_window?: TimeWindow;
  experiment_window?: TimeWindow;
  recovery_window?: TimeWindow;
  rollback_triggered: boolean;
  rollback_reason?: string;
  created_at: ISOTimestamp;
  updated_at: ISOTimestamp;
}

// =============================================================================
// Telemetry & Findings (P3)
// =============================================================================

export interface TelemetryModel {
  id: UUID;
  run_id: UUID;
  application_id: UUID;
  service_id?: UUID;
  window_type: WindowType;
  start_time: ISOTimestamp;
  end_time: ISOTimestamp;
  metrics: {
    error_rate_percent?: number;
    http_5xx_count?: number;
    latency_p50_ms?: number;
    latency_p95_ms?: number;
    latency_p99_ms?: number;
    cpu_usage_percent?: number;
    memory_usage_percent?: number;
    active_connections?: number;
  };
  log_summary?: {
    total_errors: number;
    critical_snippets: string[];
  };
  trace_ids: string[];
  created_at: ISOTimestamp;
}

export interface FindingEvidence {
  type: EvidenceType;
  description: string;
  uri?: string;
}

export interface FindingModel {
  id: UUID;
  application_id: UUID;
  service_id: UUID;
  experiment_run_id?: UUID;
  test_run_id?: UUID;
  severity: Severity;
  category: FindingCategory;
  title: string;
  observed_behavior: string;
  evidence: FindingEvidence[];
  probable_root_cause: string;
  impact: string;
  recovery: string;
  confidence: number;
  created_at: ISOTimestamp;
}

export interface RecommendationModel {
  id: UUID;
  finding_id: UUID;
  application_id: UUID;
  action: string;
  priority: Severity;
  rationale: string;
  evidence: string[];
  confidence: number;
  implementation_guidance?: string;
  created_at: ISOTimestamp;
}

export interface ReportModel {
  id: UUID;
  application_id: UUID;
  title: string;
  executive_summary: string;
  resilience_score: number;
  metrics?: {
    tests_executed: number;
    tests_passed: number;
    experiments_executed: number;
    experiments_survived: number;
  };
  findings_count: {
    critical: number;
    high: number;
    medium: number;
    low: number;
  };
  findings_ids: UUID[];
  recommendations_ids: UUID[];
  created_at: ISOTimestamp;
}
