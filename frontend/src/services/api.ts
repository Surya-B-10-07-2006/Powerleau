function getHeaders(isJson = true): Record<string, string> {
  const headers: Record<string, string> = {};
  if (isJson) headers['Content-Type'] = 'application/json';
  return headers;
}

async function apiFetch(input: RequestInfo | URL, init: RequestInit = {}): Promise<Response> {
  return fetch(input, {
    ...init,
    credentials: 'include',
  });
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
    const headers = getHeaders(false);
    const res = await apiFetch('/api/datasets/upload', {
      method: 'POST',
      headers,
      body: formData,
    });
    return handleResponse(res);
  },

  async getDataset(datasetId: string) {
    const res = await apiFetch(`/api/datasets/${datasetId}`, {
      headers: getHeaders(),
    });
    return handleResponse(res);
  },

  async listDatasets() {
    const res = await apiFetch('/api/datasets', {
      headers: getHeaders(),
    });
    return handleResponse(res);
  },

  async deleteDataset(datasetId: string) {
    const res = await apiFetch(`/api/datasets/${datasetId}`, {
      method: 'DELETE',
      headers: getHeaders(false),
    });
    return handleResponse(res);
  },

  async startAnalysis(datasetId: string) {
    const res = await apiFetch(`/api/analysis/start/${datasetId}`, {
      method: 'POST',
      headers: getHeaders(),
    });
    return handleResponse(res);
  },

  async getAnalysisStatus(runId: string) {
    const res = await apiFetch(`/api/analysis/${runId}/status`, {
      headers: getHeaders(),
    });
    return handleResponse(res);
  },

  async getAnalysisResults(runId: string) {
    const res = await apiFetch(`/api/analysis/${runId}/results`, {
      headers: getHeaders(),
    });
    return handleResponse(res);
  },

  async rerunAnalysis(runId: string) {
    const res = await apiFetch(`/api/analysis/re-run/${runId}`, {
      method: 'POST',
      headers: getHeaders(),
    });
    return handleResponse(res);
  },

  async getIntelligencePayload(runId: string) {
    const res = await apiFetch(`/api/intelligence/${runId}`, {
      headers: getHeaders(),
    });
    return handleResponse(res);
  },

  async askConversationalQuery(runId: string, query: string) {
    const res = await apiFetch(`/api/intelligence/${runId}/qa`, {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify({ query }),
    });
    return handleResponse(res);
  },

  async getProfileActivity() {
    const res = await apiFetch('/api/profile/activity', {
      headers: getHeaders(),
    });
    return handleResponse(res);
  },

  async updateProfileSettings(data: Record<string, unknown>) {
    const res = await apiFetch('/api/profile/settings', {
      method: 'PUT',
      headers: getHeaders(),
      body: JSON.stringify(data),
    });
    return handleResponse(res);
  },

  async getHistory() {
    const res = await apiFetch('/api/history', {
      headers: getHeaders(),
    });
    return handleResponse(res);
  },

  async deleteHistoryRun(runId: string) {
    const res = await apiFetch(`/api/history/${runId}`, {
      method: 'DELETE',
      headers: getHeaders(false),
    });
    return handleResponse(res);
  },

  getExportUrl(runId: string, format: 'pdf' | 'pptx' | 'cleaned-csv' | 'cleaned-xlsx' | 'powerbi') {
    return `/api/exports/${runId}/${format}`;
  },

  async downloadExport(runId: string, format: 'pdf' | 'pptx' | 'cleaned-csv' | 'cleaned-xlsx' | 'powerbi'): Promise<void> {
    const res = await apiFetch(`/api/exports/${runId}/${format}`, {
      headers: getHeaders(false),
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
