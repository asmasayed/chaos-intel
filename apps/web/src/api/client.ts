/**
 * API Client for Person 4 (Frontend).
 * Strictly consumes Person 3's versioned REST API (/api/v1). Never accesses DB directly.
 */

const API_BASE = '/api/v1';

export async function fetchJson<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const url = `${API_BASE}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;
  const response = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `HTTP Error ${response.status}: ${response.statusText}`);
  }

  return response.json();
}

// API methods
export const api = {
  // Applications
  getApplications: () => fetchJson<any[]>('/applications'),
  getApplication: (id: string) => fetchJson<any>(`/applications/${id}`),
  analyzeApplication: (sourcePath: string, appName?: string) =>
    fetchJson<any>('/applications/analyze', {
      method: 'POST',
      body: JSON.stringify({ source_path: sourcePath, app_name: appName }),
    }),
  uploadApplication: async (file: File, appName?: string): Promise<any> => {
    const formData = new FormData();
    formData.append('file', file);
    if (appName) {
      formData.append('app_name', appName);
    }
    const response = await fetch('/api/v1/applications/upload', {
      method: 'POST',
      body: formData,
    });
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || `Upload failed (HTTP ${response.status})`);
    }
    return response.json();
  },

  // Test Runs
  getTestRuns: (appId?: string) =>
    fetchJson<any[]>(`/test-runs${appId ? `?application_id=${appId}` : ''}`),
  createTestRun: (payload: { application_id: string; actions: any[]; run_type?: string }) =>
    fetchJson<any>('/test-runs', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getTestRun: (runId: string) => fetchJson<any>(`/test-runs/${runId}`),

  // Chaos Experiments
  getExperiments: (appId?: string) =>
    fetchJson<any[]>(`/experiments${appId ? `?application_id=${appId}` : ''}`),
  getExperiment: (id: string) => fetchJson<any>(`/experiments/${id}`),
  createExperiment: (payload: any) =>
    fetchJson<any>('/experiments', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  triggerExperimentRun: (experimentId: string) =>
    fetchJson<any>(`/experiments/${experimentId}/run`, {
      method: 'POST',
    }),
  getExperimentRuns: (experimentId: string) =>
    fetchJson<any[]>(`/experiments/${experimentId}/runs`),
  getExperimentRun: (runId: string) =>
    fetchJson<any>(`/experiments/runs/${runId}`),
  abortExperimentRun: (runId: string) =>
    fetchJson<any>(`/experiments/runs/${runId}/abort`, {
      method: 'POST',
    }),

  // Findings
  getFindings: (appId?: string) =>
    fetchJson<any[]>(`/findings${appId ? `?application_id=${appId}` : ''}`),
  getFinding: (findingId: string) => fetchJson<any>(`/findings/${findingId}`),
  getRemediationAssistant: (findingId: string) =>
    fetchJson<any>(`/findings/${findingId}/assistant`),

  // Resilience Reports & Trends (Phase 4 & 5)
  getReports: (appId?: string) =>
    fetchJson<any[]>(`/reports${appId ? `?application_id=${appId}` : ''}`),
  getReport: (reportId: string) => fetchJson<any>(`/reports/${reportId}`),
  getResilienceTrends: (appId?: string) =>
    fetchJson<any>(`/reports/trends${appId ? `?application_id=${appId}` : ''}`),
  generateReport: (payload: { application_id: string; title?: string }) =>
    fetchJson<any>('/reports/generate', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  exportReportMarkdown: async (reportId: string): Promise<string> => {
    const res = await fetch(`/api/v1/reports/${reportId}/export?format=markdown`);
    if (!res.ok) throw new Error('Failed to export markdown');
    return res.text();
  },
};
