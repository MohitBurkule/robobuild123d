"""Collisions: static overlaps, joint sweeps, spinning-weapon sweeps, and "what holds this part" (port of interference.rs)."""

from __future__ import annotations

import math

import numpy as np
from scipy import ndimage

from .. import catalog, geom, measure, xform
from .. import world as world_mod
from ..finding import BLOCKER, WARNING, fail, note, ok
from ..spec import ELECTRONIC, STRUCTURAL
from . import gears
from .arm_sweep import SPIN_WEAPONS
from .waiver import valid
from .power import spin_axis  # one shared helper (also used by spinner)

G = "interference"
INF = math.inf


def allowed_depth(r, a, b, moving=False) -> float:
    """Maximum overlap depth allowed between two bodies, from the spec and from how parts are meant to fit together.

    An `allow_overlap` deeper than a fit is for linkages, which a sweep of one joint alone pulls apart: it counts while
    a joint is swept (`moving`), and is cut to BLANKET_ALLOW_MM for parts standing where they were modelled."""
    allow = r.profile.contact_tol_mm
    for ao in r.spec.allow_overlap:
        if (ao.a == a.id and ao.b == b.id) or (ao.a == b.id and ao.b == a.id):
            d = ao.max_depth_mm if ao.max_depth_mm is not None else 0.5
            allow = max(allow, d if moving else min(d, BLANKET_ALLOW_MM))

    def part(x):
        return r.parts[x.part_idx].part if x.part_idx is not None and x.part_idx < len(r.parts) else None

    pa, pb = part(a), part(b)
    if pa is not None and pb is not None:
        if _own_bell(r, a, b) or _own_bell(r, b, a):
            return INF  # an outrunner's bell round its own stator: the catalog models the 0.4 mm air gap (kin.* judge the pair)
        if pa.fused_with == pb.id or pb.fused_with == pa.id:
            return INF
        if pa.tyre_of == pb.id or pb.tyre_of == pa.id:
            allow = max(allow, 1.0)
        for x, y in ((pa, pb), (pb, pa)):
            if x.belt is not None and y.id in (x.belt.pulleys or []):
                allow = max(allow, 0.8)
            if x.weapon is not None and (x.weapon.motor == y.id and _drives(r, y) or x.weapon.locking_bar == y.id and y.kind == "locking_bar"):
                allow = max(allow, 1.0e3)
    for x, y in ((a, b), (b, a)):
        if x.fastener:
            f = next((f for f in r.spec.fasteners if f.id == x.id), None)
            if f is not None and f.threads_into == y.id:
                return INF  # fastener_seat.pilot_open judges whether the pilot is there
    return allow


def _drives(r, p) -> bool:
    """`p` can turn or push a weapon: a motor, a servo, or a catalogue part of another kind (a ram). A battery named as
    `weapon.motor` may not overlap the weapon."""
    if p.kind in ("motor", "weapon_motor", "weapon_motor_stator", "servo"):
        return True
    rp = next((x for x in r.parts if x.part.id == p.id), None)
    return rp is not None and rp.cat is not None and p.kind not in ELECTRONIC | STRUCTURAL


def _listed(r, a, b):
    """The `allow_overlap` entry of the pair; None without one, or when one is the other's own shaft (`shaft_of`), drawn twice."""
    if any(r.parts[x.part_idx].part._extra.get("shaft_of") == y.id for x, y in ((a, b), (b, a)) if x.part_idx is not None):
        return None
    return next((ao for ao in r.spec.allow_overlap if {ao.a, ao.b} == {a.id, b.id}), None)


def _own_bell(r, stator, bell) -> bool:
    """`stator`'s catalog entry names `bell`'s catalog entry as its rotor half (gr1507 / gr1507_can, split outrunners):
    the two are one COTS motor, and the bell turns round its stator by construction."""
    rs = r.parts[stator.part_idx] if stator.part_idx is not None and stator.part_idx < len(r.parts) else None
    rb = r.parts[bell.part_idx] if bell.part_idx is not None and bell.part_idx < len(r.parts) else None
    if rs is None or rb is None or rs.cat is None or rb.cat is None:
        return False
    if not (rs.cat.props or {}).get("rotor_part") or rs.cat.props["rotor_part"] != rb.cat.id:
        return False
    # placed as one motor: same origin, same axis (local X); a bell placed off its stator is still judged
    Ms, Mb = np.asarray(stator.M, float), np.asarray(bell.M, float)
    return bool(np.linalg.norm(Ms[:3, 3] - Mb[:3, 3]) < 0.05 and abs(float(Ms[:3, 0] @ Mb[:3, 0])) > 0.9995)


BLANKET_ALLOW_MM = 2.0  # an allow_overlap deeper than this is not a fit tolerance any more
BULK_MM3, BULK_LAYER_MM = 20.0, 0.5  # an allowed overlap is a fit: inserts, dowels and D-shafts share under 12 mm3, a stretched tyre more but as a thin skin


