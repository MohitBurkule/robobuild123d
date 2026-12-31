"""Containment by role: electronics inside the chassis envelope, wheels proud of the body for ground contact (and on both
faces when invertible), wires inside the chassis except declared external ports, and a clear tool line to the switch."""

from __future__ import annotations

import numpy as np
from scipy.spatial import ConvexHull, Delaunay, QhullError

from .. import measure, meshq
from ..finding import BLOCKER, WARNING, fail, note, ok
from .waiver import reference_on_file

G = "contain"
ELECTRONICS = {"battery", "esc", "receiver", "motor", "weapon_motor", "servo"}
SHELL = {"structure", "armor", "armour", "plate", "wedge", "lid", "cover", "tub", "fork"}
DRIVEN = {"wheel", "tyre", "pulley", "weapon", "shaft"}
TOL_MM = 0.5
SWITCH_REACH_MM = 40.0
MOTOR_KINDS = {"motor", "weapon_motor", "servo"}


def _hull(bodies):
    V = np.vstack([b.mesh.vertices for b in bodies])
    try:
        return Delaunay(V), V
    except QhullError:   # many nearly flat points on a whole mesh: the corners of the hull enclose the same space
        return Delaunay(V[ConvexHull(V, qhull_options="QJ").vertices], qhull_options="QJ"), V


def _sample(b, n=600):
    V = b.mesh.vertices
    if len(V) > n:
        V = V[np.linspace(0, len(V) - 1, n).astype(int)]
    return V


def _even(b, n):
    """(points, normals): about n points spread evenly over the surface, 0.1 mm proud of it (mesh corners crowd on
    shafts and roundings)."""
    P, N = b.surface(1.0)
    P = P[:-len(b.mesh.vertices)]                  # the sampler adds every mesh corner at the end
    k = np.linspace(0, len(P) - 1, min(n, len(P))).astype(int)
    N = N[k] / (np.linalg.norm(N[k], axis=1, keepdims=True) + 1e-9)
    return P[k] + N * 0.1, N


def _outside(hull, P, tol):
    """Points farther than ~tol outside the hull (tested by shrinking toward the hull centroid)."""
    inside = hull.find_simplex(P) >= 0
    if inside.all():
        return ~inside
    c = hull.points.mean(0)
    d = P - c
    nd = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    Q = P - d / nd * tol
    return ~(inside | (hull.find_simplex(Q) >= 0))


PROVEN_KEYS = ("proven_design", "reference_copy", "reference_cad", "reference_doc")


def proven(spec) -> bool:
    """A replica of a robot that already fights (its source declared): its as-built exposures are accepted as found."""
    raw = getattr(spec, "raw", {}) or {}
    return reference_on_file(spec) or any(documented(spec, raw.get(k)) for k in PROVEN_KEYS)


def documented(spec, claim) -> bool:
    """A claim to copy a real robot names its source and has photos to be compared with; the word alone proves nothing."""
    from .likeness import active

    return isinstance(claim, dict) and any(str(claim.get(k) or "").strip() for k in ("source", "evidence")) and active(spec)


def _exposed_ok(spec, p) -> bool:
    """`exposed: true` is honoured for a motor only on a proven replica; a new design must armour its motors (user
    2026-11-17: Disector, a real fighting robot, needs no added cover; a generated robot does)."""
    if not p._extra.get("exposed"):
        return False
    return p.kind not in MOTOR_KINDS or proven(spec)


def _exposed_severity(spec, p):
    """A motor declared `exposed` without a proven original is a warning (armour it, or name the original); undeclared blocks."""
    return WARNING if p._extra.get("exposed") else BLOCKER


