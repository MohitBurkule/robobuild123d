"""Mass and balance, from the B-rep volumes and the catalog, with an honest uncertainty range."""

from __future__ import annotations

import math

import numpy as np

from .. import catalog, measure, xform
from ..finding import BLOCKER, WARNING, MassLine, fail, ok
from .waiver import sourced

G = "mass"

CALIBRATION = (0.9, 1.1)  # a scale factor per part kind corrects a slicer or a filament, it does not halve a part
FILL_MIN, FILL_MIN_SOFT = 0.3, 0.12  # a printed part's walls and floors alone weigh about this much of a solid one (TPU pads print at 5 % infill)
FILL_MAX = 1.05
SLICER_MAX = 1.1  # of the solid part
WEIGHED_TOL = 0.25  # a real part off its catalogue or computed mass by more than this needs `scale_source`
OWN_SHAFT_MAX = 0.7  # of the motor half it belongs to; the 29 mm shaft of a GR1507 is 0.62 of its bell


def _solid_g(p, b):
    """Volume times density, or None when the material is unknown."""
    d = catalog.density(p.material)
    return None if d is None else b.geom.volume * 1e-3 * d


def _counted_in(r, w, p, b):
    """(True, "") when `shaft_of` names the catalogue part whose mass already includes this shaft (a motor's own)."""
    host = p._extra.get("shaft_of")
    if not host:
        return False, "A shaft that belongs to a catalogue motor says so: `shaft_of`: \"<motor id>\""
    hb = w.body(host)
    rp = r.parts[hb.part_idx] if hb is not None and hb.part_idx is not None else None
    if rp is None or rp.cat is None:
        return False, f"`shaft_of` names `{host}`, which is no catalogue part"
    if p.kind not in ("shaft", "axle", "pin") or measure.min_gap(b, hb, 1.0) > 0.1:
        return False, f"it is no shaft inside `{host}`"
    own = _solid_g(p, b)
    if own is not None and own > OWN_SHAFT_MAX * rp.cat.mass_g:
        return False, f"it weighs {own:.1f} g and `{host}` only {rp.cat.mass_g:g} g, so the catalogue mass cannot include it"
    return True, ""


def declared_mass_faults(r, w, p, rp, b, cal):
    """[(severity, message)]: a mass written in the spec has to agree with the modelled part, or say where it comes from."""
    out = []
    for k in ("scale_mass_g", "slicer_mass_g", "solid_fraction", "mass_g"):
        v = getattr(p, k)
        if v is not None and not (isinstance(v, (int, float)) and math.isfinite(v) and v > 0):
            out.append((BLOCKER, f"`{k}` is {v!r}; it must be a positive number"))
    if not (math.isfinite(cal) and CALIBRATION[0] <= cal <= CALIBRATION[1]):
        out.append((BLOCKER, f"`calibration.{p.kind}` is {cal:g}; only {CALIBRATION[0]:g} to {CALIBRATION[1]:g} is a calibration"))
    if out:
        return out
    solid, printed = _solid_g(p, b), bool(p.process) and catalog.is_printed(p.process)
    m = catalog.material(p.material) if p.material else None
    floor = (FILL_MIN_SOFT if m is not None and m.cls == "elastomer" else FILL_MIN) if printed else 1.0
    if p.scale_mass_g is not None:
        want = (rp.cat.mass_g,) * 2 if rp.cat is not None else (solid * floor, solid) if solid else None
        if want and not want[0] * (1 - WEIGHED_TOL) <= p.scale_mass_g <= want[1] * (1 + WEIGHED_TOL):
            src = str(p._extra.get("scale_source") or p._extra.get("mass_source") or "").strip()
            out.append((WARNING if sourced(r.spec, src) else BLOCKER,
                        f"`scale_mass_g` {p.scale_mass_g:g} g against {want[1]:.1f} g by "
                        + ("the catalogue" if rp.cat is not None else "volume and density")
                        + (f" (source: {src})" if src else "; give `scale_source` (a photo in the robot's folder, the date of the weighing as YYYY-MM-DD, or the shop page with the mass) or correct it")))
    elif p.slicer_mass_g is not None:
        if solid and not solid * floor <= p.slicer_mass_g <= solid * SLICER_MAX:
            out.append((BLOCKER, f"`slicer_mass_g` {p.slicer_mass_g:g} g, but the modelled part weighs {solid:.1f} g solid and at least {solid * floor:.1f} g"))
    elif rp.cat is None and solid is None and p.mass_g is not None:
        src = str(p._extra.get("mass_source") or "").strip()
        out.append((WARNING if sourced(r.spec, src) else BLOCKER,
                    f"`mass_g` {p.mass_g:g} g cannot be compared with the model, because `material` is {p.material!r}"
                    + (f" (source: {src})" if src else "; give a known `material`, or `mass_source` (shop page, date of the weighing or photo)")))
    elif p.solid_fraction is not None and rp.cat is None and not floor <= p.solid_fraction <= FILL_MAX:
        inside, why = _counted_in(r, w, p, b)
        if not inside:
            out.append((BLOCKER, f"`solid_fraction` {p.solid_fraction:g} on a {p.process or 'solid'} {p.material} part; possible is {floor:g} to {FILL_MAX:g}. "
                        + why))
    return out


