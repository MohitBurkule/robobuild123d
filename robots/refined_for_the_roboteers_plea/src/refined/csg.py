"""Shapes written as JSON (the spec's own cut trees), and the 2D outlines of gears and traced edges."""
import math

from .params import BACKLASH, MOD, PA


def place(s, at=(0, 0, 0), rot=(0, 0, 0)):
    return {"type": "place", "shape": s, "at": [round(float(v), 4) for v in at], "rot": list(rot)}


def block(x, y, z):
    """Axis-aligned box from (lo, hi) pairs."""
    return place({"type": "box", "size": [round(b - a, 4) for a, b in (x, y, z)]}, [(a + b) / 2 for a, b in (x, y, z)])


def tidy(pts):
    return [[round(float(a), 4), round(float(b), 4)] for a, b in pts]


def plan(pts, z):
    """x-y outline extruded over z = (lo, hi)."""
    return place({"type": "prism", "points": tidy(pts), "height": round(z[1] - z[0], 4)}, (0, 0, sum(z) / 2))


def side(pts, x):
    """y-z outline extruded over x = (lo, hi)."""
    return place({"type": "prism", "points": tidy((-z, y) for y, z in pts), "height": round(x[1] - x[0], 4)},
                 (sum(x) / 2, 0, 0), (0, 90, 0))


def front(pts, y):
    """x-z outline extruded over y = (lo, hi)."""
    return place({"type": "prism", "points": tidy(pts), "height": round(y[1] - y[0], 4)}, (0, sum(y) / 2, 0), (90, 0, 0))


def ring_pts(g):
    return list(g.exterior.coords)[:-1]


def soft(g, r):
    """Round every inside corner of a 2D outline to radius r (what a nozzle, a laser or a stress check wants)."""
    return g.buffer(r, quad_segs=6).buffer(-r, quad_segs=6).simplify(0.01)


def rod_x(r, x, y, z):
    return place({"type": "cylinder", "radius": r, "height": round(x[1] - x[0], 4)}, (sum(x) / 2, y, z), (0, 90, 0))


def rod_z(r, x, y, z):
    return place({"type": "cylinder", "radius": r, "height": round(z[1] - z[0], 4)}, (x, y, sum(z) / 2))


def union(*i):
    return {"type": "union", "items": list(i)}


def meet(*i):
    return {"type": "intersect", "items": list(i)}


def cut(base, *c):
    return {"type": "subtract", "base": base, "cut": list(c)}


def both(f):
    """[f(right), f(left)] for a feature written once with a side sign."""
    return [f(1), f(-1)]


def span(s, a, b):
    return tuple(sorted((s * a, s * b)))


def gear(z, shift, phase, add, n_flank=4):
    """Involute outline (y, z about the gear centre); `phase` = angle of one tooth centre."""
    pa, rp = math.radians(PA), MOD * z / 2
    rb, ra, rf = rp * math.cos(pa), rp + MOD * (add + shift), rp - MOD * (1.2 - shift)
    inv = lambda a: math.tan(a) - a
    half_p = (math.pi / 2 + 2 * shift * math.tan(pa) - BACKLASH / MOD) / z
    r0 = max(rb, rf + 0.3)
    rs = [r0 + (ra - r0) * i / n_flank for i in range(n_flank + 1)]
    half = [half_p + inv(pa) - inv(math.acos(min(1.0, rb / r))) for r in rs]
    out = []
    for k in range(z):
        c = phase + 2 * math.pi * k / z
        out.append((rf, c - half[0]))
        out += [(r, c - h) for r, h in zip(rs, half)]
        out += [(r, c + h) for r, h in zip(rs[::-1], half[::-1])]
        out.append((rf, c + half[0]))
    return [(r * math.cos(a), r * math.sin(a)) for r, a in out], ra


def smooth(pts, n=3):
    """Closed Catmull-Rom sampling of a traced organic outline."""
    m, out = len(pts), []
    for i in range(m):
        a, b, c, d = (pts[(i + k - 1) % m] for k in range(4))
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t
                                    + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t ** 3) for q in (0, 1)))
    return out
