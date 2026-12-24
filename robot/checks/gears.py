"""gear.*: declared gear pairs, turned together at their tooth ratio.

Spec key (top level): `gears: [{"a": part, "b": part, "teeth_a": n, "teeth_b": m, "module": optional mm}]`, spur
(parallel axes) or bevel (crossing axes) pairs of parts that each turn on a joint, with a rotor, or as a round part.

The one-at-a-time sweeps (interference, proxy, kinematics, wobble) turn one group and hold the rest still, so meshing
teeth always "collide" there. Only the two declared parts are exempt from those sweeps (`meshed`), and this group judges
that pair instead, all blockers:
- gear.spec       the entry is malformed, names a missing part, or repeats a pair.
- gear.axes       axes neither parallel nor crossing, or a spur pair off its centre distance module*(za+zb)/2.
- gear.clash      the teeth overlap somewhere while both turn at the declared ratio (wrong tooth count, phase, distance).
- gear.engage     with one member held, the other can turn past it: the teeth do not reach each other, no torque.
- gear.ratio      a weapon behind the pair declares a `reduction` other than its teeth / the driving teeth.
"""

from __future__ import annotations

import math

import numpy as np

from .. import measure, xform
from ..finding import BLOCKER, fail, ok
from . import linkages

G = "gears"
AXIS_MM, AXIS_DEG = 0.15, 0.5
RATIO_TOL = 0.02
PHASES = 8  # poses over one tooth pitch
ENGAGE_MM = 0.2  # tooth overlap when one member turns alone


def entries(spec):
    g = (spec.raw or {}).get("gears")
    return g if isinstance(g, list) else ([] if g is None else [g])


def meshed(spec) -> set:
    """{frozenset({a, b})} of the well-formed declared pairs that turn together: gears, and linkages (linkages.py)."""
    return {frozenset((e["a"], e["b"])) for e in entries(spec) if problem(spec, e) is None} | linkages.pairs(spec)


def problem(spec, e):
    if not isinstance(e, dict):
        return "a gear entry must be an object {a, b, teeth_a, teeth_b}"
    a, b = e.get("a"), e.get("b")
    if not a or not b or a == b or any(spec.part(x) is None for x in (a, b)):
        return f"`a` and `b` must name two different parts (got {a!r}, {b!r})"
    for k in ("teeth_a", "teeth_b"):
        n = e.get(k)
        if isinstance(n, bool) or not isinstance(n, int) or n < 5:
            return f"`{k}` must be a whole number of teeth, 5 or more (got {n!r})"
    m = e.get("module")
    if m is not None and (isinstance(m, bool) or not isinstance(m, (int, float)) or m <= 0):
        return f"`module` must be a positive number of mm (got {m!r})"
    return None


def turn_joint(spec, pid):
    """The part whose revolute joint turns `pid`: itself, its rotating group or a parent. None without one."""
    seen, cur = set(), spec.part(pid)
    while cur is not None and cur.id not in seen:
        seen.add(cur.id)
        if cur.joint is not None and cur.joint.kind == "revolute":
            return cur
        lab = cur.rotates_with if cur.rotates_with not in (None, "fixed") else None
        nxt = spec.part(lab) if lab and lab not in seen else None
        cur = nxt or (spec.part(cur.parent) if cur.parent else None)
    return None


def travel(ctx, pid):
    """(lo, hi) deg `pid` can still turn from the pose it is drawn in, or None for a full turn. min == max is a joint whose
    travel was never declared: a full turn."""
    p = turn_joint(ctx.r.spec, pid)
    if p is None or not 1e-6 < abs(p.joint.max - p.joint.min) < 360.0 - 1e-6:
        return None
    lo, hi = sorted((float(p.joint.min), float(p.joint.max)))
    now = float(ctx.world.joints.get(p.id, p.joint.default))
    return lo - now, hi - now


def pair_travel(ta, tb, b_per_a):
    """Turns of a (deg) that keep both gears inside their travel, or None when neither is limited."""
    spans = [ta] if ta else []
    if tb:
        spans.append(tuple(sorted(x / b_per_a for x in tb)))
    return (max(s[0] for s in spans), min(s[1] for s in spans)) if spans else None