def run(ctx):
    r, w = ctx.r, ctx.world
    lines, out, missing = [], [], []
    com, total = np.zeros(3), 0.0
    for b in w.bodies:
        if b.is_wire:
            continue
        if b.fastener:
            fs = next((f for f in r.spec.fasteners if f.id == b.id), None)
            fm = (getattr(fs, "material", None) or getattr(fs, "_extra", {}).get("material")) if fs is not None else None
            fd = catalog.density(fm) if fm else None  # alu / titanium / nylon screws weigh what they are made of
            grams, tol, source, kind = b.geom.volume * (fd or 7.85) * 1e-3, 0.05, "fastener", "fastener"
        else:
            if b.part_idx is None:
                continue
            rp = r.parts[b.part_idx]
            p = rp.part
            kind = p.kind
            cal = float(r.spec.calibration.get(kind, 1.0))
            for sev, why in declared_mass_faults(r, w, p, rp, b, cal):
                out.append(fail("mass.declared_value", G, sev, "Declared mass does not fit the part", f"`{p.id}`: {why}.").on(p.id)
                           .fix("Remove the override and let the mass come from the model, or make the part lighter in the CAD."))
            if p.scale_mass_g is not None:
                g, t, src = float(p.scale_mass_g), 0.005, "scale"
            elif p.slicer_mass_g is not None:
                g, t, src = float(p.slicer_mass_g), 0.06, "slicer"
            elif rp.cat is not None:
                g, t, src = rp.cat.mass_g, {"measured": 0.015, "datasheet": 0.03}.get(rp.cat.confidence, 0.15), "catalog"
            elif catalog.density(p.material) is not None:
                printed = catalog.is_printed(p.process) if p.process else False
                frac = p.solid_fraction if p.solid_fraction is not None else (0.85 if printed else 1.0)
                g, t, src = b.geom.volume * 1e-3 * catalog.density(p.material) * frac, (0.2 if printed else 0.04), "computed"
            elif p.mass_g is not None:
                g, t, src = float(p.mass_g), 0.15, "declared"
            else:
                missing.append(p.id)
                continue
            if p.mass_g is not None and rp.cat is not None and abs(p.mass_g - rp.cat.mass_g) > 0.1 * max(rp.cat.mass_g, 0.1):
                out.append(fail("mass.declared_vs_catalog", G, WARNING, "Declared mass disagrees with the catalog",
                                f"`{p.id}`: declared {p.mass_g:.1f} g, catalog {rp.cat.mass_g:.1f} g; the catalog value is used.").on(p.id))
            grams, tol, source = g * cal, t, src
        com += xform.apply(b.M, b.geom.centroid) * grams
        total += grams
        ctx.metrics[f"part_mass_g.{b.id}"] = grams
        lines.append(MassLine(b.id, kind, grams, grams * tol, source))
    for pid in missing:
        import difflib
        mat = next((x.material for x in ctx.r.spec.parts if x.id == pid), None)
        why = f"`{pid}` has no catalog entry, material or `mass_g`."
        if mat:
            near = difflib.get_close_matches(str(mat), list(catalog.MATERIALS), n=3, cutoff=0.4)
            why = (f"`{pid}`: material `{mat}` is not a known material id" + (f" (did you mean {', '.join(f'`{n}`' for n in near)}?)" if near else "")
                   + f"; known: {', '.join(sorted(catalog.MATERIALS))}.")
        out.append(fail("mass.unknown", G, BLOCKER, "Mass cannot be determined", why).on(pid)
                   .fix("Set `material` (and `process`), or `slicer_mass_g` / `scale_mass_g`."))
    wire_g = ctx.metrics.get("wire_mass_g")
    if wire_g is None:
        wire_g = estimate_wire_length(ctx) * 0.0022
    if wire_g > 0:
        lines.append(MassLine("wires", "wire", wire_g, wire_g * 0.3, "wire"))
        total += wire_g
    allow = r.profile.allowance_g
    lines.append(MassLine("allowance", "allowance", allow, allow * 0.5, "declared"))
    total += allow
    tol = sum(l.tol_g for l in lines)
    roller = is_roller(r.spec)
    rolls = [] if roller else rolling(ctx)
    if rolls:
        out.append(fail("mass.rolls", G, BLOCKER, "A robot on wheels is no walker",
                        f"`locomotion` is `{r.spec.locomotion}`, but {', '.join(f'`{i}`' for i in rolls)} stand{'s' if len(rolls) == 1 else ''} on the floor, "
                        f"round about an axle that turns it: a wheel, whatever its `kind`. The limit is {r.profile.mass_limit(True):.0f} g.").on(*rolls)
                   .fix("Give those parts the kind `wheel` and remove `locomotion`."))
    elif not roller:
        out.append(fail("mass.non_roller", G, WARNING, "Judged at the limit for walkers",
                        f"`locomotion: {r.spec.locomotion}` raises the limit to {r.profile.mass_limit(False):.0f} g; the event decides whether it counts.")
                   .fix("Ask the event before building over the roller limit."))
    limit = r.profile.mass_limit(roller or bool(rolls))
    lo, hi = total - tol, total + tol
    ctx.metrics.update({"mass_total_g": total, "mass_lo_g": lo, "mass_hi_g": hi, "mass_limit_g": limit})
    body = total - allow - wire_g
    if body > 1e-9:
        c = com / body
        ctx.metrics.update({"com_x": float(c[0]), "com_y": float(c[1]), "com_z": float(c[2])})
    est = sum(l.tol_g for l in lines if l.source in ("catalog", "declared"))
    msg = (f"{total:.1f} g (range {lo:.1f} to {hi:.1f} g) against the {limit:.0f} g limit; {est:.1f} g of the uncertainty is catalog "
           "estimates, weigh the real parts and set `scale_mass_g`.")
    if not (lo <= limit and total <= limit):  # also true for NaN
        out.append(fail("mass.over", G, BLOCKER, "Over the weight limit", msg).expect(f"<= {limit:.0f} g", f"{total:.1f} g")
                   .fix("Hollow structure, thin walls, smaller battery or motor; biggest masses are listed in the report."))
    elif not hi <= limit:
        out.append(fail("mass.may_be_over", G, BLOCKER if ctx.opts.strict_catalog else WARNING, "May be over the weight limit", msg)
                   .expect(f"<= {limit:.0f} g", f"{total:.1f} g (up to {hi:.1f})")
                   .fix("Weigh real parts and set `scale_mass_g`, or remove mass until the upper bound fits."))
    else:
        out.append(ok("mass.ok", G, "Within the weight limit", msg).expect(f"<= {limit:.0f} g", f"{total:.1f} g"))
    ctx.mass_lines = lines
    return out


