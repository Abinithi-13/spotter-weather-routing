import { useEffect, useRef, useState } from "react";
import { loadGoogleMaps } from "../lib/maps";
import { ROUTE_COLORS, fmtDateTime, fmtDuration, fmtMiles, riskInfo, arrival } from "../lib/risk";
import { Spinner } from "./ui";

const METRIC_COL = { risk: 3, wind: 4, rain: 5, snow: 6 };
const row = (k, v) => { const d = document.createElement("div"); const b = document.createElement("strong"); b.textContent = k + ": "; d.append(b, document.createTextNode(v)); return d; };

function checkpointContent(c, route) {
  const el = document.createElement("div");
  el.style.cssText = "font:13px system-ui;line-height:1.5;min-width:190px";
  const h = document.createElement("div");
  h.style.cssText = "font-weight:700;margin-bottom:2px";
  h.textContent = `${route.label} · mile ${c.mile}`;
  el.append(h, row("ETA", fmtDateTime(c.eta)));
  if (c.weather_available) {
    el.append(row("Risk", c.risk_label), row("Wind", `${c.wind_mph} mph`), row("Rain", `${c.rain_in_hr.toFixed(2)} in/hr`), row("Snow", `${c.snow_in_hr.toFixed(2)} in/hr`));
  } else el.append(row("Weather", c.unavailable_reason || "unavailable"));
  return el;
}

function heatContent(p, hour, forecastBase) {
  const el = document.createElement("div");
  el.style.cssText = "font:13px system-ui;line-height:1.5;min-width:180px";
  const t = new Date(new Date(forecastBase).getTime() + hour * 3600000);
  const h = document.createElement("div");
  h.style.cssText = "font-weight:700";
  h.textContent = `Mile ${p.mile} · ${t.toLocaleString([], { weekday: "short", hour: "numeric" })}`;
  el.append(h);
  const v = p.hours?.[hour];
  if (!v) el.append(row("Forecast", "not available for this hour"));
  else el.append(row("Risk", riskInfo(v[3]).label), row("Wind", `${v[0]} mph`), row("Rain", `${v[1].toFixed(2)} in/hr`), row("Snow", `${v[2].toFixed(2)} in/hr`));
  return el;
}

