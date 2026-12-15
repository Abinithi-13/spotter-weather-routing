const BASE = import.meta.env.VITE_API_BASE_URL || "";

export class ApiError extends Error {
  constructor(message, code, status) { super(message); this.code = code; this.status = status; }
}

function clientId() {
  try {
    let id = localStorage.getItem("spotter_client_id");
    if (!id) { id = crypto.randomUUID(); localStorage.setItem("spotter_client_id", id); }
    return id;
  } catch { return "anonymous-session-id"; }
}

async function request(path, { signal, ...opts } = {}) {
  let res;
  try {
    res = await fetch(BASE + path, { ...opts, signal, headers: { "Content-Type": "application/json", "X-Client-Id": clientId() } });
  } catch (e) {
    if (e.name === "AbortError") throw e;
    throw new ApiError("Cannot reach the server. Check your connection and try again.", "network", 0);
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(data?.error?.message || `Request failed (${res.status}).`, data?.error?.code || "error", res.status);
  return data;
}

export const api = {
  health: () => request("/api/health/"),
  autocomplete: (q, signal) => request(`/api/places/autocomplete/?q=${encodeURIComponent(q)}`, { signal }),
  planTrip: (body) => request("/api/trips/", { method: "POST", body: JSON.stringify(body) }),
  listTrips: () => request("/api/trips/"),
  getTrip: (id) => request(`/api/trips/${id}/`),
  deleteTrip: (id) => request(`/api/trips/${id}/`, { method: "DELETE" }),
  heatmap: (tripId, routeId) => request(`/api/trips/${tripId}/heatmap/?route=${routeId}`),
};