NON_ROLLER = {"walker", "shuffler"}
ROLLER_WORDS = {"roller", "wheels", "wheeled", "wheel", "tracks", "tracked", "treads"}


def is_roller(spec) -> bool:
    """AWS: anything that rolls on wheels/tracks is a roller (150 g). `walker`/`shuffler` gets 225 g only when no
    part of kind `wheel` touches the ground; a wheeled robot labelled walker is still a roller."""
    loco = (spec.locomotion or "roller").lower()
    if loco in ROLLER_WORDS:
        return True
    if loco in NON_ROLLER and any(p.kind in ("wheel", "tyre") for p in spec.parts):
        return True
    return loco not in NON_ROLLER


TOUCH_MM = 1.0       # of the lowest point of the robot
FULL_TURN_DEG = 300.0
ROUND = 0.93         # of its largest radius a wheel reaches in every direction; a cam or a foot does not
SECTORS = 12


def rolling(ctx) -> list:
    """Parts that stand on the floor and are round about an axle that turns them: their own joint, or a motor's shaft."""
    r, w = ctx.r, ctx.world
    parts = [(b, r.parts[b.part_idx]) for b in w.bodies if b.part_idx is not None]
    if not parts:
        return []
    floor = min(float(b.aabb[0][2]) for b, _ in parts)
    shafts = []
    for b, rp in parts:
        if rp.cat is not None and rp.cat.shaft and rp.part.kind in ("motor", "servo"):
            shafts.append((xform.apply(b.M, rp.cat.shaft.get("at", [0, 0, 0])), b.M[:3, :3] @ np.asarray(rp.cat.shaft["dir"], float)))
    out = []
    for b, rp in parts:
        p, axles = rp.part, list(shafts)
        if p.weapon is not None or p.kind == "weapon" or float(b.aabb[0][2]) > floor + TOUCH_MM:
            continue
        j = p.joint
        if j is not None and j.kind == "revolute" and abs(float(j.max) - float(j.min)) >= FULL_TURN_DEG:
            host = w.body(p.parent) if p.parent else None
            M = host.M if host is not None else np.eye(4)
            axles.append((xform.apply(M, j.pivot), M[:3, :3] @ np.asarray(j.axis, float)))
        if any(_round_about(b.mesh.vertices, o, a) for o, a in axles):
            out.append(p.id)
    return out


def _round_about(V, origin, axis) -> bool:
    a = xform.norm(axis)
    if abs(a[2]) > 0.5:      # a turntable does not roll
        return False
    Q = np.asarray(V, float) - np.asarray(origin, float)
    R = Q - np.outer(Q @ a, a)
    rad = np.linalg.norm(R, axis=1)
    u = np.cross(a, [0.0, 0.0, 1.0])
    u /= np.linalg.norm(u)
    k = ((np.arctan2(R @ np.cross(a, u), R @ u) / (2 * np.pi) % 1.0) * SECTORS).astype(int) % SECTORS
    reach = np.zeros(SECTORS)
    np.maximum.at(reach, k, rad)
    return bool(rad.max() > 0 and reach.min() >= ROUND * rad.max())


def estimate_wire_length(ctx):
    total = 0.0
    for wdef in ctx.r.spec.wires:
        a, b = ctx.world.port(ctx.r, getattr(wdef, "from")), ctx.world.port(ctx.r, wdef.to)
        if a is not None and b is not None:
            total += float(np.abs(b - a).sum()) * 1.15 + (wdef.slack_mm if wdef.slack_mm is not None else 8.0)
    return total