export default function MapView({ trip, selectedId, onSelect, mode, heat, hour, metric }) {
  const box = useRef(null);
  const ref = useRef({ map: null, lines: [], markers: [], circles: [], info: null });
  const [state, setState] = useState({ ready: false, error: "" });

  useEffect(() => {
    let cancelled = false;
    loadGoogleMaps().then((maps) => {
      if (cancelled || ref.current.map) return;
      ref.current.map = new maps.Map(box.current, {
        center: { lat: 39.5, lng: -98.35 }, zoom: 4, mapTypeControl: false, streetViewControl: false, fullscreenControl: true, gestureHandling: "greedy",
      });
      ref.current.info = new maps.InfoWindow();
      setState({ ready: true, error: "" });
    }).catch((e) => !cancelled && setState({ ready: false, error: e.message }));
    return () => { cancelled = true; };
  }, []);

  // Route polylines + origin/destination (rebuilt only when the trip changes)
  useEffect(() => {
    const r = ref.current;
    if (!state.ready || !trip) return;
    const gm = google.maps;
    r.lines.forEach((l) => l.line.setMap(null)); r.endpoints?.forEach((m) => m.setMap(null));
    const bounds = new gm.LatLngBounds();
    r.lines = trip.routes.map((route) => {
      const path = gm.geometry.encoding.decodePath(route.polyline);
      path.forEach((p) => bounds.extend(p));
      const line = new gm.Polyline({ path, map: r.map, strokeColor: ROUTE_COLORS[route.index % 3] });
      line.addListener("click", () => onSelect(route.id));
      return { id: route.id, index: route.index, line };
    });
    r.endpoints = [["A", trip.origin], ["B", trip.destination]].map(([label, p]) =>
      new gm.Marker({ position: p, map: r.map, label: { text: label, color: "#fff", fontWeight: "700" }, title: p.description, zIndex: 50 }));
    r.map.fitBounds(bounds, 48);
  }, [state.ready, trip]); // eslint-disable-line

  // Highlight selected / recommended route
  useEffect(() => {
    const r = ref.current;
    if (!state.ready || !trip) return;
    r.lines.forEach(({ id, line }) => {
      const route = trip.routes.find((x) => x.id === id);
      const sel = id === selectedId;
      line.setOptions({ strokeWeight: sel ? 8 : route.is_recommended ? 6 : 4, strokeOpacity: sel ? 1 : 0.55, zIndex: sel ? 20 : route.is_recommended ? 10 : 1 });
    });
  }, [state.ready, trip, selectedId]);

  // Checkpoint markers for the selected route
  useEffect(() => {
    const r = ref.current;
    if (!state.ready || !trip) return;
    const gm = google.maps;
    r.markers.forEach((m) => m.setMap(null));
    r.markers = [];
    if (mode !== "routes") return;
    const route = trip.routes.find((x) => x.id === selectedId);
    if (!route) return;
    r.markers = route.checkpoints.map((c) => {
      const info = riskInfo(c.risk);
      const m = new gm.Marker({
        position: c, map: r.map, title: `Mile ${c.mile}: ${info.label}`, zIndex: 30,
        icon: { path: gm.SymbolPath.CIRCLE, scale: c.risk === 4 ? 10 : 8, fillColor: info.color, fillOpacity: 1, strokeColor: "#fff", strokeWeight: 2 },
      });
      m.addListener("click", () => { r.info.setContent(checkpointContent(c, route)); r.info.open({ map: r.map, anchor: m }); });
      return m;
    });
  }, [state.ready, trip, selectedId, mode]);

  // Heat circles: created once per dataset, only recoloured on slider/metric changes
  useEffect(() => {
    const r = ref.current;
    if (!state.ready) return;
    const gm = google.maps;
    r.circles.forEach((c) => c.setMap(null));
    r.circles = [];
    if (mode !== "heatmap" || !heat) return;
    const radius = Math.max(heat.interval_miles * 1609.34 * 0.62, 6000);
    r.circles = heat.points.map((p) => {
      const c = new gm.Circle({ center: p, radius, map: r.map, strokeWeight: 0, fillOpacity: 0.4, zIndex: 5, clickable: true });
      c.addListener("click", () => { r.info.setContent(heatContent(p, r.hour ?? 0, heat.forecast_base)); r.info.setPosition(p); r.info.open({ map: r.map }); });
      return c;
    });
  }, [state.ready, mode, heat]);

  useEffect(() => {
    const r = ref.current;
    r.hour = hour;
    if (!heat || !r.circles.length) return;
    const col = METRIC_COL[metric];
    const id = requestAnimationFrame(() => {
      r.circles.forEach((c, i) => {
        const v = heat.points[i].hours?.[hour];
        c.setOptions({ fillColor: riskInfo(v ? v[col] : null).color, fillOpacity: v ? 0.42 : 0.18 });
      });
    });
    return () => cancelAnimationFrame(id);
  }, [heat, hour, metric, mode, state.ready]);

  return (
    <div className="relative h-[520px] overflow-hidden rounded-xl border border-slate-200 bg-slate-100">
      <div ref={box} className="h-full w-full" role="application" aria-label="Interactive route map" />
      {!state.ready && (
        <div className="absolute inset-0 flex items-center justify-center bg-slate-100 p-6 text-center">
          {state.error
            ? <div className="max-w-sm text-sm text-slate-700"><p className="font-semibold">Map unavailable</p><p className="mt-1">{state.error}</p><p className="mt-2 text-slate-500">Route, risk and checkpoint details are still available in the tables below.</p></div>
            : <Spinner label="Loading map…" />}
        </div>
      )}
      {state.ready && trip && (
        <div className="pointer-events-none absolute bottom-3 left-3 flex flex-wrap gap-2 text-xs">
          {trip.routes.map((r) => (
            <span key={r.id} className="rounded-md bg-white/95 px-2 py-1 shadow">
              <span className="mr-1 inline-block h-2 w-4 rounded-sm align-middle" style={{ background: ROUTE_COLORS[r.index % 3] }} />
              {r.label}{r.is_recommended ? " ★" : ""}: {fmtMiles(r.distance_miles)} · {fmtDuration(r.duration_min)} · ETA {fmtDateTime(arrival(trip, r))}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
