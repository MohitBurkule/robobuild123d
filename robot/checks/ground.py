"""Standing on the floor: wheels touch it, nothing else drags, the wedge sits at the right height and the centre of mass
is supported (port of ground.rs)."""

from __future__ import annotations

import math

from .. import measure
from ..finding import BLOCKER, WARNING, fail, note, ok

G = "ground"


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def hull(pts):
    p = sorted(set((float(x), float(y)) for x, y in pts))
    if len(p) < 3:
        return p
    h = []
    for seq in (p, p[::-1]):
        start = len(h)
        for q in seq:
            while len(h) >= start + 2 and _cross(h[-2], h[-1], q) <= 1e-9:
                h.pop()
            h.append(q)
        h.pop()
    return h


def margin(h, c):
    """Smallest distance from `c` to the edges of a convex hull (CCW), negative when outside."""
    if len(h) < 3:
        return -math.inf
    m = math.inf
    for i, a in enumerate(h):
        b = h[(i + 1) % len(h)]
        ln = max(math.hypot(b[0] - a[0], b[1] - a[1]), 1e-9)
        m = min(m, _cross(a, b, c) / ln)
    return m


BELOW_FLOOR_MM = 0.1  # mesh noise allowed on a skid or caster that just touches the floor


def run(ctx):
    r, w = ctx.r, ctx.world
    out = []
    wheels = [b for b in w.bodies if b.kind == "wheel"]
    if not wheels:
        out.append(note("ground.no_wheels", G, "No wheels", "No wheel parts, so ground contact is not checked."))
        ctx.not_checked.append("Ground contact, clearance, wedge height and stance: no wheel parts")
        return out
    lows = [(b, measure.lowest_point(b)) for b in wheels]
    floor = float(r.spec.ground_z) if r.spec.ground_z is not None else min(float(p[2]) for _, p in lows)
    ctx.metrics["ground_z"] = floor
    floating = [(b, float(p[2]) - floor) for b, p in lows if float(p[2]) - floor > 0.5]
    sunk = [(b, floor - float(p[2])) for b, p in lows if floor - float(p[2]) > 0.5]  # only a declared floor can be too high
    for b, dip in sunk:
        out.append(fail("ground.wheel_below", G, BLOCKER, "Wheel reaches through the declared floor",
                        f"`{b.id}` is {dip:.2f} mm below `ground_z` {floor:.2f}; the robot stands on that wheel, and every height measured from `ground_z` is wrong.")
                   .on(b.id).expect("0 mm (within 0.5)", f"-{dip:.2f} mm").fix("Remove `ground_z` (the lowest wheel point is the floor) or level the wheels."))
    if not floating and not sunk:
        out.append(ok("ground.wheels_touch", G, "Wheels touch the floor", f"All {len(lows)} wheels reach the floor plane (z = {floor:.2f} mm)."))
    for b, gap in floating:
        out.append(fail("ground.wheel_floating", G, BLOCKER, "Wheel does not touch the floor",
                        f"`{b.id}` is {gap:.2f} mm above the floor; with the other wheels down it would never drive.")
                   .on(b.id).expect("0 mm (within 0.5)", f"{gap:.2f} mm")
                   .fix("Use the same wheel diameter and axle height on every wheel, or add a tyre; a lower wheel carries all the weight."))

    worst, tips = None, []
    for b in w.bodies:
        if b.is_wire or b.kind in ("wheel", "tyre"):
            continue
        p = measure.lowest_point(b)
        if b.kind in ("wedge", "fork", "skid", "caster"):
            tips.append((b, p))
            continue
        h = float(p[2]) - floor
        if worst is None or h < worst[1]:
            worst = (b.id, h)
    mc = r.profile.min_ground_clearance_mm
    if worst is not None:
        bid, h = worst
        ctx.metrics["min_ground_clearance_mm"] = h
        if h < mc:
            out.append(fail("ground.clearance", G, WARNING, "Body is close to the floor",
                            f"`{bid}` is {h:.2f} mm above the floor; it will scrape on arena seams and ride on the ground when a tyre compresses.")
                       .on(bid).expect(f">= {mc:.1f} mm", f"{h:.2f} mm").fix("Raise the chassis or use a bigger wheel; wedges and forks may go lower."))
        else:
            out.append(ok("ground.clearance", G, "Body clears the floor", f"Lowest body part is {h:.1f} mm above the floor."))
    glo, ghi = r.profile.wedge_gap_mm
    for b, p in tips:
        gap = float(p[2]) - floor
        if b.kind not in ("wedge", "fork"):
            if gap < -BELOW_FLOOR_MM:
                out.append(fail("ground.clearance", G, BLOCKER, "Skid reaches below the floor",
                                f"`{b.id}` ({b.kind}) is {-gap:.2f} mm below the floor the wheels stand on; it lifts the wheels off.")
                           .on(b.id).here(p).expect(">= 0 mm", f"{gap:.2f} mm").fix(f"Raise it {-gap:.2f} mm."))
            continue
        if gap < glo or gap > ghi:
            out.append(fail("ground.wedge_gap", G, WARNING, "Wedge tip at the wrong height",
                            f"`{b.id}` tip is {gap:.2f} mm above the floor; it should be {glo:.1f} to {ghi:.1f} mm so it slides under opponents without digging in or dragging.")
                       .on(b.id).expect(f"{glo:.1f} to {ghi:.1f} mm", f"{gap:.2f} mm").here(p))
        else:
            out.append(ok("ground.wedge_gap", G, "Wedge tip height is right", f"`{b.id}` tip is {gap:.2f} mm above the floor."))

    if "com_x" not in ctx.metrics:
        ctx.not_checked.append("Stance: no centre of mass from the mass group; the origin was used")
    com = (ctx.metrics.get("com_x", 0.0), ctx.metrics.get("com_y", 0.0))
    support = [(float(p[0]), float(p[1])) for _, p in lows]
    wheel_y = sum(float(p[1]) for _, p in lows) / max(len(lows), 1)
    share = None
    for b, p in tips:
        if float(p[2]) - floor <= 2.0:
            support += [(float(b.aabb[0][0]) + 1.0, float(p[1])), (float(b.aabb[1][0]) - 1.0, float(p[1]))]
            span = float(p[1]) - wheel_y
            if abs(span) > 1.0:
                share = min(max((com[1] - wheel_y) / span, 0.0), 1.0)
    h = hull(support)
    m = margin(h, com)
    ctx.metrics["stance_margin_mm"] = m
    if len(h) < 3:
        out.append(fail("ground.stance", G, WARNING, "Robot has no support polygon",
                        "Only two wheel contacts and nothing else can reach the floor; the robot will pitch onto whatever touches first.")
                   .fix("Add a skid, a third wheel, or lower the wedge to within 2 mm of the floor."))
    elif m < 2.0:
        out.append(fail("ground.stance", G, BLOCKER, "Centre of mass is outside the support",
                        f"Centre of mass ({com[0]:.1f}, {com[1]:.1f}) is {m:.1f} mm from the support polygon edge; the robot tips over at rest.")
                   .expect(">= 2 mm inside", f"{m:.1f} mm"))
    else:
        out.append(ok("ground.stance", G, "Stable on the floor", f"Centre of mass is {m:.1f} mm inside the support polygon of wheels and wedge."))
    if share is not None:
        ctx.metrics["wedge_load_frac"] = share
        if share > 0.25:
            out.append(fail("ground.wedge_load", G, WARNING, "Front rests on the wedge",
                            f"About {share * 100:.0f}% of the weight sits on the wedge tip because the centre of mass is ahead of the axle; the tip drags and wears and the drive loses traction.")
                       .fix("Move the battery and motors back, or add a front skid wheel, or put the axle forward."))
    cz = ctx.metrics.get("com_z", 0.0) - floor
    if m > 0.0 and cz > 0.1:
        ctx.metrics["tip_angle_deg"] = math.degrees(math.atan(m / cz))
    if len(h) < 3 or m < 2.0:
        out.extend(pitch_rest(ctx, lows, floor, com))
    else:
        out.append(ok("ground.pitch_rest", G, "Pitch test not needed",
                      f"The robot stands on {len(h)} support points with the centre of mass {m:.1f} mm inside them, so it "
                      "does not pitch at rest (no extra skid or caster needed for that)."))
    out.extend(wheel_exposure(ctx))
    return out


