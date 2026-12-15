import { riskInfo } from "../lib/risk";

export function Spinner({ label = "Loading…" }) {
  return (
    <div role="status" className="flex items-center gap-2 text-sm text-slate-600">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-slate-300 border-t-brand-600" aria-hidden="true" />
      {label}
    </div>
  );
}

export function ErrorBanner({ error, onRetry }) {
  if (!error) return null;
  return (
    <div role="alert" className="flex items-start justify-between gap-3 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">
      <span>{error}</span>
      {onRetry && <button className="font-semibold underline" onClick={onRetry}>Retry</button>}
    </div>
  );
}

export function RiskBadge({ level }) {
  const r = riskInfo(level);
  return (
    <span className="inline-flex items-center rounded-full px-2 py-0.5 text-xs font-semibold" style={{ background: r.color, color: r.text }}>
      {r.label}
    </span>
  );
}

export function SampleBanner({ source }) {
  if (source !== "sample") return null;
  return (
    <div role="note" className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900">
      <strong>SAMPLE DATA</strong>: routes and weather are synthetic (development/testing mode). Not for real trip decisions.
    </div>
  );
}

export function Stat({ label, value, sub }) {
  return (
    <div className="card p-4">
      <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</div>
      <div className="mt-1 text-2xl font-bold">{value}</div>
      {sub && <div className="text-xs text-slate-500">{sub}</div>}
    </div>
  );
}
