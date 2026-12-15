import { useState } from "react";
import PlaceInput from "./PlaceInput";

const localInput = (d) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
const nextHour = () => { const d = new Date(); d.setMinutes(0, 0, 0); d.setHours(d.getHours() + 1); return localInput(d); };

export default function TripForm({ onSubmit, loading }) {
  const [origin, setOrigin] = useState(null);
  const [destination, setDestination] = useState(null);
  const [departure, setDeparture] = useState(nextHour);
  const [load, setLoad] = useState(42000);
  const [interval, setInterval_] = useState(25);
  const [error, setError] = useState("");

  const submit = (e) => {
    e.preventDefault();
    if (!origin || !destination) return setError("Choose both locations from the suggestion list.");
    if (!departure) return setError("Enter a departure date and time.");
    if (!(load >= 1 && load <= 150000)) return setError("Load weight must be between 1 and 150,000 lb.");
    setError("");
    onSubmit({
      origin, destination, departure_time: new Date(departure).toISOString(),
      load_lbs: Number(load), interval_miles: Number(interval),
    });
  };

  return (
    <form onSubmit={submit} className="card space-y-4 p-4" aria-label="Trip planning form" noValidate>
      <h2 className="text-lg font-bold">Plan a trip</h2>
      <PlaceInput label="Origin" value={origin} onChange={setOrigin} placeholder="e.g. Chicago, IL" />
      <PlaceInput label="Destination" value={destination} onChange={setDestination} placeholder="e.g. Denver, CO" />
      <div>
        <label htmlFor="dep" className="label">Departure (your local time)</label>
        <input id="dep" type="datetime-local" className="input" value={departure} onChange={(e) => setDeparture(e.target.value)} required />
      </div>
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label htmlFor="load" className="label">Load weight (lb)</label>
          <input id="load" type="number" min="1" max="150000" step="100" className="input" value={load} onChange={(e) => setLoad(e.target.value)} required />
        </div>
        <div>
          <label htmlFor="interval" className="label">Checkpoint every</label>
          <select id="interval" className="input" value={interval} onChange={(e) => setInterval_(e.target.value)}>
            {[10, 25, 50].map((v) => <option key={v} value={v}>{v} miles</option>)}
          </select>
        </div>
      </div>
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      <button className="btn-primary w-full" disabled={loading}>{loading ? "Analysing routes & weather…" : "Find safest route"}</button>
    </form>
  );
}
