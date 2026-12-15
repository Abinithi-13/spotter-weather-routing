// Display helpers only: all risk classification happens in the Django backend.
export const RISK = [
  { label: "Low", color: "#16a34a", text: "#fff" },
  { label: "Moderate", color: "#eab308", text: "#111" },
  { label: "High", color: "#f97316", text: "#111" },
  { label: "Severe", color: "#dc2626", text: "#fff" },
  { label: "No Travel", color: "#6b21a8", text: "#fff" },
];
export const UNKNOWN = { label: "No data", color: "#9ca3af", text: "#111" };
export const riskInfo = (level) => (level == null ? UNKNOWN : RISK[level]);
export const ROUTE_COLORS = ["#2563eb", "#db2777", "#92400e"];

const dt = { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" };
export const fmtDateTime = (iso) => new Date(iso).toLocaleString([], dt);
export const fmtDuration = (min) => `${Math.floor(min / 60)}h ${String(Math.round(min % 60)).padStart(2, "0")}m`;
export const fmtMiles = (n) => `${Math.round(n).toLocaleString()} mi`;
export const arrival = (trip, route) => new Date(new Date(trip.departure_time).getTime() + route.duration_min * 60000).toISOString();
export const avgLabel = (v) => (v == null ? "n/a" : `${RISK[Math.min(4, Math.round(v))].label} (${v.toFixed(2)})`);
