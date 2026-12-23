const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');
const TOKEN_KEY = 'aeronexus_token';

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export class ApiError extends Error {
  status: number;
  detail: any;
  constructor(status: number, message: string, detail?: any) {
    super(message);
    this.status = status;
    this.detail = detail;
  }
}

async function request<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((options.headers as Record<string, string>) || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const resp = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!resp.ok) {
    let detail: any = null;
    try {
      const body = await resp.json();
      detail = body.detail ?? body;
    } catch {
      detail = resp.statusText;
    }
    const msg =
      typeof detail === 'string'
        ? detail
        : detail?.reason || detail?.message || JSON.stringify(detail);
    throw new ApiError(resp.status, msg, detail);
  }
  if (resp.status === 204) return undefined as T;
  return resp.json() as Promise<T>;
}

async function downloadFile(path: string, filename: string): Promise<void> {
  const token = getToken();
  const resp = await fetch(`${API_BASE}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!resp.ok) {
    throw new ApiError(resp.status, 'Export download failed.');
  }
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export const api = {
  // Auth
  login: (email: string, password: string) =>
    request('/api/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  register: (payload: { name: string; email: string; password: string; role: string }) =>
    request('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  forgotPassword: (email: string) =>
    request('/api/auth/forgot-password', { method: 'POST', body: JSON.stringify({ email }) }),
  me: () => request('/api/auth/me'),

  // Dashboard
  getDashboardMetrics: () => request('/api/dashboard/metrics'),
  getTimeline: () => request('/api/dashboard/timeline'),
  getPublicStatus: () => request('/api/dashboard/status'),

  // Flights
  getFlights: (params?: { status?: string; search?: string }) => {
    const q = new URLSearchParams();
    if (params?.status && params.status !== 'All') q.set('status', params.status);
    if (params?.search) q.set('search', params.search);
    return request(`/api/flights${q.toString() ? `?${q}` : ''}`);
  },
  createFlight: (payload: any) =>
    request('/api/flights', { method: 'POST', body: JSON.stringify(payload) }),
  updateFlight: (flightNumber: string, payload: any) =>
    request(`/api/flights/${encodeURIComponent(flightNumber)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  deleteFlight: (flightNumber: string) =>
    request(`/api/flights/${encodeURIComponent(flightNumber)}`, { method: 'DELETE' }),
  getFlightHistory: (flightNumber: string) =>
    request(`/api/flights/${encodeURIComponent(flightNumber)}/history`),

  // Disruptions
  getDisruptions: (params?: { severity?: string; disruption_type?: string }) => {
    const q = new URLSearchParams();
    if (params?.severity && params.severity !== 'All') q.set('severity', params.severity);
    if (params?.disruption_type && params.disruption_type !== 'All') q.set('disruption_type', params.disruption_type);
    return request(`/api/disruptions${q.toString() ? `?${q}` : ''}`);
  },
  reportDisruption: (payload: any) =>
    request('/api/disruptions', { method: 'POST', body: JSON.stringify(payload) }),
  runAi101Demo: () => request('/api/disruptions/demo-ai101', { method: 'POST' }),
  resolveDisruption: (id: string) =>
    request(`/api/disruptions/${encodeURIComponent(id)}/resolve`, { method: 'POST' }),

  // AI Agents
  getAgents: () => request('/api/agents'),
  runAgents: (payload: { disruption_id?: string; flight_number?: string; force_demo?: boolean }) =>
    request('/api/agents/run', { method: 'POST', body: JSON.stringify(payload) }),
  getAgentActivity: () => request('/api/agents/activity'),

  // Gates
  getGates: () => request('/api/gates'),
  recommendGates: (flightNumber: string) =>
    request(`/api/gates/recommendations/${encodeURIComponent(flightNumber)}`),
  assignGate: (gateNumber: string, payload: any) =>
    request(`/api/gates/${encodeURIComponent(gateNumber)}/assign`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateGate: (gateNumber: string, payload: any) =>
    request(`/api/gates/${encodeURIComponent(gateNumber)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  // Crew
  getCrew: () => request('/api/crew'),
  assignCrew: (crewId: string, payload: any) =>
    request(`/api/crew/${encodeURIComponent(crewId)}/assign`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateCrew: (crewId: string, payload: any) =>
    request(`/api/crew/${encodeURIComponent(crewId)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  // Baggage
  getBaggage: (params?: { status?: string; flight_number?: string }) => {
    const q = new URLSearchParams();
    if (params?.status && params.status !== 'All') q.set('status', params.status);
    if (params?.flight_number) q.set('flight_number', params.flight_number);
    return request(`/api/baggage${q.toString() ? `?${q}` : ''}`);
  },
  updateBaggage: (baggageId: string, payload: any) =>
    request(`/api/baggage/${encodeURIComponent(baggageId)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  // Passenger Notifications
  getNotifications: () => request('/api/notifications'),
  createNotification: (payload: any) =>
    request('/api/notifications', { method: 'POST', body: JSON.stringify(payload) }),
  editNotification: (id: string, payload: any) =>
    request(`/api/notifications/${encodeURIComponent(id)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  approveNotification: (id: string) =>
    request(`/api/notifications/${encodeURIComponent(id)}/approve`, { method: 'POST' }),
  sendNotification: (id: string) =>
    request(`/api/notifications/${encodeURIComponent(id)}/send`, { method: 'POST' }),

  // Recovery Plans
  getRecoveryPlans: () => request('/api/recovery-plans'),
  actOnRecommendation: (planId: string, recId: string, action: 'approve' | 'reject' | 'execute', notes = '') =>
    request(`/api/recovery-plans/${encodeURIComponent(planId)}/recommendations/${encodeURIComponent(recId)}/action`, {
      method: 'POST',
      body: JSON.stringify({ action, notes }),
    }),
  downloadPlanPdf: (planId: string, flightNumber: string) =>
    downloadFile(`/api/recovery-plans/${encodeURIComponent(planId)}/export/pdf`, `AeroNexus-${flightNumber}-${planId}.pdf`),

  // Audit Logs
  getAuditLogs: (params?: { event_type?: string; severity?: string; actor?: string; date_from?: string; date_to?: string }) => {
    const q = new URLSearchParams();
    if (params?.event_type && params.event_type !== 'All') q.set('event_type', params.event_type);
    if (params?.severity && params.severity !== 'All') q.set('severity', params.severity);
    if (params?.actor) q.set('actor', params.actor);
    if (params?.date_from) q.set('date_from', params.date_from);
    if (params?.date_to) q.set('date_to', params.date_to);
    return request(`/api/audit-logs${q.toString() ? `?${q}` : ''}`);
  },
  downloadAuditCsv: (params?: { event_type?: string; severity?: string }) => {
    const q = new URLSearchParams();
    if (params?.event_type && params.event_type !== 'All') q.set('event_type', params.event_type);
    if (params?.severity && params.severity !== 'All') q.set('severity', params.severity);
    return downloadFile(`/api/audit-logs/export/csv${q.toString() ? `?${q}` : ''}`, 'aeronexus-audit-logs.csv');
  },
  downloadAuditJson: (params?: { event_type?: string; severity?: string }) => {
    const q = new URLSearchParams();
    if (params?.event_type && params.event_type !== 'All') q.set('event_type', params.event_type);
    if (params?.severity && params.severity !== 'All') q.set('severity', params.severity);
    return downloadFile(`/api/audit-logs/export/json${q.toString() ? `?${q}` : ''}`, 'aeronexus-audit-logs.json');
  },

  // Settings
  getSettings: () => request('/api/settings'),
  updateSettings: (payload: any) =>
    request('/api/settings', { method: 'PUT', body: JSON.stringify(payload) }),
  resetDemoData: () => request('/api/settings/reset-demo-data', { method: 'POST' }),
};
