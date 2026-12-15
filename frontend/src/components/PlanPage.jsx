import { useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import TripForm from "./TripForm";
import MapView from "./MapView";
import HeatmapControls from "./HeatmapControls";
import RecommendationBanner from "./RecommendationBanner";
import RouteComparison from "./RouteComparison";
import CheckpointTable from "./CheckpointTable";
import { ErrorBanner, SampleBanner } from "./ui";
import { fmtDateTime } from "../lib/risk";

export default function PlanPage({ trip, setTrip, health }) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedId, setSelectedId] = useState(null);
  const [mode, setMode] = useState("routes");
  const [hour, setHour] = useState(0);
  const [metric, setMetric] = useState("risk");
  const [heat, setHeat] = useState(null);
  const [heatLoading, setHeatLoading] = useState(false);
  const [heatError, setHeatError] = useState("");
  const cache = useRef(new Map());

  useEffect(() => {
    if (trip) setSelectedId(trip.routes.find((r) => r.is_recommended)?.id ?? trip.routes[0].id);
    setHeat(null); setHour(0);
  }, [trip]);

  useEffect(() => {
    if (mode !== "heatmap" || !trip || !selectedId) return;
    const key = `${trip.id}:${selectedId}`;
    if (cache.current.has(key)) { setHeat(cache.current.get(key)); return; }
    let live = true;
    setHeatLoading(true); setHeatError("");
    api.heatmap(trip.id, selectedId)
      .then((d) => { cache.current.set(key, d); if (live) setHeat(d); })
      .catch((e) => live && setHeatError(e.message))
      .finally(() => live && setHeatLoading(false));
    return () => { live = false; };
  }, [mode, trip, selectedId]);

  const submit = async (body) => {
    setLoading(true); setError("");
    try { setTrip(await api.planTrip(body)); setMode("routes"); }
    catch (e) { setError(e.message); }
    finally { setLoading(false); }
  };

  const selected = trip?.routes.find((r) => r.id === selectedId);
  return (
    <div className="grid gap-4 lg:grid-cols-[340px_1fr]">
      <div className="space-y-4">
        <TripForm onSubmit={submit} loading={loading} />
        <ErrorBanner error={error} />
        {health?.data_source === "sample" && !trip && <SampleBanner source="sample" />}
        {trip && (
          <p className="text-xs text-slate-500">
            {trip.origin.description} → {trip.destination.description} · departs {fmtDateTime(trip.departure_time)} · {trip.load_lbs.toLocaleString()} lb · every {trip.interval_miles} mi
          </p>
        )}
      </div>
      <div className="min-w-0 space-y-4">
        {!trip && !loading && (
          <div className="card p-8 text-center text-slate-600">
            <p className="font-semibold">Enter a trip to compare three routes.</p>
            <p className="mt-1 text-sm">Weather is sampled at each checkpoint for the truck's estimated arrival time, then scored with your load weight.</p>
          </div>
        )}
        {loading && <div className="card animate-pulse p-8 text-center text-slate-500" role="status">Fetching routes and forecasts… long trips can take several seconds.</div>}
        {trip && !loading && (
          <>
            <SampleBanner source={trip.data_source} />
            <RecommendationBanner trip={trip} />
            <div className="flex items-center gap-2" role="tablist" aria-label="Map mode">
              {[["routes", "Routes & checkpoints"], ["heatmap", "Weather heatmap"]].map(([k, name]) => (
                <button key={k} role="tab" aria-selected={mode === k} onClick={() => setMode(k)}
                  className={`btn ${mode === k ? "bg-brand-900 text-white" : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-100"}`}>{name}</button>
              ))}
            </div>
            <MapView trip={trip} selectedId={selectedId} onSelect={setSelectedId} mode={mode} heat={heat} hour={hour} metric={metric} />
            {mode === "heatmap" && (
              <>
                <ErrorBanner error={heatError} />
                <HeatmapControls heat={heat} hour={hour} setHour={setHour} metric={metric} setMetric={setMetric} loading={heatLoading} />
              </>
            )}
            <RouteComparison trip={trip} selectedId={selectedId} onSelect={setSelectedId} />
            {selected && <CheckpointTable route={selected} />}
          </>
        )}
      </div>
    </div>
  );
}
