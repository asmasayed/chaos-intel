import React, { useState, useEffect } from 'react';
import { ArchitectureGraph } from './ArchitectureGraph';
import { Node, Edge } from '@xyflow/react';
import { api } from '../../api/client';
import {
  Sparkles,
  Play,
  Layers,
  CheckCircle2,
  AlertCircle,
  Upload,
  FileArchive,
  X,
  FolderUp,
} from 'lucide-react';

const defaultFallbackNodes: Node[] = [
  {
    id: 'fe-1',
    type: 'frontend',
    position: { x: 250, y: 50 },
    data: {
      label: 'web-frontend (React 18)',
      technology: 'React + Vite',
      serviceType: 'frontend',
      ports: [5173],
      endpoints: ['/dashboard', '/experiments'],
    },
  },
  {
    id: 'api-1',
    type: 'service',
    position: { x: 250, y: 200 },
    data: {
      label: 'api-gateway (FastAPI)',
      technology: 'FastAPI / Python',
      serviceType: 'service',
      ports: [8000],
      endpoints: ['GET /api/v1/applications', 'POST /api/v1/test-runs', 'POST /api/v1/experiments'],
    },
  },
  {
    id: 'db-1',
    type: 'database',
    position: { x: 120, y: 360 },
    data: {
      label: 'postgres-db (PostgreSQL 16)',
      technology: 'PostgreSQL',
      serviceType: 'database',
      ports: [5432],
      endpoints: [],
    },
  },
  {
    id: 'cache-1',
    type: 'cache',
    position: { x: 380, y: 360 },
    data: {
      label: 'redis-cache (Redis 7)',
      technology: 'Redis',
      serviceType: 'cache',
      ports: [6379],
      endpoints: [],
    },
  },
];

const defaultFallbackEdges: Edge[] = [
  {
    id: 'e-fe-api',
    source: 'fe-1',
    target: 'api-1',
    label: 'HTTP REST',
    type: 'smoothstep',
    animated: true,
  },
  {
    id: 'e-api-db',
    source: 'api-1',
    target: 'db-1',
    label: 'DATABASE (asyncpg)',
    type: 'smoothstep',
  },
  {
    id: 'e-api-cache',
    source: 'api-1',
    target: 'cache-1',
    label: 'CACHE (redis-py)',
    type: 'smoothstep',
  },
];