WHEEL_EXPOSED_FRAC = 0.05  # share of a wheel's side and upward rays (above the belly line) that may reach open air


SPINNING_KINDS = ("weapon", "hub", "weapon_motor")  # rotating with the weapon: must never be the rest contact


def spinning(ctx, b):
    """`b` turns with a spinning weapon. A lifter, scoop or axe on a hinge does not: resting on it is how such a robot stands."""
    from .arm_sweep import is_spinner
    if b.kind not in SPINNING_KINDS:
        return False
    spec = getattr(getattr(ctx, "r", None), "spec", None)
    if spec is None:
        return True
    weapons = {p.id: p.weapon for p in spec.parts if p.weapon is not None}
    if b.id in weapons:
        return is_spinner(weapons[b.id])
    return any(is_spinner(w) for w in weapons.values())


REST_OK_KINDS = ("skid", "caster", "wedge", "fork")  # made to touch the floor
CASTER_MARGIN_MM = 0.5  # the skid must touch this much before the weapon would


def first_contact(lows, floor, com, bodies):
    """Pitch the robot about its wheel contact line toward the centre of mass: which body touches the floor first, at
    what angle (deg). Returns (body, angle, s) with s the distance ahead of the wheel line, or None if nothing does."""
    import numpy as np
    pts = np.array([[float(p[0]), float(p[1])] for _, p in lows])
    if len(pts) >= 2:
        i, j = max(((a, b) for a in range(len(pts)) for b in range(a + 1, len(pts))),
                   key=lambda t: np.linalg.norm(pts[t[0]] - pts[t[1]]))
        a, d = pts[i], pts[j] - pts[i]
        n = np.array([-d[1], d[0]]) / max(np.linalg.norm(d), 1e-9)
    else:
        a, n = pts[0], np.array([0.0, 1.0])
    c = np.array(com) - a
    if float(c @ n) < 0:
        n = -n
    best = None
    for b in bodies:
        v = b.mesh.vertices
        sd = (v[:, :2] - a) @ n
        hz = v[:, 2] - floor
        k = sd > 0.5
        if not k.any():
            continue
        ang = np.degrees(np.arctan2(np.maximum(hz[k], 0.0), sd[k]))
        i = int(np.argmin(ang))
        if best is None or ang[i] < best[1]:
            best = (b, float(ang[i]), float(sd[k][i]))
    return best


