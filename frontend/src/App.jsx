import { useCallback, useEffect, useState } from "react";
import { api } from "./lib/api";
import Dashboard from "./components/Dashboard";
import History from "./components/History";
import PlanPage from "./components/PlanPage";
import { ErrorBanner } from "./components/ui";

const NAV = [["dashboard", "Dashboard"], ["plan", "Plan trip"], ["history", "History"]];

export default function App() {
  const [view, setView] = useState("dashboard");
  const [trips, setTrips] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [trip, setTrip] = useState(null);
  const [health, setHealth] = useState(null);
  const [openError, setOpenError] = useState("");

  const reload = useCallback(async () => {
    setLoading(true); setError("");
    try { setTrips((await api.listTrips()).results); } catch (e) { setError(e.message); } finally { setLoading(false); }
  }, []);

  useEffect(() => { reload(); api.health().then(setHealth).catch(() => {}); }, [reload]);

  const setNewTrip = (t) => { setTrip(t); reload(); };
  const openTrip = async (id) => {
    setOpenError("");
    try { setTrip(await api.getTrip(id)); setView("plan"); } catch (e) { setOpenError(e.message); }
  };

  return (
    <div className="min-h-screen">
      <header className="bg-brand-900 text-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div className="text-lg font-bold">🚛 Weather-Aware Truck Routing</div>
          <nav aria-label="Main" className="flex gap-1">
            {NAV.map(([k, name]) => (
              <button key={k} onClick={() => setView(k)} aria-current={view === k ? "page" : undefined}
                className={`rounded-lg px-3 py-1.5 text-sm font-semibold focus-visible:outline focus-visible:outline-2 focus-visible:outline-white ${view === k ? "bg-white text-brand-900" : "text-white/90 hover:bg-white/10"}`}>{name}</button>
            ))}
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-7xl space-y-4 px-4 py-6">
        <ErrorBanner error={openError} />
        {view === "dashboard" && <Dashboard {...{ trips, loading, error, reload, health, openTrip }} goPlan={() => setView("plan")} />}
        {view === "plan" && <PlanPage trip={trip} setTrip={setNewTrip} health={health} />}
        {view === "history" && <History {...{ trips, loading, error, reload, openTrip }} />}
      </main>
    </div>
  );
}