def turn_axis(ctx, pid):
    """(origin, unit axis) part `pid` turns about: the revolute joint it hangs from, else its rotating group's joint, else
    its own round axis. None when it does not turn about anything measurable."""
    from .kinematics import round_axis

    r, w = ctx.r, ctx.world
    p = turn_joint(r.spec, pid)
    if p is not None:
        pb = w.body(p.parent) if p.parent else None
        M = pb.M if pb is not None else np.eye(4)
        d = M[:3, :3] @ np.asarray(p.joint.axis, float)
        return (M @ np.append(np.asarray(p.joint.pivot, float), 1.0))[:3], d / np.linalg.norm(d)
    b = w.body(pid)
    return None if b is None else round_axis(b)


def layout(axa, axb, za, zb):
    """("spur" | "bevel", centre distance or 0, mesh point, sign of b's turn for +1 of a) or an error string."""
    (oa, da), (ob, db) = axa, axb
    c = float(np.clip(da @ db, -1.0, 1.0))
    if math.degrees(math.acos(abs(c))) <= AXIS_DEG:
        q = ob - oa
        q = q - (q @ da) * da
        dist = float(np.linalg.norm(q))
        if dist < 1e-6:
            return "the two gears share one axis"
        p = oa + q * za / (za + zb)
        return ("spur", dist, p, _sign(axa, axb, p))
    # closest points of the two axes
    n = np.cross(da, db)
    gap = abs(float((ob - oa) @ n)) / float(np.linalg.norm(n))
    if gap > AXIS_MM:
        return f"the axes are neither parallel nor crossing (they pass {gap:.2f} mm apart)"
    t = np.linalg.lstsq(np.c_[da, -db], ob - oa, rcond=None)[0]
    return ("bevel", 0.0, (oa + t[0] * da + ob + t[1] * db) / 2, 0)


def _sign(axa, axb, p):
    va, vb = np.cross(axa[1], p - axa[0]), np.cross(axb[1], p - axb[0])
    return 1.0 if float(va @ vb) > 0 else -1.0


def bevel_sign(axa, axb, apex, ca, cb, za, zb):
    """Turn sense of b for +1 of a: velocities agree on the shared pitch-cone line, which lies between the two gears."""
    ua, ub = (d if float((c - apex) @ d) >= 0 else -d for d, c in ((axa[1], ca), (axb[1], cb)))
    s = math.acos(float(np.clip(ua @ ub, -1.0, 1.0)))
    da = math.atan2(math.sin(s), zb / za + math.cos(s))
    e = ub - (ub @ ua) * ua
    p = apex + math.cos(da) * ua + math.sin(da) * e / np.linalg.norm(e)
    return _sign((apex, axa[1]), (apex, axb[1]), p)


def _turned(body, ax, deg):
    return body.placed(xform.rotation_about(ax[0], ax[1], deg) @ body.M)


def poses(za, span=None):
    """Turns of a (deg): one tooth pitch in PHASES steps, spread over three places of the turn so a wrong tooth count
    (which drifts tooth by tooth) shows up. On limited joints (`span`) the places are both ends of the travel and its middle:
    teeth a pinion never reaches cannot clash."""
    pitch = 360.0 / za
    if span is not None:
        lo, hi = span
        step = min(pitch, hi - lo)
        return [s + step * i / PHASES for s in (lo, (lo + hi - step) / 2, hi - step) for i in range(PHASES + 1)]
    return [pitch * (i / PHASES + round(k * za / 3)) for k in range(3) for i in range(PHASES)]


