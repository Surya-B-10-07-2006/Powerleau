import { firebaseAuth } from '../config/firebase';

async function getBearerHeaders(isJson = true): Promise<Record<string, string>> {
  const headers: Record<string, string> = {};
  if (isJson) headers['Content-Type'] = 'application/json';
  const currentUser = firebaseAuth.currentUser;
  if (currentUser) {
    const token = await currentUser.getIdToken();
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
}

// Only redirect to same-origin paths in the allowlist to prevent open redirects.
const _SAFE_REDIRECT_PATHS = new Set(['/auth', '/dashboard', '/']);
function safeRedirect(path: string): void {
  const target = path.startsWith('/') && _SAFE_REDIRECT_PATHS.has(path) ? path : '/auth';
  if (typeof window !== 'undefined' && window.location.pathname !== target) {
    window.location.href = target;
  }
}

function redirectToLogin(): void {
  safeRedirect('/auth');
}

async function handleResponse<T = unknown>(res: Response): Promise<T> {
  if (res.status === 401) {
    redirectToLogin();
    throw new Error('Session expired or unauthorized. Please sign in again.');
  }
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      detail = body.detail || body.message || detail;
    } catch { /* non-JSON error body */ }
    throw new Error(detail);
  }
  return res.json();
}

export const apiService = {
  async uploadDataset(file: File) {
    const formData = new FormData();
    formData.append('file', file);
    const headers = await getBearerHeaders(false);
    const res = await fetch('/api/datasets/upload', {
      method: 'POST',
      headers,
      body: formData,
    });
    return handleResponse(res);
  },

  async getDataset(datasetId: string) {
    const res = await fetch(`/api/datasets/${datasetId}`, {
      headers: await getBearerHeaders(),
    });
    return handleResponse(res);
  },

  async listDatasets() {
    const res = await fetch('/api/datasets', {
      headers: await getBearerHeaders(),
    });
    return handleResponse(res);
  },

  async deleteDataset(datasetId: string) {
    const res = await fetch(`/api/datasets/${datasetId}`, {
      method: 'DELETE',
      headers: await getBearerHeaders(false),
    });
    return handleResponse(res);
  },

  async startAnalysis(datasetId: string) {
    const res = await fetch(`/api/analysis/start/${datasetId}`, {
      method: 'POST',
      headers: await getBearerHeaders(),
    });
    return handleResponse(res);
  },

  async getAnalysisStatus(runId: string) {
    const res = await fetch(`/api/analysis/${runId}/status`, {
      headers: await getBearerHeaders(),
    });
    return handleResponse(res);
  },

  async getAnalysisResults(runId: string) {
    const res = await fetch(`/api/analysis/${runId}/results`, {
      headers: await getBearerHeaders(),
    });
    return handleResponse(res);
  },

  async rerunAnalysis(runId: string) {
    const res = await fetch(`/api/analysis/re-run/${runId}`, {
      method: 'POST',
      headers: await getBearerHeaders(),
    });
    return handleResponse(res);
  },

  async getIntelligencePayload(runId: string) {
    const res = await fetch(`/api/intelligence/${runId}`, {
      headers: await getBearerHeaders(),
    });
    return handleResponse(res);
  },

  async askConversationalQuery(runId: string, query: string) {
    const res = await fetch(`/api/intelligence/${runId}/qa`, {
      method: 'POST',
      headers: await getBearerHeaders(),
      body: JSON.stringify({ query }),
    });
    return handleResponse(res);
  },

  async getProfileActivity() {
    const res = await fetch('/api/profile/activity', {
      headers: await getBearerHeaders(),
    });
    return handleResponse(res);
  },

  async updateProfileSettings(data: Record<string, unknown>) {
    const res = await fetch('/api/profile/settings', {
      method: 'PUT',
      headers: await getBearerHeaders(),
      body: JSON.stringify(data),
    });
    return handleResponse(res);
  },

  async getHistory() {
    const res = await fetch('/api/history', {
      headers: await getBearerHeaders(),
    });
    return handleResponse(res);
  },

  async deleteHistoryRun(runId: string) {
    const res = await fetch(`/api/history/${runId}`, {
      method: 'DELETE',
      headers: await getBearerHeaders(false),
    });
    return handleResponse(res);
  },

  getExportUrl(runId: string, format: 'pdf' | 'pptx' | 'cleaned-csv' | 'cleaned-xlsx' | 'powerbi') {
    return `/api/exports/${runId}/${format}`;
  },

  async downloadExport(runId: string, format: 'pdf' | 'pptx' | 'cleaned-csv' | 'cleaned-xlsx' | 'powerbi'): Promise<void> {
    const res = await fetch(`/api/exports/${runId}/${format}`, {
      headers: await getBearerHeaders(false),
    });
    if (res.status === 401) {
      redirectToLogin();
      throw new Error('Session expired.');
    }
    if (!res.ok) {
      let detail = `Export failed (${res.status})`;
      try { const b = await res.json(); detail = b.detail || detail; } catch { /* non-JSON */ }
      throw new Error(detail);
    }
    const blob = await res.blob();
    const contentDisposition = res.headers.get('content-disposition') || '';
    const filenameMatch = contentDisposition.match(/filename[^;=\n]*=(['"]?)([^'"\n;]*)\1/);
    const filename = filenameMatch?.[2]?.trim() || `PowerLeau_${format}_${runId}`;
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = filename;
    document.body.appendChild(a); a.click(); a.remove();
    URL.revokeObjectURL(url);
  },
};
