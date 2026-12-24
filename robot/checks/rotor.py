"""The whole spinning assembly of a weapon (not a check group): one place that says which parts turn with it, how far it
reaches, what it weighs and what it stores.

A weapon is rarely one part: a spider with two steel discs, a hub with a bar, a bell that carries a blade. A check that looks
only at the part of kind `weapon` misses the discs, so every number about a spinning weapon comes from here.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .. import catalog, geom
from .arm_sweep import SPIN_WEAPONS

FIGHT_SPEED = 0.85      # share of the no-load speed a weapon really reaches


def partners(spec, wid) -> set:
    """Ids of the parts that turn with weapon `wid`, itself included: its `rotates_with` group, what hangs on it without a joint
    of its own, what is fused or rigidly joined to it. A part that declares another group (a wheel hub, a `fixed` spacer or
    race) is never one of them."""
    parts = {p.id: p for p in spec.parts}
    weapon = parts.get(wid)
    if weapon is None:
        return {wid}
    group = weapon.rotates_with if weapon.rotates_with not in (None, "fixed") else None

    def may(p):
        return p.rotates_with in (None, group) and p.joint is None

    out = {wid} | {p.id for p in spec.parts if group is not None and p.rotates_with == group}
    grown = True
    while grown:
        more = {p.id for p in spec.parts if p.id not in out and may(p) and (p.parent in out or p.fused_with in out)}
        for c in spec.connections:
            if c.method in ("shaft", "bearing", "spin", "slip"):
                continue
            for a, b in ((c.a, c.b), (c.b, c.a)):
                q = parts.get(b)
                if a in out and b not in out and q is not None and may(q) and q.kind in ("hub", "pulley", "weapon"):
                    more.add(b)
        grown = bool(more)
        out |= more
    return out


@dataclass
class Rotor:
    part: object                    # the part of kind `weapon`
    body: object                    # its body
    origin: np.ndarray              # a point on the spin axis
    axis: np.ndarray                # unit spin axis
    ids: set                        # every part that turns with it
    bodies: list                    # their bodies, the weapon's first
    weighed: list = field(default_factory=list)  # [(body, kg, axial inertia kg m2, mass centre)]
    unknown: list = field(default_factory=list)  # parts whose mass is not known

    @property
    def radius(self) -> float:
        return max(self._radius(b) for b in self.bodies)

    def _radius(self, b) -> float:
        q = b.mesh.vertices - self.origin
        return float(np.linalg.norm(q - np.outer(q @ self.axis, self.axis), axis=1).max()) if len(q) else 0.0

    @property
    def span(self) -> tuple:
        """(lowest, highest) position along the axis from `origin`."""
        t = np.concatenate([(b.mesh.vertices - self.origin) @ self.axis for b in self.bodies])
        return float(t.min()), float(t.max())

    @property
    def inertia(self) -> float | None:
        return None if self.part.id in self.unknown else sum(i for _, _, i, _ in self.weighed)

    @property
    def mass(self) -> float:
        return sum(m for _, m, _, _ in self.weighed)

    @property
    def centre(self) -> np.ndarray | None:
        return sum(m * c for _, m, _, c in self.weighed) / self.mass if self.mass > 0 else None

    def low(self) -> float:
        """Lowest point any of it reaches in a turn (world z)."""
        a = abs(float(self.axis[2]))
        flat = math.sqrt(max(0.0, 1.0 - a * a))
        lows = []
        for b in self.bodies:
            t = (b.mesh.vertices - self.origin) @ self.axis
            r = np.linalg.norm(b.mesh.vertices - self.origin - np.outer(t, self.axis), axis=1)
            lows.append(float((self.origin[2] + t * self.axis[2] - r * flat).min()))
        return min(lows)

    def discs(self) -> list:
        """[(body, centre, radius, half thickness)]: each part's swept volume as a flat disc about the axis."""
        out = []
        for b in self.bodies:
            t = (b.mesh.vertices - self.origin) @ self.axis
            lo, hi = float(t.min()), float(t.max())
            out.append((b, self.origin + self.axis * (lo + hi) / 2, self._radius(b), (hi - lo) / 2))
        return out

    def distance(self, P, only=None) -> np.ndarray:
        """Distance of points to the swept volume of the whole rotor (or of the bodies in `only`), negative inside."""
        P = np.asarray(P, float)
        best = np.full(len(P), np.inf)
        for b, o, R, half in self.discs():
            if only is not None and b.id not in only:
                continue
            q = P - o
            ax = np.abs(q @ self.axis) - half
            rad = np.linalg.norm(q - np.outer(q @ self.axis, self.axis), axis=1) - R
            best = np.minimum(best, np.where((ax > 0) & (rad > 0), np.hypot(ax, rad), np.maximum(ax, rad)))
        return best


def weigh(ctx, body, part, cat, origin, axis):
    """(kg, axial inertia kg m2, mass centre) of one body, or None when nothing says what it weighs."""
    volume = float(body.geom.volume)
    if volume <= 0:
        return None
    if cat is not None:
        grams = cat.mass_g
    else:
        dens = catalog.density(part.material) if part.material else None
        grams = None if dens is None else volume * dens * 1e-3 * float(part.solid_fraction or 1.0)
    if not grams:
        return None
    second = geom.axial_inertia(body.geom, body.M, origin, axis)     # mm5 at density 1
    return grams * 1e-3, second / volume * grams * 1e-9, body.M[:3, :3] @ body.geom.centroid + body.M[:3, 3]


def of(ctx, rp):
    """The `Rotor` of resolved weapon part `rp`, or None when it has no body or no spin axis."""
    from .power import spin_axis

    w = ctx.world
    i = w.index(rp.part.id)
    sa = spin_axis(w, ctx.r, i) if i is not None else None
    if sa is None:
        return None
    ids = partners(ctx.r.spec, rp.part.id)
    resolved = {q.part.id: q for q in ctx.r.parts}
    rot = Rotor(rp.part, w.bodies[i], sa[0], sa[1], ids, [w.bodies[i]])
    for pid in sorted(ids):
        q, b = resolved.get(pid), w.body(pid)
        # a motor drawn in one piece is mostly stator: its bell's share is not known here
        if q is None or b is None or b.is_wire or b.fastener or q.part.kind == "weapon_motor":
            continue
        if pid != rp.part.id:
            rot.bodies.append(b)
        m = weigh(ctx, b, q.part, q.cat, rot.origin, rot.axis)
        if m is None:
            rot.unknown.append(pid)
        else:
            rot.weighed.append((b, *m))
    return rot


def spinners(ctx) -> list:
    """The rotor of every spinning weapon."""
    out = []
    for rp in ctx.r.parts:
        wd = rp.part.weapon
        if rp.part.kind == "weapon" and wd is not None and wd.kind in SPIN_WEAPONS:
            rot = of(ctx, rp)
            if rot is not None:
                out.append(rot)
    return out


def rpm(ctx, pid):
    """No-load speed of one weapon, from the power group."""
    return ctx.metrics.get(f"weapon_rpm.{pid}", ctx.metrics.get("weapon_rpm"))
