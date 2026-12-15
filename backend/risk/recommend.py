"""Route summarising and recommendation.

Aggregation (documented, deterministic):
* Each checkpoint covers the miles between the midpoints to its neighbours
  (first starts at mile 0, last ends at route end), so mile totals sum to the
  route distance.
* Checkpoints with unknown weather (None) add to `unknown_miles` and are
  excluded from the average risk (never treated as Low).
* average_risk = mile-weighted mean of the Risk ordinal (0-4) over known miles.
* Routes containing No Travel are never 'safe': they sort after all routes
  without No Travel, and are flagged.
Priority (assessment order): severe miles, high miles, average risk, duration.
"""
from .engine import Risk


def segment_miles(miles_marks, total_miles):
    out = []
    for i, m in enumerate(miles_marks):
        start = 0.0 if i == 0 else (miles_marks[i - 1] + m) / 2
        end = total_miles if i == len(miles_marks) - 1 else (m + miles_marks[i + 1]) / 2
        out.append(max(end - start, 0.0))
    return out


def summarize_route(route_id, distance_miles, duration_min, checkpoints):
    """checkpoints: list of {'mile': float, 'risk': Risk|None}"""
    segs = segment_miles([c["mile"] for c in checkpoints], distance_miles)
    miles = {r: 0.0 for r in Risk}
    unknown = 0.0
    for c, s in zip(checkpoints, segs):
        if c["risk"] is None:
            unknown += s
        else:
            miles[Risk(c["risk"])] += s
    known = sum(miles.values())
    avg = sum(int(r) * m for r, m in miles.items()) / known if known else None
    return {
        "route_id": route_id,
        "distance_miles": distance_miles,
        "duration_min": duration_min,
        "low_miles": miles[Risk.LOW], "moderate_miles": miles[Risk.MODERATE],
        "high_miles": miles[Risk.HIGH], "severe_miles": miles[Risk.SEVERE],
        "no_travel_miles": miles[Risk.NO_TRAVEL],
        "unknown_miles": unknown,
        "average_risk": avg,
        "has_no_travel": miles[Risk.NO_TRAVEL] > 0 or any(
            c["risk"] == Risk.NO_TRAVEL for c in checkpoints),
    }


def _key(s):
    avg = s["average_risk"] if s["average_risk"] is not None else float("inf")
    return (s["has_no_travel"], s["severe_miles"], s["high_miles"], avg,
            s["duration_min"], s["route_id"])


def recommend(summaries):
    ranked = sorted(summaries, key=_key)
    best = ranked[0]
    warnings = []
    if best["has_no_travel"]:
        warnings.append("All routes contain No Travel conditions; none is safe.")
        return {"recommended": best["route_id"], "safe": False,
                "reason": "Least-bad option; it still contains No Travel conditions.",
                "warnings": warnings, "ranking": [s["route_id"] for s in ranked]}
    reason = "Selected by priority: severe miles, high miles, average risk, travel time."
    if len(ranked) > 1:
        r = ranked[1]
        for name, label in (("severe_miles", "fewer Severe miles"),
                            ("high_miles", "fewer High miles"),
                            ("average_risk", "lower average risk"),
                            ("duration_min", "a shorter travel time")):
            if best[name] != r[name]:
                reason = f"Route {best['route_id']} has {label} than the next best route."
                break
        else:
            reason = "Routes tied on every criterion; lowest route id chosen."
    if best["unknown_miles"] > 0:
        warnings.append(f"{best['unknown_miles']:.0f} mi lack forecast data and are excluded from risk.")
    return {"recommended": best["route_id"], "safe": True, "reason": reason,
            "warnings": warnings, "ranking": [s["route_id"] for s in ranked]}
