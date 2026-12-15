import { RISK, UNKNOWN } from "../lib/risk";

const METRICS = [["risk", "Overall risk"], ["wind", "Wind"], ["rain", "Rain"], ["snow", "Snow"]];

export default function HeatmapControls({ heat, hour, setHour, metric, setMetric, loading }) {
  const t = heat ? new Date(new Date(heat.forecast_base).getTime() + hour * 3600000) : null;
  const col = { risk: 3, wind: 4, rain: 5, snow: 6 }[metric];
  const counts = [0, 0, 0, 0, 0, 0];
  heat?.points.forEach((p) => { const v = p.hours?.[hour]; counts[v ? v[col] : 5] += 1; });
  const label = t ? `+${hour}h · ${t.toLocaleString([], { weekday: "short", month: "short", day: "numeric", hour: "numeric" })}` : "";

  return (
    <div className="card space-y-3 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div role="group" aria-label="Heatmap layer" className="flex gap-1">
          {METRICS.map(([k, name]) => (
            <button key={k} aria-pressed={metric === k} onClick={() => setMetric(k)}
              className={`btn px-3 py-1.5 ${metric === k ? "bg-brand-600 text-white" : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-100"}`}>{name}</button>
          ))}
        </div>
        <output className="text-sm font-semibold tabular-nums" aria-live="polite">{loading ? "Loading forecast…" : label}</output>
      </div>
      <div>
        <label htmlFor="hour" className="label">Forecast time (0–48 hours from now)</label>
        <input id="hour" type="range" min="0" max="48" step="1" value={hour} disabled={!heat}
          onChange={(e) => setHour(Number(e.target.value))} className="w-full accent-blue-700"
          aria-valuetext={label} />
        <div className="flex justify-between text-xs text-slate-500"><span>Now</span><span>+12h</span><span>+24h</span><span>+36h</span><span>+48h</span></div>
      </div>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
        {[...RISK, UNKNOWN].map((r, i) => (
          <span key={r.label} className="inline-flex items-center gap-1">
            <span className="h-3 w-3 rounded-sm" style={{ background: r.color }} aria-hidden="true" />{r.label}{heat ? ` (${counts[i]})` : ""}
          </span>
        ))}
      </div>
      <p className="text-xs text-slate-500">Circles show each checkpoint along the corridor at the selected forecast hour. Click one for wind, rain and snow. Counts are checkpoints per level.</p>
    </div>
  );
}
