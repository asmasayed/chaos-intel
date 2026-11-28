import { describe, it, expect, vi, beforeEach } from 'vitest';
import { api, fetchJson } from '../client';

describe('API Client Unit Tests', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('fetchJson successfully returns JSON data on HTTP 200', async () => {
    const mockData = { status: 'healthy', version: '1.0.0' };
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockData,
    });

    const result = await fetchJson<{ status: string }>('/health');
    expect(result).toEqual(mockData);
    expect(globalThis.fetch).toHaveBeenCalledWith('/api/v1/health', expect.any(Object));
  });

  it('fetchJson throws an error with detailed message on HTTP 400/500', async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 404,
      statusText: 'Not Found',
      json: async () => ({ detail: 'Service not found in catalog' }),
    });

    await expect(fetchJson('/unknown')).rejects.toThrow('Service not found in catalog');
  });

  it('api.getResilienceTrends calls /reports/trends correctly', async () => {
    const mockTrends = { trajectory: 'IMPROVING', delta_score: 10.7, total_audits: 2 };
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockTrends,
    });

    const trends = await api.getResilienceTrends('app-123');
    expect(trends).toEqual(mockTrends);
    expect(globalThis.fetch).toHaveBeenCalledWith('/api/v1/reports/trends?application_id=app-123', expect.any(Object));
  });

  it('api.getRemediationAssistant calls /findings/{id}/assistant correctly', async () => {
    const mockPatch = {
      finding_id: 'find-1',
      target_file: 'main.py',
      unified_diff: '--- a/main.py\n+++ b/main.py',
    };
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockPatch,
    });

    const patch = await api.getRemediationAssistant('find-1');
    expect(patch).toEqual(mockPatch);
    expect(globalThis.fetch).toHaveBeenCalledWith('/api/v1/findings/find-1/assistant', expect.any(Object));
  });
});
