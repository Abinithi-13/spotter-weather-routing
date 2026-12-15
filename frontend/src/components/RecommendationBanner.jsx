import { fmtDuration, fmtMiles } from "../lib/risk";

export default function RecommendationBanner({ trip }) {
  const rec = trip.recommendation;
  const best = trip.routes.find((r) => r.is_recommended);
  const safe = rec.safe;
  const tone = safe ? "border-emerald-300 bg-emerald-50 text-emerald-900" : "border-red-300 bg-red-50 text-red-900";
  return (
    <section aria-label="Route recommendation" className={`rounded-xl border p-4 ${tone}`}>
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="text-lg font-bold">{safe ? `Recommended: ${best.label}` : `⚠ No safe route: least-bad option is ${best.label}`}</h2>
        {best.has_no_travel && <span className="rounded-full bg-purple-800 px-2 py-0.5 text-xs font-semibold text-white">Contains No Travel conditions</span>}
      </div>
      <p className="mt-1 text-sm">{rec.reason}</p>
      <p className="mt-1 text-sm">{fmtMiles(best.distance_miles)} · {fmtDuration(best.duration_min)} · {best.severe_miles} mi Severe · {best.high_miles} mi High</p>
      {[...rec.warnings, ...trip.notes].map((w) => <p key={w} className="mt-1 text-sm">• {w}</p>)}
    </section>
  );
}
