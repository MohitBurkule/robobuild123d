"""Assembler: hypothesis + layout -> complete spec.json, then the verifier gate (`gate.py`) repairs or rejects it.

Pipeline (each step one small function writing into a `Plan`):
  frame -> drive -> clamshell screw sites -> internal layout (CSP) -> component pockets + switch -> front interface
  -> weapon module -> wiring -> shell halves -> electronics/claims -> spec dict.
"""

from __future__ import annotations

import re

import copy
import json
from pathlib import Path

from . import hypothesis as hyp_mod
from .external import drive, electronics, fasteners, front, pockets, shell, switch, weapon, wiring
from .external.plan import Frame, Plan
from .external.weapon_drisk import WEDGELET_T
from . import intent as intent_mod
from . import threats as threats_mod
from .layout import Component, Keepout, LayoutInputs, Link, solve

ROBOT_TYPE = {"none_pusher": "wedge", "wedge": "wedge", "lifter": "lifter", "hspin_bar": "horizontal_spinner", "undercutter": "horizontal_spinner",
              "vspin_drisk": "vertical_spinner"}


class BuildError(ValueError):
    pass


# ---------------------------------------------------------------- frame
# design side load on the perimeter wall: a 150 g robot at 3 m/s glancing off a wall/opponent, stopped over ~10 mm,
# shared by about 4 wall strips between housings: 0.15 * 9 / (2 * 0.01) / 4 ~ 17 N; doubled for a weapon hit -> 34 N
SIDE_HIT_N = 34.0

from .external import shell as _shell


def frame_params(h, user: dict | None = None) -> dict:
    """Default body box for a hypothesis (user `outline`/`height` override)."""
    user = user or {}
    R = h.wheel_dia / 2
    # body bottom 2 mm above the wheel bottom at most (small wheels: the 7.7 mm default would drag on the floor)
    zb = -max(min(7.7, R - 2.0), R - 4.0)
    zt = min(10.0, R - 1.5) if h.invertible else 10.0
    p = {"axle_y": -16.0, "y0": -40.0, "y1": 36.0, "zb": zb, "zt": zt, "floor_z": -R}
    if h.weapon == "hspin_bar":
        p.update(axle_y=-14.0, y0=-48.0, y1=44.0, floor=1.1)
    if h.weapon == "undercutter":
        from .external.weapon_under import belly_z, roof_z
        p.update(axle_y=-30.0, y0=-50.0, y1=44.0, floor=1.1, zb=belly_z(-R), zt=roof_z(-R))
    if h.weapon == "vspin_drisk":
        # y1 50: the front bay must take the 52 mm 2S research pack above the ESC (layout CSP)
        p.update(axle_y=-14.0, y0=-36.0, y1=50.0, floor=1.1)
    if h.weapon == "lifter":
        p.update(axle_y=-18.0, y0=-42.0, y1=30.0, zb=-11.8)
    p.update({k: v for k, v in user.items() if k in p})
    lim = -R + 2.0  # body bottom must clear the floor (wheel bottom) by >= 2 mm, or the chassis cuts go negative
    if p["zb"] < lim:
        raise ValueError(f"intent zb {p['zb']:g} is below the floor: wheels are {h.wheel_dia:g} mm (floor at z = {-R:g}), "
                         f"so zb must be >= {lim:g}. Raise zb, or pick bigger wheels (hypothesis wheel axis) for a taller body.")
    if p["zt"] <= p["zb"] + 6.0:
        raise ValueError(f"intent zt {p['zt']:g} must be > zb + 6 = {p['zb'] + 6:g} (room for the floor, lid and parts).")
    if "y0" not in user:  # room behind the wheels for the rear clamshell screws
        p["y0"] = min(p["y0"], p["axle_y"] - R - 16.5)
    return p


FRONT_CORNER_R = 4.0