def rotor_ids(r, weapon_part) -> set:
    """Part ids that turn with a spinning weapon: parts in its `rotates_with` group, plus its descendants along the
    `parent` chain that do not declare a different motion group. They cannot be hit by their own sweep."""
    wp = weapon_part
    group = wp.rotates_with if wp.rotates_with not in (None, "fixed") else None
    parts = {q.id: q for q in r.spec.parts}
    out = {wp.id}
    for q in r.spec.parts:
        if group is not None and q.rotates_with == group:
            out.add(q.id)
            continue
        if q.rotates_with not in (None, group):
            continue  # e.g. a bearing outer race or a `fixed` part hung off the rotor in the tree
        seen, cur = set(), q
        while cur is not None and cur.parent and cur.parent not in seen:
            seen.add(cur.parent)
            if cur.parent == wp.id:
                out.add(q.id)
                break
            cur = parts.get(cur.parent)
            if cur is not None and cur.rotates_with not in (None, group):
                break
    return out


def riding_fasteners(r, moved) -> set:
    """Fastener ids that move with a set of parts: a screw through, or threaded into, one of them turns with it
    (drisk bolts, prop-mount screws). Fasteners have no `parent`, so without this they stay put while their parts move."""
    out = set()
    for f in r.spec.fasteners:
        ids = set(f.through or []) | ({f.threads_into} if f.threads_into else set())
        rw = (f._extra or {}).get("rotates_with") if hasattr(f, "_extra") else None
        if rw == "fixed":
            continue
        if ids & moved:
            out.add(f.id)
    return out


def blanket_allowances(r):
    out = []
    for ao in r.spec.allow_overlap:
        dep = ao.max_depth_mm if ao.max_depth_mm is not None else 0.5
        if dep > BLANKET_ALLOW_MM:
            out.append(fail("interference.blanket_allow", G, WARNING, "Overlap allowance deeper than a fit",
                            f"`allow_overlap` lets `{ao.a}` and `{ao.b}` overlap by up to {dep:g} mm ({ao.reason or 'no reason given'}); "
                            f"that depth is never reported while a joint moves, and {BLANKET_ALLOW_MM:g} mm is the limit where the parts stand.")
                       .on(ao.a, ao.b).expect(f"<= {BLANKET_ALLOW_MM:g} mm", f"{dep:g} mm")
                       .fix("Model the real fit (bore, pocket, clearance hole) so the parts only touch, or keep the allowance to a press-fit depth."))
    return out


ESCAPE_PAIRS = 16  # measured escape moves for the first N colliding pairs (each costs ~50 mesh booleans)


def feature_note(ctx, a, b, at):
    """Which catalogue feature of a or b the overlap is on, measured: a shaft (with its true profile radius, a D-flat
    shaft's corners reach past its nominal radius) or a rigid lead / connector stub ending at a port."""
    if at is None:
        return ""
    P = np.asarray(at, float)
    r = ctx.r
    notes = []
    for x, y in ((a, b), (b, a)):
        if x.part_idx is None:
            continue
        rp = r.parts[x.part_idx]
        cat = rp.cat
        if cat is None:
            continue
        R = x.M[:3, :3]
        if cat.shaft:
            o = x.M[:3, 3] + R @ np.asarray(cat.shaft.get("at", [0, 0, 0]), float)
            d = R @ np.asarray(cat.shaft["dir"], float)
            d = d / np.linalg.norm(d)
            t = (P - o) @ d
            rad = np.linalg.norm((P - o) - t * d)
            if -0.5 <= t <= float(cat.shaft.get("len", 10)) + 0.5 and rad <= float(cat.shaft.get("dia", 3)):
                V = np.asarray(x.mesh.vertices) - o
                tv = V @ d
                sel = (tv > t - 1.0) & (tv < t + 1.0)
                rv = np.linalg.norm(V[sel] - np.outer(tv[sel], d), axis=1) if sel.any() else np.array([0.0])
                rmax = float(rv[rv <= float(cat.shaft.get("dia", 3))].max(initial=0.0))
                notes.append(f"It is on `{x.id}`'s shaft (nominal d {cat.shaft.get('dia')} mm; its profile reaches r "
                             f"{rmax:.2f} mm here, e.g. D-flat corners): a hole in `{y.id}` round it needs r >= {rmax + 0.3:.2f} mm "
                             f"(profile + 0.3 fit), or a matching D shape.")
        for pname, pl in (cat.ports or {}).items():
            q = x.M[:3, 3] + R @ np.asarray(pl, float)
            c = x.M[:3, 3]
            seg = q - c
            L = float(np.linalg.norm(seg))
            if L < 1e-6:
                continue
            u = float(np.clip((P - c) @ seg / L ** 2, 0, 1))
            if u > 0.5 and np.linalg.norm(P - (c + u * seg)) < 3.0:
                notes.append(f"It is on `{x.id}`'s lead / connector toward port `{pname}` at ({', '.join(f'{v:.1f}' for v in q)}): "
                             f"the lead is rigid geometry {L:.0f} mm from the part origin and turns with `rot`. Point it into "
                             f"free space (`robot probe spec.json --place {x.id}` tries every yaw).")
                break
    return " ".join(notes)


