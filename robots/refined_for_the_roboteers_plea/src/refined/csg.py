"""Shapes written as JSON (the spec's own cut trees), and the 2D outlines of gears and traced edges."""
import math

from .params import BACKLASH, MOD, PA


DIGITS = 4


def num(v):
    return round(float(v), DIGITS)


def place(s, at=(0, 0, 0), rot=(0, 0, 0)):
    return {"type": "place", "shape": s, "at": [num(v) for v in at], "rot": list(rot)}


def block(x, y, z):
    """Axis-aligned box from (lo, hi) pairs."""
    return place({"type": "box", "size": [num(b - a) for a, b in (x, y, z)]}, [(a + b) / 2 for a, b in (x, y, z)])


def tidy(pts):
    return [[num(a), num(b)] for a, b in pts]


def plan(pts, z):
    """x-y outline extruded over z = (lo, hi)."""
    return place({"type": "prism", "points": tidy(pts), "height": num(z[1] - z[0])}, (0, 0, sum(z) / 2))


def side(pts, x):
    """y-z outline extruded over x = (lo, hi)."""
    return place({"type": "prism", "points": tidy((-z, y) for y, z in pts), "height": num(x[1] - x[0])},
                 (sum(x) / 2, 0, 0), (0, 90, 0))


def front(pts, y):
    """x-z outline extruded over y = (lo, hi)."""
    return place({"type": "prism", "points": tidy(pts), "height": num(y[1] - y[0])}, (0, sum(y) / 2, 0), (90, 0, 0))


def ring_pts(g):
    return list(g.exterior.coords)[:-1]


def prism(pts, height):
    return {"type": "prism", "points": tidy(pts), "height": height}


def cylinder(r, height):
    return {"type": "cylinder", "radius": r, "height": height}


def soft(g, r):
    """Round every inside corner of a 2D outline to radius r (what a nozzle, a laser or a stress check wants)."""
    return g.buffer(r, quad_segs=6).buffer(-r, quad_segs=6).simplify(0.01)


def rod_x(r, x, y, z):
    return place({"type": "cylinder", "radius": r, "height": num(x[1] - x[0])}, (sum(x) / 2, y, z), (0, 90, 0))


def rod_z(r, x, y, z):
    return place({"type": "cylinder", "radius": r, "height": num(z[1] - z[0])}, (x, y, sum(z) / 2))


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
    out = []
    for before, a, b, after in zip([pts[-1], *pts[:-1]], pts, [*pts[1:], pts[0]], [*pts[2:], *pts[:2]]):
        for t in (j / n for j in range(n)):
            out.append(tuple(_hermite(t, a[q], b[q], (b[q] - before[q]) / 2, (after[q] - a[q]) / 2) for q in (0, 1)))
    return out


def _hermite(t, a, b, slope_a, slope_b):
    """Cubic from a to b with these slopes at its ends."""
    ease = t * t * (3 - 2 * t)
    return a + (b - a) * ease + slope_a * t * (1 - t) ** 2 - slope_b * t * t * (1 - t)


def arc(r, deg0, deg1, n):
    """n + 1 points on a circle round the origin."""
    turns = (math.radians(deg0 + (deg1 - deg0) * k / n) for k in range(n + 1))
    return [(r * math.cos(a), r * math.sin(a)) for a in turns]