def run(ctx):
    r, w = ctx.r, ctx.world
    out = []
    kind = {p.id: p.kind for p in r.spec.parts}
    shell = [b for b in w.bodies if b.part_idx is not None and kind.get(b.id) in SHELL]
    if not shell:
        ctx.not_checked.append("contain: no chassis/armour parts, so containment was not checked")
        return [note("contain.no_shell", G, "No chassis envelope", "No structure/armour parts to contain the electronics.")]
    hull, V = _hull(shell)
    driven = [b for b in w.bodies if kind.get(b.id) in DRIVEN]
    # 1. electronics inside the envelope
    bad = 0
    for b in w.bodies:
        p = r.spec.part(b.id) if b.part_idx is not None else None
        if p is None or p.kind not in ELECTRONICS or _exposed_ok(r.spec, p):
            continue
        P = _sample(b)
        o = _outside(hull, P, TOL_MM)
        if o.any() and driven:
            o[o] = ~measure.inside_any(driven, P[o])  # a shaft inside its own wheel/hub/weapon is fine
        if o.any():
            bad += 1
            out.append(fail("contain.electronics_exposed", G, _exposed_severity(r.spec, p), "Electronics outside the armour",
                            f"`{p.id}` has {o.mean() * 100:.0f} % of its surface outside the chassis envelope; a hit lands on it directly.")
                       .on(p.id).here(P[o][0])
                       .fix("Move it inside the chassis/armour. `exposed: true` is accepted for a motor only on a replica of a robot that "
                            "already fights (spec `proven_design: {robot, source}`); a new design must armour it."))
    if not bad:
        out.append(ok("contain.electronics", G, "Electronics are inside the armour", "Every battery, ESC, receiver and motor sits inside the chassis envelope."))
    # 2. wheels proud of the body
    wheels = [b for b in w.bodies if kind.get(b.id) == "wheel"]
    if wheels:
        body_lo, body_hi = V.min(0), V.max(0)
        wlo = min(b.aabb[0][2] for b in wheels)
        whi = max(b.aabb[1][2] for b in wheels)
        if wlo > body_lo[2] - 0.1:
            out.append(fail("contain.wheel_ground", G, BLOCKER, "Wheels do not stick out below the body",
                            f"Lowest wheel point z={wlo:.2f} is not below the body bottom z={body_lo[2]:.2f}; the body, not the wheels, rests on the floor.")
                       .on(*[b.id for b in wheels]))
        if r.spec.can_run_inverted and whi < body_hi[2] + 0.1:
            out.append(fail("contain.wheel_invert", G, BLOCKER, "Wheels do not reach the floor when inverted",
                            f"The robot is declared invertible but the top wheel point z={whi:.2f} is not above the body top z={body_hi[2]:.2f}.")
                       .on(*[b.id for b in wheels]).fix("Use larger wheels or lower the top armour so the wheels protrude on both faces."))
        if wlo <= body_lo[2] - 0.1 and (not r.spec.can_run_inverted or whi >= body_hi[2] + 0.1):
            out.append(ok("contain.wheels", G, "Wheels protrude as declared",
                          f"Wheels reach {body_lo[2] - wlo:.1f} mm below the body" + (f" and {whi - body_hi[2]:.1f} mm above it." if r.spec.can_run_inverted else ".")))
    # 3. wires inside
    if r.spec.wires:
        if not ctx.routes:
            ctx.not_checked.append("contain.wire_exposed: no wire routes (wiring skipped or failed)")
        else:
            ext = {wi.id for wi in r.spec.wires if wi._extra.get("external")}
            nb = 0
            for rt in ctx.routes:
                if rt.id in ext:
                    continue
                P = np.asarray(rt.points, float)
                if len(P) < 2:
                    continue
                S = np.vstack([a + (b2 - a) * t for a, b2 in zip(P, P[1:]) for t in np.linspace(0, 1, max(int(np.linalg.norm(b2 - a) / 0.5), 1), endpoint=False)] + [P[-1:]])
                o = _outside(hull, S, TOL_MM)
                if o.any():
                    nb += 1
                    out.append(fail("contain.wire_exposed", G, BLOCKER, "Wire runs outside the chassis",
                                    f"Wire `{rt.id}` leaves the chassis envelope for about {o.sum() * 0.5:.1f} mm.")
                               .on(rt.id).here(S[o][0]).fix("Route it inside, or mark the wire `external: true` if it is a deliberate outside port."))
            if not nb:
                out.append(ok("contain.wires", G, "Wires stay inside the chassis", f"{len(ctx.routes)} routes checked against the chassis envelope."))
    # 4. switch tool line
    for b in w.bodies:
        if kind.get(b.id) != "switch":
            continue
        others = [o for o in w.bodies if o is not b and not o.is_wire]
        sc = measure.Scene(others)
        lo, hi = b.aabb
        # aim from the part origin (the actuator body) first: the box centre is skewed by terminal tabs
        centres = [np.clip(b.M[:3, 3], lo, hi), (lo + hi) / 2]
        best, c, why = None, centres[0], {}
        for c in centres:
            for ax in range(3):
                for s in (-1, 1):
                    d = np.zeros(3)
                    d[ax] = s
                    face = c.copy()
                    face[ax] = (hi if s > 0 else lo)[ax] + 0.05 * s
                    ax2 = [i for i in range(3) if i != ax]
                    pts = np.array([face] + [face + np.eye(3)[i] * k for i in ax2 for k in (-0.8, 0.8)])
                    name = "+-"[s < 0] + "xyz"[ax]
                    if measure.inside_any(others, pts).any():
                        why.setdefault(name, f"starts inside another part at ({', '.join(f'{v:.1f}' for v in face)})")
                        continue
                    dist, _ = sc.first_hit(pts, np.tile(d, (len(pts), 1)), SWITCH_REACH_MM)
                    if np.all(~np.isfinite(dist)):
                        best = name
                        break
                    k = int(np.nanargmin(np.where(np.isfinite(dist), dist, np.inf)))
                    hp = pts[k] + d * dist[k]
                    who = next((o.id for o in others if o.sdf(hp[None] + d * 0.05)[0] < 0.1), "?")
                    hole = [f"{'xyz'[i]} {face[i]:.1f}" for i in ax2]
                    why.setdefault(name, f"hits `{who}` after {dist[k]:.1f} mm at ({', '.join(f'{v:.1f}' for v in hp)}); "
                                         f"a hole r >= 1.2 centred at {', '.join(hole)} clears it")
                if best:
                    break
            if best:
                break
        if best:
            out.append(ok("contain.switch_access", G, "Switch reachable from outside", f"`{b.id}` has a clear 1.6 mm tool line out along {best}."))
        else:
            out.append(fail("contain.switch_access", G, BLOCKER, "Switch cannot be reached from outside",
                            f"No straight 1.6 mm wide tool line from `{b.id}` leaves the robot within {SWITCH_REACH_MM:.0f} mm on any axis. "
                            + "; ".join(f"{k}: {v}" for k, v in why.items()))
                       .on(b.id).here(c).fix("Open a slot in the armour over the switch actuator."))
        # 5. switch lever throw clearance (the protruding lever must be able to slide along its throw axis)
        rp = r.parts[b.part_idx] if b.part_idx is not None else None
        props = (rp.cat.props or {}) if (rp is not None and rp.cat is not None) else {}
        travel_prop = (rp.part._extra.get("lever_travel_mm") if rp is not None else None) or props.get("lever_travel_mm")
        P_sw, _ = b.surface(0.4)
        V_loc = (np.linalg.inv(b.M) @ np.c_[P_sw, np.ones(len(P_sw))].T).T[:, :3]
        z_max, z_min = float(V_loc[:, 2].max()), float(V_loc[:, 2].min())
        tip_mask = V_loc[:, 2] >= z_max - 2.0
        tip_loc = V_loc[tip_mask]
        tip_dx = float(tip_loc[:, 0].max() - tip_loc[:, 0].min()) if len(tip_loc) else 0.0
        body_dx = float(V_loc[:, 0].max() - V_loc[:, 0].min())
        if travel_prop is not None or (z_max - z_min > 4.0 and 0.0 < tip_dx < 0.6 * body_dx):
            travel = float(travel_prop if travel_prop is not None else 2.5)
            tip_world = P_sw[tip_mask]
            x_mean = float(tip_loc[:, 0].mean())
            slide_ax = b.M[:3, 0] / (np.linalg.norm(b.M[:3, 0]) or 1.0)
            od = rp.part._extra.get("off_dir") if rp is not None else None
            if abs(x_mean) > 0.3:
                throw_dirs = [-np.sign(x_mean) * slide_ax]
            elif od is not None and np.linalg.norm(od) > 1e-6:
                od_u = np.asarray(od, float) / np.linalg.norm(od)
                throw_dirs = [od_u]
            else:
                throw_dirs = [slide_ax, -slide_ax]
            parts_others = [o for o in others if not o.fastener]
            clear_dir, hit_info = None, None
            for td in throw_dirs:
                blocked = None
                for t in np.linspace(0.5, travel, 6):
                    pts_t = tip_world + td * float(t)
                    p_lo, p_hi = pts_t.min(0), pts_t.max(0)
                    for o in parts_others:
                        if measure.aabb_overlap((p_lo, p_hi), o.aabb):
                            ins = o.inside(pts_t)
                            if ins.any():
                                blocked = (o.id, float(t), pts_t[ins][0], td)
                                break
                    if blocked is not None:
                        break
                if blocked is None:
                    clear_dir = td
                    break
                if hit_info is None or blocked[1] > hit_info[1]:
                    hit_info = blocked
            if clear_dir is not None:
                out.append(ok("contain.switch_travel", G, "Switch actuator has room to slide",
                              f"`{b.id}` lever can slide {travel:.1f} mm along ({', '.join(f'{v:.2f}' for v in clear_dir)}) without hitting the slot wall."))
            elif hit_info is not None:
                who, dist_t, hp, td = hit_info
                out.append(fail("contain.switch_travel", G, BLOCKER, "Switch has no room to move when toggled",
                                f"`{b.id}` lever needs {travel:.1f} mm of throw along ({', '.join(f'{v:.2f}' for v in td)}), "
                                f"but hits `{who}` after {dist_t:.1f} mm at ({', '.join(f'{v:.1f}' for v in hp)}).")
                           .on(b.id, who).here(hp)
                           .fix(f"Elongate the switch slot in `{who}` along ({', '.join(f'{v:.2f}' for v in td)}) by at least {travel:.1f} mm beyond the static lever footprint."))
    out.extend(line_of_sight(ctx))
    return out