def _add_escape(ctx, f, a, b, allow):
    """Append the measured smallest clearing moves to an overlap finding (message + machine-readable hints)."""
    from .. import escape

    r = ctx.r
    try:
        opts = escape.options(ctx.world, a, b, allow, lambda x, y: allowed_depth(r, x, y),
                              carry=lambda pid: descendants(r, pid))
    except Exception as e:  # noqa: BLE001  never let the hint kill the check
        ctx.not_checked.append(f"interference: escape moves for `{a.id}`/`{b.id}` not measured ({e})")
        return
    f.message += " " + escape.summary(opts)
    try:
        note = feature_note(ctx, a, b, f.at)
    except Exception:  # noqa: BLE001
        note = ""
    if note:
        f.message += " " + note
    for m in [m for m in opts if not m.new_hits][:3]:
        f.hint(f"{m.part}.at", "move", round(m.mm, 2), why=f"shift {m.axis} {m.vec}", parts=[m.part], kind="move")


def run(ctx):
    r, w = ctx.r, ctx.world
    out = blanket_allowances(r)
    bad = checked = 0
    n = len(w.bodies)
    for i in range(n):
        a = w.bodies[i]
        for j in range(i + 1, n):
            b = w.bodies[j]
            if not measure.aabb_overlap(a.aabb, b.aabb):
                continue
            allow = allowed_depth(r, a, b)
            if math.isinf(allow):
                continue
            checked += 1
            o = measure.overlap(a, b, cap=allow)
            if o is not None and o.depth <= allow and o.volume > BULK_MM3 and o.layer > BULK_LAYER_MM and (ao := _listed(r, a, b)) is not None:
                sev = WARNING if valid(ao.reason, r.spec) else BLOCKER  # the original robot has it too, part by part
                bad += sev == BLOCKER
                out.append(fail("interference.allowed_bulk", G, sev, "One part runs through another",
                                f"`allow_overlap` lists `{a.id}` and `{b.id}`, but they share {o.volume:.0f} mm3, {o.layer:.1f} mm thick on average: "
                                f"no fit squeezes that much.").on(a.id, b.id).here(o.at)
                           .expect(f"at most {BULK_MM3:g} mm3, or a skin under {BULK_LAYER_MM:g} mm", f"{o.volume:.0f} mm3, {o.layer:.1f} mm")
                           .fix("Cut the pocket or bore one part needs in the other, and leave only the press fit overlapping."))
            elif o is not None and o.depth > allow:
                from .asm_dump import known_interference

                why = known_interference(ctx, a.id, b.id, float(o.volume))
                if why:   # the original interferes the same way: a known waiver citing the SolidWorks report
                    out.append(note("interference.known", G, "Overlap also present in the reference assembly",
                                    f"`{a.id}` and `{b.id}` overlap by {o.depth:.2f} mm ({o.volume:.1f} mm3): {why}.").on(a.id, b.id).here(o.at))
                    continue
                bad += 1
                f = (fail("interference.overlap", G, BLOCKER, "Parts collide",
                          f"`{a.id}` and `{b.id}` overlap by {o.depth:.2f} mm (about {o.volume:.1f} mm3).")
                     .on(a.id, b.id).here(o.at)
                     .expect(f"overlap <= {allow:.2f} mm (touching is fine)", f"{o.depth:.2f} mm")
                     .fix("Move or resize one of them, cut a pocket in the housing, or list a deliberate press fit in `allow_overlap`."))
                if bad <= ESCAPE_PAIRS:
                    _add_escape(ctx, f, a, b, allow)
                out.append(f)
    if bad == 0:
        out.append(ok("interference.overlap", G, "No parts collide",
                      f"{checked} touching or overlapping pairs checked; touching is allowed, overlap deeper than "
                      f"{r.profile.contact_tol_mm:.2f} mm is not."))
    if ctx.opts.deep:
        out.extend(joint_sweeps(ctx))
        out.extend(spin_sweeps(ctx))
    else:
        ctx.not_checked.append("Joint range sweeps and spinning-weapon sweep (fast mode skipped them)")
    out.extend(wheel_clearance(ctx))
    out.extend(captive(ctx))
    return out


WHEEL_CLEARANCE_MM = 1.0  # running clearance between a wheel or tyre and anything that does not turn with it
HUB_METHODS = {"press_fit", "shaft", "pin", "screw", "glue", "interlock", "snap", "tape", "velcro"}


