import React from 'react';
import { ShieldCheck, Activity, AlertTriangle, Layers, ArrowUpRight, Cpu } from 'lucide-react';

export const Dashboard: React.FC = () => {
  const stats = [
    { label: 'Resilience Index', value: '88.4%', change: '+4.2%', icon: ShieldCheck, color: 'text-emerald-400' },
    { label: 'Active Workflows', value: '14', change: '3 running', icon: Activity, color: 'text-cyan-400' },
    { label: 'Open Critical Findings', value: '2', change: '1 high', icon: AlertTriangle, color: 'text-rose-400' },
    { label: 'Discovered Services', value: '8', change: 'across 3 apps', icon: Layers, color: 'text-blue-400' },
  ];

  const recentExperiments = [
    { name: 'Database Latency Surge (+300ms)', target: 'postgres-db', status: 'COMPLETED', outcome: 'SURVIVED' },
    { name: 'Container Kill (api-gateway)', target: 'api-gateway', status: 'ROLLED_BACK', outcome: 'FAILED' },
    { name: 'Packet Loss (20% Drop)', target: 'payment-service', status: 'COMPLETED', outcome: 'DEGRADED' },
  ];

  return (
    <div className="space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white">System Resilience Dashboard</h1>
        <p className="text-slate-400 text-sm mt-1">
          Autonomous failure discovery metrics, active test runs, and root cause findings.
        </p>
      </div>

      {/* Top Stat Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((s, idx) => {
          const Icon = s.icon;
          return (
            <div key={idx} className="glass-panel p-5 rounded-xl border border-slate-800">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">{s.label}</span>
                <Icon className={`w-5 h-5 ${s.color}`} />
              </div>
              <div className="mt-3 flex items-baseline gap-2">
                <span className="text-2xl font-bold font-mono text-white">{s.value}</span>
                <span className="text-xs text-slate-400">{s.change}</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Two Column Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Recent Chaos Experiments */}
        <div className="lg:col-span-2 glass-panel p-6 rounded-xl border border-slate-800">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-white">Recent Controlled Chaos Experiments</h2>
            <span className="text-xs text-slate-400 font-mono">Last 24 Hours</span>
          </div>
          <div className="divide-y divide-slate-800/80">
            {recentExperiments.map((exp, idx) => (
              <div key={idx} className="py-3.5 flex items-center justify-between">
                <div>
                  <div className="font-medium text-sm text-slate-200">{exp.name}</div>
                  <div className="text-xs text-slate-500 font-mono mt-0.5">Target: {exp.target}</div>
                </div>
                <div className="flex items-center gap-3">
                  <span className={`text-xs px-2.5 py-1 rounded-full font-mono ${
                    exp.outcome === 'SURVIVED'
                      ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                      : exp.outcome === 'FAILED'
                      ? 'bg-rose-500/10 text-rose-400 border border-rose-500/20'
                      : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                  }`}>
                    {exp.outcome}
                  </span>
                  <span className="text-xs text-slate-400 font-mono">{exp.status}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right: Critical Findings Action List */}
        <div className="glass-panel p-6 rounded-xl border border-slate-800">
          <h2 className="text-base font-semibold text-white mb-4">Urgent Remediation Items</h2>
          <div className="space-y-4">
            <div className="p-3.5 rounded-lg bg-rose-500/10 border border-rose-500/20">
              <span className="text-xs font-bold text-rose-400 uppercase tracking-wider block">Critical Severity</span>
              <p className="text-xs text-slate-200 font-medium mt-1">
                Database timeout causes cascading 504 gateway failures across api-gateway.
              </p>
              <span className="text-[11px] text-slate-400 mt-2 block">
                Recommendation: Add circuit breaker with 2.5s fallback threshold.
              </span>
            </div>

            <div className="p-3.5 rounded-lg bg-amber-500/10 border border-amber-500/20">
              <span className="text-xs font-bold text-amber-400 uppercase tracking-wider block">High Severity</span>
              <p className="text-xs text-slate-200 font-medium mt-1">
                External payment API lacks rate-limiting queue and retry backoff.
              </p>
              <span className="text-[11px] text-slate-400 mt-2 block">
                Recommendation: Implement exponential jitter retry policy.
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
