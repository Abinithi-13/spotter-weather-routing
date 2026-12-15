"""Run:  python -m risk.check_rules      (from the backend folder; no database needed)

Checks every threshold boundary, the load rules and the route-recommendation order
against the assessment PDF, and prints PASS / FAIL for each line.
"""
from .engine import RISK_LABELS, Risk as R, classify_checkpoint
from .recommend import recommend, summarize_route

L, M, H, S_, N = R.LOW, R.MODERATE, R.HIGH, R.SEVERE, R.NO_TRAVEL
results = []


def check(name, got, expected):
    ok = got == expected
    results.append(ok)
    name_of = lambda v: RISK_LABELS[int(v)] if isinstance(v, int) and not isinstance(v, bool) else v
    print(f"{'PASS' if ok else 'FAIL'}  {name:<46} got={name_of(got)!s:<10} expected={name_of(expected)}")


def level(wind=0, rain=0, snow=0, load=1000):
    return classify_checkpoint(wind, rain, snow, load)[0]


print("\n--- WIND (load 1,000 lb) ---")
for v, e in [(24.9, L), (25, M), (34.9, M), (35, H), (44.9, H), (45, S_), (54.9, S_), (55, N)]:
    check(f"wind {v} mph", level(wind=v), e)

print("\n--- RAIN ---")
for v, e in [(0.09, L), (0.10, M), (0.249, M), (0.25, H), (0.499, H), (0.50, S_), (1.00, S_), (1.01, N)]:
    check(f"rain {v} in/hr", level(rain=v), e)

print("\n--- SNOW ---")
for v, e in [(0.49, L), (0.5, M), (0.99, M), (1.0, H), (1.99, H), (2.0, S_), (3.0, S_), (3.01, N)]:
    check(f"snow {v} in/hr", level(snow=v), e)

print("\n--- LOAD RULES ---")
check("wind 55, load 1,000 (any load)", level(wind=55, load=1000), N)
check("wind 50, load 30,000", level(wind=50, load=30000), S_)
check("wind 50, load 30,001", level(wind=50, load=30001), N)
check("wind 40, load 40,000", level(wind=40, load=40000), H)
check("wind 40, load 40,001", level(wind=40, load=40001), S_)
check("wind 30, load 90,000 (rule not applicable)", level(wind=30, load=90000), M)
check("wind 10, rain 0.6, snow 0.1 (worst wins)", level(10, 0.6, 0.1), S_)
check("wind 40, snow 3.5, load 50,000 (never lowers)", level(40, 0, 3.5, 50000), N)

print("\n--- MISSING DATA (never fabricated) ---")
check("all values missing -> unknown (None)", classify_checkpoint(None, None, None, 1000)[0], None)
check("only rain 0.3 known -> High", classify_checkpoint(None, 0.3, None, 1000)[0], H)


def route(rid, minutes, risks, miles=100):
    cps = [{"mile": i * miles / len(risks), "risk": r} for i, r in enumerate(risks)]
    return summarize_route(rid, miles, minutes, cps)


def best(*routes):
    return recommend(list(routes))


print("\n--- RECOMMENDATION ORDER ---")
check("1. fewer Severe beats faster",
      best(route("A", 100, [S_, L, L, L]), route("B", 300, [H, H, L, L]))["recommended"], "B")
check("2. equal Severe -> fewer High wins",
      best(route("A", 100, [H, L, L, L]), route("B", 90, [H, H, L, L]))["recommended"], "A")
check("3. equal High -> lower average risk wins",
      best(route("A", 100, [M, M, M, M]), route("B", 100, [L, L, M, M]))["recommended"], "B")
check("4. all equal -> shortest time wins",
      best(route("A", 120, [L] * 4), route("B", 100, [L] * 4))["recommended"], "B")
r = best(route("A", 50, [N, L, L, L]), route("B", 500, [S_, S_, S_, S_]))
check("5. No Travel route loses to a Severe route", r["recommended"], "B")
check("6. that pick is marked safe", r["safe"], True)
r = best(route("A", 50, [N, L]), route("B", 60, [N, N]))
check("7. all routes No Travel -> NOT safe", r["safe"], False)
check("8. unknown miles excluded from average", route("A", 10, [L, None])["average_risk"], 0)

passed = sum(results)
print(f"\n{passed}/{len(results)} checks passed" + ("  ✔ all good" if passed == len(results) else "  ✖ SOMETHING IS WRONG"))