def pitch_rest(ctx, lows, floor, com):
    """Two-wheel (or tippy) robots rest on whatever touches first when they pitch toward the centre of mass. That must
    be a skid, caster or wedge, never the spinning weapon (it grinds the floor and drags the robot)."""
    w = ctx.world
    bodies = [b for b in w.bodies if not b.is_wire and b.kind not in ("wheel", "tyre")]
    fc = first_contact(lows, floor, com, bodies)
    if fc is None:
        return [fail("ground.pitch_rest", G, WARNING, "Robot falls on its face",
                     "Nothing ahead of the wheels can reach the floor on the centre-of-mass side; the robot pitches over.")
                .fix("Add a skid or ball caster (kind `skid`/`caster`) ahead of the centre of mass.")]
    b, ang, sd = fc
    ctx.metrics["pitch_rest_deg"] = ang
    ctx.metrics["pitch_rest_part"] = b.id
    import math as _m
    if spinning(ctx, b):
        need = sd * _m.tan(_m.radians(ang))
        return [fail("ground.pitch_rest", G, WARNING, "Robot tips onto its spinning weapon",
                     f"With only the wheels down, the centre of mass pulls the robot forward {ang:.1f} deg until `{b.id}` "
                     f"hits the floor {sd:.1f} mm ahead of the wheel line: the weapon grinds the floor and drags the robot.")
                .on(b.id).here(com + (floor,))
                .fix(f"Add a skid or ball caster (kind `skid`/`caster`) on the centre-of-mass side: at s mm ahead of the "
                     f"wheel line its bottom must be <= s x {_m.tan(_m.radians(ang)):.3f} - {CASTER_MARGIN_MM} mm above the "
                     f"floor (e.g. at {sd:.0f} mm: <= {max(need - CASTER_MARGIN_MM, 0):.1f} mm). Or move the battery behind the axle.")]
    if b.kind not in (*REST_OK_KINDS, "weapon"):
        return [fail("ground.pitch_rest", G, WARNING, "Robot rests on its body",
                     f"The robot pitches {ang:.1f} deg forward onto `{b.id}` ({b.kind}); it drags and wears.")
                .on(b.id).fix("Add a skid or ball caster (kind `skid`/`caster`) where it lands, or move mass behind the axle.")]
    return [ok("ground.pitch_rest", G, "Rests on a skid", f"Pitches {ang:.1f} deg onto `{b.id}` ({b.kind}), not the weapon.")]