def _pair(ctx, e):
    r, w = ctx.r, ctx.world
    a, b, za, zb = e["a"], e["b"], e["teeth_a"], e["teeth_b"]
    ba, bb = w.body(a), w.body(b)
    if ba is None or bb is None:
        return [fail("gear.spec", G, BLOCKER, "Gear has no geometry", f"`{a}` or `{b}` did not load.").on(a, b)]
    axa, axb = turn_axis(ctx, a), turn_axis(ctx, b)
    if axa is None or axb is None:
        return [fail("gear.axes", G, BLOCKER, "Gear axis unknown",
                     f"`{a if axa is None else b}` has no joint, rotating group or round shape to turn about.").on(a, b)
                .fix("Give the gear (or the part it is fixed to) a revolute joint.")]
    lay = layout(axa, axb, za, zb)
    if isinstance(lay, str):
        return [fail("gear.axes", G, BLOCKER, "Gear axes cannot mesh", f"`{a}` and `{b}`: {lay}.").on(a, b)
                .fix("Spur gears need parallel shafts, bevel gears shafts whose centre lines cross.")]
    kind, dist, at, sign = lay
    if kind == "bevel":
        sign = bevel_sign(axa, axb, at, ba.center, bb.center, za, zb)
    m = e.get("module")
    if kind == "spur" and m is not None and abs(dist - m * (za + zb) / 2) > AXIS_MM:
        want = m * (za + zb) / 2
        return [fail("gear.axes", G, BLOCKER, "Gears at the wrong centre distance",
                     f"`{a}` and `{b}` shafts are {dist:.2f} mm apart; module {m:g} with {za}+{zb} teeth needs {want:.2f} mm.")
                .on(a, b).expect(f"{want:.2f} +- {AXIS_MM} mm", f"{dist:.2f} mm").fix("Move one shaft or change a tooth count.")]
    tol = r.profile.contact_tol_mm
    span = pair_travel(travel(ctx, a), travel(ctx, b), sign * za / zb)
    if span is not None and span[1] < span[0]:
        return [fail("gear.axes", G, BLOCKER, "Gear joints have no travel in common",
                     f"The joint limits of `{a}` and `{b}` allow no pose in which both are in range.").on(a, b)
                .fix("Set both joints' min / max to the travel the pair really has.")]
    turns = poses(za, span)
    worst = (0.0, 0.0, None)
    for d in turns:
        o = measure.overlap(_turned(ba, axa, d), _turned(bb, axb, sign * d * za / zb), cap=tol)
        if o is not None and o.depth > max(tol, worst[0]):
            worst = (o.depth, d, o.at)
    if worst[0] > tol:
        return [fail("gear.clash", G, BLOCKER, "Gear teeth collide",
                     f"`{a}` ({za} teeth) and `{b}` ({zb} teeth) turning together overlap {worst[0]:.2f} mm with `{a}` at "
                     f"{worst[1]:.1f} deg.").on(a, b).here(worst[2]).expect(f"overlap <= {tol:.2f} mm", f"{worst[0]:.2f} mm")
                .fix("Check the tooth counts, start one gear on a tooth gap, and leave 0.1-0.2 mm backlash.")]
    # hold a, turn b alone through one of its pitches: the flanks must stop it
    pitch = 360.0 / zb
    if not any(measure.overlap_exceeds(ba, _turned(bb, axb, pitch * i / PHASES), ENGAGE_MM) for i in range(1, PHASES)):
        return [fail("gear.engage", G, BLOCKER, "Gear teeth do not engage",
                     f"With `{a}` held still `{b}` turns a whole tooth without touching it: the pair carries no torque.")
                .on(a, b).fix("Bring the gears closer (centre distance = module x (za + zb) / 2) or make the teeth deeper.")]
    out = [ok("gear.mesh", G, "Gears mesh", f"`{a}`/`{b}` {za}:{zb} {kind} pair turns {len(turns)} poses without clash and "
              "the teeth lock when one is held.").on(a, b)]
    return out + _ratio(ctx, e)


def _ratio(ctx, e):
    from .interference import rotor_ids

    r = ctx.r
    out = []
    for rp in r.parts:
        p = rp.part
        if p.kind != "weapon" or p.weapon is None:
            continue
        rotor = rotor_ids(r, p)
        for x, y, zx, zy in ((e["a"], e["b"], e["teeth_a"], e["teeth_b"]), (e["b"], e["a"], e["teeth_b"], e["teeth_a"])):
            if x not in rotor or y in rotor:
                continue
            red = float(p.weapon.reduction) if p.weapon.reduction is not None else 1.0
            if abs(red - zx / zy) > RATIO_TOL * zx / zy:
                out.append(fail("gear.ratio", G, BLOCKER, "Weapon reduction is not the gear ratio",
                                f"`{p.id}` declares reduction {red:g}, but its {zx}-tooth `{x}` is driven by {zy}-tooth `{y}`: {zx / zy:.3f}.")
                           .on(p.id, x, y).expect(f"{zx / zy:.3f}", f"{red:g}").fix("Set `weapon.reduction` to driven teeth / driving teeth."))
    return out


def run(ctx):
    out, seen = [], set()
    spec = ctx.r.spec
    for e in entries(spec):
        why = problem(spec, e)
        key = None if why else frozenset((e["a"], e["b"]))
        if key in seen and key is not None:
            why = f"`{e['a']}` and `{e['b']}` are declared twice"
        if why:
            out.append(fail("gear.spec", G, BLOCKER, "Bad gear entry", why + "."))
            continue
        seen.add(key)
        out += _pair(ctx, e)
    return out + linkages.run(ctx)
