const CACHE_PREFIX = "agrovision_cache_";
const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

export function apiUrl(path) {
  if (!path) return "";
  if (/^https?:\/\//i.test(path)) return path;
  return `${API_BASE}${path.startsWith("/") ? path : `/${path}`}`;
}

function readCache(key) {
  try {
    const raw = localStorage.getItem(CACHE_PREFIX + key);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function writeCache(key, data) {
  try {
    localStorage.setItem(CACHE_PREFIX + key, JSON.stringify(data));
  } catch {
    // Ignore storage errors
  }
}

async function request(path, options = {}, cacheKey = null) {
  try {
    const res = await fetch(apiUrl(path), options);
    const contentType = res.headers.get("content-type") || "";
    const payload = contentType.includes("application/json") ? await res.json() : await res.text();

    if (!res.ok) {
      const err = new Error(
        typeof payload === "object"
          ? payload?.detail?.message || payload?.detail || "Request failed"
          : String(payload)
      );
      err.status = res.status;
      err.payload = payload;
      throw err;
    }

    if (cacheKey && (!options.method || options.method === "GET")) {
      writeCache(cacheKey, payload);
    }
    return payload;
  } catch (err) {
    if (cacheKey && (!options.method || options.method === "GET")) {
      const cached = readCache(cacheKey);
      if (cached !== null) {
        return cached;
      }
    }
    throw err;
  }
}

export const api = {
  getHealth: () => request("/api/health", {}, "health"),
  getModelStatus: () => request("/api/model/status", {}, "model_status"),
  getModelMetrics: () => request("/api/model/metrics", {}, "model_metrics"),
  getCrops: () => request("/api/crops", {}, "crops"),
  getDiseases: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.q) qs.set("q", params.q);
    if (params.crop && params.crop !== "All") qs.set("crop", params.crop);
    if (params.pathogen_type && params.pathogen_type !== "All") qs.set("pathogen_type", params.pathogen_type);
    const query = qs.toString();
    const path = `/api/diseases${query ? `?${query}` : ""}`;
    return request(path, {}, `diseases_${query || "all"}`);
  },
  getTreatments: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.crop && params.crop !== "All") qs.set("crop", params.crop);
    if (params.disease_label) qs.set("disease_label", params.disease_label);
    const query = qs.toString();
    return request(`/api/treatments${query ? `?${query}` : ""}`, {}, `treatments_${query || "all"}`);
  },
  predictLeaf: (formData) =>
    request("/api/predict", {
      method: "POST",
      body: formData,
    }),
  getDashboardStats: () => request("/api/dashboard/stats", {}, "dashboard_stats"),
  getHistory: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.q) qs.set("q", params.q);
    if (params.crop && params.crop !== "All") qs.set("crop", params.crop);
    if (params.status && params.status !== "All") qs.set("status", params.status);
    if (params.severity && params.severity !== "All") qs.set("severity", params.severity);
    if (params.review_status && params.review_status !== "All") qs.set("review_status", params.review_status);
    const query = qs.toString();
    return request(`/api/history${query ? `?${query}` : ""}`, {}, `history_${query || "all"}`);
  },
  getHistoryDetail: (id) => request(`/api/history/${id}`, {}, `history_${id}`),
  deleteHistory: (id) => request(`/api/history/${id}`, { method: "DELETE" }),
  chatAssistant: (body) =>
    request("/api/assistant/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  getWeatherAlerts: (body) =>
    request("/api/advisory/weather-alerts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  recommendCrops: (body) =>
    request("/api/advisory/crop-recommend", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  // Admin endpoints
  getAdminStats: () => request("/api/admin/stats"),
  createCrop: (body) =>
    request("/api/admin/crops", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  updateCrop: (id, body) =>
    request(`/api/admin/crops/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  deleteCrop: (id) => request(`/api/admin/crops/${id}`, { method: "DELETE" }),
  createDisease: (body) =>
    request("/api/admin/diseases", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  updateDisease: (id, body) =>
    request(`/api/admin/diseases/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  deleteDisease: (id) => request(`/api/admin/diseases/${id}`, { method: "DELETE" }),
  createTreatment: (body) =>
    request("/api/admin/treatments", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  updateTreatment: (id, body) =>
    request(`/api/admin/treatments/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  deleteTreatment: (id) => request(`/api/admin/treatments/${id}`, { method: "DELETE" }),
  getUsers: () => request("/api/admin/users"),
  createUser: (body) =>
    request("/api/admin/users", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  updateUser: (id, body) =>
    request(`/api/admin/users/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  deleteUser: (id) => request(`/api/admin/users/${id}`, { method: "DELETE" }),
  getAdminDetections: () => request("/api/admin/detections"),
  reviewDetection: (id, body) =>
    request(`/api/admin/detections/${id}/review`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
};