def wheel_axis(r, w, i):
    """(origin, unit axis) a wheel turns about: its revolute joint, else its catalog axle, else its thinnest local axis."""
    b = w.bodies[i]
    rp = r.parts[b.part_idx]
    j = rp.part.joint
    if j is not None and j.kind == "revolute":
        pb = w.body(rp.part.parent) if rp.part.parent else None
        PM = pb.M if pb is not None else np.eye(4)
        ax = PM[:3, :3] @ np.asarray(j.axis, float)
        if np.linalg.norm(ax) > 1e-9:
            return (PM @ np.append(np.asarray(j.pivot, float), 1.0))[:3], ax / np.linalg.norm(ax)
    if rp.cat is not None and rp.cat.shaft is not None:
        sh = rp.cat.shaft
        ax = b.M[:3, :3] @ np.asarray(sh.get("dir", [1, 0, 0]), float)
        return (b.M @ np.append(np.asarray(sh.get("at", [0, 0, 0]), float), 1.0))[:3], ax / np.linalg.norm(ax)
    lo, hi = b.geom.bounds
    k = int(np.argmin(hi - lo))
    ax = b.M[:3, :3] @ np.eye(3)[k]
    return (b.M @ np.append((lo + hi) / 2, 1.0))[:3], ax / np.linalg.norm(ax)


def wheel_clearance(ctx):
    """Running clearance of wheels and tyres: the wheel revolved about its axle must keep WHEEL_CLEARANCE_MM from every
    part that does not turn with it (pocket walls, wedge, armour). Distances are measured in the (radius, axial) plane, so
    a surface of revolution is handled exactly up to the 0.5 mm surface sampling."""
    from scipy.spatial import cKDTree

    r, w = ctx.r, ctx.world
    out = []
    clr = WHEEL_CLEARANCE_MM
    turning = {}
    for i, b in enumerate(w.bodies):
        if b.part_idx is None:
            continue
        p = r.parts[b.part_idx].part
        if p.kind == "wheel" or p.tyre_of:
            turning[b.id] = i
    if not turning:
        return out
    hub = {}
    for c in r.spec.connections:
        if c.method in HUB_METHODS:
            hub.setdefault(c.a, set()).add(c.b)
            hub.setdefault(c.b, set()).add(c.a)
    for f in r.spec.fasteners:
        ids = set(f.through or []) | ({f.threads_into} if f.threads_into else set())
        for x in ids:
            hub.setdefault(x, set()).update(ids - {x})
    bad = 0
    for wid, i in sorted(turning.items()):
        b = w.bodies[i]
        p = r.parts[b.part_idx].part
        origin, axis = wheel_axis(r, w, i)
        skip = set(hub.get(wid, ())) | descendants(r, wid) | set(turning)
        if p.tyre_of:
            skip.add(p.tyre_of)
        skip |= {q.id for q in r.spec.parts if q.tyre_of == wid}

        def ra(P):
            q = np.atleast_2d(P) - origin
            a = q @ axis
            return np.linalg.norm(q - np.outer(a, axis), axis=1), a

        pts, _ = b.surface(0.5)
        wr, wa = ra(pts)
        tree = cKDTree(np.c_[wr, wa])
        rmax, amin, amax = float(wr.max()), float(wa.min()), float(wa.max())
        nb = max(int(math.ceil((amax - amin) / 0.5)), 1)
        rbin = np.zeros(nb)
        np.maximum.at(rbin, np.clip(((wa - amin) / 0.5).astype(int), 0, nb - 1), wr)
        worst = {}
        for o in w.bodies:
            if o is b or o.is_wire or o.fastener or o.id in skip:
                continue
            ad = allowed_depth(r, b, o)
            if math.isinf(ad) or ad >= 1.0e3:
                continue
            cr, ca = ra(_corners(o.aabb))
            if ca.max() < amin - clr or ca.min() > amax + clr:
                continue
            if not measure.aabb_overlap(b.aabb, o.aabb, rmax + clr):
                continue
            P, _ = o.surface(0.5)
            pr, pa = ra(P)
            m = (pr <= rmax + clr) & (pa >= amin - clr) & (pa <= amax + clr)
            if not m.any():
                continue
            P, pr, pa = P[m], pr[m], pa[m]
            d, _ = tree.query(np.c_[pr, pa])
            inside = (pa >= amin) & (pa <= amax) & (pr < rbin[np.clip(((pa - amin) / 0.5).astype(int), 0, nb - 1)])
            d = np.where(inside, 0.0, d)
            k = int(np.argmin(d))
            if d[k] < clr:
                worst[o.id] = (float(d[k]), P[k])
        for oid, (g, at) in sorted(worst.items()):
            bad += 1
            out.append(fail("interference.wheel_clearance", G, WARNING, "Wheel has no running clearance",
                            f"`{wid}` turning about its axle comes within {g:.2f} mm of `{oid}`; it needs {clr:.1f} mm so tyre "
                            f"squash, flex and debris do not make it rub.")
                       .on(wid, oid).here(at).expect(f">= {clr:.1f} mm", f"{g:.2f} mm")
                       .fix("Open the wheel pocket so it clears the wheel by 1 mm on every side (radius and both faces)."))
    if bad == 0:
        out.append(ok("interference.wheel_clearance", G, "Wheels run clear",
                      f"{len(turning)} wheels and tyres keep at least {clr:.1f} mm from every part that does not turn with them."))
    return out