def default_outline(half_w, y0, y1, chamfer=4.0, rear_r=7.0) -> list:
    """Square front (the weapon/wedge mounts across it), rounded rear corners."""
    import math
    rr = max(rear_r, chamfer)
    fr = FRONT_CORNER_R  # front corners rounded too: no box corner for a tooth to bite (designer review 2026-11-17)
    pts = []
    for cx, cy, r, a0 in ((-half_w + fr, y1 - fr, fr, 90.0), (-half_w + rr, y0 + rr, rr, 180.0),
                          (half_w - rr, y0 + rr, rr, 270.0), (half_w - fr, y1 - fr, fr, 0.0)):
        for i in range(6):
            a = math.radians(a0 + 90.0 * i / 5)
            pts.append([round(cx + r * math.cos(a), 3), round(cy + r * math.sin(a), 3)])
    return pts  # counter-clockwise


ROUND_MAX_R = 74.0  # a round body stays inside the 150 mm floor square (1 mm margin)


def ellipse_outline(half_w, y0, y1, n=48) -> list:
    """Oval body: the ellipse that holds the default box (half_w x y0..y1) inside it, capped by the size rule."""
    import math
    cy = (y0 + y1) / 2
    half_w, ry = min(half_w * 2 ** 0.5, ROUND_MAX_R), min((y1 - y0) / 2 * 2 ** 0.5, ROUND_MAX_R)
    return [[round(half_w * math.cos(2 * math.pi * i / n), 3), round(cy + ry * math.sin(2 * math.pi * i / n), 3)]
            for i in range(n)]


def disc_outline(half_w, y0, y1, n=48) -> list:
    """Round body: a circle covering the front/rear span, at least as wide as the wheel track."""
    import math
    r = min(math.hypot(half_w, (y1 - y0) / 2), ROUND_MAX_R)  # circle through the box corners
    cy = (y0 + y1) / 2
    return [[round(r * math.cos(2 * math.pi * i / n), 3), round(cy + r * math.sin(2 * math.pi * i / n), 3)]
            for i in range(n)]


OUTLINE_SHAPES = {"default": default_outline, "box": default_outline, "oval": ellipse_outline, "round": disc_outline}


def shell_profile(user) -> list | None:
    """User wall slope: `profile` [[t, inset_mm], ..] (t 0 = belly, 1 = roof) or `taper` mm (straight cone to the roof)."""
    user = user or {}
    if user.get("profile"):
        return [[float(t), float(d)] for t, d in user["profile"]]
    if user.get("taper"):
        return [[0.0, 0.0], [1.0, float(user["taper"])]]
    return None


def make_plan(h, user=None) -> tuple:
    fp = frame_params(h, user)
    # 4WD belt: front axle as far forward as the front well allows (longest wheelbase = most stable, longest belt)
    front_y = fp["y1"] - fp.get("wall", 1.6) - 0.2 - (h.wheel_dia + 5.8) / 2
    g = drive.geom_for(h, fp["axle_y"], front_y)
    W = round(g.half_width, 2)
    shape = (user or {}).get("shape", "default")
    if shape not in OUTLINE_SHAPES:
        raise ValueError(f"shape `{shape}` unknown; pick one of {sorted(OUTLINE_SHAPES)} or give `outline` points")
    outline = (user or {}).get("outline") or OUTLINE_SHAPES[shape](W, fp["y0"], fp["y1"])
    # wall from the side load it must carry between the housings that back it (see intent.wall_for)
    wall = intent_mod.wall_for(SIDE_HIT_N, span_mm=25.0, material="nylon")
    fr = Frame(outline=[list(map(float, p)) for p in outline], zb=fp["zb"], zt=fp["zt"], floor=fp.get("floor", 1.5),
               wall=wall, profile=shell_profile(user))
    plan = Plan(hyp=h, frame=fr, name=(user or {}).get("name") or f"gen {h.weapon}",
                robot_type=ROBOT_TYPE.get(h.weapon, "other"))
    plan.extra["_floor_z"] = fp["floor_z"]
    plan.extra["wheel_r"] = h.wheel_dia / 2
    if (user or {}).get("teeth"):  # weapon tooth count from the photo (vspin_drisk single disc)
        plan.extra["teeth"] = int(user["teeth"])
    if (user or {}).get("drum_width"):  # vspin_drisk as a drum: same mount, rotor this wide along the axis
        plan.extra["drum_w"] = float(user["drum_width"])
    if g.belt and h.front == "wedgelets":
        plan.extra["axle_out"] = WEDGELET_T / 2  # the standoff end enters the wedgelet's bore (takes the shear); the
        # screw along its axis clamps the wedgelet to the end face (Revron RV17/18)
    plan.extra["wall_basis"] = (f"side hit {SIDE_HIT_N} N on a strip between housings needs "
                                f"{(1.5 * SIDE_HIT_N / intent_mod.SIGMA_ALLOW['nylon']) ** 0.5:.2f} mm; print minimum "
                                f"{intent_mod.MIN_WALL_FDM} mm (4 perimeters) -> {wall} mm")
    plan.extra["lighten"] = tuple((user or {}).get("lighten", ()))
    plan.extra["thin_forks"] = bool((user or {}).get("thin_forks"))
    return plan, g


