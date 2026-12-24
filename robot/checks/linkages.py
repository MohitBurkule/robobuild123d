"""link.*: a declared linkage (servo horn pushing a lever, cam on a flap), both parts turned together.

Spec key (top level): `linkages: [{"a": part, "b": part, "angles": [[deg_a, deg_b], ...]}]`. Each row is one pose of the real
mechanism, in the angles of the two joints; between rows both turn in proportion. The rows run through the whole declared
range of both joints, so no part of the travel stays unjudged.

Turning one side alone pushes it through the other, a motion that never happens. Only the declared pair is exempt from the
one-at-a-time sweeps (as gear pairs are); this check judges it instead, all blockers:
- link.spec     the entry is malformed, a part has no limited joint, or the rows leave out part of a joint's range.
- link.clash    the two overlap in some pose by more than their `allow_overlap` (contact tolerance without one).
- link.contact  they stay apart in most poses: then nothing pushes, and the pair is no linkage.
"""

from __future__ import annotations

import numpy as np

from .. import measure, xform
from ..finding import BLOCKER, fail, ok

G = "gears"
STEP_DEG = 2.0    # largest turn of either part between two poses
REACH_MM = 1.0    # a pushing pair is this close or closer
END_DEG = 0.5     # how exactly the rows meet the ends of the joints' ranges


def entries(spec):
    e = (spec.raw or {}).get("linkages")
    return e if isinstance(e, list) else ([] if e is None else [e])


def limited(spec, pid):
    """(joint part, lo, hi) of the limited revolute joint that turns `pid`, or None."""
    from .gears import turn_joint

    p = turn_joint(spec, pid)
    if p is None or not 1e-6 < abs(p.joint.max - p.joint.min) < 360.0 - 1e-6:
        return None
    return (p, *sorted((float(p.joint.min), float(p.joint.max))))


def problem(spec, e):
    if not isinstance(e, dict):
        return "a linkage entry must be an object {a, b, angles}"
    a, b, rows = e.get("a"), e.get("b"), e.get("angles")
    if not a or not b or a == b or any(spec.part(x) is None for x in (a, b)):
        return f"`a` and `b` must name two different parts (got {a!r}, {b!r})"
    try:
        T = np.asarray(rows, float)
    except (TypeError, ValueError):
        T = np.empty(0)
    if T.ndim != 2 or T.shape[1:] != (2,) or len(T) < 2 or not np.isfinite(T).all():
        return "`angles` must be two or more rows [deg_a, deg_b]"
    js = [limited(spec, x) for x in (a, b)]
    if None in js:
        return f"`{(a, b)[js.index(None)]}` hangs on no revolute joint with a `min` and `max`"
    if js[0][0].id == js[1][0].id:
        return f"`{a}` and `{b}` turn on the same joint"
    for x, col, (_, lo, hi) in zip((a, b), T.T, js):
        d = np.diff(col)
        if not ((d >= 0).all() or (d <= 0).all()):
            return f"the angles of `{x}` turn back and forth; list one stroke from end to end"
        if abs(col.min() - lo) > END_DEG or abs(col.max() - hi) > END_DEG:
            return f"the angles of `{x}` run {col.min():g}..{col.max():g} deg, its joint {lo:g}..{hi:g}: cover the whole range"
    return None


def pairs(spec) -> set:
    """{frozenset({a, b})} of the well-formed declared linkages."""
    return {frozenset((e["a"], e["b"])) for e in entries(spec) if problem(spec, e) is None}


def poses(rows):
    """The rows with poses in between, neither part turning more than STEP_DEG from one to the next."""
    T = np.asarray(rows, float)
    out = [T[:1]]
    for p, q in zip(T, T[1:]):
        n = max(int(np.ceil(np.abs(q - p).max() / STEP_DEG)), 1)
        out.append(p + (q - p) * (np.arange(1, n + 1) / n)[:, None])
    return np.vstack(out)


def _pair(ctx, e):
    from .gears import turn_axis
    from .interference import _listed, allowed_depth

    r, w = ctx.r, ctx.world
    ids = e["a"], e["b"]
    bs = [w.body(x) for x in ids]
    if None in bs:
        return [fail("link.spec", G, BLOCKER, "Linkage part has no geometry", f"`{ids[0]}` or `{ids[1]}` did not load.").on(*ids)]
    axes = [turn_axis(ctx, x) for x in ids]
    joints = [limited(r.spec, x)[0] for x in ids]
    now = [float(w.joints.get(j.id, j.joint.default)) for j in joints]
    room = r.profile.contact_tol_mm
    if _listed(r, *bs) is not None:
        room = max(room, allowed_depth(r, *bs))
    T, worst, near = poses(e["angles"]), (room, None, None), 0
    for row in T:
        A, B = (b.placed(xform.rotation_about(ax[0], ax[1], v - v0) @ b.M) for b, ax, v, v0 in zip(bs, axes, row, now))
        o = measure.overlap(A, B, cap=room)
        if o is not None and o.depth > worst[0]:
            worst = (o.depth, row, o.at)
        near += measure.min_gap(A, B, REACH_MM) <= REACH_MM
    if worst[1] is not None:
        return [fail("link.clash", G, BLOCKER, "Linkage parts collide",
                     f"`{ids[0]}` and `{ids[1]}` turning together overlap {worst[0]:.2f} mm at {worst[1][0]:.1f} / {worst[1][1]:.1f} deg.")
                .on(*ids).here(worst[2]).expect(f"overlap <= {room:.2f} mm", f"{worst[0]:.2f} mm")
                .fix("Check the angles against the mechanism, or cut the parts back where they meet.")]
    if near * 2 < len(T):
        return [fail("link.contact", G, BLOCKER, "Linkage does not push",
                     f"`{ids[0]}` and `{ids[1]}` are within {REACH_MM:g} mm in only {near} of {len(T)} poses: nothing carries the motion.")
                .on(*ids).fix("Give the angles at which the parts touch, or drop the entry and clear the sweeps.")]
    return [ok("link.moves", G, "Linkage moves", f"`{ids[0]}` / `{ids[1]}` turn together through {len(T)} poses without clash, "
               f"in reach of each other in {near}.").on(*ids)]


def run(ctx):
    out, seen = [], set()
    for e in entries(ctx.r.spec):
        why = problem(ctx.r.spec, e)
        key = None if why else frozenset((e["a"], e["b"]))
        if why is None and key in seen:
            why = f"`{e['a']}` and `{e['b']}` are declared twice"
        if why:
            out.append(fail("link.spec", G, BLOCKER, "Bad linkage entry", why + "."))
            continue
        seen.add(key)
        out += _pair(ctx, e)
    return out