def descendants(r, root):
    s = {root}
    while True:
        before = len(s)
        for p in r.spec.parts:
            if p.parent and p.parent in s:
                s.add(p.id)
        if len(s) == before:
            return s


def joint_sweeps(ctx):
    r, w0 = ctx.r, ctx.world
    mesh = gears.meshed(r.spec)  # turned together, at their ratio, by the gears group
    out, anyj = [], False
    for rp in r.parts:
        j = rp.part.joint
        if j is None:
            continue
        anyj = True
        moved = descendants(r, rp.part.id)
        riders = riding_fasteners(r, moved)
        i0 = w0.index(rp.part.id)
        lo, hi = min(j.min, j.max), max(j.min, j.max)
        step = 0.8 if j.kind == "prismatic" else 3.0
        n = int(min(max(math.ceil((hi - lo) / step), 1), 80))
        worst = {}
        for k in range(n + 1):
            v = lo + (hi - lo) * k / n
            w = world_mod.World.build(r, {rp.part.id: v})
            # Bodies that do not move are identical to the start world; reuse them (cached meshes / manifolds).
            for idx, b in enumerate(w.bodies):
                if b.id not in moved and idx < len(w0.bodies) and w0.bodies[idx].id == b.id:
                    w.bodies[idx] = w0.bodies[idx]
            if riders:
                dM = w.bodies[i0].M @ np.linalg.inv(w0.bodies[i0].M)
                for idx, b in enumerate(w.bodies):
                    if b.id in riders:
                        w.bodies[idx] = b.placed(dM @ b.M)
            moved_all = moved | riders
            for a in w.bodies:
                if a.id not in moved_all:
                    continue
                for b in w.bodies:
                    if b.id in moved_all or not measure.aabb_overlap(a.aabb, b.aabb):
                        continue
                    if frozenset((a.id, b.id)) in mesh:
                        continue
                    allow = allowed_depth(r, a, b, moving=True)
                    if math.isinf(allow):
                        continue
                    o = measure.overlap(a, b, cap=allow)
                    if o is not None and o.depth > allow:
                        key = (a.id, b.id)
                        if key not in worst or o.depth > worst[key][0]:
                            worst[key] = (o.depth, v, o.at)
        unit = "mm" if j.kind == "prismatic" else "deg"
        for (a, b), (depth, v, at) in sorted(worst.items()):
            out.append(fail("interference.sweep", G, BLOCKER, "Moving part hits another part",
                            f"`{a}` moving on joint `{rp.part.id}` runs into `{b}` (depth {depth:.2f} mm) at {v:.1f} {unit}.")
                       .on(a, b).here(at)
                       .expect(f"no contact anywhere in {lo:.0f}..{hi:.0f} {unit}", f"contact at {v:.1f} {unit}")
                       .fix("Limit the joint range (`min`/`max`), move the pivot, or cut clearance into the part it hits."))
        spun = _riding_rotors(ctx, rp.part.id, moved | riders, lo, hi, n)
        out.extend(spun)
        if not worst and not spun:
            out.append(ok("interference.sweep", G, "Joint sweep is clear",
                          f"`{rp.part.id}` swept {lo:.0f}..{hi:.0f} {unit} in {n} steps without hitting anything."))
    if not anyj:
        out.append(note("interference.sweep", G, "No joints to sweep", "No part has a joint."))
    return out


SPUN_MM3 = 2.0  # of a fixed part inside the turning weapon, on a 0.5 mm grid: less is grid noise