# ---------------------------------------------------------------- layout
def layout_inputs(plan, h, user=None) -> LayoutInputs:
    comps = []
    for c in electronics.components(h, (user or {}).get("margin_tier", 0)):
        size = electronics.size_of(c["catalog"])
        fixed = ((user or {}).get("fixed") or {}).get(c["id"])
        comps.append(Component(c["id"], c["kind"], size, electronics.mass_of(c["catalog"]), c["catalog"],
                               fixed_at=tuple(fixed) if fixed else None, ports=electronics.ports_of(c["catalog"]),
                               min_front_mm=c.get("min_front_mm", 0.0),
                               min_side_mm=max(c.get("min_side_mm", 0.0), plan.extra.get(f"{c['kind']}_side_mm", 0.0)),
                               port_room=pockets.PORT_ROOM + pockets.GAP,
                               rot_choices=(0.0, 90.0, 180.0, 270.0) if c["kind"] == "battery" else (0.0, 90.0)))
    # the switch slides along x, across the robot: square to the front-rear scrape (CF-GD06)
    comps.append(Component("power_switch", "switch", switch.SIZE, 0.5, "switch_slide_12x4", on_wall=True,
                           rot_choices=(0.0, 90.0) if (user or {}).get("switch_free") else (0.0,), ports={"in": (-4, 0, 0), "out": (4, 0, 0)}))
    links = [Link(a.split(".")[0] if a.split(".")[0] in {c.id for c in comps} else a,
                  b.split(".")[0] if b.split(".")[0] in {c.id for c in comps} else b)
             for _, a, b, _, _ in electronics.harness(h, plan.extra.get("weapon_motor"), plan.extra.get("servo"))]
    anchors = {k: (v[0], v[1]) for k, v in plan.anchors.items()}
    fixed_mass = [(p_mass(p), p["at"][0], p["at"][1]) for p in plan.parts]
    keep = [Keepout(*k) for k in plan.keepouts]
    f = plan.frame
    # sloped shell: components must fit the smallest section (the roof of a cone), so lay out inside that
    lay = f.outline if not f.profile else [list(p) for p in _shell.section(f.outline, f.max_inset())]
    return LayoutInputs(outline=lay, height=f.zt - f.zb, wall=f.wall + 0.2, components=comps, keepouts=keep,
                        links=links, anchors=anchors, fixed_mass=fixed_mass,
                        cog_target=(0.0, plan.extra.get("cog_y", plan.extra.get("axle_y", 0.0) + 6.0)),
                        seed=(user or {}).get("seed", 0), avoid=[tuple(a) for a in (user or {}).get("avoid", [])])


def p_mass(p) -> float:
    from .. import catalog
    if p.get("mass_g"):
        return float(p["mass_g"])
    if p.get("catalog"):
        return float(catalog.find(p["catalog"]).mass_g)
    return 2.0


