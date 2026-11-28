import React, { useState, useEffect } from 'react';
import { api } from '../../api/client';
import {
  Activity,
  Play,
  CheckCircle2,
  XCircle,
  Clock,
  Layers,
  RefreshCw,
  Search,
  Zap,
} from 'lucide-react';

export const TestWorkflowsView: React.FC = () => {
  const [testRuns, setTestRuns] = useState<any[]>([]);
  const [selectedRun, setSelectedRun] = useState<any | null>(null);
  const [applications, setApplications] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [isTriggering, setIsTriggering] = useState(false);

  const loadData = async () => {
    try {
      setLoading(true);
      const [runs, apps] = await Promise.all([
        api.getTestRuns(),
        api.getApplications(),
      ]);
      setTestRuns(runs);
      setApplications(apps);
      if (runs.length > 0 && !selectedRun) {
        const firstRunDetails = await api.getTestRun(runs[0].id);
        setSelectedRun(firstRunDetails);
      }
    } catch (err) {
      console.error('Failed to load test runs:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleSelectRun = async (runId: string) => {
    try {
      const details = await api.getTestRun(runId);
      setSelectedRun(details);
    } catch (err) {
      console.error('Failed to fetch run details:', err);
    }
  };

  const handleTriggerQuickSmoke = async () => {
    if (applications.length === 0) {
      alert('Please analyze an application first from the Architecture page.');
      return;
    }
    try {
      setIsTriggering(true);
      const app = applications[0];
      const res = await api.createTestRun({
        application_id: app.id,
        run_type: 'API',
        actions: [
          {
            step_id: 'smoke_health_get',
            action_type: 'HTTP_REQUEST',
            parameters: { endpoint: '/health', method: 'GET', expected_status: 200 },
          },
          {
            step_id: 'smoke_root_get',
            action_type: 'HTTP_REQUEST',
            parameters: { endpoint: '/', method: 'GET', expected_status: 200 },
          },
        ],
      });
      await loadData();
      await handleSelectRun(res.run_id);
    } catch (err: any) {
      alert(`Trigger failed: ${err.message}`);
    } finally {
      setIsTriggering(false);
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
            <Activity className="w-6 h-6 text-cyan-400" />
            Automated Test Workflows & Regression Suites
          </h1>
          <p className="text-slate-400 text-sm mt-1">
            Person 2 HTTPX test runner executing synthetic workflows and capturing step-by-step telemetry.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleTriggerQuickSmoke}
            disabled={isTriggering || applications.length === 0}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-medium text-sm transition-all shadow-lg shadow-emerald-500/20 disabled:opacity-40"
          >
            <Play className="w-4 h-4" />
            {isTriggering ? 'Dispatching...' : 'Trigger API Regression Suite'}
          </button>
          <button
            onClick={loadData}
            className="p-2 rounded-lg border border-slate-800 bg-slate-900/60 hover:bg-slate-800 text-slate-300"
            title="Refresh Runs"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Runs List */}
        <div className="lg:col-span-1 space-y-3">
          <h3 className="text-xs uppercase tracking-wider text-slate-400 font-semibold">
            Execution History ({testRuns.length})
          </h3>
          <div className="space-y-2 max-h-[600px] overflow-y-auto pr-1">
            {testRuns.length === 0 ? (
              <div className="p-6 text-center rounded-xl border border-dashed border-slate-800 text-slate-500 text-xs">
                No test runs recorded. Click Trigger API Regression Suite above.
              </div>
            ) : (
              testRuns.map((r) => {
                const isSelected = selectedRun && selectedRun.id === r.id;
                return (
                  <div
                    key={r.id}
                    onClick={() => handleSelectRun(r.id)}
                    className={`p-3.5 rounded-xl border transition-all cursor-pointer ${
                      isSelected
                        ? 'border-cyan-500/60 bg-cyan-950/30'
                        : 'border-slate-800/80 bg-slate-900/40 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-mono text-xs font-semibold text-white">
                        Run: {r.id.slice(0, 8)}
                      </span>
                      <span
                        className={`text-[10px] font-mono px-2 py-0.5 rounded font-bold ${
                          r.status === 'PASSED'
                            ? 'bg-emerald-950/80 text-emerald-400 border border-emerald-800/40'
                            : r.status === 'RUNNING'
                            ? 'bg-amber-950/80 text-amber-400 border border-amber-800/40 animate-pulse'
                            : r.status === 'QUEUED'
                            ? 'bg-slate-900 text-slate-400 border border-slate-800'
                            : 'bg-rose-950/80 text-rose-400 border border-rose-800/40'
                        }`}
                      >
                        {r.status}
                      </span>
                    </div>
                    <div className="text-[11px] text-slate-400 flex items-center justify-between">
                      <span>Type: {r.run_type}</span>
                      <span className="font-mono">{r.created_at.slice(11, 19)} UTC</span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Selected Run Details */}
        <div className="lg:col-span-2">
          {selectedRun ? (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/50 p-6 space-y-5">
              <div className="flex items-center justify-between pb-4 border-b border-slate-800">
                <div>
                  <h3 className="text-base font-bold text-white flex items-center gap-2">
                    <Activity className="w-5 h-5 text-cyan-400" />
                    Test Run: {selectedRun.id}
                  </h3>
                  <span className="text-xs text-slate-400 font-mono">
                    Environment: {selectedRun.environment} &bull; Created: {selectedRun.created_at}
                  </span>
                </div>
                <span
                  className={`px-3 py-1 rounded-full text-xs font-bold font-mono ${
                    selectedRun.status === 'PASSED'
                      ? 'bg-emerald-950 text-emerald-400 border border-emerald-800/50'
                      : 'bg-rose-950 text-rose-400 border border-rose-800/50'
                  }`}
                >
                  {selectedRun.status}
                </span>
              </div>

              {selectedRun.result ? (
                <div className="space-y-4">
                  {/* Summary Metrics Cards */}
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
                      <span className="text-[10px] text-slate-500 uppercase font-semibold block">Duration</span>
                      <span className="font-mono text-sm font-bold text-cyan-400">
                        {selectedRun.result.duration_ms} ms
                      </span>
                    </div>
                    <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
                      <span className="text-[10px] text-slate-500 uppercase font-semibold block">Steps Passed</span>
                      <span className="font-mono text-sm font-bold text-emerald-400">
                        {selectedRun.result.steps_passed} / {selectedRun.result.steps_total}
                      </span>
                    </div>
                    <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
                      <span className="text-[10px] text-slate-500 uppercase font-semibold block">p50 Latency</span>
                      <span className="font-mono text-sm font-bold text-white">
                        {selectedRun.result.metrics_summary?.latency_p50_ms || 0} ms
                      </span>
                    </div>
                    <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
                      <span className="text-[10px] text-slate-500 uppercase font-semibold block">Error Rate</span>
                      <span className="font-mono text-sm font-bold text-emerald-400">
                        {selectedRun.result.metrics_summary?.error_rate_percent || 0}%
                      </span>
                    </div>
                  </div>

                  {/* Step Results Table */}
                  <div>
                    <h4 className="text-xs uppercase tracking-wider text-slate-400 font-semibold mb-2">
                      Executed Steps ({selectedRun.result.step_results?.length || 0})
                    </h4>
                    <div className="space-y-2">
                      {selectedRun.result.step_results?.map((step: any, idx: number) => (
                        <div
                          key={idx}
                          className="p-3 rounded-xl bg-slate-950/80 border border-slate-800/80 flex items-center justify-between text-xs"
                        >
                          <div className="flex items-center gap-2.5">
                            {step.status === 'PASSED' ? (
                              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                            ) : (
                              <XCircle className="w-4 h-4 text-rose-400" />
                            )}
                            <span className="font-mono text-slate-200">{step.step_id}</span>
                          </div>
                          <div className="flex items-center gap-4 text-slate-400 font-mono">
                            <span>{step.duration_ms} ms</span>
                            <span
                              className={`font-semibold ${
                                step.status === 'PASSED' ? 'text-emerald-400' : 'text-rose-400'
                              }`}
                            >
                              {step.status}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="py-12 text-center text-xs text-slate-500 font-mono">
                  Execution in progress or queued in worker cluster...
                </div>
              )}
            </div>
          ) : (
            <div className="h-full flex items-center justify-center p-12 rounded-2xl border border-dashed border-slate-800 text-slate-500 text-sm">
              Select a test run from the history to inspect step metrics.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