def _riding_rotors(ctx, joint_id, moved, lo, hi, n):
    """A spinning weapon on a moving arm, as the full disc it sweeps, against the parts that stay behind, at every arm step."""
    r, w0 = ctx.r, ctx.world
    out = []
    for i, b in enumerate(w0.bodies):
        wd = r.parts[b.part_idx].part.weapon if b.part_idx is not None else None
        if wd is None or wd.kind not in SPIN_WEAPONS or b.id not in moved or b.id == joint_id:
            continue
        sa = spin_axis(w0, r, i)
        if sa is None:
            continue
        rotor = rotor_ids(r, r.parts[b.part_idx].part)
        rotor |= riding_fasteners(r, rotor)
        revs = [(m, Revolved.build(m, *sa, 0.5)) for m in w0.bodies if (m.id == b.id or m.id in rotor) and not m.is_wire]
        if any(rv is None for _, rv in revs):
            ctx.not_checked.append(f"`{b.id}` spinning while joint `{joint_id}` moves: too large to rasterise")
            continue
        fixed = {}
        for o in w0.bodies:
            if o.is_wire or o.id in moved or o.id in rotor:
                continue
            occ, glo, h = geom.voxelize(o.mesh, 0.5, o.aabb[0], o.aabb[1])
            P = glo + (np.argwhere(occ) + 0.5) * h
            use = [rv for m, rv in revs if allowed_depth(r, m, o, moving=True) <= r.profile.contact_tol_mm]
            if len(P) and use:
                fixed[o.id] = (P, use, float(np.prod(h)) if np.ndim(h) else float(h) ** 3)
        worst = {}
        for k in range(n + 1):
            v = lo + (hi - lo) * k / n
            back = w0.bodies[i].M @ np.linalg.inv(world_mod.World.build(r, {joint_id: v}).bodies[i].M)
            for oid, (P, use, mm3) in fixed.items():
                Q = xform.apply(back, P)
                hit = np.zeros(len(Q), bool)
                for rv in use:
                    hit |= rv.near(Q, 0)
                vol = float(hit.sum()) * mm3
                if vol > max(SPUN_MM3, worst.get(oid, (0,))[0]):
                    worst[oid] = (vol, v, P[int(np.argmax(hit))])
        for oid, (vol, v, at) in sorted(worst.items()):
            out.append(fail("interference.sweep_spin", G, BLOCKER, "Weapon on a moving arm cuts the robot",
                            f"`{b.id}` spinning, with joint `{joint_id}` at {v:.0f}, sweeps through `{oid}` (about {vol:.0f} mm3).")
                       .on(b.id, oid).here(at).fix(f"Limit the range of `{joint_id}`, move the pivot, or clear the part out of the swept disc."))
    return out


def _corners(bb):
    lo, hi = bb
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])


class Revolved:
    """Occupancy of a part revolved about an axis, on a grid of (radius, axial position)."""

    def __init__(self, origin, axis, cell, nr, na, amin, occ):
        self.origin, self.axis, self.cell, self.nr, self.na, self.amin, self.occ = origin, axis, cell, nr, na, amin, occ

    def _ra(self, P):
        q = np.atleast_2d(P) - self.origin
        a = q @ self.axis
        r = np.linalg.norm(q - np.outer(a, self.axis), axis=1)
        return r, a

    @staticmethod
    def build(body, origin, axis, cell):
        q = _corners(body.aabb) - origin
        a = q @ axis
        rmax = float(np.linalg.norm(q - np.outer(a, axis), axis=1).max())
        amin, amax = float(a.min()), float(a.max())
        nr = int(math.ceil(rmax / cell)) + 2
        na = int(math.ceil((amax - amin) / cell)) + 2
        if nr * na > 4_000_000:
            return None
        lo, hi = body.aabb[0] - 0.2, body.aabb[1] + 0.2
        if np.prod(np.ceil((hi - lo) / cell)) > 40_000_000:
            return None
        occ3, glo, h = geom.voxelize(body.mesh, cell, lo, hi)
        rv = Revolved(origin, axis, cell, nr, na, amin, np.zeros((na, nr), bool))
        idx = np.argwhere(occ3)
        if len(idx):
            P = glo + (idx + 0.5) * h
            r, aa = rv._ra(P)
            ir = (r / cell).astype(np.int64)
            ia = np.floor((aa - amin) / cell).astype(np.int64)
            m = (ir >= 0) & (ia >= 0) & (ir < nr) & (ia < na)
            rv.occ[ia[m], ir[m]] = True
        return rv

    def near(self, P, pad: int):
        """Occupied within `pad` cells, for each point."""
        occ = self.occ if pad <= 0 else ndimage.binary_dilation(self.occ, np.ones((2 * pad + 1, 2 * pad + 1), bool))
        r, a = self._ra(P)
        ir = (r / self.cell).astype(np.int64)
        ia = np.floor((a - self.amin) / self.cell).astype(np.int64)
        m = (ir >= 0) & (ia >= 0) & (ir < self.nr) & (ia < self.na)
        out = np.zeros(len(ir), bool)
        out[m] = occ[ia[m], ir[m]]
        return out