def wheel_exposure(ctx):
    """Wheels that stick out of the body: rays from the wheel above the belly line, sideways and upward, that reach open
    air. An exposed wheel is the first thing a spinner or a wall hits (tyre torn off, axle bent)."""
    import numpy as np

    w = ctx.world
    out = []
    wheels = [b for b in w.bodies if b.kind == "wheel" and not b.fastener]
    if not wheels:
        return out
    solid = [b for b in w.bodies if not b.is_wire]
    rest = [b for b in solid if b.kind not in ("wheel", "tyre") and not b.fastener]
    if not rest:
        ctx.not_checked.append("Wheel exposure: no body to shield the wheels")
        return out
    belly = min(float(b.aabb[0][2]) for b in rest)
    dirs = []
    for k in range(8):
        a = k * math.pi / 4
        for z in (0.0, 0.7):
            v = np.array([math.cos(a), math.sin(a), z])
            dirs.append(v / np.linalg.norm(v))
    dirs = np.array(dirs)
    bad = 0
    for b in wheels:
        pts = b.surface(1.5)[0]
        pts = pts[pts[:, 2] >= belly + 0.5]
        if not len(pts):
            continue
        pts = pts[:: max(len(pts) // 60, 1)]
        O = (pts[:, None, :] + dirs[None] * 0.6).reshape(-1, 3)
        D = np.tile(dirs, (len(pts), 1))
        leave = ~b.inside(O)
        if not leave.any():
            continue
        O, D = O[leave], D[leave]
        dist, _ = measure.Scene([o for o in solid if o is not b]).first_hit(O, D, 400.0)
        open_ = ~np.isfinite(dist)
        frac = float(open_.sum()) / len(O)
        ctx.metrics[f"wheel_exposed_frac.{b.id}"] = frac
        if frac > WHEEL_EXPOSED_FRAC:
            bad += 1
            out.append(fail("ground.wheel_exposed", G, WARNING, "Wheel sticks out of the body",
                            f"`{b.id}` reaches open air from {frac * 100:.0f}% of its side and upward rays above the belly line "
                            f"(allowed {WHEEL_EXPOSED_FRAC * 100:.0f}%); a spinner or a wall hits the tyre first.")
                       .on(b.id).here(O[np.nonzero(open_)[0][0]])
                       .fix("Pull the wheel inside the outline, or add a side wall or guard over the exposed tread."))
    if bad == 0:
        out.append(ok("ground.wheel_exposed", G, "Wheels are shielded",
                      f"{len(wheels)} wheels sit inside the body outline above the belly line."))
    return out