SIGHT_KINDS = {"battery", "esc", "receiver", "motor", "servo"}  # shielded from every side, not just inside the hull
# a weapon motor is often the spinning hub itself (exposed by design); drive motors and servos are not
SHIELD_SKIP = {"battery", "esc", "receiver", "wire"}  # never armour; motors/servos/wheels/the switch body do shield (a wire under the switch in its slot is covered)
SIGHT_FRAC = 0.10                                  # more than this share of the surface seen straight from outside
SIGHT_POINTS = 400
WIRE_FRAC = 0.15
EDGE_ON = 0.05                                     # a face within 3 deg of edge-on to the view shows nothing: a ray skims
                                                   # out through the fitting gap beside a servo in its wall window


def _dirs():
    D = [np.array(v, float) for v in np.ndindex(3, 3, 3)]
    D = [d - 1 for d in D if np.any(d != 1)]
    D = [d / np.linalg.norm(d) for d in D]
    return [d for d in D if d[2] > -0.7]          # straight down is the floor


def _seen(shields, P, dirs, normals=None):
    """(fraction of points with a clear straight line out, best direction, its fraction). Casts body by body, only
    the rays still escaping and only into bodies whose box they touch (low memory: no merged scene). With `normals`,
    points whose face lies edge-on to the view don't count as seen."""
    if not shields:
        return 1.0, dirs[0], 1.0
    any_out = np.zeros(len(P), bool)
    best = (0.0, dirs[0])
    for d in dirs:
        O = P + d * 0.05
        D = np.tile(d, (len(P), 1))
        esc = np.ones(len(P), bool) if normals is None else np.abs(normals @ d) > EDGE_ON
        for sb in shields:
            idx = np.nonzero(esc)[0]
            if not len(idx):
                break
            lo, hi = sb.aabb
            m = measure._rays_touch_box(lo, hi, O[idx], D[idx])
            if not m.any():
                continue
            j = idx[m]
            esc[j[meshq.first_hit(sb.mesh, O[j], D[j])[1] >= 0]] = False
        any_out |= esc
        if esc.mean() > best[0]:
            best = (float(esc.mean()), d)
    return float(any_out.mean()), best[1], best[0]


