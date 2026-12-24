"""The outline of a tub seen from above: a polygon with a radius at every corner, the same left and right."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import groupby

import build123d as bd

from robot.shapes import self_intersecting

SAME = 1e-6
NEAR = 1e-3             # mm, finds a corner again after an earlier fillet
MIN_R = 0.6             # mm, a corner that was round stays round when the outline is inset


def _cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def _shifted(p, q, d):
    """Line p -> q moved `d` to its left, as (point, direction)."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = (dx * dx + dy * dy) ** 0.5
    return (p[0] - dy / n * d, p[1] + dx / n * d), (dx / n, dy / n)


def inset_ring(ring, d):
    """Corners of a counter-clockwise polygon moved in by `d`, each with whether it is an outside corner."""
    out = []
    for before, here, after in zip([ring[-1], *ring[:-1]], ring, [*ring[1:], ring[0]]):
        a, b = _shifted(before, here, d), _shifted(here, after, d)
        out.append((_meet(a, b), _cross(a[1], b[1]) > 0))
    return out


def _meet(one, two):
    (p, u), (q, v) = one, two
    k = _cross(u, v)
    if abs(k) < SAME:                                     # one straight run: no corner here
        return q
    t = _cross((q[0] - p[0], q[1] - p[1]), v) / k
    return p[0] + t * u[0], p[1] + t * u[1]


@dataclass(frozen=True)
class Plan:
    """`half`: the corners (x, y, radius) of the right half from the rear to the front; the left half is its mirror image.
    `bow`: the rear edge is an arc that comes out this much further in the middle."""

    half: tuple
    bow: float = 0.0

    @classmethod
    def rect(cls, half_width, y0, y1, r=0.0) -> Plan:
        return cls(((half_width, y0, r), (half_width, y1, r)))

    @classmethod
    def tee(cls, rear, front, y0, step, y1, rear_r, front_r, blend) -> Plan:
        """Two bays of different width that meet at y = `step`; `rear` and `front` are half widths, `blend` rounds the notch."""
        wide_r, notch = (rear_r, "front") if rear > front else (front_r, "rear")
        step_rear, step_front = (wide_r, blend) if notch == "front" else (blend, wide_r)
        return cls(((rear, y0, rear_r), (rear, step, step_rear), (front, step, step_front), (front, y1, front_r)))

    def corners(self, inset=0.0) -> list[tuple]:
        """All corners (x, y, radius), counter-clockwise, of the outline moved in by `inset`."""
        ring = [*self.half, *((-x, y, r) for x, y, r in reversed(self.half))]
        moved = inset_ring([c[:2] for c in ring], inset)
        if self.bow and inset:
            x, y = self._on_bow(moved[1][0], moved[0][0], inset)
            moved[0], moved[-1] = ((x, y), moved[0][1]), ((-x, y), moved[-1][1])
        return [(*p, max(r - inset, MIN_R) if r and convex else r) for (p, convex), (_, _, r) in zip(moved, ring)]

    def inset(self, d) -> Plan:
        """This outline moved in by `d` (out, if negative) as a plan of its own: for a lid between the walls or a seat in them."""
        half = tuple(self.corners(d)[:len(self.half)])
        if not self.bow:
            return Plan(half)
        mid, r = self._arc
        return Plan(half, bow=half[0][1] - (mid - (r - d)))

    def problems(self, inset=0.0) -> list[str]:
        """Why the outline is no outline, or leaves no room once it is moved in by `inset`. A step in it that is shorter than
        `inset` is no problem: the sides beside it meet without it."""
        was, now = ([c[:2] for c in self.corners(d)] for d in (0.0, inset))
        if self_intersecting(was):
            return ["the outline crosses itself"]
        sides = [[(q[0] - p[0], q[1] - p[1]) for p, q in zip(ring, ring[1:] + ring[:1])] for ring in (was, now)]
        turned = all(a[0] * b[0] + a[1] * b[1] < 0 for a, b in zip(*sides))         # narrower and shorter than twice the inset
        area = sum(_cross(p, q) for p, q in zip(now, now[1:] + now[:1])) / 2
        return [f"nothing is left of the outline moved in by {inset:g} mm"] if turned or area <= SAME else []

    @property
    def _arc(self) -> tuple[float, float]:
        """(y of the middle, radius) of the bowed rear edge."""
        x, y, _ = self.half[0]
        r = (x * x + self.bow * self.bow) / (2 * self.bow)
        return y - self.bow + r, r

    def _on_bow(self, front, rear, inset):
        """Where the side from `front` to `rear` meets the rear arc moved in by `inset`."""
        (px, py), (qx, qy), (mid, r) = front, rear, self._arc
        n = ((qx - px) ** 2 + (qy - py) ** 2) ** 0.5
        ux, uy = (qx - px) / n, (qy - py) / n
        along = px * ux + (py - mid) * uy
        t = (along * along - px * px - (py - mid) ** 2 + (r - inset) ** 2) ** 0.5 - along
        return px + t * ux, py + t * uy

    def sketch(self, inset=0.0):
        corners = self.corners(inset)
        s = bd.Sketch() + bd.make_face(bd.Polyline(*(c[:2] for c in corners), close=True))
        if self.bow:
            right, left = corners[0][:2], corners[-1][:2]
            s = s + bd.make_face([bd.ThreePointArc(right, (0, self.half[0][1] - self.bow + inset), left), bd.Line(left, right)])
        for r, group in groupby(sorted((c for c in corners if c[2]), key=lambda c: c[2]), key=lambda c: c[2]):
            spots = [bd.Vector(x, y) for x, y, _ in group]
            s = bd.fillet([v for v in s.vertices() if any((bd.Vector(v) - p).length < NEAR for p in spots)], r)
        return s

    def holds(self, x, y) -> bool:
        """True for a point inside the outline."""
        ring, inside = [c[:2] for c in self.corners()], False
        for (px, py), (qx, qy) in zip(ring, ring[1:] + ring[:1]):
            if (py > y) != (qy > y) and x < px + (y - py) / (qy - py) * (qx - px):
                inside = not inside
        if self.bow and not inside and y <= self.half[0][1]:
            mid, r = self._arc
            return x * x + (y - mid) ** 2 < r * r
        return inside

    def reach(self, x, y, axis, sign) -> float:
        """Distance from (x, y) to the outline, going along X (0) or Y (1) in the direction of `sign`."""
        hits = self._hits(x, y, axis, sign)
        if not hits:
            raise ValueError(f"({x:g}, {y:g}) is outside the plan")
        return min(hits)

    def gap_to(self, x, y, axis, sign) -> float:
        """Like `reach`, for a point outside the outline: infinite where nothing lies ahead."""
        return min(self._hits(x, y, axis, sign), default=float("inf"))

    def _hits(self, x, y, axis, sign) -> list[float]:
        ring, here = [c[:2] for c in self.corners()], (x, y)
        hits = []
        for p, q in zip(ring, ring[1:] + ring[:1]):
            lo, hi = sorted((p[1 - axis], q[1 - axis]))
            if lo <= here[1 - axis] <= hi and hi > lo:
                t = (here[1 - axis] - p[1 - axis]) / (q[1 - axis] - p[1 - axis])
                d = sign * (p[axis] + t * (q[axis] - p[axis]) - here[axis])
                if self.bow and axis and sign < 0 and (p, q) == (ring[-1], ring[0]):
                    mid, r = self._arc
                    d = y - mid + (r * r - x * x) ** 0.5
                hits += [d] if d >= -SAME else []
        return hits

    def half_width(self, y) -> float:
        return self.reach(0.0, y, 0, 1)

