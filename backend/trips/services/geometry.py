import math
from bisect import bisect_right

EARTH_RADIUS_MI = 3958.7613


def haversine_miles(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_MI * math.asin(math.sqrt(a))


def decode_polyline(encoded, precision=5):
    coords, index, lat, lng, factor = [], 0, 0, 0, 10 ** precision
    while index < len(encoded):
        deltas = []
        for _ in range(2):
            shift = result = 0
            while True:
                b = ord(encoded[index]) - 63
                index += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            deltas.append(~(result >> 1) if result & 1 else result >> 1)
        lat += deltas[0]
        lng += deltas[1]
        coords.append((lat / factor, lng / factor))
    return coords


def encode_polyline(points, precision=5):
    factor, out, plat, plng = 10 ** precision, [], 0, 0
    for lat, lng in points:
        ilat, ilng = int(round(lat * factor)), int(round(lng * factor))
        for d in (ilat - plat, ilng - plng):
            v = ~(d << 1) if d < 0 else d << 1
            while v >= 0x20:
                out.append(chr((0x20 | (v & 0x1F)) + 63))
                v >>= 5
            out.append(chr(v + 63))
        plat, plng = ilat, ilng
    return "".join(out)


def cumulative_miles(points):
    cum = [0.0]
    for a, b in zip(points, points[1:]):
        cum.append(cum[-1] + haversine_miles(a[0], a[1], b[0], b[1]))
    return cum


def point_at(points, cum, mile):
    if mile <= 0:
        return points[0]
    if mile >= cum[-1]:
        return points[-1]
    i = bisect_right(cum, mile)
    seg = cum[i] - cum[i - 1]
    t = (mile - cum[i - 1]) / seg if seg > 0 else 0.0
    (la, lo), (lb, lb2) = points[i - 1], points[i]
    return (la + (lb - la) * t, lo + (lb2 - lo) * t)


def checkpoint_miles(total, interval):
    """0, interval, 2*interval ... and always the final mile (no near-duplicate end)."""
    marks, m = [], 0.0
    while m < total - 1e-9:
        marks.append(round(m, 3))
        m += interval
    if len(marks) > 1 and total - marks[-1] < 0.5:
        marks[-1] = round(total, 3)
    else:
        marks.append(round(total, 3))
    return marks


def routes_similar(a, b, tolerance_miles=1.5, samples=25):
    """Two routes are duplicates if they stay within tolerance at evenly spaced fractions."""
    ca, cb = cumulative_miles(a), cumulative_miles(b)
    for k in range(samples + 1):
        f = k / samples
        pa, pb = point_at(a, ca, ca[-1] * f), point_at(b, cb, cb[-1] * f)
        if haversine_miles(pa[0], pa[1], pb[0], pb[1]) > tolerance_miles:
            return False
    return True
