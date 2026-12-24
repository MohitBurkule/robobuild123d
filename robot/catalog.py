"""Parts catalog (real components with locked dimensions, mass, ports, ratings), materials and screw sizes.

Built-in entries are the same as the Rust crate (same frames, same shapes) so verdicts carry over. Entries from the shared
research file `catalog_data/components.json` are merged in as box-shaped `estimate` entries (id = `c_<slug>`); their
numbers are parsed from the research text and are only as good as that text.

Frame conventions: motors and wheels have their shaft/axle along local +X, origin at the body centre; batteries have their
long side along X; flat electronics lie in the XY plane.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path


# Shape helpers (JSON shape trees, see shapes.py).
def box(x, y, z):
    return {"type": "box", "size": [x, y, z]}


def cyl(r, h):
    return {"type": "cylinder", "radius": r, "height": h}


def at(s, x, y, z):
    return {"type": "place", "shape": s, "at": [x, y, z], "rot": [0.0, 0.0, 0.0]}


def rot(s, r):
    return {"type": "place", "shape": s, "at": [0.0, 0.0, 0.0], "rot": list(r)}


def cyl_x(r, length):
    return rot(cyl(r, length), [0.0, 90.0, 0.0])


def union(items):
    return {"type": "union", "items": items}


def minus(base, cuts):
    return {"type": "subtract", "base": base, "cut": cuts} if cuts else base


def _gr1507_base():
    """GR1507 stator base as in the RVRN 2.0 STEP: a 2 mm cross (4 arms 3.5 wide, round tips to R9.8) round a R3.9 hub,
    one d1.6 tap-drill hole per arm at R6 (the M2 stator screws; the STEP shows d2.0). Measured sections, not a plate: a solid disc was 3.5 mm too much."""
    arm = [box(2.0, 16.1, 3.5), box(2.0, 3.5, 16.1)] + [at(rot(cyl(1.75, 2.0), [0.0, 90.0, 0.0]), 0, sy * 8.05, sz * 8.05)
                                                       for sy, sz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    holes = [at(cyl_x(0.8, 3.0), 0, 6.0 * sy, 6.0 * sz) for sy, sz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    return minus(union(arm + [cyl_x(3.9, 2.0)]), holes)


# GR1507 outrunner, local frame (X along the axis, +X = bell top / output side, -X = stator base). Bell: wall r7.4-9.8 and a solid r4 core
# (RVRN 2.0 STEP sections), closed top 4.3..6.7. The STEP leaves the stator out; ours is a real 12-slot stack (OD 13.8, 7 mm) on the base cross.
BELL_CORE_R, BELL_X0 = 4.0, -4.5
# datasheet bell: the drawing's 29.1 total - 12 mm shaft stick-out = 17.1 mm body, so the cap top is 17.1 above the base back (-10.4): 6.7.
# Wall r7.9-9.8 holds the magnets round a 15 mm stator with 0.4 mm air each side (OD 19.6).
BELL_WALL_R, BELL_TOP_X = (7.9, 9.8), (5.8, 6.7)
# STEP bell: wall r7.4-9.8, top 4.3..5.2 (the STEP top runs to 6.7 but its spider's inner face is at 5.2: the original overlaps the spider by 1.5 mm)
STEP_BELL_WALL_R, STEP_BELL_TOP_X = (7.4, 9.8), (4.3, 5.2)


def bell_dims(variant="datasheet"):
    """(wall radii, cap top span) of the bell of a motor variant."""
    return (STEP_BELL_WALL_R, STEP_BELL_TOP_X) if variant == "step" else (BELL_WALL_R, BELL_TOP_X)


BELL_CHAMFER_T = 0.25   # axial depth of the cap chamfer (9.8 -> flat r6.2)
BELL_CAP_R, BELL_WIN_W, BELL_WIN_R = 6.2, 4.2, (4.3, 8.9)   # flat of the chamfered cap; width and radial span of the 4 windows between the X spokes
BELL_BOSS_R, BELL_BOSS_L = 1.9, 2.1                           # spider-screw tapping bosses under the top (top 0.9 + boss 2.1 = 3.0 mm of thread)
STATOR_BASE_X, STATOR_STACK_X0 = -8.4, -3.5              # top face of the base cross; the stack sits inside the bell on a post from it
STATOR_BACK_X = STATOR_BASE_X - 2.0                    # back face of the 2 mm base cross (the drawing's rear datum: total 29.1 runs from here to the shaft tip)
STATOR_STACK_H, STATOR_SLOTS = 7.0, 12                 # GR1507: 15 mm class stator, 7 mm stack
STATOR_BORE_R, STATOR_YOKE_R, STATOR_TIP_R = 2.9, 4.4, 7.5   # bore (clears the r4 rotor core), yoke outer, tooth tip (drawing: 15 mm stator)
SHAFT_STUB_R = 2.5                                     # rotor shaft down through the stator bore to the base
STATOR_POST_R = SHAFT_STUB_R + 0.6 + 0.1               # holder post round the shaft: the arch.boss_aligned ring (shaft + 0.6) plus a 0.1 wall
LEAD_R, LEAD_Z, LEAD_PITCH = 0.45, (-3.9, -7.6), 1.0
LEAD_X = STATOR_BACK_X + LEAD_R   # leads lie on the base back face so the body stays the drawing's 17.1 long;
# 3 phase leads leave the hub sideways (datasheet photo), run out along the -Z arm and end 7.6 mm off the axis so the bundle clears the shaft stub
BELL_SCREW_R, BELL_SCREW_PHASE = 4.5, -54.889  # spider screw circle on the bell top and its phase about the axis (STEP; local frame)


def _gr1507_bell(variant="datasheet"):
    """GR1507 bell, local X = -world X (RVRN 2.0 STEP sections): solid r4 core through (-4.5..6.5), wall r7.4-9.8 over -4.5..4.3,
    and a vented top: a r6.2 disc (4.3..6.7) joined to the wall by 8 ribs (two per quadrant at world 34 and 62 deg), the 4 vents
    between them. Rotates with the weapon; the stator inside is `_gr1507_stator`."""
    wall_r, top = bell_dims(variant)
    wl = top[0] - BELL_X0
    wall = minus(cyl_x(wall_r[1], wl), [cyl_x(wall_r[0], wl + 1.0)])
    tl = top[1] - top[0]
    if variant == "step":   # STEP simplified bell: closed flat disc cap out to the wall OD (it joins wall and core: one solid), no windows
        cap = at(cyl_x(wall_r[1], tl), top[0] + 0.5 * tl, 0, 0)
    else:                   # datasheet: chamfered cap, wall OD down to the flat
        cap = {"type": "revolve", "profile": [[0.0, 0.0], [wall_r[1], 0.0], [BELL_CAP_R, BELL_CHAMFER_T], [BELL_CAP_R, tl], [0.0, tl]], "angle": 360.0}
        cap = at(rot(cap, [0.0, 90.0, 0.0]), top[0], 0, 0)
    bosses = [at(rot(at(cyl_x(BELL_BOSS_R, BELL_BOSS_L), 0, BELL_SCREW_R, 0), [BELL_SCREW_PHASE + 90.0 * k, 0.0, 0.0]), top[0] - 0.5 * BELL_BOSS_L, 0, 0) for k in range(4)]   # tapping bosses under the cap: 3 mm of thread for the spider screws
    holes = [at(rot(at(cyl_x(0.8, tl + BELL_BOSS_L + 0.2), 0, BELL_SCREW_R, 0), [BELL_SCREW_PHASE + 90.0 * k, 0.0, 0.0]), top[0] + 0.5 * (tl - BELL_BOSS_L), 0, 0) for k in range(4)]   # M2 tap holes (ISO 2306 r0.8), blind through cap + boss
    vents = [at(rot(at(box(tl + 0.2, BELL_WIN_W, BELL_WIN_R[1] - BELL_WIN_R[0]), 0, 0.5 * sum(BELL_WIN_R), 0), [BELL_SCREW_PHASE + 45.0 + 90.0 * k, 0.0, 0.0]), top[0] + 0.5 * tl, 0, 0) for k in range(4)]   # 4 fan windows between the X spokes: the windings show (datasheet top view)
    if variant == "step":
        core = at(cyl_x(BELL_CORE_R, top[1] - BELL_X0), 0.5 * (BELL_X0 + top[1]), 0, 0)
        return union([at(wall, 0.5 * (BELL_X0 + top[0]), 0, 0), core, minus(union([cap] + bosses), holes)])
    return union([at(wall, 0.5 * (BELL_X0 + top[0]), 0, 0), minus(union([cap] + bosses), holes + vents + [at(cyl_x(SHAFT_STUB_R, tl + 0.4), top[0] + 0.5 * tl, 0, 0)])])


def _gr1507_geom(variant="datasheet"):
    """Mounting geometry of the GR1507 (catalog frame, +X = bell top): what a robot fits to the motor, read from the
    same constants the shapes are drawn with. body_x = (stator base back face, bell cap top); mount_holes / top_holes
    = [pitch circle d, count, screw d, phase deg] (base cross holes, bell-top spider screws); the shaft runs through."""
    wall_r, top = bell_dims(variant)
    return {"body_x": [STATOR_BACK_X, top[1]], "bell_r": wall_r[1], "base_h": STATOR_BASE_X - STATOR_BACK_X, "base_hub_r": 3.9,
            "mount_holes": [[12.0, 4, 2.0, 0.0]], "top_holes": [[2 * BELL_SCREW_R, 4, 2.0, BELL_SCREW_PHASE]],
            "shaft_thread_mm": 10.0 if variant == "step" else 8.0, "shaft_through": True}


def _gr1507_stator():
    """Fixed stator: 12-slot stack (yoke ring, 12 teeth with tip shoes, windings on the teeth) standing on the base cross and
    running up into the bell with 0.5 mm of air to the magnets."""
    h = STATOR_STACK_H
    tooth_r = STATOR_TIP_R - STATOR_YOKE_R
    parts = [minus(cyl_x(STATOR_YOKE_R, h), [cyl_x(STATOR_BORE_R, h + 0.2)])]
    for k in range(STATOR_SLOTS):
        a = [360.0 / STATOR_SLOTS * k, 0.0, 0.0]
        parts.append(rot(at(box(h, 1.6, tooth_r), 0, 0, STATOR_YOKE_R + 0.5 * tooth_r - 0.1), a))              # tooth
        parts.append(rot(at(box(h, 2.6, 0.5), 0, 0, STATOR_TIP_R - 0.25), a))                                  # tip shoe
        wl, zc = STATOR_TIP_R - STATOR_YOKE_R - 0.6, 0.5 * (STATOR_YOKE_R + STATOR_TIP_R - 0.6)
        parts += [rot(at(box(h + 0.4, 1.9, wl), 0, 0, zc), a), rot(at(box(h, 2.4, wl), 0, 0, zc), a)]   # copper winding: end turns past the stack, bevelled
    parts.append(at(minus(cyl_x(STATOR_POST_R, STATOR_STACK_X0 - STATOR_BASE_X), [cyl_x(SHAFT_STUB_R + 0.1, STATOR_STACK_X0 - STATOR_BASE_X + 0.2)]), -0.5 * (STATOR_STACK_X0 - STATOR_BASE_X) - 0.5 * h, 0, 0))   # holder post: base to the stack
    return at(union(parts), STATOR_STACK_X0 + 0.5 * h, 0, 0)


def _gr1507_leads():
    return union([at(cyl(LEAD_R, LEAD_Z[0] - LEAD_Z[1]), LEAD_X, dy * LEAD_PITCH, 0.5 * sum(LEAD_Z)) for dy in (-1, 0, 1)])


# 1806 outrunner split (bl_1806_2300kv, robot frame +X = bell top, origin at the can centre, can -7..7): the one-piece
# entry stands in for whole-motor placements; a robot that bolts the stator down and spins the bell places the split
# pair (cots.motor_split). 1806 class: 18 mm stator (tooth tips r9.0, 6 mm stack) on an r9.5 base flange with 4 M2
# taps on 16 mm; 21 mm bell (wall r9.2-10.5 over the magnets, closed cap) on a solid r4 rotor core bored for the
# 3 mm shaft the robot draws; 0.2 mm air gap tooth tip to magnet wall. The bell skirt starts 3.5 above the base back
# so the M2 stator screws (3.25 mm engagement) end 1.25 mm clear of the spinning skirt.
_BL_BASE_X0, _BL_BASE_X1 = -7.0, -3.5
_BL_BELL_X0, _BL_BELL_TOP = -2.5, 5.0
_BL_WALL_R = (9.2, 10.5)
_BL_CORE_R, _BL_SHAFT_R = 4.0, 1.45
_BL_TIP_R, _BL_YOKE_R, _BL_STATOR_BORE_R = 9.0, 6.5, 4.6
_BL_STACK_H, _BL_SLOTS = 6.0, 12
_BL_BASE_R = 9.5


def _bl1806_bell():
    wl = _BL_BELL_TOP - _BL_BELL_X0
    wall = at(minus(cyl_x(_BL_WALL_R[1], wl), [cyl_x(_BL_WALL_R[0], wl + 1.0)]),
              0.5 * (_BL_BELL_X0 + _BL_BELL_TOP), 0, 0)
    cap = at(cyl_x(_BL_WALL_R[1], 2.0), _BL_BELL_TOP + 1.0, 0, 0)
    core = at(cyl_x(_BL_CORE_R, wl + 2.0), 0.5 * (_BL_BELL_X0 + _BL_BELL_TOP) + 1.0, 0, 0)
    return minus(union([wall, cap, core]), [at(cyl_x(_BL_SHAFT_R, 14.0), 1.5, 0, 0)])


def _bl1806_stator():
    h = _BL_STACK_H
    tooth_r = _BL_TIP_R - _BL_YOKE_R
    stack = [minus(cyl_x(_BL_YOKE_R, h), [cyl_x(_BL_STATOR_BORE_R, h + 0.2)])]
    for k in range(_BL_SLOTS):
        a = [360.0 / _BL_SLOTS * k, 0.0, 0.0]
        stack.append(rot(at(box(h, 1.6, tooth_r), 0, 0, _BL_YOKE_R + 0.5 * tooth_r - 0.1), a))
        stack.append(rot(at(box(h, 2.6, 0.5), 0, 0, _BL_TIP_R - 0.25), a))
        wl, zc = tooth_r - 0.6, 0.5 * (_BL_YOKE_R + _BL_TIP_R - 0.6)
        stack += [rot(at(box(h + 0.4, 1.9, wl), 0, 0, zc), a), rot(at(box(h, 2.4, wl), 0, 0, zc), a)]
    parts = [at(cyl_x(_BL_BASE_R, _BL_BASE_X1 - _BL_BASE_X0), 0.5 * (_BL_BASE_X0 + _BL_BASE_X1), 0, 0),
             at(union(stack), _BL_BASE_X1 + 0.5 * h, 0, 0)]
    taps = [at(cyl_x(0.85, _BL_BASE_X1 - _BL_BASE_X0 + 0.2), 0.5 * (_BL_BASE_X0 + _BL_BASE_X1), 8.0 * sy, 8.0 * sz)
            for sy, sz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    return minus(at(union(parts), 0.0, 0, 0), [at(cyl_x(1.55, 30.0), 0.0, 0, 0)] + taps)


def _bl1806_leads():
    return union([at(cyl(0.45, 2.6), -6.5, dy * 1.0, 0.0) for dy in (-1, 0, 1)])  # flush with the flange face: nothing may proud the mounting face


# Repeat 2004 2800 kV outrunner split (repeat_2004_2800kv, same frame as the one-piece entry: origin at the can
# centre, +X = bell top, bell skirt x -6.4..7.4, base back face x -7.4). A robot that bolts the stator down and spins
# the bell with the weapon places this pair (cots.motor_split). 2004 class: 24.7 mm bell (wall r11.5-12.35) over a
# wound stator (tooth tips r11.0 on an r7 yoke, r4.6 bore), back mounting ring r9.5 (2.4 thick) with 3 M2.5 taps on a 15 mm circle,
# front flange 2.0 mm with the same 3 M3 taps (the weapon bolts here), through shaft 3 mm protruding 13 mm past the
# bell face. 0.5 mm air gap tooth tip to magnet wall.
_R2_BASE_X0, _R2_BASE_X1 = -7.4, -4.8   # 2.6 mm mounting ring: M2.5x6 screws engage 2.6 = 1.04d, tips 0.6 clear of the skirt
_R2_SKIRT_X0, _R2_FACE_X1 = -3.0, 7.4   # 1.8 air behind the skirt: the M2.5x6 stator screw tips end 1.4 mm clear of it
_R2_FLANGE_T = 2.6
_R2_WALL_R = (11.5, 12.35)
_R2_CORE_R, _R2_SHAFT_R = 4.0, 1.6   # 0.05 over the bore: the shaft fuses with the bore wall, not floating in it
_R2_YOKE_R, _R2_TIP_R, _R2_BORE_R = 7.0, 11.0, 4.6
_R2_STATOR_SHAFT_CLR_R = 1.75   # the stator clears the 3.2 mm drawn shaft (the real motor has a 3 mm shaft in a 3.1 bore)
_R2_STACK_X0, _R2_STACK_X1 = -5.5, 3.9   # 0.9 axial air to the face flange: the M3x6 disc screws (tip 0.5 past the flange) clear the stack
_R2_STACK_H = _R2_STACK_X1 - _R2_STACK_X0
_R2_RING_R = 9.5
_R2_TAP_R, _R2_TAP_HOLE_R = 7.5, 1.05   # M2.5 stator taps
_R2_CAN_TAP_HOLE_R = 1.35   # M3 taps in the bell face flange (the weapon bolts here)
_R2_TAP_ANGLES = (45.0, 165.0, 285.0)
_R2_TOOTH_W = 2.6   # wound-slot width: the copper fills the slot between the teeth (cots.motor_bore fill)


def _r2004_taps(x0, x1, r=_R2_TAP_HOLE_R):
    import math
    return [at(cyl_x(r, x1 - x0 + 0.2), 0.5 * (x0 + x1), _R2_TAP_R * math.cos(math.radians(a)),
               _R2_TAP_R * math.sin(math.radians(a))) for a in _R2_TAP_ANGLES]


def _r2004_stator():
    import math
    h = _R2_STACK_H
    cx = 0.5 * (_R2_STACK_X0 + _R2_STACK_X1)
    tooth_r = _R2_TIP_R - _R2_YOKE_R
    parts = [at(cyl_x(_R2_RING_R, _R2_BASE_X1 - _R2_BASE_X0), 0.5 * (_R2_BASE_X0 + _R2_BASE_X1), 0, 0),
             at(minus(cyl_x(_R2_YOKE_R, h), [cyl_x(_R2_BORE_R, h + 0.2)]), cx, 0, 0)]
    for k in range(12):
        a = [30.0 * k, 0.0, 0.0]
        parts.append(rot(at(box(h, _R2_TOOTH_W, tooth_r), cx, 0, _R2_YOKE_R + 0.5 * tooth_r - 0.1), a))
        parts.append(rot(at(box(h, _R2_TOOTH_W + 0.4, 0.5), cx, 0, _R2_TIP_R - 0.25), a))
    return minus(union(parts), [at(cyl_x(_R2_STATOR_SHAFT_CLR_R, 40.0), 0.0, 0, 0)] + _r2004_taps(_R2_BASE_X0, _R2_BASE_X1))


def _r2004_leads():
    return union([at(rot(cyl(0.45, 8.0), [90, 0, 0]), _R2_BASE_X0 + 0.5, -4.0, dz * 1.4) for dz in (-1, 0, 1)])


def _r2004_can():
    wl = _R2_FACE_X1 - _R2_SKIRT_X0
    wall = at(minus(cyl_x(_R2_WALL_R[1], wl), [cyl_x(_R2_WALL_R[0], wl + 1.0)]),
              0.5 * (_R2_SKIRT_X0 + _R2_FACE_X1), 0, 0)
    face = at(cyl_x(_R2_WALL_R[1], _R2_FLANGE_T), _R2_FACE_X1 - 0.5 * _R2_FLANGE_T, 0, 0)
    core = at(cyl_x(_R2_CORE_R, _R2_FACE_X1 - _R2_FLANGE_T - _R2_SKIRT_X0),
              0.5 * (_R2_SKIRT_X0 + _R2_FACE_X1 - _R2_FLANGE_T), 0, 0)
    body = minus(union([wall, face, core]),
                 [at(cyl_x(1.55, 40.0), 0.0, 0, 0)] + _r2004_taps(_R2_FACE_X1 - _R2_FLANGE_T, _R2_FACE_X1 + 0.2, _R2_CAN_TAP_HOLE_R))
    return union([body, at(cyl_x(_R2_SHAFT_R, 12.95), _R2_FACE_X1 + 12.95 / 2, 0, 0)])   # drawn shaft = the declared one (face 7.4..20.35): reaches the bearing outer face, fusing with the bored bore walls


@dataclass
class CatalogEntry:
    id: str
    kind: str
    name: str
    mass_g: float
    confidence: str
    shape: dict
    ports: dict = field(default_factory=dict)
    shaft: dict | None = None
    props: dict = field(default_factory=dict)
    color: str = "#b0b4ba"
    source: str = "builtin"

    def to_dict(self):
        return dict(self.__dict__)


def gearmotor(id, name, can_len, can_dia, flats, gb_len, gb_h, shaft_len, mass, p):
    total = can_len + gb_len
    gb_c = total / 2 - gb_len / 2
    can_c = -total / 2 + can_len / 2
    can = at({"type": "intersect", "items": [cyl_x(can_dia / 2, can_len), box(can_len + 2, flats, can_dia + 2)]}, can_c, 0, 0)
    gb = at(box(gb_len, flats, gb_h), gb_c, 0, 0)
    shaft_at = total / 2
    # micro-gearmotor output shafts carry a D-flat (same 3 mm D as the printed wheel bores, flat 1.0 from the axis)
    dflat = {"type": "place", "shape": box(shaft_len + 2, 3.2, 2.6), "at": [0.0, 0.0, -0.3], "rot": [0.0, 0.0, 0.0]}
    shaft = at({"type": "intersect", "items": [cyl_x(1.5, shaft_len), dflat]}, shaft_at + shaft_len / 2, 0, 0)
    return CatalogEntry(id, "motor", name, mass, "estimate", union([can, gb, shaft]), {"terminals": [-total / 2 + 0.1, 0, 0]},
                        {"at": [shaft_at, 0, 0], "dir": [1, 0, 0], "len": shaft_len, "dia": 3.0}, dict(p), "#9aa0a6")


def outrunner(id, name, dia, length, shaft_len, mass, kv, p):
    body = cyl_x(dia / 2, length)
    shaft = at(cyl_x(2.5, shaft_len), length / 2 + shaft_len / 2 - 1, 0, 0)
    pr = dict(p)
    pr["kv"] = kv
    return CatalogEntry(id, "weapon_motor", name, mass, "estimate", union([body, shaft]), {"phases": [-length / 2, 0, 0]},
                        {"at": [length / 2 - 1, 0, 0], "dir": [1, 0, 0], "len": shaft_len, "dia": 5.0}, pr, "#3a3d42")


def lipo(id, name, l, w, h, mass, cells, mah, c, conn="xt30", **more):
    return CatalogEntry(id, "battery", name, mass, "estimate", box(l, w, h), {conn: [0, w / 2 + 2, 0]}, None, {
        "cells": cells, "capacity_mah": mah, "c_rating": c, "nominal_v": 3.7 * cells,
        "internal_resistance_mohm": 90 / max(mah / 100, 0.5) * cells, **more}, "#2a9d8f")


def flat(id, name, kind, x, y, z, mass, pts, p, color):
    return CatalogEntry(id, kind, name, mass, "estimate", box(x, y, z), dict(pts), None, dict(p), color)


def wheel(id, dia, width, hub, mass, d_bore=False):
    tire = minus(cyl_x(dia / 2, width), [cyl_x(hub / 2 - 0.5, width + 2)])
    # micro-gearmotor output shafts carry a D-flat (flat 1.0 from the axis, see gearmotor()): a d_bore wheel's
    # hub bore is cut to the same D so the profiles mate (visual.shaft_mate)
    bore = ({"type": "intersect", "items": [cyl_x(1.45, width + 2),
              {"type": "place", "shape": box(width + 4, 3.2, 2.6), "at": [0.0, 0.0, -0.3], "rot": [0, 0, 0]}]}
            if d_bore else cyl_x(1.5, width + 2))
    hubs = minus(cyl_x(hub / 2, width), [bore])
    return CatalogEntry(id, "wheel", f"{dia:g} x {width:g} mm wheel (printed hub, silicone tyre)", mass, "estimate", union([tire, hubs]), {},
                        {"at": [-width / 2, 0, 0], "dir": [1, 0, 0], "len": width, "dia": 3.0},
                        {"diameter_mm": dia, "width_mm": width, "friction": 0.9}, "#25282c")


def hexagon(r):
    return [[r * math.cos(math.radians(i * 60)) * 1.1547, r * math.sin(math.radians(i * 60)) * 1.1547] for i in range(6)]


def hex_prism(s, h):
    """Hexagonal prism, `s` across flats, height `h`, centred on the origin, axis z (corners on +-x)."""
    return {"type": "prism", "points": hexagon(s / 2), "height": h}


def hex_nut(s, m, bore_d):
    """ISO 4032/4035 style nut: true hexagon `s` across flats, height `m`, 30 deg chamfer on both faces down to the
    bearing circle (dia = s), through bore. Envelope (bbox) is the same as the plain hexagon prism."""
    R = s / 2 * 1.1547
    c = (R - s / 2) * math.tan(math.radians(30))
    chamf = {"type": "revolve", "profile": [[0.0, -m / 2], [s / 2, -m / 2], [R + 0.05, -m / 2 + c + 0.03],
                                            [R + 0.05, m / 2 - c - 0.03], [s / 2, m / 2], [0.0, m / 2]]}
    return minus({"type": "intersect", "items": [hex_prism(s, m), chamf]}, [cyl(bore_d / 2, m + 1.0)])


def heatset(od, length, bore_d, ribs=12):
    """Brass heat-set insert: cylinder `od` x `length` with `ribs` axial knurl grooves cut into its outer face (inside the
    OD, so the envelope is unchanged) and a through bore."""
    r = od / 2
    g = max(0.12, 0.06 * od)
    grooves = [at(cyl(g, length + 1.0), r * math.cos(math.pi * (2 * i + 1) / ribs), r * math.sin(math.pi * (2 * i + 1) / ribs), 0.0)
               for i in range(ribs)]
    return minus(cyl(r, length), [cyl(bore_d / 2, length + 1.0)] + grooves)


def hex_recess(key, depth, z0, toward=1.0):
    """Hex socket cut: key `key` across flats, `depth` deep from the plane z=z0 into the head along `toward` (+1/-1 z).
    Overlaps the face by 0.05 so the cut opens cleanly. (No drill-point cone: its apex tessellates non-watertight.)"""
    e = 0.05
    return at(hex_prism(key, depth + e), 0.0, 0.0, z0 + toward * (depth - e) / 2)


def slot_recess(width, depth, across, z0):
    """Straight screwdriver slot: `width` wide, right across a head of diameter `across`, `depth` deep from z=z0 towards +z."""
    e = 0.05
    return at(box(across + 1.0, width, depth + e), 0.0, 0.0, z0 + (depth - e) / 2)


def is_slot_recess(c) -> bool:
    """True if `c` is a placed box cut that is much longer than wide, i.e. a screwdriver slot."""
    b = (c.get("shape") or {}) if isinstance(c, dict) and c.get("type") == "place" else {}
    return b.get("type") == "box" and b["size"][0] > 3 * b["size"][1]


def is_hex_recess(c) -> bool:
    """True if `c` is (contains) a hexagonal prism cut, i.e. a hex drive or nut-shaped cut."""
    if not isinstance(c, dict):
        return False
    if c.get("type") == "prism":
        return len(c.get("points") or []) == 6
    return any(is_hex_recess(x) for x in (c.get("items") or []) + ([c["shape"]] if isinstance(c.get("shape"), dict) else []))


def has_drive_recess(shape) -> bool:
    """A fastener shape carries a drive if, somewhere in its tree, a subtract cuts a hexagonal (or other polygonal)
    socket or a straight slot out of it."""
    if not isinstance(shape, dict):
        return False
    if shape.get("type") == "subtract" and any(is_hex_recess(c) or is_slot_recess(c) for c in shape.get("cut") or []):
        return True
    kids = list(shape.get("items") or []) + [shape.get(k) for k in ("base", "shape") if isinstance(shape.get(k), dict)]
    return any(has_drive_recess(k) for k in kids)


def is_hex_nut(shape) -> bool:
    """A nut shape is hexagonal if its solid (subtract base, possibly intersected with a chamfer) is a 6-sided prism
    and it has a through bore cut."""
    if not isinstance(shape, dict):
        return False
    if shape.get("type") == "place":
        return is_hex_nut(shape.get("shape"))
    if shape.get("type") != "subtract" or not shape.get("cut"):
        return False
    base = shape.get("base") or {}
    if base.get("type") == "prism":
        return len(base.get("points") or []) == 6
    if base.get("type") == "intersect":
        return any(i.get("type") == "prism" and len(i.get("points") or []) == 6 for i in base.get("items") or [])
    return False


def builtin() -> list[CatalogEntry]:
    v = [
        gearmotor("n10_300rpm_6v", "N10 micro gearmotor 6 V 300 rpm", 12, 12, 10, 9.1, 12, 9, 7.5,
                  {"nominal_v": 6.0, "rpm_nominal": 300.0, "stall_current_a": 1.0, "no_load_current_a": 0.06, "stall_torque_gcm": 900.0}),
        gearmotor("n10_2200rpm_6v", "N10 micro gearmotor 6 V 2200 rpm", 12, 12, 10, 9.1, 12, 9, 7.5,
                  {"nominal_v": 6.0, "rpm_nominal": 2200.0, "stall_current_a": 1.0, "no_load_current_a": 0.08, "stall_torque_gcm": 150.0}),
        gearmotor("n20_1000rpm_6v", "N20 gearmotor 6 V 1000 rpm", 15, 12, 10, 9, 12, 10, 10.5,
                  {"nominal_v": 6.0, "rpm_nominal": 1000.0, "stall_current_a": 2.2, "no_load_current_a": 0.2, "stall_torque_gcm": 600.0}),
        outrunner("bl_1806_2300kv", "1806 2300 kV outrunner", 21, 14, 8, 17.5, 2300, {"max_current_a": 15.0, "typ_current_a": 8.0}),
        CatalogEntry("bl_1806_stator", "weapon_motor", "1806 2300 kV outrunner, fixed half: r9.5 base flange with 4 M2 on 16 mm, 12-slot wound 18 mm stator, 3 phase leads (bell is `bl_1806_can`)", 6.5, "estimate",
                     minus(union([_bl1806_stator(), _bl1806_leads()]), [at(cyl_x(1.55, 30.0), 0.0, 0, 0)]),
                     {"phases": [-7.0, 0.0, 0.0]}, {"at": [7.0, 0.0, 0.0], "dir": [1.0, 0.0, 0.0], "len": 14.0, "dia": 3.0},
                     {"kv": 2300, "max_current_a": 15.0, "typ_current_a": 8.0, "bell_mass_frac": 0.0, "rotor_part": "bl_1806_can", "half_of": "bl_1806_2300kv"}, "#3a3d42"),
        CatalogEntry("bl_1806_can", "other", "1806 2300 kV outrunner, rotating half: 21 mm bell (r9.2-10.5 magnet wall, closed cap), solid r4 rotor core bored for the 3 mm shaft", 11.0, "estimate",
                     _bl1806_bell(),
                     {}, None, {"half_of": "bl_1806_2300kv"}, "#3a3d42"),
        CatalogEntry("repeat_2004_stator", "weapon_motor", "Repeat 2004 2800 kV outrunner, fixed half: r9.5 back mounting ring with 3 M3 taps on a 15 mm circle, 12-slot wound stator (tooth tips r11.0), 3 phase leads (bell is `repeat_2004_can`)", 5.5, "estimate",
                     minus(union([_r2004_stator(), _r2004_leads()]), [at(cyl_x(1.55, 40.0), 0.0, 0, 0)]),
                     {"phases": [-6.9, -8.0, 0.0]}, {"at": [7.4, 0.0, 0.0], "dir": [1.0, 0.0, 0.0], "len": 12.95, "dia": 3.0},
                     {"kv": 2800, "max_current_a": 15.0, "typ_current_a": 7.5, "bell_mass_frac": 0.0, "rotor_part": "repeat_2004_can",
                      "mount_holes": [[15.0, 3, 3.0]], "top_holes": [[15.0, 3, 3.0]], "body_x": [-7.4, 7.4], "bell_r": 12.35, "base_h": 1.0,
                      "half_of": "repeat_2004_2800kv"}, "#3a3d42"),
        CatalogEntry("repeat_2004_can", "other", "Repeat 2004 2800 kV outrunner, rotating half: 24.7 mm bell (r11.5-12.35 magnet wall) with a 2 mm front flange carrying 3 M3 taps on a 15 mm circle, r4 rotor core, 3 mm through shaft protruding 13 mm past the face", 6.0, "estimate",
                     _r2004_can(),
                     {}, {"at": [7.4, 0.0, 0.0], "dir": [1.0, 0.0, 0.0], "len": 12.95, "dia": 3.0}, {"half_of": "repeat_2004_2800kv"}, "#3a3d42"),
        outrunner("bl_2306_1400kv", "2306 1400 kV outrunner", 27.5, 14, 10, 29, 1400, {"max_current_a": 20.0, "typ_current_a": 10.0}),
        lipo("lipo_2s_180", "2S 180 mAh LiPo (nano-tech class)", 28, 18, 10, 12.5, 2, 180, 40),
        lipo("lipo_2s_350", "2S 350 mAh LiPo", 36, 17, 11, 21.5, 2, 350, 30),
        lipo("lipo_2s_450", "2S 450 mAh LiPo (short stacked pack, two 36 x 20 x 6.5 pouch cells)", 36, 20, 13, 27.0, 2, 450, 45),
        lipo("lipo_1s_300", "1S 300 mAh LiPo", 30, 13, 8, 8.5, 1, 300, 30),
        flat("esc_dual_brushed", "Dual brushed ESC (hobby, heat-shrunk)", "esc", 15, 10, 5, 3.0,
             {"bat": [0, -6, 3], "m1": [-8, 0, 3], "m2": [8, 0, 3], "rx": [0, 6, 3]},
             {"cont_current_a": 2.5, "burst_current_a": 5.0, "channels": 2.0}, "#e76f51"),
        flat("esc_brushless_12a", "Brushless ESC 12 A with BEC", "esc", 20, 12, 4, 6.0,
             {"bat": [0, -6.5, 0], "motor": [-10.5, 0, 0], "rx": [10.5, 0, 0]},
             {"cont_current_a": 12.0, "burst_current_a": 15.0, "channels": 1.0}, "#d4af37"),
        flat("rx_fs_ia6_decased", "FlySky FS-iA6 receiver, decased", "receiver", 20, 14, 4, 4.5,
             {"esc": [0, 6.8, 0], "servo": [-5, 6.8, 0]}, {"antenna_len_mm": 80.0}, "#ff9800"),
        # 9 g micro-servo envelope from the TowerPro SG90 datasheet drawing ("SERVO MOTOR SG90 DATA SHEET", table A-F:
        # B 23 body length, D 12 width, E 32 over the ears, F 19.5 bottom to ear top). No KingMax CS07 drawing is
        # published; its 1.8 kgcm / 4.8 V rating is the SG90's, so the SG90 frame stands in. Ear 2.5 thick; the slot
        # centres 2.25 in from the ear ends (27.5 pitch) are derived from the drawing, not dimensioned on it.
        CatalogEntry("servo_cs07", "servo", "KingMax CS07 micro servo (SG90-class 9 g frame, 2 x M2 ear slots)", 9.0, "datasheet",
                     union([box(23, 12, 22.7), minus(at(box(32, 12, 2.5), 0, 0, 6.9), [at(cyl(1.1, 3), x, 0, 6.9) for x in (-13.75, 13.75)])]),
                     {"signal": [-11.5, 0, 0]}, None,
                     {"stall_torque_kgcm": 1.8, "nominal_v": 4.8, "stall_current_a": 0.7, "mount_holes_mm": [[13.75, 0, 5.65], [-13.75, 0, 5.65]],
                      "mount_thread": "M2", "mount_source": "TowerPro SG90 datasheet (E 32, F 19.5); pitch 27.5 derived"}, "#4a4e57"),
        CatalogEntry("servo_cs07_no_ears", "servo", "KingMax CS07 micro servo with both mounting ears cut off, held in a box", 8.7, "estimate",
                     box(23, 12, 22.7), {"signal": [-11.5, 0, 0]}, None,
                     {"stall_torque_kgcm": 1.8, "nominal_v": 4.8, "stall_current_a": 0.7, "mount_holes_mm": []}, "#4a4e57"),
        # Savox SB-2272MG data sheet: 40.3 x 20.2 x 38.7 over the spline, 66 g, 7 kgcm and 0.032 s/60 deg at 7.4 V, stall 7.4 A.
        # Mounting ears cut off (2 x 7 x 20 x 2.5 aluminium, 1.9 g) and the 250 mm lead with plug cut to 50 mm (about 3 g): 61 g.
        CatalogEntry("servo_sb2272mg", "servo", "Savox SB-2272MG brushless HV servo, ears and lead cut short", 61.0, "estimate",
                     union([at(box(40.3, 20.2, 34.5), 0, 0, -2.1), at(cyl(2.95, 4.4), 10.15, 0, 17.15)]),
                     {"signal": [20.15, 0, -13.0]}, {"at": [10.15, 0, 15.15], "dir": [0, 0, 1], "len": 4.2, "dia": 5.9},
                     {"stall_torque_kgcm": 7.0, "nominal_v": 7.4, "stall_current_a": 7.4, "no_load_current_a": 0.22}, "#17191c"),
        # KST DS215MG V3.0, metal case, seen in The Underminer's photos. 23 x 12 x 27.5 mm, 20 g, 3.1 kgcm at 6 V and 3.7 kgcm
        # at 7.4 V are the maker's figures as listed by dealers (rcdrone.top, aerobertics.be). Ear length (32), ear height
        # and the output shaft's offset are read from the AWS 67 photo; the 1.5 A stall current is an estimate from
        # torque x no-load speed (0.05 s/60 deg) at 7.4 V, no published value was found.
        CatalogEntry("servo_kst_ds215mg", "servo", "KST DS215MG V3.0 metal-case servo (23 x 12 x 27.5, 2S)", 20.0, "datasheet",
                     union([box(23, 12, 27.5), minus(at(box(32, 12, 2.0), 0, 0, 7.2), [at(cyl(1.1, 3), x, 0, 7.2) for x in (-13.75, 13.75)]),
                            at(cyl(2.5, 4.0), 5.75, 0, 15.25)]),
                     {"signal": [-11.5, 0, -11.0]}, None,
                     {"stall_torque_kgcm": 3.7, "nominal_v": 7.4, "stall_current_a": 1.5, "mount_holes_mm": [[13.75, 0, 6.2], [-13.75, 0, 6.2]],
                      "mount_thread": "M2", "mount_source": "ear length from photo, 27.5 pitch as on other 23 mm servos (estimate)"}, "#a9adb0"),
        flat("switch_slide_12x4", "Miniature slide switch 11.8 x 3.8 (PCB-pin body, no mounting ears: bonded)", "switch", 11.8, 3.8, 4, 0.5,
             {"in": [-4, 0, -2.5], "out": [4, 0, -2.5]}, {"mount_holes_mm": []}, "#111111"),
        CatalogEntry("switch_slide_bbb_ant", "switch", "BBB ant slide switch 11.8 x 3.8 with a front mounting ear (2 x M2 holes)", 0.6, "estimate",
                     union([box(11.8, 3.8, 4), minus(at(box(15.8, 6.4, 1.0), 13.8, 0.8, 2.5), [at(cyl(1.1, 3), x, 0.8, 2.5) for x in (12.1, 18.1)])]),
                     {"in": [-4, 0, -2.5], "out": [4, 0, -2.5]}, None, {"mount_holes_mm": [[12.1, 0.8, 3.0], [18.1, 0.8, 3.0]], "mount_thread": "M2"}, "#111111"),
        # Removable power link: the red JST RCY plug + receptacle, mated (jst.co.uk pid 12605: 23.3 long, 4.0 thick, 3 A, 2.5 pitch). The
        # 6.6 depth, the smaller plug end and the mass (PA66 + 4 brass crimps) are estimates.
        CatalogEntry("jst_rcy_pair", "connector", "JST RCY plug + receptacle, mated (23.3 x 6.6 x 4.0), used as removable power link", 0.8, "estimate",
                     union([at(box(16.0, 4.0, 6.6), 3.65, 0, 0), at(box(7.5, 3.4, 5.8), -7.9, 0, 0)]),
                     {"in": [11.65, 0, 0], "out": [-11.65, 0, 0]}, None, {"rated_current_a": 3.0, "mount_holes_mm": []}, "#d8322f",
                     "https://www.jst.co.uk/productSeries.php?pid=12605"),
        CatalogEntry("link_jst_rcy", "connector", "Removable power link: JST-RCY (BEC) 2-way pair, plug half with a wire loop; pull it out to switch off", 0.9, "estimate",
                     union([box(5.0, 7.0, 13.0), at(box(5.0, 5.4, 7.0), 0, -0.8, 10.0)]),
                     {"in": [0, -2.0, -7.0], "out": [0, 2.0, -7.0]}, None, {"rated_current_a": 3.0}, "#c22536"),
        wheel("wheel_28x10", 28, 10, 19, 3.4),
        wheel("wheel_30x8", 30, 8, 19, 3.0),
        wheel("wheel_20x8", 20, 8, 12, 1.8, d_bore=True),
        # RVRN reference-CAD envelopes (Revron audit 2026-10): vendor/reference envelopes, not memory.
        CatalogEntry("n10_2200rpm_spicy", "motor", "Turnabot Spicy N10 2200 rpm (micro-metal 10 x 12, 33.8 incl. 9.5 mm shaft)", 9.5, "datasheet",
                     union([at({"type": "intersect", "items": [cyl_x(6.3, 13.0), box(15.0, 10.0, 12.0)]}, -6.4, 0, 0),
                            at(cyl_x(2.4, 3.0), -14.4, 0, 0)]
                           + [at(box(0.9, 10.0, 12.0), x, 0, 0) for x in (0.6, 3.35, 7.15)]
                           + [at(cyl_x(1.1, 7.6), 3.9, 0, z) for z in (-3.5, 3.5)]
                           + [at(box(3.1, 2.0, 0.4), -14.35, 0, z) for z in (-3.8, 3.8)]       # RV12 STEP solder tabs: 0.4 thick, 2.0 wide, 3.8 off the axis, tips at the 33.8 mm length (tab tip -15.9)
                           + [minus(at(cyl_x(1.5, 10.4), 12.7, 0, 0), [at(box(10.4, 3.0, 1.0), 12.7, 0, 0.9 + 0.5)])]),   # shaft starts 0.1 inside the last gearbox plate: one solid; D-flat 0.9 above the axis (mates the hub D-bore)
                     {"terminals": [-15.9, 0, 3.8]}, {"at": [7.9, 0, 0], "dir": [1, 0, 0], "len": 10.0, "dia": 3.0},
                     {"nominal_v": 6.0, "rpm_nominal": 2200.0, "stall_current_a": 1.6, "no_load_current_a": 0.1, "stall_torque_gcm": 150.0}, "#9aa0a6"),
        CatalogEntry("be1806_bbb", "weapon_motor", "BBB BE1806 2300 kV outrunner (23 mm bell, 20.5 incl. base and shaft collar, 5 mm shaft bore)", 18.5, "datasheet",
                     minus(union([at(cyl_x(11.5, 15.0), 0.75, 0, 0), at(cyl_x(9.5, 3.5), -8.5, 0, 0), at(cyl_x(2.95, 2.0), 9.25, 0, 0),
                                  at(box(1.5, 5.0, 8.0), -7.6, 0, -15.5)]), [cyl_x(2.55, 22.0)]),
                     {"phases": [-7.5, 0, -15.0]}, {"at": [8.25, 0, 0], "dir": [1, 0, 0], "len": 2.0, "dia": 5.0},
                     {"kv": 2300, "max_current_a": 15.0, "typ_current_a": 8.0, "bell_mass_frac": 0.5}, "#3a3d42"),
        # Sold with its JST RCY plug fitted and rated 90C (16.2 A) for 15 s as a unit (itgresa.com, Turnabot 180 mAh 2S 45-90C)
        lipo("lipo_2s_180_turnabot", "Turnabot 2S 180 mAh LiPo (36 x 18 x 11)", 36, 18, 11, 12.5, 2, 180, 40, conn="jst_rcy", connector_burst_a=16.2),
        # Malenki-Nano user documentation (2021-12): 3 brushed channels, 1.8 A at most each, 3.6 to 8.5 V, servo pads give pulses only.
        # The 3 A / 6 A these entries used to carry were wrong; the maker sells the board as 1 A continuous.
        flat("malenki_nano", "Malenki Nano (Rx + 2 brushed drive ESC), kapton wrapped", "esc", 23, 16, 5, 3.5,
             {"bat": [-11.5, -4, 0], "m1": [11.5, 4, 0], "m2": [-11.5, 4, 0], "wpn": [11.5, -4, 0]},
             {"cont_current_a": 1.0, "burst_current_a": 1.8, "channels": 3.0, "max_cells": 2.0, "min_supply_v": 3.6}, "#e76f51"),
        flat("bbb_ant_esc", "BBB brushless ant ESC (heat-shrunk)", "esc", 22, 11, 4, 3.0,
             {"bat": [-11, -3, 0], "motor": [11, 0, 0], "rx": [-11, 3, 0]},
             {"cont_current_a": 12.0, "burst_current_a": 18.0, "channels": 1.0, "max_cells": 4.0}, "#d4af37"),
        CatalogEntry("nut_m3_alu", "nut", "M3 aluminium hex nut (5.5 AF)", 0.1, "datasheet",
                     hex_nut(5.5, 2.4, 3.0), {}, None, {"thread_d_mm": 3.0}, "#c0c4c8"),
        CatalogEntry("heatset_m2", "insert", "M2 brass heat-set insert 3.0 mm", 0.12, "estimate", heatset(3.2, 3.0, 2.0),
                     {}, None, {"thread_d_mm": 2.0}, "#d4af37"),
        # RVRN 2.0 STEP envelopes (Revron rebuild 2026-10): measured outline of the vendor models, not memory.
        CatalogEntry("gr1507", "weapon_motor", "GR1507 outrunner, fixed half: 4-arm cross base with 4 M2 on 12 mm, 12-slot wound stator stack, 3 phase leads (bell is `gr1507_can`)", 8.5, "datasheet",
                     minus(union([at(_gr1507_base(), -9.4, 0, 0), _gr1507_stator(), _gr1507_leads()]), [at(cyl_x(SHAFT_STUB_R + 0.1, 30.0), 0.0, 0, 0)]),
                     {"phases": [LEAD_X, 0, LEAD_Z[1]]}, {"at": [4.1, 0, 0], "dir": [1, 0, 0], "len": 14.6, "dia": 5.0},
                     {"kv": 2850, "max_current_a": 18.0, "typ_current_a": 8.0, "bell_mass_frac": 0.0, "rotor_part": "gr1507_can", **_gr1507_geom("datasheet")}, "#3a3d42"),
        CatalogEntry("gr1507_can", "other", "GR1507 outrunner, rotating half: 19.6 bell (r7.4-9.8 wall, solid r4 core, 8-rib vented top), threaded 5 mm shaft out of the bell face", 7.0, "datasheet",
                     at(_gr1507_bell(), 0.0, 0, 0),
                     {}, {"at": [4.1, 0, 0], "dir": [1, 0, 0], "len": 14.6, "dia": 5.0}, {}, "#3a3d42"),
        CatalogEntry("gr1507_step", "weapon_motor", "GR1507 outrunner, STEP-simplified fixed half (base cross and pin only, as the STEP): 4-arm cross base with 4 M2 on 12 mm, 12-slot wound stator stack, 3 phase leads (bell is `gr1507_can`)", 8.5, "datasheet",
                     minus(union([at(_gr1507_base(), -9.4, 0, 0), at(cyl_x(0.75, 1.4), -11.1, 0, 0)]), [at(cyl_x(SHAFT_STUB_R + 0.1, 30.0), 0.0, 0, 0)]),
                     {"phases": [-11.8, 0, -9.0]}, {"at": [4.1, 0, 0], "dir": [1, 0, 0], "len": 14.6, "dia": 5.0},
                     {"kv": 2850, "max_current_a": 18.0, "typ_current_a": 8.0, "bell_mass_frac": 0.0, "rotor_part": "gr1507_step_can", **_gr1507_geom("step")}, "#3a3d42"),
        CatalogEntry("gr1507_step_can", "other", "GR1507 outrunner, STEP-simplified rotating half: 19.6 bell (r7.4-9.8 wall, solid r4 core, 8-rib vented top), threaded 5 mm shaft out of the bell face", 7.0, "datasheet",
                     at(_gr1507_bell("step"), 0.0, 0, 0),
                     {}, {"at": [4.1, 0, 0], "dir": [1, 0, 0], "len": 14.6, "dia": 5.0}, {"solid_core_r": BELL_CORE_R}, "#3a3d42"),
        flat("malenki_nano_rvrn2", "Malenki Nano (Rx + 2 brushed ESC), kapton wrapped with its leads (RVRN 2.0 RV13 envelope)", "esc", 32, 20, 4.4, 4.0,
             {"bat": [-16, -6, -1.0], "m1": [16, 6, -1.0], "m2": [-16, 6, -1.0], "wpn": [16, -6, -1.0]},
             {"cont_current_a": 1.0, "burst_current_a": 1.8, "channels": 3.0, "max_cells": 2.0, "min_supply_v": 3.6}, "#e76f51"),
        flat("bbb_ant_esc_rvrn2", "BBB brushless ant ESC, heat-shrunk (RVRN 2.0 RV14 envelope)", "esc", 23.5, 12, 5, 3.0,
             {"bat": [-11.75, -3, 0], "motor": [11.75, 0, 0], "rx": [-11.75, 3, 0]},
             {"cont_current_a": 12.0, "burst_current_a": 18.0, "channels": 1.0, "max_cells": 4.0}, "#d4af37"),
        CatalogEntry("switch_bbb_ant_rvrn2", "switch", "BBB ant switch (RVRN 2.0 RV15): 10.6 x 5.8 x 3.5 body, 20 x 5.8 flange with 2.2 holes in ears on 15 mm (STEP RV15 envelope 20 long), 2.9 x 3 lever, 3 pins", 1.0, "estimate",
                     union([at(box(10.6, 5.8, 3.5), 0, 0, 0), minus(at(box(20.0, 5.8, 0.5), 0, 0, 2.0), [at(cyl(1.1, 1.0), 7.5, 0, 2.0), at(cyl(1.1, 1.0), -7.5, 0, 2.0)]), at(box(2.9, 3.0, 3.2), 1.75, 0, 3.85),
                            at(box(1.0, 3.0, 4.0), -3.0, 0, -3.75), at(box(1.0, 3.0, 4.0), 0.0, 0, -3.75), at(box(1.0, 3.0, 4.0), 3.0, 0, -3.75)]),
                     {"in": [-3.0, 0, -5.5], "out": [0.0, 0, -5.5]}, None, {"lever_travel_mm": 3.0, "mount_thread": "M2", "mount_holes_mm": [[-7.5, 0, 2.25], [7.5, 0, 2.25]]}, "#111111"),
        CatalogEntry("nut_m3_thin", "nut", "M3 thin hex nut BS EN 24036 (5.5 AF x 1.8)", 0.25, "datasheet",
                     hex_nut(5.5, 1.8, 3.0), {}, None, {"thread_d_mm": 3.0}, "#aaaaaa"),
        CatalogEntry("heatset_m2_4", "insert", "M2 brass heat-set insert 3.5 OD x 4 (FS1)", 0.15, "estimate", heatset(3.5, 4.0, 2.0),
                     {}, None, {"thread_d_mm": 2.0}, "#d4af37"),
        CatalogEntry("nut_m5_nyloc", "nut", "M5 nylon-insert lock nut DIN 985 (8 AF x 5)", 1.1, "datasheet",
                     hex_nut(8.0, 5.0, 5.0), {}, None, {"thread_d_mm": 5.0}, "#a9adb2"),
        CatalogEntry("nut_m2", "nut", "M2 hex nut", 0.1, "datasheet",
                     hex_nut(4.0, 1.6, 2.0), {}, None, {"thread_d_mm": 2.0}, "#aaaaaa"),
    ]
    v += pneumatics()
    return v


def pneumatics() -> list[CatalogEntry]:
    """Low pressure air parts of a pneumatic flipper. Axis along +x; masses and sizes are estimates unless noted."""
    ram_pin = at(rot(cyl(1.15, 4.0), [90.0, 0.0, 0.0]), -12.0, 0, 0)
    return [
        CatalogEntry("air_tank_26x55", "gas_tank", "Aluminium buffer tank 26 OD x 55.5, 0.5 mm wall, 27 ml, filled to 5 bar",
                     9.0, "estimate", cyl_x(13.0, 55.5), {"out": [10.0, 13.0, 0], "fill": [23.5, 12.9, 1.5]}, None,
                     {"gas": "air", "volume_ml": 27.0, "pressure_bar": 5.0}, "#c0c4c8"),
        CatalogEntry("air_fill_valve_m7", "fill_valve", "Aluminium fill valve, 7 mm threaded body, 11 AF hex head, one-way seal",
                     2.5, "estimate", union([cyl_x(3.5, 11.0), at(rot({"type": "prism", "points": [
                         [round(6.35 * math.cos(math.radians(60 * k + 30)), 3), round(6.35 * math.sin(math.radians(60 * k + 30)), 3)]
                         for k in range(6)], "height": 3.0}, [0.0, 90.0, 0.0]), 6.0, 0, 0)]),
                     {"out": [-5.5, 0, 0]}, None, {"max_bar": 10.0}, "#1aa0c8"),
        CatalogEntry("valve_3way_7mm", "valve", "7 mm 3-port direct solenoid valve (SMC S070 class, 0.5 W type: 5 bar max)",
                     5.0, "estimate", box(25.0, 11.0, 7.0), {"coil": [-12.5, 3.0, 0], "in": [-8.0, -5.5, 0], "out": [-4.5, -2.5, 3.5]}, None,
                     {"power_w": 0.5, "max_bar": 5.0}, "#d8dade",
                     "https://my.misumi-ec.com/vona2/detail/221300030124/"),
        CatalogEntry("ram_8bore_8stroke", "ram", "Single-acting spring-return mini cylinder, 8 mm bore, 8 mm stroke, rear clevis",
                     9.0, "estimate",
                     {"type": "subtract", "base": union([cyl_x(5.5, 18.0), at(cyl_x(1.5, 6.0), 12.0, 0, 0), at(box(5.0, 3.0, 6.0), -11.5, 0, 0)]),
                      "cut": [ram_pin]},
                     {"port": [-6.0, -5.5, 0], "rod": [15.0, 0, 0]}, None,
                     {"bore_mm": 8.0, "stroke_mm": 8.0, "max_bar": 10.0}, "#1565c0"),
    ]


CATEGORY_KIND = {
    "drive_motor": "motor", "weapon_motor": "weapon_motor", "battery": "battery", "lipo": "battery", "esc": "esc",
    "drive_esc": "esc", "weapon_esc": "esc", "receiver": "receiver", "rx": "receiver", "switch": "switch",
    "power_switch": "switch", "servo": "servo", "wheel": "wheel", "tyre": "tyre", "bearing": "bearing",
    "insert": "insert", "fastener": "other", "motor_mount": "other",
}


def _num(s, pat):
    m = re.search(pat, s, re.I)
    return float(m.group(1)) if m else None


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:40]


def research_entries(path: Path | None = None) -> list[CatalogEntry]:
    path = path or Path(__file__).parent / "catalog_data" / "components.json"
    try:
        rows = json.loads(path.read_text())
    except (OSError, ValueError):
        return []
    out, seen = [], set()
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict):
            continue
        kind = CATEGORY_KIND.get(str(row.get("category", "")).lower())
        mass = _num(str(row.get("mass_g", "")), r"([0-9]+(?:\.[0-9]+)?)")
        dims = re.search(r"([0-9.]+)\s*x\s*([0-9.]+)(?:\s*x\s*([0-9.]+))?", str(row.get("dimensions_mm", "")))
        if not kind or mass is None or not dims:
            continue
        try:
            a, b = float(dims.group(1)), float(dims.group(2))
            c = float(dims.group(3)) if dims.group(3) else min(a, b)
        except ValueError:
            continue
        if min(a, b, c) <= 0 or max(a, b, c) > 300:
            continue
        cid = "c_" + _slug(str(row.get("name", "")))
        if cid in seen:
            continue
        seen.add(cid)
        text = " ".join(str(row.get(k, "")) for k in ("electrical", "dimensions_mm", "notes"))
        props = {}
        for key, pat in (("kv", r"([0-9]+)\s*kv"), ("rpm_nominal", r"([0-9]+)\s*rpm"), ("stall_current_a", r"([0-9.]+)\s*A\s*stall"),
                         ("capacity_mah", r"([0-9]+)\s*mah"), ("cells", r"([0-9])\s*S\b"), ("c_rating", r"([0-9]+)\s*C\b")):
            val = _num(text, pat)
            if key == "cells" and kind not in ("battery", "esc", "weapon_motor"):
                continue        # "0.09 s" is a servo's speed, not nine cells
            if val is not None:
                props[key] = val
        if kind == "battery" and "cells" in props:
            props["nominal_v"] = 3.7 * props["cells"]
        l, w, h = sorted([a, b, c], reverse=True)
        shape = box(l, w, h)
        ports = {}
        if kind == "motor":
            shape = cyl_x(h / 2, l) if abs(w - h) < 0.5 else box(l, w, h)
            ports = {"terminals": [-l / 2 - 0.3, 0, 0]}
        elif kind == "weapon_motor":
            shape = cyl_x(max(w, h) / 2, min(l, max(w, h)))
            ports = {"phases": [-min(l, max(w, h)) / 2, 0, 0]}
        elif kind == "battery":
            ports = {"xt30": [0, w / 2 + 2, 0]}
        elif kind in ("esc", "receiver", "switch"):
            ports = {"in": [-l / 2, 0, 0], "out": [l / 2, 0, 0]}
        out.append(CatalogEntry(cid, kind, str(row.get("name", cid)), mass, "estimate", shape, ports, None, props, "#8a8f98",
                                str(row.get("url") or row.get("source") or "components.json")))
    return out


SPLIT_FIXED, SPLIT_BELL = "__fixed", "__bell"   # derived halves of a one-piece outrunner (split_outrunner)
SPLIT_GAP = 0.2                                # axial air between the derived fixed half and the bell


def split_outrunner(e):
    """(fixed, bell) entries of a one-piece outrunner that declares its mounting geometry (props body_x, bell_len):
    the fixed half is everything behind the bell (base flange, stator neck, leads), the bell is the rotating can from
    its skirt to the cap; both are bored for the motor's own shaft (shaft_through), which the robot draws as its own
    part. The fixed half names the bell as its `rotor_part`, like a split catalog motor (gr1507 / gr1507_can); the
    halves are not swap candidates themselves (props `half_of`). None when the entry cannot be split."""
    pr = e.props or {}
    if e.kind != "weapon_motor" or pr.get("rotor_part") or pr.get("half_of") or not pr.get("body_x") or not pr.get("bell_len"):
        return None
    x0, x1 = pr["body_x"]
    xs = x1 - pr["bell_len"]                                       # bell skirt
    big = 4.0 * max(pr.get("bell_r", 10.0), pr.get("base_r", 10.0), 10.0)
    sr = float((e.shaft or {}).get("dia", 3.0)) / 2 + 0.05
    bore = [cyl_x(sr, 4 * big)]

    def half(lo, hi):
        return minus({"type": "intersect", "items": [e.shape, at(box(hi - lo, big, big), 0.5 * (lo + hi), 0, 0)]}, bore)
    br = float(pr.get("bell_r", 9.0))
    wall = max(1.0, br * 0.2)
    bore_r = max(sr + 0.5, br - wall)
    stator_r = max(sr + 0.3, bore_r - 0.5)
    cap_t = min(1.5, float(pr["bell_len"]) * 0.2)
    cav_lo, cav_hi = xs - 0.1, x1 - cap_t
    cav = at(cyl_x(bore_r, cav_hi - cav_lo), 0.5 * (cav_lo + cav_hi), 0, 0)
    core_lo, core_hi = xs - SPLIT_GAP - 0.1, cav_hi - 0.4
    core = minus(at(cyl_x(stator_r, core_hi - core_lo), 0.5 * (core_lo + core_hi), 0, 0), bore)
    fixed_sh = {"type": "union", "items": [half(x0 - big, xs - SPLIT_GAP), core]} if core_hi > core_lo + 0.5 else half(x0 - big, xs - SPLIT_GAP)
    bell_sh = minus(half(xs, x1 + 0.01), [cav]) if cav_hi > cav_lo + 0.5 else half(xs, x1 + 0.01)
    frac = float(pr.get("bell_mass_frac", 0.5))
    fixed = CatalogEntry(e.id + SPLIT_FIXED, "weapon_motor", e.name + " (fixed half: base, stator, leads)", round(e.mass_g * (1 - frac), 3), e.confidence,
                         fixed_sh, dict(e.ports), dict(e.shaft) if e.shaft else None,
                         {**pr, "bell_mass_frac": 0.0, "rotor_part": e.id + SPLIT_BELL, "half_of": e.id}, e.color, e.source)
    bell = CatalogEntry(e.id + SPLIT_BELL, "other", e.name + " (bell: rotating can)", round(e.mass_g * frac, 3), e.confidence,
                        bell_sh, {}, dict(e.shaft) if e.shaft else None, {"half_of": e.id}, e.color, e.source)
    return fixed, bell


@lru_cache(maxsize=1)
def catalog() -> tuple:
    from robot import cots_alts   # vendor-sourced alternatives (lazy: cots_alts imports this module's helpers)
    out = builtin() + cots_alts.entries() + research_entries()
    return tuple(out + [h for e in out for h in (split_outrunner(e) or ())])


def find(cid: str):
    for c in catalog():
        if c.id == cid:
            return c
    return None


@dataclass(frozen=True)
class Material:
    density: float
    cls: str  # printed, sheet, elastomer, laminate, metal, tape
    brittle: bool
    min_wall_mm: float


_MAT = [
    (("pla", "pla_st"), Material(1.24, "printed", True, 0.9)),
    (("petg",), Material(1.27, "printed", False, 0.9)),
    (("abs", "asa"), Material(1.05, "printed", False, 0.9)),
    (("nylon", "taulman910", "pa12"), Material(1.12, "printed", False, 0.9)),
    (("pla_cf", "petg_cf", "pa_cf", "cf_filament"), Material(1.3, "printed", True, 1.0)),
    (("pc", "polycarbonate"), Material(1.2, "sheet", False, 0.5)),
    (("resin",), Material(1.15, "printed", True, 0.8)),
    (("tpu", "tpu_95a", "tpu_85a"), Material(1.2, "elastomer", False, 1.2)),
    (("silicone",), Material(1.1, "elastomer", False, 1.0)),
    (("rubber", "lego_tyre"), Material(1.15, "elastomer", False, 0.8)),
    (("hdpe",), Material(0.95, "sheet", False, 1.0)),
    (("pp", "polypropylene"), Material(0.91, "sheet", False, 1.0)),
    (("uhmw",), Material(0.94, "sheet", False, 1.0)),
    (("cf_plate", "carbon_fibre"), Material(1.55, "laminate", True, 0.5)),
    (("fr4", "g10"), Material(1.85, "laminate", True, 0.5)),
    (("aluminium", "aluminum"), Material(2.7, "metal", False, 0.5)),
    (("steel", "hardox", "stainless", "304"), Material(7.9, "metal", False, 0.3)),
    (("titanium",), Material(4.43, "metal", False, 0.4)),
    (("brass",), Material(8.5, "metal", False, 0.3)),
    (("copper",), Material(8.96, "metal", False, 0.2)),
    (("tape", "kapton", "duct_tape"), Material(0.9, "tape", False, 0.0)),
    (("double_sided_tape", "foam_tape"), Material(0.5, "tape", False, 0.0)),
    (("heat_shrink",), Material(1.2, "tape", False, 0.0)),
    (("velcro",), Material(0.4, "tape", False, 0.0)),
]
MATERIALS = {name: m for names, m in _MAT for name in names}
MATERIAL_LIST = ["pla", "petg", "abs", "asa", "nylon", "pla_cf", "petg_cf", "pa_cf", "tpu", "silicone", "rubber", "hdpe", "pp", "uhmw",
                 "pc", "cf_plate", "fr4", "aluminium", "steel", "titanium", "brass", "copper", "tape", "velcro", "resin"]


def material(mid):
    return MATERIALS.get(mid) if mid else None


def density(mid):
    m = material(mid)
    return m.density if m else None


def is_printed(process):
    return process in ("fdm", "resin")


def part_is_printed(process, mat):
    if process is not None:
        return is_printed(process)
    m = material(mat)
    return bool(m and m.cls == "printed")


def screw_dims(d):
    """(head diameter, head height, key size) of an ISO socket-head screw by thread diameter."""
    for lim, v in ((1.65, (3.0, 1.6, 1.5)), (2.05, (3.8, 2.0, 1.5)), (2.55, (4.5, 2.5, 2.0)), (3.05, (5.5, 3.0, 2.5)), (4.05, (7.0, 4.0, 3.0))):
        if d <= lim:
            return v
    return (8.5, 5.0, 4.0)


def parse_designation(s):
    s = str(s or "").strip().lstrip("Mm")
    m = re.fullmatch(r"([0-9.]+)\s*[xX]\s*([0-9.]+)", s)
    if not m:
        return None
    try:
        d, l = float(m.group(1)), float(m.group(2))
    except ValueError:
        return None
    return (d, l) if 0 < d < 12 and 0 < l < 100 else None


# Diametral press-fit interference (mm) by the material class of the two parts, (min, max). A printed bore creeps and
# splits above ~0.3 mm; metal-in-metal needs a few hundredths; an elastomer takes far more.
PRESS_FIT_MM = {
    ("printed", "printed"): (0.05, 0.3),
    ("metal", "printed"): (0.05, 0.4),  # shaft, pin or insert into a printed bore
    ("metal", "metal"): (0.005, 0.05),
    ("metal", "sheet"): (0.01, 0.1),
    ("printed", "sheet"): (0.05, 0.3),
    ("sheet", "sheet"): (0.02, 0.15),
    ("elastomer", "elastomer"): (0.2, 1.5),
}
PRESS_FIT_ELASTOMER_MM = (0.1, 1.0)  # an elastomer against anything rigid
PRESS_FIT_DEFAULT_MM = (0.05, 0.4)  # a side with unknown material (catalog motor shaft into a catalog hub)


def press_fit_range(mat_a, mat_b) -> tuple:
    """(min, max) interference for a press fit between two materials, and a short label of the pair."""
    ca = material(mat_a).cls if material(mat_a) else None
    cb = material(mat_b).cls if material(mat_b) else None
    if ca is None or cb is None:
        return PRESS_FIT_DEFAULT_MM, "unknown material"
    key = tuple(sorted((ca, cb)))
    if key in PRESS_FIT_MM:
        return PRESS_FIT_MM[key], f"{key[0]}/{key[1]}"
    if "elastomer" in key:
        return PRESS_FIT_ELASTOMER_MM, f"{key[0]}/{key[1]}"
    return PRESS_FIT_DEFAULT_MM, f"{key[0]}/{key[1]}"


# Tape and hook-and-loop: grams of part per cm2 of contact they can hold through a 50 g-class hit (conservative).
TAPE_MAX_G_PER_CM2 = 2.0
TAPE_LIKE = {"tape", "double_sided_tape", "foam_tape", "velcro", "hook_and_loop"}
TAPE_CONTACT_GAP_MM = 0.5


# Mechanical properties for the strength checks: (yield or tensile strength MPa, shear strength MPa, Young's modulus GPa).
# Printed values are in-plane (XY) strengths of typical FDM parts; across layers use PRINTED_Z_FACTOR. Conservative
# handbook values, not datasheets: a blend or grade that matters should be measured.
_MECH = [
    (("pla", "pla_st"), (50.0, 30.0, 3.5)),
    (("petg",), (45.0, 28.0, 2.0)),
    (("abs", "asa"), (38.0, 24.0, 2.2)),
    (("nylon", "taulman910", "pa12"), (45.0, 30.0, 1.6)),
    (("pla_cf", "petg_cf", "pa_cf", "cf_filament"), (55.0, 32.0, 5.0)),
    (("pc", "polycarbonate"), (60.0, 40.0, 2.4)),
    (("resin",), (40.0, 25.0, 2.0)),
    (("tpu", "tpu_95a", "tpu_85a"), (8.0, 6.0, 0.03)),
    (("hdpe",), (25.0, 15.0, 0.9)),
    (("pp", "polypropylene"), (30.0, 18.0, 1.4)),
    (("uhmw",), (20.0, 14.0, 0.7)),
    (("cf_plate", "carbon_fibre"), (500.0, 60.0, 60.0)),
    (("fr4", "g10"), (250.0, 100.0, 20.0)),
    (("aluminium", "aluminum"), (240.0, 150.0, 69.0)),
    (("steel", "304", "stainless"), (350.0, 210.0, 200.0)),
    (("hardox",), (1000.0, 600.0, 200.0)),
    (("titanium",), (830.0, 550.0, 114.0)),
    (("brass",), (200.0, 140.0, 100.0)),
    (("copper",), (70.0, 50.0, 117.0)),
]
MECH = {name: v for names, v in _MECH for name in names}
PRINTED_Z_FACTOR = 0.5  # strength across layer lines relative to in-plane


def mech(mid):
    """(yield MPa, shear MPa, E GPa) of a material, or None when unknown."""
    return MECH.get(mid) if mid else None


# ---- Process-aware manufacturability (checks/process.py) ----
# Process names in specs -> canonical process. Kerf (mm) for 2D-cut processes = minimum internal corner radius.
PROCESS_ALIASES = {
    "fdm": "fdm", "fff": "fdm", "resin": "sla", "sla": "sla", "msla": "sla",
    "sheet_cut": "sheet_cut", "laser": "sheet_cut", "waterjet": "sheet_cut", "plasma": "sheet_cut",
    "wire_edm": "sheet_cut", "router_sheet": "sheet_cut",
    "sheet_bent": "sheet_bent", "bent": "sheet_bent", "brake": "sheet_bent", "line_bent": "sheet_bent",
    "turned": "turned", "lathe": "turned", "milled": "milled", "cnc": "milled",
    "cots": "cots", "bought": "cots", "molded": "molded", "moulded": "molded", "cast": "cast",
}
KERF_MM = {"laser": 0.1, "waterjet": 0.5, "plasma": 1.0, "wire_edm": 0.15, "router_sheet": 1.5, "sheet_cut": 0.5}
MILL_MIN_TOOL_RADIUS_MM = 1.0

# Common sheet stock thicknesses (mm) per material family.
SHEET_STOCK_MM = {
    "steel": [0.5, 0.8, 1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0],
    "spring_steel": [0.3, 0.5, 0.8, 1.0, 1.2, 1.5, 2.0],
    "hardox": [3.0, 4.0, 5.0, 6.0, 8.0, 10.0],
    "titanium": [0.5, 0.8, 0.9, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0],  # 0.9 = 0.035 in (US Ti Gr5 sheet)
    "aluminium": [0.5, 0.8, 1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0],
    "cf_plate": [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0],
    "polycarbonate": [0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0],
    "hdpe": [1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0],
    "uhmw": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0],
    "g10": [0.5, 0.8, 1.0, 1.5, 1.6, 2.0, 3.0],
}
SHEET_FAMILY = {
    "steel": "steel", "304": "steel", "stainless": "steel", "mild_steel": "steel", "spring_steel": "spring_steel",
    "hardox": "hardox", "ar400": "hardox", "ar500": "hardox", "titanium": "titanium", "ti6al4v": "titanium",
    "aluminium": "aluminium", "aluminum": "aluminium", "cf_plate": "cf_plate", "carbon_fibre": "cf_plate",
    "pc": "polycarbonate", "polycarbonate": "polycarbonate", "hdpe": "hdpe", "uhmw": "uhmw", "fr4": "g10", "g10": "g10",
}
# Metals where a cut hole must be >= 1x thickness (others 0.5x).
HARD_SHEET = {"steel", "spring_steel", "hardox", "titanium"}
# Minimum inside bend radius as a multiple of thickness (default 1.0).
BEND_MIN_R_OVER_T = {"spring_steel": 2.0, "hardox": 3.0, "titanium": 2.5, "polycarbonate": 1.0}
# Round bar / dowel stock diameters (mm) for bought pins and shafts.
ROD_STOCK_MM = {
    "steel": [1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0],
    "titanium": [2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0],
    "aluminium": [2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0],
}
# Ball bearings: designation -> (bore, OD, width) mm.
BEARINGS = {
    "684": (4.0, 9.0, 4.0), "mr84": (4.0, 8.0, 3.0), "mr104": (4.0, 10.0, 4.0), "694": (4.0, 11.0, 4.0),
    "604": (4.0, 12.0, 4.0), "683": (3.0, 7.0, 3.0), "mr83": (3.0, 8.0, 3.0), "mr63": (3.0, 6.0, 2.5), "623": (3.0, 10.0, 4.0),
    "mr52": (2.0, 5.0, 2.5), "681x": (1.5, 4.0, 2.0), "mf85": (5.0, 8.0, 2.5), "mr85": (5.0, 8.0, 2.5), "685": (5.0, 11.0, 5.0), "mr105": (5.0, 10.0, 4.0), "625": (5.0, 16.0, 5.0), "686": (6.0, 13.0, 5.0),
    "688": (8.0, 16.0, 5.0), "608": (8.0, 22.0, 7.0),
}
# Flange OD of flanged bearings (the drawn envelope includes the flange).
BEARING_FLANGE_OD = {"mf85": 9.2, "mf63": 7.2, "mf84": 9.2, "f683": 8.1, "f684": 10.3}


def process_canon(p):
    return PROCESS_ALIASES.get(str(p).lower()) if p else None


def sheet_family(mid):
    return SHEET_FAMILY.get(str(mid).lower()) if mid else None


# Outrunner faces (kinematics checks): which end of the motor is the static stator mount and how deep that face zone is.
# "-x"/"+x" in the catalog frame (shaft stub along +X). Everything else of an outrunner's can is the rotating bell.
MOTOR_FACES = {
    "bl_1806_2300kv": {"stator_face": "-x", "depth_mm": 2.0},
    "bl_1806_stator": {"stator_face": "-x", "depth_mm": 2.0},
    "be1806_bbb": {"stator_face": "-x", "depth_mm": 3.5},
    "gr1507": {"stator_face": "-x", "depth_mm": 2.0},
    "dys_be1104_4000kv": {"stator_face": "-x", "depth_mm": 3.5},
    "dys_be1104_4000kv__fixed": {"stator_face": "-x", "depth_mm": 3.5},
}
