import React, { useState, useEffect } from 'react';
import { api } from '../../api/client';
import {
  FlaskConical,
  Play,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  Clock,
  Activity,
  CheckCircle2,
  XCircle,
  RotateCcw,
  Sliders,
  Layers,
  Zap,
  Server,
  StopCircle,
  RefreshCw,
} from 'lucide-react';

export const ChaosLabView: React.FC = () => {
  const [experiments, setExperiments] = useState<any[]>([]);
  const [applications, setApplications] = useState<any[]>([]);
  const [selectedRun, setSelectedRun] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Safety Approval Modal State
  const [approvalModalOpen, setApprovalModalOpen] = useState(false);
  const [pendingExperiment, setPendingExperiment] = useState<any | null>(null);
  const [safetyAcknowledged, setSafetyAcknowledged] = useState(false);

  // New Experiment Form State
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [name, setName] = useState('Redis Cache Latency Surge');
  const [hypothesis, setHypothesis] = useState(
    'Target service gracefully degrades with local cache without 5xx errors under 300ms network latency.'
  );
  const [faultType, setFaultType] = useState('NETWORK_LATENCY');
  const [durationSeconds, setDurationSeconds] = useState(15);
  const [blastRadiusPercent, setBlastRadiusPercent] = useState(33);
  const [latencyMs, setLatencyMs] = useState(300);

  const loadData = async () => {
    try {
      setLoading(true);
      const [exps, apps] = await Promise.all([
        api.getExperiments(),
        api.getApplications(),
      ]);
      setExperiments(exps);
      setApplications(apps);
    } catch (err) {
      console.error('Failed to load experiments:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Poll active run if running
  useEffect(() => {
    if (!selectedRun || selectedRun.status === 'COMPLETED' || selectedRun.status === 'ABORTED') {
      return;
    }
    const interval = setInterval(async () => {
      try {
        const updated = await api.getExperimentRun(selectedRun.id);
        setSelectedRun(updated);
        if (updated.status === 'COMPLETED' || updated.status === 'ABORTED') {
          loadData();
        }
      } catch (err) {
        console.error('Failed to poll experiment run:', err);
      }
    }, 1500);

    return () => clearInterval(interval);
  }, [selectedRun]);

  const handleCreateExperiment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (applications.length === 0) {
      alert('Please analyze an application first from the Architecture page.');
      return;
    }

    try {
      setIsSubmitting(true);
      const targetApp = applications[0];
      const targetServiceId = targetApp.services?.[0] || targetApp.id;

      const created = await api.createExperiment({
        application_id: targetApp.id,
        name,
        hypothesis,
        target_service_id: targetServiceId,
        fault_type: faultType,
        parameters: faultType === 'NETWORK_LATENCY' ? { latency_ms: latencyMs } : { restart_delay_seconds: 5 },
        duration_seconds: durationSeconds,
        blast_radius_percent: blastRadiusPercent,
        rollback_strategy: 'AUTO_WATCHDOG',
        environment: 'local',
      });

      setShowCreateModal(false);
      await loadData();
      // Prompt safety gate
      promptApproval(created);
    } catch (err: any) {
      alert(`Creation failed: ${err.message}`);
    } finally {
      setIsSubmitting(false);
    }
  };

  const promptApproval = (exp: any) => {
    setPendingExperiment(exp);
    setSafetyAcknowledged(false);
    setApprovalModalOpen(true);
  };

  const handleApproveAndTrigger = async () => {
    if (!pendingExperiment) return;
    try {
      setIsSubmitting(true);
      const res = await api.triggerExperimentRun(pendingExperiment.id);
      setApprovalModalOpen(false);

      // Fetch newly created run to start observation
      const runDetails = await api.getExperimentRun(res.run_id);
      setSelectedRun(runDetails);
      loadData();
    } catch (err: any) {
      alert(`Execution trigger failed: ${err.message}`);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleAbortRun = async (runId: string) => {
    try {
      const res = await api.abortExperimentRun(runId);
      setSelectedRun(res);
      loadData();
    } catch (err: any) {
      alert(`Abort request failed: ${err.message}`);
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
            <FlaskConical className="w-6 h-6 text-pink-400" />
            Chaos Lab & Controlled Fault Injection
          </h1>
          <p className="text-slate-400 text-sm mt-1">
            Automated resilience testing with deterministic 3-window observation (Baseline &rarr; Fault Injection &rarr; Steady Recovery), protected by autonomous rollback watchdogs.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowCreateModal(true)}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-pink-600 hover:bg-pink-500 text-white font-medium text-sm transition-all shadow-lg shadow-pink-500/20"
          >
            <Sliders className="w-4 h-4" />
            Configure Experiment
          </button>
          <button
            onClick={loadData}
            className="p-2 rounded-lg border border-slate-800 bg-slate-900/60 hover:bg-slate-800 text-slate-300"
            title="Refresh Catalog"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Safety Guardrail Summary Pills */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="p-3.5 rounded-xl border border-slate-800/80 bg-slate-950/60 flex items-center gap-3">
          <div className="p-2 rounded-lg bg-emerald-500/10 text-emerald-400">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div>
            <span className="text-[11px] uppercase tracking-wider text-slate-500 font-semibold block">Safety Guardrails</span>
            <span className="text-xs font-mono text-emerald-300 font-medium">Production Locked • Blast &le; 50%</span>
          </div>
        </div>

        <div className="p-3.5 rounded-xl border border-slate-800/80 bg-slate-950/60 flex items-center gap-3">
          <div className="p-2 rounded-lg bg-cyan-500/10 text-cyan-400">
            <Clock className="w-5 h-5" />
          </div>
          <div>
            <span className="text-[11px] uppercase tracking-wider text-slate-500 font-semibold block">Rollback Watchdog</span>
            <span className="text-xs font-mono text-cyan-300 font-medium">Auto-Recovery Guaranteed (&le; 300s)</span>
          </div>
        </div>

        <div className="p-3.5 rounded-xl border border-slate-800/80 bg-slate-950/60 flex items-center gap-3">
          <div className="p-2 rounded-lg bg-purple-500/10 text-purple-400">
            <Activity className="w-5 h-5" />
          </div>
          <div>
            <span className="text-[11px] uppercase tracking-wider text-slate-500 font-semibold block">Observation Windows</span>
            <span className="text-xs font-mono text-purple-300 font-medium">Baseline &bull; Active Chaos &bull; Recovery</span>
          </div>
        </div>
      </div>

      {/* Active Run Telemetry Visualizer (3-Window Progression) */}
      {selectedRun && (
        <div className="rounded-2xl border border-pink-900/50 bg-gradient-to-br from-slate-950 via-[#0d1021] to-slate-950 p-6 shadow-2xl relative overflow-hidden">
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 mb-6 pb-4 border-b border-slate-800/80">
            <div>
              <div className="flex items-center gap-3">
                <span className="text-xs font-mono text-pink-400 bg-pink-950/60 border border-pink-800/40 px-2 py-0.5 rounded uppercase">
                  Active Run: {selectedRun.id.slice(0, 8)}
                </span>
                <span
                  className={`text-xs px-2.5 py-0.5 rounded-full font-mono font-medium ${
                    selectedRun.status === 'COMPLETED'
                      ? 'bg-emerald-950/80 text-emerald-400 border border-emerald-800/40'
                      : selectedRun.status === 'RUNNING'
                      ? 'bg-amber-950/80 text-amber-400 border border-amber-800/40 animate-pulse'
                      : 'bg-rose-950/80 text-rose-400 border border-rose-800/40'
                  }`}
                >
                  STATUS: {selectedRun.status}
                </span>
              </div>
              <h3 className="text-lg font-bold text-white mt-1">
                {selectedRun.experiment?.name || 'Controlled Fault Injection Run'}
              </h3>
            </div>

            {selectedRun.status === 'RUNNING' && (
              <button
                onClick={() => handleAbortRun(selectedRun.id)}
                className="flex items-center gap-2 px-3.5 py-1.5 rounded-lg bg-rose-600/90 hover:bg-rose-600 text-white font-medium text-xs transition-all shadow-lg shadow-rose-600/20"
              >
                <StopCircle className="w-4 h-4" />
                Emergency Abort
              </button>
            )}
          </div>

          {/* 3 Telemetry Windows Comparison Grid */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Window 1: Baseline */}
            <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/40 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                  1. Baseline Window
                </span>
                <span className="text-[10px] font-mono text-emerald-400 bg-emerald-950/40 px-1.5 py-0.5 rounded">
                  {selectedRun.baseline_window ? 'Captured' : 'Pending'}
                </span>
              </div>
              {selectedRun.baseline_window ? (
                <div className="space-y-1.5 text-xs font-mono text-slate-300">
                  <div className="flex justify-between">
                    <span className="text-slate-500">p50 Latency:</span>
                    <span className="text-emerald-400 font-bold">{selectedRun.baseline_window.p50_latency_ms} ms</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">p95 Latency:</span>
                    <span>{selectedRun.baseline_window.p95_latency_ms} ms</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Error Rate:</span>
                    <span className="text-emerald-400 font-bold">{selectedRun.baseline_window.error_rate_percent}%</span>
                  </div>
                </div>
              ) : (
                <div className="py-6 text-center text-xs text-slate-500 font-mono">Sampling steady-state...</div>
              )}
            </div>

            {/* Window 2: Chaos Injection */}
            <div className="p-4 rounded-xl border border-amber-900/50 bg-amber-950/10 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-amber-300 flex items-center gap-1.5">
                  <Zap className="w-3.5 h-3.5 text-amber-400" />
                  2. Active Chaos Injection
                </span>
                <span className="text-[10px] font-mono text-amber-400 bg-amber-950/60 px-1.5 py-0.5 rounded">
                  {selectedRun.experiment_window ? 'Injected' : 'In Flight'}
                </span>
              </div>
              {selectedRun.experiment_window ? (
                <div className="space-y-1.5 text-xs font-mono text-slate-300">
                  <div className="flex justify-between">
                    <span className="text-slate-500">Degraded p50:</span>
                    <span className="text-amber-400 font-bold">{selectedRun.experiment_window.p50_latency_ms} ms</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Degraded p95:</span>
                    <span className="text-rose-400 font-bold">{selectedRun.experiment_window.p95_latency_ms} ms</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Error Surge:</span>
                    <span className="text-rose-400 font-bold">{selectedRun.experiment_window.error_rate_percent}%</span>
                  </div>
                  {selectedRun.experiment_window.sla_breached && (
                    <div className="mt-2 text-[10px] font-semibold text-rose-300 bg-rose-950/60 border border-rose-800/40 px-2 py-1 rounded text-center">
                      SLA BREACH DETECTED &bull; FINDING LOGGED
                    </div>
                  )}
                </div>
              ) : (
                <div className="py-6 text-center text-xs text-slate-500 font-mono">Injecting fault...</div>
              )}
            </div>

            {/* Window 3: Steady-State Recovery */}
            <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/40 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                  <RotateCcw className="w-3.5 h-3.5 text-cyan-400" />
                  3. Steady-State Recovery
                </span>
                <span className="text-[10px] font-mono text-cyan-400 bg-cyan-950/40 px-1.5 py-0.5 rounded">
                  {selectedRun.recovery_window ? 'Steady' : 'Waiting'}
                </span>
              </div>
              {selectedRun.recovery_window ? (
                <div className="space-y-1.5 text-xs font-mono text-slate-300">
                  <div className="flex justify-between">
                    <span className="text-slate-500">Restored p50:</span>
                    <span className="text-cyan-400 font-bold">{selectedRun.recovery_window.p50_latency_ms} ms</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Recovery Time:</span>
                    <span className="text-cyan-300">{selectedRun.recovery_window.recovery_time_seconds}s</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Final Error Rate:</span>
                    <span className="text-emerald-400 font-bold">{selectedRun.recovery_window.error_rate_percent}%</span>
                  </div>
                </div>
              ) : (
                <div className="py-6 text-center text-xs text-slate-500 font-mono">Awaiting recovery...</div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Experiments Catalog */}
      <div className="space-y-4">
        <h3 className="text-base font-semibold text-slate-200 flex items-center gap-2">
          <Server className="w-4 h-4 text-cyan-400" />
          Registered Resilience Experiments ({experiments.length})
        </h3>

        {experiments.length === 0 ? (
          <div className="p-8 text-center rounded-2xl border border-dashed border-slate-800 text-slate-500 text-sm">
            No experiments registered yet. Click &quot;Configure Experiment&quot; above or analyze an application to generate candidates.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {experiments.map((exp) => (
              <div
                key={exp.id}
                className="p-5 rounded-xl border border-slate-800/80 bg-slate-900/40 hover:border-slate-700 transition-all flex flex-col justify-between space-y-4"
              >
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-mono text-pink-400 bg-pink-950/40 px-2 py-0.5 rounded border border-pink-800/30">
                      {exp.fault_type}
                    </span>
                    <span className="text-xs font-mono text-slate-400">
                      {exp.duration_seconds}s &bull; {exp.blast_radius_percent}% Blast
                    </span>
                  </div>
                  <h4 className="font-semibold text-white text-sm">{exp.name}</h4>
                  <p className="text-slate-400 text-xs mt-1 line-clamp-2">{exp.hypothesis}</p>
                </div>

                <div className="pt-3 border-t border-slate-800 flex items-center justify-between">
                  <span className="text-[11px] text-slate-500 font-mono">Env: {exp.environment}</span>
                  <button
                    onClick={() => promptApproval(exp)}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-pink-600 hover:bg-pink-500 text-white font-medium text-xs transition-all shadow-md shadow-pink-600/20"
                  >
                    <Play className="w-3.5 h-3.5" />
                    Launch Experiment
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Pre-Execution Safety Approval Modal */}
      {approvalModalOpen && pendingExperiment && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fade-in">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-5">
            <div className="flex items-center gap-3 pb-3 border-b border-slate-800">
              <div className="p-2 rounded-xl bg-pink-500/10 text-pink-400">
                <ShieldAlert className="w-6 h-6" />
              </div>
              <div>
                <h3 className="text-base font-bold text-white">Pre-Execution Safety Approval</h3>
                <span className="text-xs text-slate-400">Person 2 Guardrails & Autonomous Watchdog Verification</span>
              </div>
            </div>

            <div className="space-y-3 text-xs text-slate-300">
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 space-y-1 font-mono">
                <div className="text-slate-400 font-semibold text-[11px] uppercase mb-1">Experiment Details</div>
                <div>Name: <span className="text-white">{pendingExperiment.name}</span></div>
                <div>Fault Type: <span className="text-pink-400">{pendingExperiment.fault_type}</span></div>
                <div>Duration: <span className="text-cyan-400">{pendingExperiment.duration_seconds}s</span></div>
                <div>Blast Radius: <span className="text-amber-400">{pendingExperiment.blast_radius_percent}%</span></div>
              </div>

              {/* Guardrails checklist */}
              <div className="space-y-2">
                <div className="flex items-center gap-2 text-emerald-400">
                  <CheckCircle2 className="w-4 h-4 shrink-0" />
                  <span>Target environment validated as non-production (local/test).</span>
                </div>
                <div className="flex items-center gap-2 text-emerald-400">
                  <CheckCircle2 className="w-4 h-4 shrink-0" />
                  <span>Blast radius does not exceed safety ceiling (max 50%).</span>
                </div>
                <div className="flex items-center gap-2 text-emerald-400">
                  <CheckCircle2 className="w-4 h-4 shrink-0" />
                  <span>External timeout watchdog armed for autonomous rollback.</span>
                </div>
              </div>

              {/* Operator checkbox */}
              <label className="flex items-center gap-2.5 p-3 rounded-lg bg-slate-950/60 border border-slate-800 cursor-pointer hover:border-slate-700">
                <input
                  type="checkbox"
                  checked={safetyAcknowledged}
                  onChange={(e) => setSafetyAcknowledged(e.target.checked)}
                  className="rounded border-slate-700 text-pink-600 focus:ring-pink-500 w-4 h-4"
                />
                <span className="text-[11px] text-slate-300 font-medium select-none">
                  I authorize controlled fault injection with automated rollback boundaries.
                </span>
              </label>
            </div>

            <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-800">
              <button
                onClick={() => setApprovalModalOpen(false)}
                className="px-4 py-2 rounded-lg text-xs font-medium text-slate-400 hover:text-slate-200 hover:bg-slate-800"
              >
                Cancel
              </button>
              <button
                onClick={handleApproveAndTrigger}
                disabled={!safetyAcknowledged || isSubmitting}
                className="flex items-center gap-2 px-4 py-2 rounded-lg bg-pink-600 hover:bg-pink-500 text-white font-medium text-xs transition-all shadow-lg shadow-pink-500/20 disabled:opacity-40"
              >
                <Play className="w-3.5 h-3.5" />
                {isSubmitting ? 'Enqueuing...' : 'Authorize & Execute'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Configure Experiment Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fade-in">
          <form
            onSubmit={handleCreateExperiment}
            className="bg-slate-900 border border-slate-800 rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-4"
          >
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Sliders className="w-5 h-5 text-pink-400" />
                Configure Resilience Experiment
              </h3>
              <button
                type="button"
                onClick={() => setShowCreateModal(false)}
                className="text-slate-400 hover:text-white text-xs"
              >
                ✕
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block text-slate-400 font-semibold mb-1">Experiment Name</label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-pink-500"
                  required
                />
              </div>

              <div>
                <label className="block text-slate-400 font-semibold mb-1">Resilience Hypothesis</label>
                <textarea
                  rows={2}
                  value={hypothesis}
                  onChange={(e) => setHypothesis(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-slate-300 font-sans focus:outline-none focus:border-pink-500"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-400 font-semibold mb-1">Fault Type</label>
                  <select
                    value={faultType}
                    onChange={(e) => setFaultType(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-pink-500"
                  >
                    <option value="NETWORK_LATENCY">NETWORK_LATENCY (netem)</option>
                    <option value="CONTAINER_KILL">CONTAINER_KILL (Docker stop)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-slate-400 font-semibold mb-1">Duration ({durationSeconds}s)</label>
                  <input
                    type="range"
                    min="5"
                    max="60"
                    step="5"
                    value={durationSeconds}
                    onChange={(e) => setDurationSeconds(Number(e.target.value))}
                    className="w-full accent-pink-500 mt-2"
                  />
                </div>
              </div>

              {faultType === 'NETWORK_LATENCY' && (
                <div>
                  <label className="block text-slate-400 font-semibold mb-1">
                    Latency Overhead: {latencyMs} ms
                  </label>
                  <input
                    type="range"
                    min="50"
                    max="1500"
                    step="50"
                    value={latencyMs}
                    onChange={(e) => setLatencyMs(Number(e.target.value))}
                    className="w-full accent-pink-500"
                  />
                </div>
              )}

              <div>
                <label className="block text-slate-400 font-semibold mb-1">
                  Blast Radius: {blastRadiusPercent}% (Max 50%)
                </label>
                <input
                  type="range"
                  min="10"
                  max="50"
                  step="5"
                  value={blastRadiusPercent}
                  onChange={(e) => setBlastRadiusPercent(Number(e.target.value))}
                  className="w-full accent-pink-500"
                />
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-800">
              <button
                type="button"
                onClick={() => setShowCreateModal(false)}
                className="px-4 py-2 rounded-lg text-xs font-medium text-slate-400 hover:text-white"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={isSubmitting}
                className="px-4 py-2 rounded-lg bg-pink-600 hover:bg-pink-500 text-white font-medium text-xs transition-all shadow-lg shadow-pink-500/20"
              >
                Save & Proceed to Approval
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
