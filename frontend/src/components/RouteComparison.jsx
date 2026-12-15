import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ROUTE_COLORS, RISK, UNKNOWN, arrival, avgLabel, fmtDateTime, fmtDuration, fmtMiles } from "../lib/risk";

const SERIES = [["low_miles", 0], ["moderate_miles", 1], ["high_miles", 2], ["severe_miles", 3], ["no_travel_miles", 4]];

export default function RouteComparison({ trip, selectedId, onSelect }) {
  const data = trip.routes.map((r) => ({ name: r.label, ...Object.fromEntries(SERIES.map(([k]) => [k, r[k]])), unknown_miles: r.unknown_miles }));
  return (
    <section aria-label="Route comparison" className="card p-4">
      <h2 className="mb-3 text-lg font-bold">Route comparison</h2>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[720px] text-sm">
          <caption className="sr-only">Routes ranked by severe miles, high miles, average risk, then travel time</caption>
          <thead className="text-left text-xs uppercase tracking-wide text-slate-500">
            <tr>{["Route", "Rank", "Distance", "Duration", "Arrival", "Severe mi", "High mi", "Avg risk", "Flags"].map((h) => <th key={h} scope="col" className="px-2 py-2">{h}</th>)}</tr>
          </thead>
          <tbody>
            {[...trip.routes].sort((a, b) => a.rank - b.rank).map((r) => (
              <tr key={r.id} className={`border-t border-slate-100 ${r.id === selectedId ? "bg-brand-50" : ""}`}>
                <th scope="row" className="px-2 py-2 text-left">
                  <button className="inline-flex items-center gap-2 font-semibold hover:underline" onClick={() => onSelect(r.id)} aria-pressed={r.id === selectedId}>
                    <span className="h-3 w-3 rounded-full" style={{ background: ROUTE_COLORS[r.index % 3] }} aria-hidden="true" />{r.label}{r.is_recommended && " ★"}
                  </button>
                </th>
                <td className="px-2 py-2">#{r.rank}</td>
                <td className="px-2 py-2">{fmtMiles(r.distance_miles)}</td>
                <td className="px-2 py-2">{fmtDuration(r.duration_min)}</td>
                <td className="px-2 py-2">{fmtDateTime(arrival(trip, r))}</td>
                <td className="px-2 py-2">{r.severe_miles}</td>
                <td className="px-2 py-2">{r.high_miles}</td>
                <td className="px-2 py-2">{avgLabel(r.average_risk)}</td>
                <td className="px-2 py-2 text-xs">
                  {r.has_no_travel && <span className="mr-1 rounded bg-purple-800 px-1.5 py-0.5 font-semibold text-white">No Travel {r.no_travel_miles} mi</span>}
                  {r.unknown_miles > 0 && <span className="rounded bg-slate-200 px-1.5 py-0.5">{r.unknown_miles} mi no forecast</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h3 className="mb-1 mt-5 text-sm font-semibold">Miles by risk level</h3>
      <div className="h-48" role="img" aria-label="Stacked bar chart of miles at each risk level for each route">
        <ResponsiveContainer>
          <BarChart data={data} layout="vertical" margin={{ left: 8, right: 16 }}>
            <CartesianGrid strokeDasharray="3 3" horizontal={false} />
            <XAxis type="number" unit=" mi" /><YAxis type="category" dataKey="name" width={70} />
            <Tooltip /><Legend />
            {SERIES.map(([k, lvl]) => <Bar key={k} dataKey={k} name={RISK[lvl].label} stackId="a" fill={RISK[lvl].color} isAnimationActive={false} />)}
            <Bar dataKey="unknown_miles" name={UNKNOWN.label} stackId="a" fill={UNKNOWN.color} isAnimationActive={false} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
