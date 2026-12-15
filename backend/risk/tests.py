import unittest
from .engine import *
from .recommend import summarize_route, recommend, segment_miles

L = Risk
class Boundaries(unittest.TestCase):
    def test_wind(self):
        for v, e in [(24.9,L.LOW),(25,L.MODERATE),(34.9,L.MODERATE),(35,L.HIGH),
                     (44.9,L.HIGH),(45,L.SEVERE),(54.9,L.SEVERE),(55,L.NO_TRAVEL)]:
            self.assertEqual(wind_level(v), e, v)
    def test_rain(self):
        for v, e in [(0.09,L.LOW),(0.10,L.MODERATE),(0.249,L.MODERATE),(0.25,L.HIGH),
                     (0.5,L.SEVERE),(1.0,L.SEVERE),(1.01,L.NO_TRAVEL)]:
            self.assertEqual(rain_level(v), e, v)
    def test_snow(self):
        for v, e in [(0.49,L.LOW),(0.5,L.MODERATE),(1.0,L.HIGH),(2.0,L.SEVERE),
                     (3.0,L.SEVERE),(3.01,L.NO_TRAVEL)]:
            self.assertEqual(snow_level(v), e, v)

class LoadRules(unittest.TestCase):
    def test_any_load_55(self):
        self.assertEqual(classify_checkpoint(55,0,0,1000)[0], L.NO_TRAVEL)
    def test_45_54_heavy(self):
        self.assertEqual(classify_checkpoint(50,0,0,30001)[0], L.NO_TRAVEL)
        self.assertEqual(classify_checkpoint(50,0,0,30000)[0], L.SEVERE)
    def test_35_44_heavy(self):
        self.assertEqual(classify_checkpoint(40,0,0,40001)[0], L.SEVERE)
        self.assertEqual(classify_checkpoint(40,0,0,40000)[0], L.HIGH)
    def test_load_never_lowers(self):
        self.assertEqual(classify_checkpoint(40,0,3.5,50000)[0], L.NO_TRAVEL)
    def test_worst_factor_wins(self):
        self.assertEqual(classify_checkpoint(10,0.6,0.1,1)[0], L.SEVERE)
    def test_missing_never_fabricated(self):
        self.assertIsNone(classify_checkpoint(None,None,None,1)[0])
        self.assertEqual(classify_checkpoint(None,0.3,None,1)[0], L.HIGH)

def S(rid, dur, risks, dist=100):
    cps = [{"mile": i*dist/len(risks), "risk": r} for i, r in enumerate(risks)]
    return summarize_route(rid, dist, dur, cps)

class Recommend(unittest.TestCase):
    def test_segments_sum(self):
        self.assertAlmostEqual(sum(segment_miles([0,25,50,75,100],100)), 100)
    def test_severe_first(self):
        a = S("A", 100, [L.SEVERE, L.LOW]); b = S("B", 300, [L.HIGH, L.HIGH])
        self.assertEqual(recommend([a,b])["recommended"], "B")
    def test_high_second(self):
        a = S("A", 100, [L.HIGH, L.LOW]); b = S("B", 90, [L.HIGH, L.HIGH])
        self.assertEqual(recommend([a,b])["recommended"], "A")
    def test_avg_third(self):
        a = S("A", 100, [L.MODERATE, L.MODERATE]); b = S("B", 90, [L.LOW, L.LOW, L.MODERATE, L.MODERATE])
        self.assertEqual(recommend([a,b])["recommended"], "B")
    def test_time_last(self):
        a = S("A", 120, [L.LOW]*4); b = S("B", 100, [L.LOW]*4)
        self.assertEqual(recommend([a,b])["recommended"], "B")
    def test_no_travel_never_safe(self):
        a = S("A", 50, [L.NO_TRAVEL, L.LOW]); b = S("B", 500, [L.SEVERE, L.SEVERE])
        r = recommend([a,b]); self.assertEqual(r["recommended"], "B"); self.assertTrue(r["safe"])
        r = recommend([a, S("C", 60, [L.NO_TRAVEL])]); self.assertFalse(r["safe"])
    def test_unknown_excluded(self):
        s = S("A", 10, [L.LOW, None]); self.assertEqual(s["average_risk"], 0)
        self.assertGreater(s["unknown_miles"], 0)
        self.assertIsNone(S("B", 10, [None])["average_risk"])

if __name__ == "__main__":
    unittest.main()
