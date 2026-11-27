function getCsrfToken(): string {
  const match = document.cookie.match(/(?:^|;\s*)csrf_token=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : '';
}

function getHeaders(isJson = true, includeCsrf = false): Record<string, string> {
  const headers: Record<string, string> = {};
  if (isJson) headers['Content-Type'] = 'application/json';
  if (includeCsrf) {
    const csrf = getCsrfToken();
    if (csrf) headers['X-CSRF-Token'] = csrf;
  }
  return headers;
}

// Only redirect to same-origin paths in the allowlist to prevent open redirects.
const _SAFE_REDIRECT_PATHS = new Set(['/login', '/dashboard', '/']);
function safeRedirect(path: string): void {
  const target = path.startsWith('/') && _SAFE_REDIRECT_PATHS.has(path) ? path : '/login';
  if (typeof window !== 'undefined' && window.location.pathname !== target) {
    window.location.href = target;
  }
}

function redirectToLogin(): void {
  safeRedirect('/login');
}

async function handleResponse<T = unknown>(res: Response): Promise<T> {
  if (res.status === 401) {
    redirectToLogin();
    throw new Error('Session expired or unauthorized. Please log in again.');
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

const BASE: RequestInit = { credentials: 'include' };

export const apiService = {
  async uploadDataset(file: File) {
    const formData = new FormData();
    formData.append('file', file);
    const res = await fetch('/api/datasets/upload', {
      ...BASE,
      method: 'POST',
      headers: { 'X-CSRF-Token': getCsrfToken() },
      body: formData,
    });
    return handleResponse(res);
  },

  async getDataset(datasetId: string) {
    const res = await fetch(`/api/datasets/${datasetId}`, { ...BASE, headers: getHeaders() });
    return handleResponse(res);
  },

  async listDatasets() {
    const res = await fetch('/api/datasets', { ...BASE, headers: getHeaders() });
    return handleResponse(res);
  },

  async deleteDataset(datasetId: string) {
    const res = await fetch(`/api/datasets/${datasetId}`, {
      ...BASE, method: 'DELETE', headers: getHeaders(false, true),
    });
    return handleResponse(res);
  },

  async startAnalysis(datasetId: string) {
    const res = await fetch(`/api/analysis/start/${datasetId}`, {
      ...BASE, method: 'POST', headers: getHeaders(true, true),
    });
    return handleResponse(res);
  },

  async getAnalysisStatus(runId: string) {
    const res = await fetch(`/api/analysis/${runId}/status`, { ...BASE, headers: getHeaders() });
    return handleResponse(res);
  },

  async getAnalysisResults(runId: string) {
    const res = await fetch(`/api/analysis/${runId}/results`, { ...BASE, headers: getHeaders() });
    return handleResponse(res);
  },

  async rerunAnalysis(runId: string) {
    const res = await fetch(`/api/analysis/re-run/${runId}`, {
      ...BASE, method: 'POST', headers: getHeaders(true, true),
    });
    return handleResponse(res);
  },

  async getIntelligencePayload(runId: string) {
    const res = await fetch(`/api/intelligence/${runId}`, { ...BASE, headers: getHeaders() });
    return handleResponse(res);
  },

  async askConversationalQuery(runId: string, query: string) {
    const res = await fetch(`/api/intelligence/${runId}/qa`, {
      ...BASE, method: 'POST',
      headers: getHeaders(true, true),
      body: JSON.stringify({ query }),
    });
    return handleResponse(res);
  },

  async sendWhatsAppAlert(runId: string, recipientPhone: string) {
    const res = await fetch('/api/notifications/whatsapp', {
      ...BASE, method: 'POST',
      headers: getHeaders(true, true),
      body: JSON.stringify({ run_id: runId, recipient_phone: recipientPhone }),
    });
    return handleResponse(res);
  },

  async getProfileActivity() {
    const res = await fetch('/api/profile/activity', { ...BASE, headers: getHeaders() });
    return handleResponse(res);
  },

  async updateProfileSettings(data: Record<string, unknown>) {
    const res = await fetch('/api/profile/settings', {
      ...BASE, method: 'PUT',
      headers: getHeaders(true, true),
      body: JSON.stringify(data),
    });
    return handleResponse(res);
  },

  async getHistory() {
    const res = await fetch('/api/history', { ...BASE, headers: getHeaders() });
    return handleResponse(res);
  },

  async deleteHistoryRun(runId: string) {
    const res = await fetch(`/api/history/${runId}`, {
      ...BASE, method: 'DELETE', headers: getHeaders(false, true),
    });
    return handleResponse(res);
  },

  getExportUrl(runId: string, format: 'pdf' | 'pptx' | 'cleaned-csv' | 'cleaned-xlsx' | 'powerbi') {
    return `/api/exports/${runId}/${format}`;
  },

  async downloadExport(runId: string, format: 'pdf' | 'pptx' | 'cleaned-csv' | 'cleaned-xlsx' | 'powerbi'): Promise<void> {
    const res = await fetch(`/api/exports/${runId}/${format}`, { ...BASE });
    if (res.status === 401) { redirectToLogin(); throw new Error('Session expired.'); }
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
