import type {
  PortfolioItem,
  Evidence,
  LinkedInPost,
  HealthStatus,
  DashboardSummary,
  AIRebrandResult,
  TrainingSample,
  TrainedModelRun,
  UserAccount,
  AuthResponse,
} from './types';

const API_BASE = '';
const TOKEN_KEY = 'portopulse_auth_token';

export const authStorage = {
  getToken: () => localStorage.getItem(TOKEN_KEY),
  setToken: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clearToken: () => localStorage.removeItem(TOKEN_KEY),
};

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const token = authStorage.getToken();
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      ...(options?.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options?.headers || {}),
    },
    ...options,
  });
  if (res.status === 401 && !path.startsWith('/api/auth/login') && !path.startsWith('/api/auth/register')) {
    authStorage.clearToken();
    window.dispatchEvent(new Event('portopulse:unauthorized'));
  }
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      msg = data.detail || data.message || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json();
}

export const api = {
  // Auth
  login: (email: string, password: string) =>
    request<AuthResponse>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  register: (full_name: string, email: string, password: string) =>
    request<AuthResponse>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ full_name, email, password }),
    }),
  me: () => request<UserAccount>('/api/auth/me'),

  health: () => request<HealthStatus>('/api/health'),
  summary: () => request<DashboardSummary>('/api/dashboard/summary'),

  listItems: (category?: string, search?: string) => {
    const params = new URLSearchParams();
    if (category && category !== 'all') params.set('category', category);
    if (search) params.set('search', search);
    const qs = params.toString();
    return request<PortfolioItem[]>(`/api/items${qs ? `?${qs}` : ''}`);
  },
  createItem: (payload: Partial<PortfolioItem>) =>
    request<PortfolioItem>('/api/items', { method: 'POST', body: JSON.stringify(payload) }),
  updateItem: (id: number, payload: Partial<PortfolioItem>) =>
    request<PortfolioItem>(`/api/items/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  updatePosition: (id: number, pos_x: number, pos_y: number) =>
    request<PortfolioItem>(`/api/items/${id}/position`, {
      method: 'PATCH',
      body: JSON.stringify({ pos_x, pos_y }),
    }),
  deleteItem: (id: number) => request<{ deleted: boolean }>(`/api/items/${id}`, { method: 'DELETE' }),

  uploadEvidence: (itemId: number, file: File, caption?: string) => {
    const fd = new FormData();
    fd.append('file', file);
    if (caption) fd.append('caption', caption);
    return request<Evidence>(`/api/items/${itemId}/evidences`, { method: 'POST', body: fd });
  },
  uploadEvidencesBatch: (itemId: number, files: File[], caption?: string) => {
    const fd = new FormData();
    files.forEach((f) => fd.append('files', f));
    if (caption) fd.append('caption', caption);
    return request<Evidence[]>(`/api/items/${itemId}/evidences/batch`, { method: 'POST', body: fd });
  },
  deleteEvidence: (evidenceId: number) =>
    request<{ deleted: boolean }>(`/api/evidences/${evidenceId}`, { method: 'DELETE' }),

  rebrandWithAI: (payload: {
    item_id?: number;
    raw_title: string;
    raw_description: string;
    category: string;
    tech_stack: string[];
    impact_metrics?: string;
    provider: string;
    model?: string;
    language: string;
  }) => request<AIRebrandResult>('/api/ai/rebrand', { method: 'POST', body: JSON.stringify(payload) }),

  smartIntakeWithAI: (payload: {
    raw_input: string;
    provider?: string;
    language?: string;
  }) =>
    request<{
      category: string;
      title: string;
      subtitle: string;
      organization: string;
      role: string;
      professional_description: string;
      impact_metrics: string;
      tech_stack: string[];
      tags: string[];
      provider_used: string;
      model_used: string;
    }>('/api/ai/smart-intake', { method: 'POST', body: JSON.stringify(payload) }),

  generateLinkedInPost: (payload: {
    item_id: number;
    provider: string;
    model?: string;
    tone: string;
    language: string;
    custom_angle?: string;
  }) =>
    request<{ content: string; provider_used: string; model_used: string }>('/api/ai/generate-post', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getLinkedInAuthUrl: () => request<{ url: string }>('/api/linkedin/auth-url'),
  listLinkedInPosts: () => request<LinkedInPost[]>('/api/linkedin/posts'),
  createLinkedInPost: (payload: {
    item_id?: number;
    content: string;
    ai_provider?: string;
    ai_model?: string;
    tone?: string;
    language?: string;
    visibility?: string;
    image_evidence_id?: number | null;
    scheduled_at?: string | null;
    publish_now?: boolean;
  }) => request<LinkedInPost>('/api/linkedin/posts', { method: 'POST', body: JSON.stringify(payload) }),
  publishLinkedInPost: (postId: number) =>
    request<LinkedInPost>(`/api/linkedin/posts/${postId}/publish`, { method: 'POST' }),
  deleteLinkedInPost: (postId: number) =>
    request<{ deleted: boolean }>(`/api/linkedin/posts/${postId}`, { method: 'DELETE' }),

  getSettings: () => request<Record<string, any>>('/api/settings'),
  saveSettings: (settings: Record<string, any>) =>
    request<Record<string, any>>('/api/settings', {
      method: 'PUT',
      body: JSON.stringify({ settings }),
    }),

  // Custom AI Trainer
  listTrainingSamples: () => request<TrainingSample[]>('/api/trainer/samples'),
  createTrainingSample: (payload: {
    task_type: string;
    category: string;
    tone: string;
    language: string;
    input_text: string;
    output_text: string;
    tags: string[];
  }) => request<TrainingSample>('/api/trainer/samples', { method: 'POST', body: JSON.stringify(payload) }),
  deleteTrainingSample: (id: number) =>
    request<{ deleted: boolean }>(`/api/trainer/samples/${id}`, { method: 'DELETE' }),
  importPortfolioToDataset: () =>
    request<{ imported: number; total_samples: number }>('/api/trainer/import-portfolio', { method: 'POST' }),
  trainCustomModel: (model_name: string, include_portfolio_items: boolean) =>
    request<TrainedModelRun>('/api/trainer/train', {
      method: 'POST',
      body: JSON.stringify({ model_name, include_portfolio_items }),
    }),
  listTrainingRuns: () => request<TrainedModelRun[]>('/api/trainer/runs'),
  predictWithCustomModel: (payload: {
    text: string;
    task_type: string;
    language: string;
  }) => request<any>('/api/trainer/predict', { method: 'POST', body: JSON.stringify(payload) }),
};
