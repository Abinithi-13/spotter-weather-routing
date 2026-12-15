import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { RISK, fmtDateTime, fmtDuration, fmtMiles } from "../lib/risk";
import { ErrorBanner, SampleBanner, Spinner, Stat } from "./ui";

export default function Dashboard({ trips, loading, error, reload, health, openTrip, goPlan }) {
  if (loading) return <Spinner label="Loading dashboard…" />;
  const flagged = trips.filter((t) => t.recommendation.safe === false).length;
  const withRec = trips.filter((t) => t.recommended);
  const avgSevere = withRec.length ? withRec.reduce((s, t) => s + t.recommended.severe_miles, 0) / withRec.length : 0;
  const chart = [...withRec].slice(0, 8).reverse().map((t) => ({
    name: `#${t.id}`, moderate: t.recommended.moderate_miles, high: t.recommended.high_miles,
    severe: t.recommended.severe_miles, no_travel: t.recommended.no_travel_miles,
  }));
  return (
    <div className="space-y-4">
      <ErrorBanner error={error} onRetry={reload} />
      <SampleBanner source={health?.data_source} />
      {health && health.data_source === "live" && (!health.routing_configured || !health.weather_configured) && (
        <ErrorBanner error="Server API keys are not configured (Google and/or OpenWeather). Add them to backend/.env or enable USE_SAMPLE_DATA for a demo." />
      )}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Trips planned" value={trips.length} />
        <Stat label="No safe route" value={flagged} sub="all routes had No Travel / no data" />
        <Stat label="Avg severe miles" value={avgSevere.toFixed(1)} sub="on recommended routes" />
        <Stat label="Latest trip" value={trips[0] ? fmtMiles(trips[0].recommended?.distance_miles ?? 0) : "—"} sub={trips[0] ? `${trips[0].origin.description.split(",")[0]} → ${trips[0].destination.description.split(",")[0]}` : "No trips yet"} />
      </div>
      {trips.length === 0 ? (
        <div className="card p-8 text-center">
          <p className="font-semibold">No trips yet</p>
          <button className="btn-primary mt-3" onClick={goPlan}>Plan your first trip</button>
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          <section className="card p-4" aria-label="Risk miles on recent recommended routes">
            <h2 className="mb-2 text-lg font-bold">Risk miles on recommended routes</h2>
            <div className="h-60" role="img" aria-label="Stacked bar chart of risk miles for recent trips">
              <ResponsiveContainer>
                <BarChart data={chart}>
                  <CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="name" /><YAxis unit=" mi" /><Tooltip /><Legend />
                  <Bar dataKey="moderate" name="Moderate" stackId="a" fill={RISK[1].color} isAnimationActive={false} />
                  <Bar dataKey="high" name="High" stackId="a" fill={RISK[2].color} isAnimationActive={false} />
                  <Bar dataKey="severe" name="Severe" stackId="a" fill={RISK[3].color} isAnimationActive={false} />
                  <Bar dataKey="no_travel" name="No Travel" stackId="a" fill={RISK[4].color} isAnimationActive={false} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>
          <section className="card p-4" aria-label="Recent trips">
            <h2 className="mb-2 text-lg font-bold">Recent trips</h2>
            <ul className="divide-y divide-slate-100">
              {trips.slice(0, 5).map((t) => (
                <li key={t.id}>
                  <button className="flex w-full items-center justify-between gap-3 py-2 text-left hover:bg-slate-50" onClick={() => openTrip(t.id)}>
                    <span><span className="block text-sm font-semibold">{t.origin.description} → {t.destination.description}</span>
                      <span className="text-xs text-slate-500">{fmtDateTime(t.departure_time)}{t.recommended && ` · ${t.recommended.label} · ${fmtDuration(t.recommended.duration_min)}`}</span></span>
                    <span className={`shrink-0 rounded-full px-2 py-0.5 text-xs font-semibold ${t.recommendation.safe ? "bg-emerald-100 text-emerald-800" : "bg-red-100 text-red-800"}`}>{t.recommendation.safe ? "Safe pick" : "Flagged"}</span>
                  </button>
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </div>
  );
}