def spin_sweeps(ctx):
    r, w = ctx.r, ctx.world
    out = []
    pad_close = max(int(math.ceil(r.profile.min_clearance_moving_mm / 0.5)), 1)
    mesh = gears.meshed(r.spec)
    for i, b in enumerate(w.bodies):
        if b.part_idx is None:
            continue
        wd = r.parts[b.part_idx].part.weapon
        if wd is None or wd.kind not in SPIN_WEAPONS:
            continue
        sa = spin_axis(w, r, i)
        if sa is None:
            continue
        origin, axis = sa
        # The whole rotor turns: the weapon plus the parts that rotate with it (shaft, hub, screws, nuts). Rotor parts are
        # swept too, and never tested against each other.
        rotor = rotor_ids(r, r.parts[b.part_idx].part)
        rotor |= riding_fasteners(r, rotor)
        members = [b] + [w.bodies[k] for k in range(len(w.bodies)) if k != i and w.bodies[k].id in rotor and not w.bodies[k].is_wire]
        revs = []
        for m in members:
            rv = Revolved.build(m, origin, axis, 0.5)
            if rv is None:
                break
            revs.append((m, rv))
        if len(revs) < len(members):
            bad = members[len(revs)].id
            out.append(fail("interference.spin", G, WARNING, "Weapon sweep not checked", f"`{bad}` is too large to rasterise.").on(b.id))
            ctx.not_checked.append(f"Spinning sweep of `{b.id}`: `{bad}` too large to rasterise")
            continue
        reach = max(rv.nr * rv.cell for _, rv in revs) + 1.0
        tol = r.profile.contact_tol_mm
        hits = {}
        for j, o in enumerate(w.bodies):
            if j == i or o.is_wire or o.id in rotor:
                continue
            ad = allowed_depth(r, b, o)
            if math.isinf(ad) or ad >= 1.0e3:  # the weapon's own motor, its locking bar, fused/threaded parts
                continue
            q = _corners(o.aabb) - origin
            rad = np.linalg.norm(q - np.outer(q @ axis, axis), axis=1)
            size = float(np.linalg.norm(o.aabb[1] - o.aabb[0]))
            if not np.any(rad < reach + size):
                continue
            P = None
            for m, rv in revs:
                if m is not b and allowed_depth(r, m, o) > tol:
                    continue  # a declared running fit (shaft in its bearing, hub on the motor bell)
                if frozenset((m.id, o.id)) in mesh:
                    continue
                if P is None:
                    occ, glo, h = geom.voxelize(o.mesh, 0.5, o.aabb[0], o.aabb[1])
                    idx = np.argwhere(occ)
                    P = glo + (idx + 0.5) * h if len(idx) else np.zeros((0, 3))
                    pr, _ = rv._ra(P)
                    P = P[pr <= reach]
                if not len(P):
                    break
                hit = rv.near(P, 0)
                close = ~hit & rv.near(P, pad_close)
                if hit.any():
                    hits[o.id] = (True, P[np.argmax(hit)], m.id)
                    break
                if close.any() and o.id not in hits:
                    hits[o.id] = (False, P[np.argmax(close)], m.id)
        for oid, (hit, at, mid) in sorted(hits.items()):
            via = "" if mid == b.id else f" (its rotor part `{mid}`)"
            if hit:
                out.append(fail("interference.spin", G, BLOCKER, "Spinning weapon hits the robot",
                                f"`{b.id}`{via} spinning sweeps through `{oid}`.").on(b.id, oid).here(at)
                           .fix("Move the part out of the swept disc, shrink the weapon, or add an explicit gap of at least 1 mm."))
            else:
                out.append(fail("interference.spin_clearance", G, WARNING, "Spinning weapon has almost no clearance",
                                f"`{oid}` is within {r.profile.min_clearance_moving_mm:.1f} mm of the sweep of `{b.id}`{via}; bearings, flex and hits will make them touch.")
                           .on(b.id, oid).here(at)
                           .fix("Leave at least 1 mm between a spinning weapon and anything fixed."))
        if not hits:
            out.append(ok("interference.spin", G, "Weapon sweep is clear", f"`{b.id}` and {len(members) - 1} rotor part(s) swept a full turn without touching another part."))
    return out


CAPTIVE_MAX_PLAY_MM = 0.5  # a part is captive only if it cannot move more than this in any of the 6 axis directions
SKIP_KINDS = {"structure", "wedge", "armor", "plate", "fork"}
MUST = {"battery", "motor", "weapon_motor", "servo"}
SHOULD = {"esc", "receiver", "switch", "insert", "nut", "bearing", "shaft", "pin"}
DIRS = [("+x", (1, 0, 0)), ("-x", (-1, 0, 0)), ("+y", (0, 1, 0)), ("-y", (0, -1, 0)), ("+z", (0, 0, 1)), ("-z", (0, 0, -1))]


