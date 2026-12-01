const API_BASE = import.meta.env.VITE_API_BASE || import.meta.env.VITE_API_URL || "";

let metaCache = null;

function buildQuery(params = {}) {
  const qs = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== "" && v !== null && v !== undefined)
  ).toString();
  return qs ? `?${qs}` : "";
}

export function getStoredToken() {
  return localStorage.getItem("mp_grievance_token");
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem("mp_grievance_token", token);
  } else {
    localStorage.removeItem("mp_grievance_token");
    metaCache = null;
  }
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    setStoredToken(null);
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const err = await response.json();
      message = err.detail || err.message || message;
    } catch {
      // ignore json parse error
    }
    throw new Error(message);
  }

  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    return response.json();
  }
  return response.text();
}

export const api = {
  // Auth
  login: (username, password) =>
    request("/api/auth/login", { method: "POST", body: JSON.stringify({ username, password }) }),
  me: () => request("/api/auth/me"),
  demoAccounts: () => request("/api/auth/demo-accounts"),

  // Analytics
  getDashboard: (params = {}) => request(`/api/analytics/dashboard${buildQuery(params)}`),
  getDistrictAnalytics: (department = "") =>
    request(`/api/analytics/districts${buildQuery({ department })}`),
  getPredictiveAnalytics: (params = {}) => request(`/api/analytics/predictive${buildQuery(params)}`),

  // Complaints
  getComplaintsMeta: async () => {
    if (metaCache) return metaCache;
    const data = await request("/api/complaints/meta");
    metaCache = data;
    return data;
  },
  getComplaints: (params = {}) => request(`/api/complaints${buildQuery(params)}`),
  createComplaint: async (payload) => {
    const res = await request("/api/complaints", { method: "POST", body: JSON.stringify(payload) });
    metaCache = null;
    return res;
  },
  updateComplaint: (id, payload) =>
    request(`/api/complaints/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deleteComplaint: (id) => request(`/api/complaints/${id}`, { method: "DELETE" }),

  // AI Engine
  analyzeText: (payload) =>
    request("/api/ai/analyze", { method: "POST", body: JSON.stringify(payload) }),
  checkDuplicates: (payload) =>
    request("/api/ai/duplicates", { method: "POST", body: JSON.stringify(payload) }),
  getRootCauses: (params = {}) => request(`/api/ai/root-causes${buildQuery(params)}`),
  verifyCluster: (clusterId, verification_status) =>
    request(`/api/ai/root-causes/${clusterId}/verify`, {
      method: "PATCH",
      body: JSON.stringify({ verification_status }),
    }),
  recomputeClusters: () => request("/api/ai/recompute", { method: "POST" }),

  // Interventions & Recommendations
  getInterventions: (params = {}) => request(`/api/interventions${buildQuery(params)}`),
  getInterventionsSummary: () => request("/api/interventions/summary"),
  createIntervention: (payload) =>
    request("/api/interventions", { method: "POST", body: JSON.stringify(payload) }),
  updateIntervention: (id, payload) =>
    request(`/api/interventions/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  generateRecommendations: () => request("/api/interventions/generate", { method: "POST" }),

  // Governance & Reports
  getAuditLogs: (params = {}) => request(`/api/governance/audit-logs${buildQuery(params)}`),
  getSettings: () => request("/api/governance/settings"),
  updateSetting: (key, value) =>
    request(`/api/governance/settings/${encodeURIComponent(key)}`, {
      method: "PATCH",
      body: JSON.stringify({ value: String(value) }),
    }),
  downloadReport: async (format = "csv", params = {}) => {
    const token = getStoredToken();
    const qs = new URLSearchParams({
      format,
      ...Object.fromEntries(Object.entries(params).filter(([, v]) => v)),
    }).toString();
    const res = await fetch(`${API_BASE}/api/reports/export?${qs}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error("Failed to export report");
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `mp_grievance_report.${format}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  },
};