export const ArchitectureView: React.FC = () => {
  const [nodes, setNodes] = useState<Node[]>(defaultFallbackNodes);
  const [edges, setEdges] = useState<Edge[]>(defaultFallbackEdges);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState<any | null>(null);
  const [testRunStatus, setTestRunStatus] = useState<string | null>(null);

  // Upload Modal State
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [customAppName, setCustomAppName] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const handleAnalyzeDemoApp = async () => {
    setIsAnalyzing(true);
    setTestRunStatus(null);
    try {
      const result = await api.analyzeApplication('examples/demo-ecommerce-app', 'E-Commerce Microservices');
      setAnalysisResult(result);

      if (result.graph && result.graph.nodes && result.graph.nodes.length > 0) {
        setNodes(result.graph.nodes);
        setEdges(result.graph.edges || []);
      }
    } catch (err: any) {
      console.error('Analysis failed:', err);
      alert(`Ingestion error: ${err.message || 'Make sure the backend is running'}`);
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      if (!file.name.toLowerCase().endsWith('.zip')) {
        setUploadError('Please select a valid .zip archive.');
        setSelectedFile(null);
        return;
      }
      setSelectedFile(file);
      setUploadError(null);
      if (!customAppName) {
        setCustomAppName(file.name.replace(/\.zip$/i, ''));
      }
    }
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) {
      setUploadError('Please select a .zip file to upload.');
      return;
    }

    setIsUploading(true);
    setUploadError(null);

    try {
      const result = await api.uploadApplication(selectedFile, customAppName.trim() || undefined);
      setAnalysisResult(result);

      if (result.graph && result.graph.nodes && result.graph.nodes.length > 0) {
        setNodes(result.graph.nodes);
        setEdges(result.graph.edges || []);
      }

      setIsUploadModalOpen(false);
      setSelectedFile(null);
      setCustomAppName('');
    } catch (err: any) {
      console.error('Upload failed:', err);
      setUploadError(err.message || 'Failed to upload and analyze repository archive.');
    } finally {
      setIsUploading(false);
    }
  };

  const handleRunGeneratedTests = async () => {
    if (!analysisResult) {
      alert('Please analyze an application first to generate test candidates.');
      return;
    }

    const testCandidates = analysisResult.candidates?.test_candidates || [];
    const actions = testCandidates.map((c: any) => ({
      step_id: c.candidate_id,
      action_type: 'HTTP_REQUEST',
      parameters: c.parameters,
    }));

    try {
      setTestRunStatus('Queueing test workflow...');
      const res = await api.createTestRun({
        application_id: analysisResult.application.id,
        actions: actions.length > 0 ? actions : [
          {
            step_id: 'step_1',
            action_type: 'HTTP_REQUEST',
            parameters: { endpoint: '/health', method: 'GET', expected_status: 200 },
          },
        ],
        run_type: 'API',
      });

      setTestRunStatus(`Test Run enqueued! Run ID: ${res.run_id}`);
    } catch (err: any) {
      setTestRunStatus(`Failed to queue tests: ${err.message}`);
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Top Banner and Actions */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
            <Layers className="w-6 h-6 text-cyan-400" />
            Application Architecture & Dependency Graph
          </h1>
          <p className="text-slate-400 text-sm mt-1">
            Machine-readable model generated by Person 1 static parser pipeline. Rendered live with React Flow.
          </p>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center gap-3">
          {/* Upload Codebase ZIP Button */}
          <button
            onClick={() => setIsUploadModalOpen(true)}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-white font-medium text-sm transition-all shadow-lg shadow-cyan-500/20"
          >
            <FolderUp className="w-4 h-4" />
            Upload Repository / ZIP
          </button>

          {/* Quick Demo App Button */}
          <button
            onClick={handleAnalyzeDemoApp}
            disabled={isAnalyzing}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 font-medium text-sm transition-all disabled:opacity-50"
          >
            <Sparkles className={`w-4 h-4 ${isAnalyzing ? 'animate-spin' : ''}`} />
            {isAnalyzing ? 'Analyzing...' : 'Analyze Demo App'}
          </button>

          {analysisResult && (
            <button
              onClick={handleRunGeneratedTests}
              className="flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-medium text-sm transition-all shadow-lg shadow-emerald-500/20"
            >
              <Play className="w-4 h-4" />
              Run Generated Tests
            </button>
          )}
        </div>
      </div>

      {/* Analysis Status Alert if active */}
      {analysisResult && (
        <div className="p-4 rounded-xl bg-cyan-950/30 border border-cyan-800/40 text-xs text-slate-300 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <CheckCircle2 className="w-4 h-4 text-cyan-400 shrink-0" />
            <span>
              Ingestion complete for <strong>{analysisResult.application.name}</strong>! Discovered{' '}
              <strong>{analysisResult.summary.total_services_modeled} services</strong>,{' '}
              <strong>{analysisResult.summary.total_technologies_detected} technologies</strong> (
              {analysisResult.application.technologies.join(', ')}), and{' '}
              <strong>{analysisResult.risks.length} potential risk candidates</strong>.
            </span>
          </div>
          {testRunStatus && (
            <span className="font-mono text-emerald-400 bg-emerald-950/40 px-2 py-1 rounded">
              {testRunStatus}
            </span>
          )}
        </div>
      )}

      {/* Interactive React Flow Canvas */}
      <ArchitectureGraph initialNodes={nodes} initialEdges={edges} />

      {/* Modal: Upload Repository / ZIP */}
      {isUploadModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-lg shadow-2xl p-6 relative">
            <button
              onClick={() => {
                if (!isUploading) {
                  setIsUploadModalOpen(false);
                  setUploadError(null);
                }
              }}
              className="absolute top-4 right-4 p-1.5 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>

            <div className="flex items-center gap-3 mb-2">
              <div className="p-2.5 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
                <FileArchive className="w-6 h-6" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-white">Upload Codebase / ZIP Archive</h2>
                <p className="text-xs text-slate-400">
                  Ingest repository source code or manifests (.zip) for automated resilience discovery
                </p>
              </div>
            </div>

            <form onSubmit={handleUploadSubmit} className="space-y-4 mt-5">
              {/* File Dropzone */}
              <div className="relative border-2 border-dashed border-slate-700 hover:border-cyan-500/60 rounded-xl p-6 text-center transition-colors bg-slate-950/40">
                <input
                  type="file"
                  accept=".zip,application/zip,application/x-zip-compressed"
                  onChange={handleFileSelect}
                  disabled={isUploading}
                  className="absolute inset-0 w-full h-full opacity-0 cursor-pointer disabled:cursor-not-allowed"
                />
                <div className="flex flex-col items-center gap-2">
                  <Upload className="w-8 h-8 text-cyan-400" />
                  {selectedFile ? (
                    <div>
                      <p className="text-sm font-medium text-white">{selectedFile.name}</p>
                      <p className="text-xs text-slate-400 mt-0.5">
                        {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB • Ready for ingestion
                      </p>
                    </div>
                  ) : (
                    <div>
                      <p className="text-sm font-medium text-slate-200">
                        Drop your codebase <span className="text-cyan-400">.zip</span> here, or click to browse
                      </p>
                      <p className="text-xs text-slate-400 mt-1">
                        Supports Node.js, Python, Go, Docker Compose, Kubernetes manifests
                      </p>
                    </div>
                  )}
                </div>
              </div>

              {/* Application Name Input */}
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Application Name (Optional)
                </label>
                <input
                  type="text"
                  placeholder="e.g. Payments Gateway Microservices"
                  value={customAppName}
                  onChange={(e) => setCustomAppName(e.target.value)}
                  disabled={isUploading}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
                />
              </div>

              {uploadError && (
                <div className="p-3 rounded-lg bg-rose-950/40 border border-rose-800/40 text-rose-300 text-xs flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{uploadError}</span>
                </div>
              )}

              {/* Actions */}
              <div className="flex items-center justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setIsUploadModalOpen(false)}
                  disabled={isUploading}
                  className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-sm font-medium transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={!selectedFile || isUploading}
                  className="flex items-center gap-2 px-5 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white text-sm font-medium transition-all shadow-lg shadow-cyan-600/20"
                >
                  <Sparkles className={`w-4 h-4 ${isUploading ? 'animate-spin' : ''}`} />
                  {isUploading ? 'Extracting & Parsing...' : 'Ingest & Build Graph'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
