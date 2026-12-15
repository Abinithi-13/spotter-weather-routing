import { api } from "../lib/api";
import { fmtDateTime, fmtDuration, fmtMiles } from "../lib/risk";
import { ErrorBanner, Spinner } from "./ui";

export default function History({ trips, loading, error, reload, openTrip }) {
  const remove = async (t) => {
    if (!window.confirm(`Delete trip #${t.id}?`)) return;
    try { await api.deleteTrip(t.id); } finally { reload(); }
  };
  if (loading) return <Spinner label="Loading history…" />;
  return (
    <section className="card p-4" aria-label="Trip history">
      <h2 className="mb-3 text-lg font-bold">Trip history</h2>
      <ErrorBanner error={error} onRetry={reload} />
      {trips.length === 0 ? <p className="text-sm text-slate-600">Planned trips appear here.</p> : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] text-sm">
            <thead className="text-left text-xs uppercase tracking-wide text-slate-500">
              <tr>{["#", "Trip", "Departure", "Load", "Recommended", "Status", ""].map((h) => <th key={h} scope="col" className="px-2 py-2">{h}</th>)}</tr>
            </thead>
            <tbody>
              {trips.map((t) => (
                <tr key={t.id} className="border-t border-slate-100">
                  <td className="px-2 py-2">{t.id}</td>
                  <td className="px-2 py-2">{t.origin.description} → {t.destination.description}{t.data_source === "sample" && <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-xs text-amber-900">sample</span>}</td>
                  <td className="px-2 py-2">{fmtDateTime(t.departure_time)}</td>
                  <td className="px-2 py-2">{t.load_lbs.toLocaleString()} lb</td>
                  <td className="px-2 py-2">{t.recommended ? `${t.recommended.label} · ${fmtMiles(t.recommended.distance_miles)} · ${fmtDuration(t.recommended.duration_min)}` : "—"}</td>
                  <td className="px-2 py-2"><span className={t.recommendation.safe ? "text-emerald-700" : "font-semibold text-red-700"}>{t.recommendation.safe ? "Safe pick" : "Flagged"}</span></td>
                  <td className="whitespace-nowrap px-2 py-2 text-right">
                    <button className="btn-ghost mr-2 px-3 py-1" onClick={() => openTrip(t.id)}>Open</button>
                    <button className="btn-ghost px-3 py-1 text-red-700" onClick={() => remove(t)} aria-label={`Delete trip ${t.id}`}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