def line_of_sight(ctx):
    """Electronics and wires visible straight from outside through an opening (an open top window passes the hull
    test but a hit or a pit hazard lands right on them). Rays from the part's surface in 21 directions (not down)
    must hit armour; electronics/switch/wires never shield each other. Ripsaw, 2026-11-16: top-plate window over
    battery, ESC and wires passed contain.electronics."""
    r, w = ctx.r, ctx.world
    kind = {p.id: p.kind for p in r.spec.parts}
    out, dirs = [], _dirs()

    def shield_for(skip):
        bs = [b for b in w.bodies if not b.is_wire and b.id not in skip and kind.get(b.id) not in SHIELD_SKIP]
        return sorted(bs, key=lambda b: -float(np.prod(b.aabb[1] - b.aabb[0])))   # big armour first: fewer casts

    bad = 0
    for b in w.bodies:
        p = r.spec.part(b.id) if b.part_idx is not None else None
        if p is None or p.kind not in SIGHT_KINDS or _exposed_ok(r.spec, p):
            continue
        P, N = _even(b, SIGHT_POINTS)
        frac, d, fd = _seen(shield_for({b.id}), P, dirs, N)
        if fd > SIGHT_FRAC:
            bad += 1
            out.append(fail("contain.line_of_sight", G, _exposed_severity(r.spec, p), "Electronics visible through an opening",
                            f"`{b.id}`: {fd * 100:.0f} % of its surface has a clear straight line out along "
                            f"({d[0]:+.1f}, {d[1]:+.1f}, {d[2]:+.1f}) ({frac * 100:.0f} % from some direction); nothing "
                            f"armours it there.").on(b.id).here(P[0])
                       .fix("Close the opening over it (lid / cover plate), or move it behind a wall; a deliberately "
                            "open bay needs `exposed: true` with a reason."))
    routes = {rt.id: rt for rt in (ctx.routes or [])}
    ext = {wi.id for wi in r.spec.wires if wi._extra.get("external")}
    shield = shield_for(set()) if routes else None
    for wid, rt in routes.items():
        if wid in ext:
            continue
        P = np.asarray(rt.points, float)
        if len(P) < 2:
            continue
        S = np.vstack([a + (b2 - a) * t for a, b2 in zip(P, P[1:]) for t in np.linspace(0, 1, max(int(np.linalg.norm(b2 - a) / 1.0), 1), endpoint=False)])
        frac, d, fd = _seen(shield, S, dirs)
        if fd > WIRE_FRAC:
            bad += 1
            out.append(fail("contain.wire_line_of_sight", G, BLOCKER, "Wire visible through an opening",
                            f"Wire `{wid}`: {fd * 100:.0f} % of its run is in straight view from outside along "
                            f"({d[0]:+.1f}, {d[1]:+.1f}, {d[2]:+.1f}).").on(wid).here(S[0])
                       .fix("Route it under a cover or close the opening above it."))
    if not bad:
        out.append(ok("contain.line_of_sight", G, "Electronics and wires are shielded",
                      "No battery, ESC, receiver or wire run is in straight view from outside."))
    return out