def place_components(plan, h, lay):
    for c in electronics.components(h):
        pl = lay.placements[c["id"]]
        size = electronics.size_of(c["catalog"])
        z = component_z(plan, size[2])
        extra = {"ports": electronics.ports_of(c["catalog"])} if c["catalog"] in electronics.PORTS else {}
        pockets.add_component(plan, c["id"], c["kind"], c["catalog"], size, pl.x, pl.y, z, pl.rot_z, **extra)
        plan.placements[c["id"]] = (pl.x, pl.y, z, pl.rot_z)
    sw = lay.placements["power_switch"]
    z = switch.add_switch(plan, sw.x, sw.y, sw.rot_z)
    plan.placements["power_switch"] = (sw.x, sw.y, z, sw.rot_z)


def component_z(plan, height) -> float:
    f = plan.frame
    lo, hi = f.zb + f.floor + 0.4 + height / 2, f.zt - f.floor - 0.4 - height / 2
    return round(min(max(0.0, lo), hi), 2)


# ---------------------------------------------------------------- wiring
def add_wiring(plan, h):
    wm = plan.extra.get("weapon_motor")
    for wid, a, b, kind, awg in electronics.harness(h, wm, plan.extra.get("servo")):
        ends = {a.split(".")[0], b.split(".")[0]}
        avoid = {"drive_mid"}
        avoid |= set(plan.extra.get("wire_avoid_ok", ()))
        wiring.add_wire(plan, wid, a, b, kind, awg=awg, slack=8.0 if kind == "power" else 6.0, avoid=avoid)
    if wm and h.weapon != "undercutter":  # (its motor sits inside the body: no gap to cross)
        for w in plan.wires:
            if w.get("to") == f"{wm}.phases":
                # the weapon motor is the front hub module: its phase leads must cross the open gap between the
                # chassis front wall and the motor, so the span cannot run in a channel (wire.exterior_support opt-out)
                w["exposed_reason"] = ("weapon-motor phase leads cross the open gap between the chassis front wall and the "
                                       "front hub motor; the bundle is laced to the upright foot in the build sheet and no "
                                       "solid spans the gap to channel through")


# ---------------------------------------------------------------- spec
def _seat_inserts(plan):
    """Every heat-set insert is melted into the half that holds it: declare that press fit (support / kinematics read
    connections, not the `retained` tag), by construction."""
    ids = {p["id"] for p in plan.parts}
    have = {(c["a"], c["b"]) for c in plan.connections} | {(c["b"], c["a"]) for c in plan.connections}
    for p in plan.parts:
        if p.get("kind") != "insert":
            continue
        half = p.pop("_half", None)
        if half is None:
            continue
        host = "tub" if "tub" in ids and half in ("top", "bottom") else f"chassis_{half}"
        if host in ids and (p["id"], host) not in have:
            plan.connect(p["id"], host, "press_fit",
                         "heat-set insert melted into its bore: the knurl keys it and the melted plastic locks it",
                         interference_mm=0.1)


def to_spec(plan, h) -> dict:
    _seat_inserts(plan)
    weaponed = plan.extra.get("weapon_motor") or plan.extra.get("servo")
    threats_mod.answer(plan)
    cells = 1 if h.battery == "lipo_1s_300" else 2
    spec = {
        "name": plan.name, "profile": "aws2025", "robot_type": plan.robot_type, "locomotion": "roller",
        "parts": plan.parts, "fasteners": plan.fasteners, "wires": plan.wires,
        "electronics": {"failsafe": True, "weapon_remote_disable": bool(weaponed), "radio": "2.4 GHz", "cells": cells,
                        **plan.electronics},
        "can_run_inverted": bool(h.invertible), "allow_overlap": plan.allow_overlap, "connections": plan.connections,
        "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
                   {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}]
        + plan.claims,
        "generator": {"hypothesis": h.to_dict(), "slug": h.slug, "notes": plan.notes,
                      "layout": {k: list(v) for k, v in plan.placements.items()},
                      "features": plan.features, "ground_game": _ground_game(plan, h)},
    }
    if plan.archetype:
        spec["archetype"] = plan.archetype
    spec.update({k: v for k, v in plan.extra.items() if k in ("start_pose", "weapon_lock")})
    return spec


