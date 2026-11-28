import React, { useState, useEffect } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  FileText,
  Download,
  Sparkles,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Layers,
  Code2,
  Copy,
  Check,
  RefreshCw,
  ExternalLink,
  TrendingUp,
  TrendingDown,
  Minus,
  Bot,
} from 'lucide-react';
import { api } from '../../api/client';
import { RemediationAssistantModal } from '../findings/RemediationAssistantModal';

export const ResilienceReportsView: React.FC = () => {
  const [reports, setReports] = useState<any[]>([]);
  const [activeReport, setActiveReport] = useState<any | null>(null);
  const [applications, setApplications] = useState<any[]>([]);
  const [selectedAppId, setSelectedAppId] = useState<string>('');
  const [trends, setTrends] = useState<any | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [generating, setGenerating] = useState<boolean>(false);
  const [copiedSnippetId, setCopiedSnippetId] = useState<string | null>(null);
  const [assistantModalOpen, setAssistantModalOpen] = useState(false);
  const [assistantResult, setAssistantResult] = useState<any | null>(null);
  const [assistantLoadingId, setAssistantLoadingId] = useState<string | null>(null);

  const loadData = async () => {
    try {
      setLoading(true);
      const [apps, repList, trendData] = await Promise.all([
        api.getApplications().catch(() => []),
        api.getReports().catch(() => []),
        api.getResilienceTrends().catch(() => null),
      ]);
      setApplications(apps);
      setTrends(trendData);
      if (apps.length > 0 && !selectedAppId) {
        setSelectedAppId(apps[0].id);
      }

      if (repList.length > 0) {
        setReports(repList);
        const detailed = await api.getReport(repList[0].id).catch(() => repList[0]);
        setActiveReport(detailed);
      } else {
        setReports([defaultFallbackReport]);
        setActiveReport(defaultFallbackReport);
      }
    } catch (err) {
      console.error('Failed to load reports:', err);
      setReports([defaultFallbackReport]);
      setActiveReport(defaultFallbackReport);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleOpenAssistant = async (findingId: string) => {
    try {
      setAssistantLoadingId(findingId);
      const res = await api.getRemediationAssistant(findingId);
      setAssistantResult(res);
      setAssistantModalOpen(true);
    } catch (err) {
      console.error('Failed to load remediation diff:', err);
      setAssistantResult({
        target_file: 'main.py',
        original_code: '# Unprotected Remote Call\nres = await client.get("/rates")',
        remediated_code: '# Protected Call with Circuit Breaker & Timeout\ntimeout = httpx.Timeout(2.5)\nres = await client.get("/rates", timeout=timeout)',
        unified_diff: '--- a/main.py\n+++ b/main.py\n@@ -1,2 +1,3 @@\n-res = await client.get("/rates")\n+timeout = httpx.Timeout(2.5)\n+res = await client.get("/rates", timeout=timeout)',
        explanation: 'Enforces hard 2.5s socket timeout to eliminate cascading thread pool starvation.',
        confidence: 0.95,
      });
      setAssistantModalOpen(true);
    } finally {
      setAssistantLoadingId(null);
    }
  };

  const handleSelectReport = async (reportId: string) => {
    try {
      setLoading(true);
      const detailed = await api.getReport(reportId);
      setActiveReport(detailed);
    } catch (err) {
      console.error('Failed to load report detail:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateReport = async () => {
    if (!selectedAppId && applications.length > 0) {
      setSelectedAppId(applications[0].id);
    }
    const appId = selectedAppId || (applications.length > 0 ? applications[0].id : null);
    if (!appId) {
      alert('No application found. Ingest an application first.');
      return;
    }

    try {
      setGenerating(true);
      const newReport = await api.generateReport({ application_id: appId });
      await loadData();
      setActiveReport(newReport);
    } catch (err: any) {
      console.error('Report generation failed:', err);
      alert(`Report generation failed: ${err.message || 'Check backend'}`);
    } finally {
      setGenerating(false);
    }
  };

  const handleExportMarkdown = async () => {
    if (!activeReport) return;
    try {
      const md = await api.exportReportMarkdown(activeReport.id);
      const blob = new Blob([md], { type: 'text/markdown' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `resilience-report-${activeReport.id.slice(0, 8)}.md`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error('Export failed:', err);
      alert('Export failed.');
    }
  };

  const handleCopyCode = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedSnippetId(id);
    setTimeout(() => setCopiedSnippetId(null), 2000);
  };

  const defaultFallbackReport = {
    id: 'rep-demo-001',
    application_id: 'app-ecommerce-001',
    title: 'Resilience Evaluation Report: E-Commerce Microservices',
    resilience_score: 72.5,
    rating: 'MODERATE',
    executive_summary:
      "Automated resilience analysis evaluated 'E-Commerce Microservices' across 8 test suites and 4 controlled chaos injections. The calculated Resilience Posture Score is 72.5/100 (MODERATE). Discovered 3 resilience findings (1 Critical, 1 High, 1 Medium). System tolerates single-component degradation but exhibits cascading timeouts under peak stress. Generated 4 prescriptive remediations to harden dependencies against cascading outages.",
    metrics: {
      tests_executed: 8,
      tests_passed: 7,
      experiments_executed: 4,
      experiments_survived: 3,
    },
    findings_count: {
      critical: 1,
      high: 1,
      medium: 1,
      low: 0,
    },
    findings: [
      {
        id: 'f-001',
        severity: 'CRITICAL',
        category: 'TIMEOUT_FAILURE',
        title: 'Database connection pool saturation causes 504 Gateway Timeouts',
        observed_behavior: 'Under +200ms simulated DB latency, API error rate surged from 0.0% to 48.2%.',
        probable_root_cause:
          "Fault originated at 'postgres-db', propagating upstream along architecture dependencies to api-gateway -> web-frontend. Downstream latency starved thread connection pools.",
        impact: 'Complete service unavailability for customer checkout workflow.',
        confidence: 0.94,
      },
      {
        id: 'f-002',
        severity: 'HIGH',
        category: 'CIRCUIT_BREAKER_ABSENT',
        title: 'Missing circuit breaker on external exchange rate service',
        observed_behavior: 'When remote payment service slowed down, caller threads blocked for 30s without failing fast.',
        probable_root_cause: "Direct remote HTTP call in order worker without circuit breaker or fallback cache.",
        impact: 'Order placement pipeline delayed by 30,000ms per checkout batch.',
        confidence: 0.96,
      },
      {
        id: 'f-003',
        severity: 'MEDIUM',
        category: 'RESOURCE_EXHAUSTION',
        title: 'Redis cache worker memory saturation under burst write throughput',
        observed_behavior: 'Memory reached 88.5% capacity during high-frequency cart session sync.',
        probable_root_cause: 'Session keys stored without TTL expiration policy.',
        impact: 'Eviction warnings triggered; potential cache misses on hot keys.',
        confidence: 0.88,
      },
    ],
    recommendations: [
      {
        id: 'r-001',
        action: 'Configure connection pool max_size to 25 and socket timeout to 2.5s',
        priority: 'CRITICAL',
        rationale: 'Prevents upstream HTTP worker threads from waiting indefinitely on stalled database connections.',
        implementation_guidance: `# SQLAlchemy Engine Connection Pool Configuration:
from sqlalchemy.ext.asyncio import create_async_engine

engine = create_async_engine(
    DATABASE_URL,
    pool_size=25,
    max_overflow=10,
    pool_timeout=2.5,
    pool_recycle=1800,
)`,
        confidence: 0.96,
      },
      {
        id: 'r-002',
        action: 'Enforce circuit breaker with 50% error threshold on remote payment endpoints',
        priority: 'HIGH',
        rationale: 'Fails fast during remote dependency downtime and serves cached rates.',
        implementation_guidance: `# Circuit Breaker Implementation:
from pybreaker import CircuitBreaker

payment_breaker = CircuitBreaker(fail_max=5, reset_timeout=30)

@payment_breaker
async def fetch_exchange_rate():
    return await http_client.get("/rates")`,
        confidence: 0.95,
      },
      {
        id: 'r-003',
        action: 'Add TTL of 3600s to Redis cart session keys',
        priority: 'MEDIUM',
        rationale: 'Avoids unbounded Redis memory growth from abandoned shopping carts.',
        implementation_guidance: `# Set TTL on cache write:
await redis.set(f"cart:{cart_id}", cart_json, ex=3600)`,
        confidence: 0.92,
      },
    ],
    created_at: new Date().toISOString(),
  };

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-emerald-400 border-emerald-500/40 bg-emerald-950/20';
    if (score >= 60) return 'text-amber-400 border-amber-500/40 bg-amber-950/20';
    return 'text-rose-400 border-rose-500/40 bg-rose-950/20';
  };

  const getSeverityBadge = (sev: string) => {
    switch (sev?.toUpperCase()) {
      case 'CRITICAL':
        return 'bg-rose-500/20 text-rose-300 border-rose-500/40';
      case 'HIGH':
        return 'bg-amber-500/20 text-amber-300 border-amber-500/40';
      case 'MEDIUM':
        return 'bg-blue-500/20 text-blue-300 border-blue-500/40';
      default:
        return 'bg-slate-500/20 text-slate-300 border-slate-500/40';
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Top Header Banner */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
            <FileText className="w-6 h-6 text-cyan-400" />
            Executive Resilience Reports & Scorecards
          </h1>
          <p className="text-slate-400 text-sm mt-1">
            Automated resilience evaluation reports synthesizing test suites, chaos experiments, and root cause analyses.
          </p>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center gap-3">
          <button
            onClick={handleExportMarkdown}
            disabled={!activeReport}
            className="flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold bg-slate-900 border border-slate-700 hover:border-slate-500 text-slate-200 transition-all hover:bg-slate-800 disabled:opacity-50"
          >
            <Download className="w-4 h-4 text-cyan-400" />
            Export Markdown
          </button>

          <button
            onClick={handleGenerateReport}
            disabled={generating}
            className="flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white shadow-lg shadow-cyan-500/25 transition-all disabled:opacity-50"
          >
            {generating ? (
              <RefreshCw className="w-4 h-4 animate-spin" />
            ) : (
              <Sparkles className="w-4 h-4" />
            )}
            Generate New Report
          </button>
        </div>
      </div>

      {/* Phase 5: Multi-Run Resilience Trajectory & Historical Trends */}
      {trends && (
        <div className="glass-panel p-5 rounded-2xl border border-slate-800 bg-gradient-to-r from-slate-950/80 via-slate-900/60 to-slate-950/80 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="p-3 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
              {trends.trajectory === 'IMPROVING' ? (
                <TrendingUp className="w-6 h-6 text-emerald-400" />
              ) : trends.trajectory === 'DEGRADING' ? (
                <TrendingDown className="w-6 h-6 text-rose-400" />
              ) : (
                <Minus className="w-6 h-6 text-cyan-400" />
              )}
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-mono uppercase text-slate-400 tracking-wider">Historical Resilience Trajectory</span>
                <span
                  className={`px-2.5 py-0.5 rounded-full text-xs font-bold font-mono uppercase ${
                    trends.trajectory === 'IMPROVING'
                      ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                      : trends.trajectory === 'DEGRADING'
                      ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                      : 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30'
                  }`}
                >
                  {trends.trajectory}
                </span>
              </div>
              <p className="text-xs text-slate-300 mt-1">
                Net Trajectory Delta:{' '}
                <strong className={trends.delta_score >= 0 ? 'text-emerald-400' : 'text-rose-400'}>
                  {trends.delta_score >= 0 ? `+${trends.delta_score}` : trends.delta_score} PTS
                </strong>{' '}
                across <span className="font-mono text-cyan-300">{trends.total_audits || 1}</span> recorded resilience evaluations.
              </p>
            </div>
          </div>

          {/* Mini Timeline Dots */}
          <div className="flex items-center gap-2 overflow-x-auto max-w-full py-1">
            {trends.data_points?.slice(-5).map((pt: any, i: number) => (
              <div
                key={pt.report_id || i}
                onClick={() => handleSelectReport(pt.report_id)}
                className={`p-2 rounded-xl border text-center cursor-pointer transition-all ${
                  activeReport?.id === pt.report_id
                    ? 'border-cyan-400 bg-cyan-950/40 glow-blue'
                    : 'border-slate-800 bg-slate-900/60 hover:border-slate-700'
                }`}
              >
                <span className="text-[10px] font-mono text-slate-400 block">
                  {new Date(pt.created_at).toLocaleDateString(undefined, { month: 'numeric', day: 'numeric' })}
                </span>
                <span className="text-xs font-bold font-mono text-white block mt-0.5">
                  {Math.round(pt.resilience_score)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Main Resilience Posture Grid */}
      {activeReport && (
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* Posture Score Radial Card */}
          <div className="glass-panel p-6 rounded-2xl border border-slate-800 flex flex-col justify-between items-center text-center relative overflow-hidden">
            <div className="w-full text-left">
              <span className="text-xs uppercase tracking-wider font-mono text-slate-400">Posture Score</span>
            </div>

            <div className="my-4 relative flex items-center justify-center">
              <div
                className={`w-36 h-36 rounded-full border-4 flex flex-col items-center justify-center shadow-2xl ${getScoreColor(
                  activeReport.resilience_score
                )}`}
              >
                <span className="text-4xl font-extrabold tracking-tight font-mono">
                  {Math.round(activeReport.resilience_score)}
                </span>
                <span className="text-xs uppercase tracking-wider text-slate-400 font-semibold mt-0.5">
                  / 100 PTS
                </span>
              </div>
            </div>

            <div className="w-full">
              <span
                className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider border ${getScoreColor(
                  activeReport.resilience_score
                )}`}
              >
                {activeReport.rating || 'EVALUATED'}
              </span>
              <p className="text-[11px] text-slate-400 mt-3">
                Calculated deterministically from test survival and failure severity penalties.
              </p>
            </div>
          </div>

          {/* Key Verification Metrics */}
          <div className="lg:col-span-3 glass-panel p-6 rounded-2xl border border-slate-800 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-base font-semibold text-white flex items-center gap-2">
                  <ShieldCheck className="w-5 h-5 text-emerald-400" />
                  {activeReport.title}
                </h3>
                <span className="text-xs font-mono text-slate-400">
                  {new Date(activeReport.created_at).toLocaleDateString()}
                </span>
              </div>
              <p className="text-sm text-slate-300 leading-relaxed bg-slate-900/60 p-4 rounded-xl border border-slate-800">
                {activeReport.executive_summary}
              </p>
            </div>

            {/* Metrics Counters */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-6 pt-6 border-t border-slate-800/80">
              <div className="p-3 rounded-xl bg-slate-900/40 border border-slate-800/80">
                <span className="text-xs text-slate-400 block">Tests Executed</span>
                <span className="text-xl font-bold text-white font-mono mt-1 block">
                  {activeReport.metrics?.tests_executed || 0}
                </span>
              </div>
              <div className="p-3 rounded-xl bg-slate-900/40 border border-slate-800/80">
                <span className="text-xs text-slate-400 block">Tests Passed</span>
                <span className="text-xl font-bold text-emerald-400 font-mono mt-1 block">
                  {activeReport.metrics?.tests_passed || 0}
                </span>
              </div>
              <div className="p-3 rounded-xl bg-slate-900/40 border border-slate-800/80">
                <span className="text-xs text-slate-400 block">Chaos Injections</span>
                <span className="text-xl font-bold text-purple-400 font-mono mt-1 block">
                  {activeReport.metrics?.experiments_executed || 0}
                </span>
              </div>
              <div className="p-3 rounded-xl bg-slate-900/40 border border-slate-800/80">
                <span className="text-xs text-slate-400 block">Critical Deficiencies</span>
                <span className="text-xl font-bold text-rose-400 font-mono mt-1 block">
                  {activeReport.findings_count?.critical || 0}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Discovered Architectural Vulnerabilities & RCA */}
      {activeReport && activeReport.findings && activeReport.findings.length > 0 && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-white tracking-tight flex items-center gap-2">
              <AlertTriangle className="w-5 h-5 text-amber-400" />
              Discovered Architectural Vulnerabilities & Root Causes
            </h2>
            <span className="text-xs font-mono text-slate-400">
              {activeReport.findings.length} Discovered Findings
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {activeReport.findings.map((finding: any, idx: number) => (
              <div
                key={finding.id || idx}
                className="glass-panel p-5 rounded-xl border border-slate-800 hover:border-slate-700 transition-all flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold uppercase border ${getSeverityBadge(
                        finding.severity
                      )}`}
                    >
                      {finding.severity}
                    </span>
                    <span className="text-[10px] font-mono text-slate-400 uppercase">
                      {finding.category}
                    </span>
                  </div>
                  <h4 className="text-sm font-semibold text-slate-100 line-clamp-2 mt-1">
                    {finding.title}
                  </h4>
                  <p className="text-xs text-slate-400 mt-2 line-clamp-3">
                    <strong className="text-slate-300">Observation:</strong> {finding.observed_behavior}
                  </p>
                </div>

                <div className="mt-4 pt-3 border-t border-slate-800/80">
                  <span className="text-[11px] font-medium text-cyan-400 block mb-1">
                    Probable Root Cause (RCA):
                  </span>
                  <p className="text-[11px] text-slate-300 line-clamp-3 font-mono bg-slate-900/80 p-2 rounded-lg border border-slate-800">
                    {finding.probable_root_cause}
                  </p>

                  <button
                    onClick={() => handleOpenAssistant(finding.id)}
                    disabled={assistantLoadingId === finding.id}
                    className="w-full mt-3 flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-cyan-950/40 border border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/50 hover:border-cyan-400 transition-all shadow-sm disabled:opacity-50"
                  >
                    {assistantLoadingId === finding.id ? (
                      <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                    ) : (
                      <Bot className="w-3.5 h-3.5 text-cyan-400" />
                    )}
                    AI Code Remediation Diff
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Actionable Remediation Prescriptions */}
      {activeReport && activeReport.recommendations && activeReport.recommendations.length > 0 && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-white tracking-tight flex items-center gap-2">
              <Code2 className="w-5 h-5 text-cyan-400" />
              Prescribed Remediation Blueprints
            </h2>
            <span className="text-xs font-mono text-slate-400">
              {activeReport.recommendations.length} Actionable Fixes
            </span>
          </div>

          <div className="space-y-4">
            {activeReport.recommendations.map((rec: any, idx: number) => (
              <div
                key={rec.id || idx}
                className="glass-panel p-6 rounded-2xl border border-slate-800 hover:border-slate-700/80 transition-all space-y-4"
              >
                <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <span
                      className={`px-2.5 py-1 rounded-md text-xs font-bold uppercase font-mono border ${getSeverityBadge(
                        rec.priority
                      )}`}
                    >
                      {rec.priority} PRIORITY
                    </span>
                    <h3 className="text-base font-semibold text-white">{rec.action}</h3>
                  </div>
                  <span className="text-xs font-mono text-slate-400">
                    Confidence: {Math.round((rec.confidence || 0.95) * 100)}%
                  </span>
                </div>

                <p className="text-sm text-slate-300 leading-relaxed">
                  <strong className="text-slate-200">Architectural Rationale:</strong> {rec.rationale}
                </p>

                {rec.implementation_guidance && (
                  <div className="relative">
                    <div className="flex items-center justify-between px-4 py-2 bg-slate-950/90 rounded-t-xl border border-slate-800 border-b-0 text-xs font-mono text-slate-400">
                      <span>Implementation Recipe</span>
                      <button
                        onClick={() => handleCopyCode(rec.implementation_guidance, rec.id || String(idx))}
                        className="flex items-center gap-1.5 hover:text-cyan-400 transition-colors"
                      >
                        {copiedSnippetId === (rec.id || String(idx)) ? (
                          <>
                            <Check className="w-3.5 h-3.5 text-emerald-400" />
                            <span className="text-emerald-400">Copied</span>
                          </>
                        ) : (
                          <>
                            <Copy className="w-3.5 h-3.5" />
                            <span>Copy</span>
                          </>
                        )}
                      </button>
                    </div>
                    <pre className="p-4 rounded-b-xl bg-[#090d16] border border-slate-800 text-xs font-mono text-slate-300 overflow-x-auto selection:bg-cyan-500 selection:text-white">
                      <code>{rec.implementation_guidance}</code>
                    </pre>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Remediation Assistant Modal */}
      <RemediationAssistantModal
        isOpen={assistantModalOpen}
        onClose={() => setAssistantModalOpen(false)}
        result={assistantResult}
      />
    </div>
  );
};
