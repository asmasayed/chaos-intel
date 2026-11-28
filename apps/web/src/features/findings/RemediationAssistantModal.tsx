import React, { useState } from 'react';
import { X, Sparkles, Copy, Check, FileCode, ArrowRight, ShieldCheck } from 'lucide-react';

interface RemediationAssistantModalProps {
  isOpen: boolean;
  onClose: () => void;
  result: {
    target_file: string;
    original_code: string;
    remediated_code: string;
    unified_diff: string;
    explanation: string;
    confidence: number;
  } | null;
  findingTitle?: string;
}

export const RemediationAssistantModal: React.FC<RemediationAssistantModalProps> = ({
  isOpen,
  onClose,
  result,
  findingTitle,
}) => {
  const [copied, setCopied] = useState(false);
  const [activeTab, setActiveTab] = useState<'diff' | 'remediated'>('diff');

  if (!isOpen || !result) return null;

  const handleCopy = () => {
    navigator.clipboard.writeText(result.unified_diff || result.remediated_code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  // Render unified diff with colorized line indicators
  const renderDiffLines = (diffText: string) => {
    return diffText.split('\n').map((line, idx) => {
      let bgClass = 'text-slate-300';
      if (line.startsWith('+') && !line.startsWith('+++')) {
        bgClass = 'bg-emerald-950/40 text-emerald-300 border-l-2 border-emerald-500 pl-2';
      } else if (line.startsWith('-') && !line.startsWith('---')) {
        bgClass = 'bg-rose-950/40 text-rose-300 border-l-2 border-rose-500 pl-2 opacity-80';
      } else if (line.startsWith('@@')) {
        bgClass = 'text-cyan-400 font-bold bg-cyan-950/20 pl-2';
      }
      return (
        <div key={idx} className={`font-mono text-[11px] leading-5 py-0.5 px-2 ${bgClass}`}>
          {line || ' '}
        </div>
      );
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="relative w-full max-w-4xl rounded-2xl bg-[#090d18] border border-cyan-500/30 shadow-2xl shadow-cyan-950/50 flex flex-col max-h-[90vh] overflow-hidden">
        {/* Modal Header */}
        <div className="flex items-center justify-between p-5 border-b border-slate-800 bg-slate-950/80">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-base font-bold text-white tracking-tight">AI Contextual Code Remediation</h3>
                <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-cyan-950 border border-cyan-700/50 text-cyan-300">
                  {Math.round(result.confidence * 100)}% Match
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                Target: <strong className="text-cyan-300 font-mono">{result.target_file}</strong>
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 overflow-y-auto space-y-5 text-sm">
          {findingTitle && (
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 text-xs text-slate-300">
              <strong className="text-slate-100">Addressing:</strong> {findingTitle}
            </div>
          )}

          {/* Architectural Rationale Callout */}
          <div className="p-4 rounded-xl bg-gradient-to-r from-cyan-950/30 to-blue-950/20 border border-cyan-800/40">
            <span className="text-xs font-semibold uppercase tracking-wider text-cyan-400 block mb-1">
              Architectural Rationale
            </span>
            <p className="text-xs text-slate-200 leading-relaxed">{result.explanation}</p>
          </div>

          {/* Tab Controls & Copy Button */}
          <div className="flex items-center justify-between pt-2">
            <div className="flex items-center gap-2 bg-slate-950 p-1 rounded-xl border border-slate-800">
              <button
                onClick={() => setActiveTab('diff')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                  activeTab === 'diff'
                    ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                Unified Git Patch (Diff)
              </button>
              <button
                onClick={() => setActiveTab('remediated')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                  activeTab === 'remediated'
                    ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                Clean Remediation Code
              </button>
            </div>

            <button
              onClick={handleCopy}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-200 transition-colors"
            >
              {copied ? (
                <>
                  <Check className="w-3.5 h-3.5 text-emerald-400" />
                  <span className="text-emerald-400">Copied Patch</span>
                </>
              ) : (
                <>
                  <Copy className="w-3.5 h-3.5" />
                  <span>Copy Patch</span>
                </>
              )}
            </button>
          </div>

          {/* Code Container */}
          <div className="rounded-xl border border-slate-800 bg-[#050811] overflow-hidden">
            <div className="px-4 py-2 bg-slate-950/90 border-b border-slate-800 flex items-center justify-between text-xs font-mono text-slate-400">
              <span className="flex items-center gap-2">
                <FileCode className="w-3.5 h-3.5 text-cyan-400" />
                {result.target_file}
              </span>
              <span>{activeTab === 'diff' ? 'git diff format' : 'source preview'}</span>
            </div>

            <div className="p-3 overflow-x-auto max-h-96">
              {activeTab === 'diff' ? (
                <div>{renderDiffLines(result.unified_diff)}</div>
              ) : (
                <pre className="font-mono text-xs text-slate-200 leading-relaxed selection:bg-cyan-500 selection:text-white">
                  <code>{result.remediated_code}</code>
                </pre>
              )}
            </div>
          </div>
        </div>

        {/* Modal Footer */}
        <div className="p-4 border-t border-slate-800 bg-slate-950/80 flex items-center justify-between">
          <span className="text-xs text-slate-400 flex items-center gap-1.5">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            Verified against canonical schema and blast radius contracts.
          </span>
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-xl text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-white transition-all"
          >
            Close Assistant
          </button>
        </div>
      </div>
    </div>
  );
};