def _ground_game(plan, h) -> dict:
    gg = hyp_mod.ground_game(h)
    if plan.extra.get("thin_forks"):
        for d in ("left", "right"):
            gg["accepted"][d + ".bite"] = ("mass trade: 1.5 mm Ti tines with M2 button heads (a countersink needs a 2 mm "
                                           "plate, 1 g more than this robot has); a tooth that catches a head bends a "
                                           "spare tine")
    return gg


def _base(h, user):
    plan, g = make_plan(h, user)
    plan.extra["axle_y"] = g.axle_y
    drive.add_drive(plan, g)
    weapon.prepare(plan, h, g)
    sites = fasteners.clamshell_sites(plan)
    if plan.is_tub:
        fasteners.add_tub_screws(plan, sites)
    else:
        fasteners.add_clamshell_screws(plan, sites)
    return plan, g


def _finish(plan, g, h, lay):
    place_components(plan, h, lay)
    add_front(plan, h)
    weapon.add(plan, h, g)
    add_wiring(plan, h)
    shell.add_skirts(plan, plan.extra["_floor_z"])
    shell.add_shell(plan)
    return to_spec(plan, h)


def layouts(h, user=None, k=5):
    plan, _ = _base(h, user)
    return solve(layout_inputs(plan, h, user), k=k)


def build(h, user: dict | None = None, layout_index: int = 0, k: int = 5) -> dict:
    """Spec dict for hypothesis `h`: the `layout_index`-th best layout whose wires can all be channelled
    (layouts that cannot be wired are skipped)."""
    if isinstance(h, dict):
        h = hyp_mod.Hypothesis.from_dict(h)
    if not hyp_mod.buildable(h, bool((user or {}).get("experimental"))):
        raise BuildError(f"no assembler for {h.slug} yet (buildable: {sorted(hyp_mod.BUILDABLE)})")
    errors = []
    for tier, free in [(t, False) for t in range(len(electronics.MARGIN_TIERS))] + [(len(electronics.MARGIN_TIERS) - 1, True)]:
        u = dict(user or {}, margin_tier=tier, switch_free=free)
        try:
            spec = _build(h, u, layout_index, k)
        except BuildError as e:
            errors.append(str(e))
            continue
        spec["generator"]["margins"] = {"tier": tier, "battery_front_side_mm": list(electronics.MARGIN_TIERS[tier][:2]),
                                        "electronics_front_side_mm": list(electronics.MARGIN_TIERS[tier][2:]),
                                        "why": electronics.MARGIN_WHY[tier],
                                        "switch_across": not free}  # False: the switch had to turn along the robot
        return spec
    raise BuildError(errors[-1] if errors else f"{h.slug}: no layout")


def _build(h, user, layout_index, k):
    errors, usable, avoid = [], 0, []
    for _round in range(6):  # layouts whose wiring fails push the components at the failing wire ends elsewhere
        u = dict(user or {}, avoid=list(avoid))
        try:
            lays = layouts(h, u, k=max(k, layout_index + 1) * 2)
        except ValueError as e:
            errors.append(str(e))
            break
        for lay in lays:
            plan, g = _base(h, user)
            try:
                spec = _finish(plan, g, h, lay)
            except ValueError as e:
                errors.append(str(e))
                for cid in re.findall(r"from (\w+)\.\w+ to (\w+)\.", str(e))[:1]:
                    for c in cid:
                        if c in lay.placements:
                            q = lay.placements[c]
                            avoid.append((c, q.x, q.y, q.rot_z))
                continue
            if usable == layout_index:
                return spec
            usable += 1
    raise BuildError(f"{h.slug}: no wireable layout ({'; '.join(errors[:3])})")


def add_front(plan, h):
    if h.front == "wedge":
        front.add_wedge(plan, length=plan.extra.get("wedge_len", 46.0))
    elif h.front in ("forks", "wedgelets") and h.weapon in ("vspin_drisk", "lifter"):
        pass  # the weapon module adds its own fork tines / lifting scoop
    elif h.front in ("forks", "wedgelets", "skirt", "plow"):
        front.add_front(plan, h.front)


def write(spec: dict, out_dir: str | Path, slug: str | None = None) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{slug or 'spec'}.json"
    path.write_text(json.dumps(copy.deepcopy(spec), indent=1))
    return path