def captive(ctx):
    r, w = ctx.r, ctx.world
    out = []
    slop = min(r.profile.capture_slop_mm, CAPTIVE_MAX_PLAY_MM)
    checked = loose_ok = 0
    cmap = {}
    for i, b in enumerate(w.bodies):
        if b.part_idx is None:
            continue
        p = r.parts[b.part_idx].part
        if p.kind in SKIP_KINDS:
            continue
        grown = np.array([b.aabb[0] - slop - 0.3, b.aabb[1] + slop + 0.3])
        near = []
        for j, o in enumerate(w.bodies):
            if j == i or o.is_wire or not measure.aabb_overlap(o.aabb, grown):
                continue
            ad = allowed_depth(r, b, o)
            if ad >= 1.0e3:
                continue
            near.append((o, ad))
        free, blockers = [], []
        for name, d in DIRS:
            blocked = False
            for o, ad in near:
                # overlap depth = half the slab thickness, so add twice the threshold:
                # blocked exactly when the gap to `o` is smaller than `slop`.
                shift = np.asarray(d, float) * (slop + 2 * (ad + 0.02))
                if measure.overlap_exceeds(b, o, ad + 0.02, shift):
                    blocked = True
                    if not o.fastener and o.id not in blockers:
                        blockers.append(o.id)
            if not blocked:
                free.append(name)
        if not free:
            cmap[p.id] = blockers
        must, should = p.kind in MUST, p.kind in SHOULD
        if not (must or should) or p.fused_with is not None:
            continue
        if any(f.threads_into == p.id or p.id in (f.through or []) for f in r.spec.fasteners):
            continue
        checked += 1
        if p.kind == "battery" and p.retained is None:
            out.append(fail("retention.battery_undeclared", G, BLOCKER, "Battery retention is not declared",
                            f"`{p.id}` has no screw through it and no `retained`; the battery is the heaviest loose part and "
                            f"must say how it is held (`retained: pocket` if the pocket alone holds it, which is then measured).")
                       .on(p.id).here(b.aabb.mean(axis=0))
                       .fix("Set `retained` (pocket, velcro, strap, press_fit, tape) or screw a retaining plate over it."))
            continue
        if p.retained is not None and p.retained != "pocket":  # `pocket` claims captive: the geometry must prove it
            loose_ok += 1
            out.append(note("retention.declared", G, "Held by declared method", f"`{p.id}` is held by {p.retained}.").on(p.id))
            continue
        wv = loose_waiver(r, w, b, p, free)
        if wv is not None and wv[0] is True:
            free = [x for x in free if x != wv[1]]
            out.append(note("retention.loose_waived", G, "Play matches original", f"`{p.id}`: {wv[2]}").on(p.id))
        if not free:
            continue
        bad = f" Invalid loose_ok: {wv[1]}." if wv is not None and wv[0] is False else ""
        out.append(fail("retention.loose", G, BLOCKER if must else WARNING, "Nothing holds this part in place",
                        f"`{p.id}` can move more than {slop:.1f} mm toward {', '.join(free)} without touching anything (captive means at most "
                        f"{CAPTIVE_MAX_PLAY_MM:.1f} mm of play in every direction); in a hit it will fall out or rattle.{bad}")
                   .on(p.id).here(b.aabb.mean(axis=0))
                   .fix("Make the pocket snug on that side (0.2 to 0.5 mm gap), add a retaining rib or strap, or declare how it is held in `retained` (tape, adhesive, velcro, press_fit)."))
    ctx.captive = cmap
    if checked > 0 and all(f.passed or f.id == "retention.declared" for f in out):
        out.append(ok("retention.captive", G, "Every loose part is held",
                      f"{checked} parts checked, {loose_ok} held by a declared method, the rest captive in their pockets."))
    return out


LOOSE_OK_MAX_MM = 3.0


def loose_waiver(r, w, b, p, free):
    """Part `loose_ok: {axis: "+x", max_mm, reason}`: the original has the same play along ONE axis direction. Re-tested:
    moved max_mm (<= LOOSE_OK_MAX_MM) that way the part must hit something; the reason must be >= 20 chars and cite the
    reference. None when absent, (True, axis, note) when valid, else (False, why)."""
    wv = (getattr(p, "_extra", None) or {}).get("loose_ok")
    if wv is None:
        return None
    dirs = dict(DIRS)
    if not isinstance(wv, dict) or wv.get("axis") not in dirs or not valid(wv.get("reason"), r.spec):
        return False, "needs {axis: +x/-x/+y/-y/+z/-z, max_mm, reason} with a reason >= 20 chars citing RVRN / RVnn / FSn"
    try:
        mx = float(wv.get("max_mm"))
    except (TypeError, ValueError):
        return False, "`max_mm` is required"
    if not 0 < mx <= LOOSE_OK_MAX_MM:
        return False, f"max_mm must be in (0, {LOOSE_OK_MAX_MM}]"
    if wv["axis"] not in free:
        return False, f"`{p.id}` is not free toward {wv['axis']} (stale waiver)"
    d = np.asarray(dirs[wv["axis"]], float)
    grown = np.array([b.aabb[0] - mx - 0.3, b.aabb[1] + mx + 0.3])
    for o in w.bodies:
        if o is b or o.is_wire or not measure.aabb_overlap(o.aabb, grown):
            continue
        ad = allowed_depth(r, b, o)
        if ad < 1.0e3 and measure.overlap_exceeds(b, o, ad + 0.02, d * (mx + 2 * (ad + 0.02))):
            return True, wv["axis"], f"moves at most {mx} mm toward {wv['axis']} (stops on `{o.id}`), waived: {wv['reason']}"
    return False, f"still free {mx} mm toward {wv['axis']}"


def is_printed_part(r, pid) -> bool:
    p = r.spec.part(pid)
    return p is not None and catalog.part_is_printed(p.process, p.material)
