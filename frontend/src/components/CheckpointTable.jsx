import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fmtDateTime, RISK } from "../lib/risk";
import { RiskBadge } from "./ui";

export default function CheckpointTable({ route }) {
  const chart = route.checkpoints.map((c) => ({ mile: c.mile, risk: c.risk, wind: c.wind_mph }));
  return (
    <section aria-label="Checkpoint weather" className="card p-4">
      <h2 className="mb-1 text-lg font-bold">{route.label}: checkpoint weather at estimated arrival</h2>
      <div className="h-40" role="img" aria-label="Line chart of risk level by mile">
        <ResponsiveContainer>
          <LineChart data={chart} margin={{ left: 0, right: 12, top: 8 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="mile" unit=" mi" /><YAxis domain={[0, 4]} ticks={[0, 1, 2, 3, 4]} tickFormatter={(v) => RISK[v].label} width={80} />
            <Tooltip formatter={(v, n) => (n === "risk" && v != null ? RISK[v].label : v)} />
            <Line type="stepAfter" dataKey="risk" stroke="#1d4ed8" dot={{ r: 3 }} connectNulls={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <div className="mt-2 max-h-72 overflow-auto">
        <table className="w-full min-w-[640px] text-sm">
          <thead className="sticky top-0 bg-white text-left text-xs uppercase tracking-wide text-slate-500">
            <tr>{["Mile", "ETA", "Risk", "Wind mph", "Rain in/hr", "Snow in/hr"].map((h) => <th key={h} scope="col" className="px-2 py-2">{h}</th>)}</tr>
          </thead>
          <tbody>
            {route.checkpoints.map((c) => (
              <tr key={c.seq} className="border-t border-slate-100">
                <td className="px-2 py-1.5">{c.mile}</td><td className="px-2 py-1.5">{fmtDateTime(c.eta)}</td>
                <td className="px-2 py-1.5"><RiskBadge level={c.risk} /></td>
                {c.weather_available
                  ? <><td className="px-2 py-1.5">{c.wind_mph}</td><td className="px-2 py-1.5">{c.rain_in_hr.toFixed(2)}</td><td className="px-2 py-1.5">{c.snow_in_hr.toFixed(2)}</td></>
                  : <td colSpan={3} className="px-2 py-1.5 text-xs text-slate-500">{c.unavailable_reason}</td>}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
