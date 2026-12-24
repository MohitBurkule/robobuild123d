"""Every screw of GYROniNO, once. `cut` drills a part for the screws that touch it; `spec` emits fasteners + inserts."""
import math
from dataclasses import dataclass

import build123d as bd

from robot.cad.holes import hole_tool

from . import params as P
from .solids import post

ROTOR = ("arm_r", "body", "housing", "shaft", "floor", "motor")  # each sheet is screwed to its gear on the bench, before any of these
DOWN, UP, LEFT, RIGHT, BACK = (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0), (0, -1, 0)


@dataclass(frozen=True)
class Screw:
    id: str
    at: tuple            # point on the outer face of the clamped part
    axis: tuple          # the way the screw travels
    size: str
    head: str
    clamps: str          # part under the head
    grip: float          # its thickness
    into: str            # part that holds the thread
    insert: bool = True  # brass insert in a print; False: tapped metal
    why: str = ""        # reason when the screw is off the usual pattern
    before: tuple = ()   # parts fitted after this screw is driven, so they are not in the driver's way
    cbore: float | None = None
    also: str | None = None  # a second part in the clamped stack, between head and thread

    @property
    def face(self):
        """Where the clamped part meets the threaded one."""
        return tuple(a + d * self.grip for a, d in zip(self.at, self.axis))


def chamfer_normal():
    dy, dz = P.CHAMFER_Y, P.Z1 - P.CHAMFER_Z
    n = math.hypot(dy, dz)
    return -dz / n, dy / n


def _polar(r, deg):
    return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))


def end_plate():
    e = P.INSERT_BOSS_R + P.WALL / 2
    x = P.X_R + P.END_T
    spots = ((P.BATTERY_AT[1] + 8.5 + P.INSERT_BOSS_R + 1.5 * P.CORNER_R, P.Z0 + e), (P.DEPTH - e, P.Z0 + e), (P.DEPTH - e, P.Z1 - e), (P.CHAMFER_Y + 1, P.Z1 - e))
    return [Screw(f"s_end{i}", (x, y, z), LEFT, "M2x6", "button", "end_plate", P.END_T, "body") for i, (y, z) in enumerate(spots)]


def rear_plate():
    ny, nz = chamfer_normal()
    my, mz = P.CHAMFER_Y / 2 + ny * P.REAR_T, (P.CHAMFER_Z + P.Z1) / 2 + nz * P.REAR_T
    return [Screw(f"s_rear{i}", (x, my, mz), (0, -ny, -nz), "M2x6", "button", "rear_plate", P.REAR_T, "body")
            for i, x in enumerate(P.REAR_SCREW_X)]


def horns():
    y = sum(P.HORN_Y) / 2
    mid = sum(P.HORN_X) / 2
    return [Screw(f"s_horn{i}", (mid, y + s * P.HORN_BOLT, P.Z1 + P.HORN_BASE), DOWN, "M2x6", "button", "horns", P.HORN_BASE, "body")
            for i, s in enumerate((-1, 1))]


def floor():
    out = [Screw(f"s_floor{i}", (x, y, P.FLOOR_Z), UP, "M2x6", "csk", "floor", P.FLOOR_T, "body") for i, (x, y) in enumerate(P.FLOOR_BOLTS)]
    for i, (r, a) in enumerate(P.MOTOR_BOLTS):
        for k in (0, 1):
            dx, dy = _polar(r, a + 180 * k)
            out.append(Screw(f"s_motor{2 * i + k}", (P.MOTOR_X + dx, P.SHAFT_Y + dy, P.FLOOR_Z - P.FOOT_R_T), UP, "M2x8", "csk",
                             "foot_r", P.FLOOR_T + P.FOOT_R_T, "motor", insert=False, also="floor"))
    spots = [(sx, back) for back in P.HOUSE_BOLT_Y for sx in (-1, 1)]
    out += [Screw(f"s_house{i}", (P.MOTOR_X + sx * P.HOUSE_BOLT, P.SHAFT_Y - back, P.FLOOR_Z), UP, "M2x6", "csk", "floor", P.FLOOR_T, "housing")
            for i, (sx, back) in enumerate(spots)]
    return out


def arms():
    y = P.DEPTH + P.FLANGE_T
    out = [Screw(f"s_arm{i}", (x, y, z), BACK, "M2x8", "button", "arm_r", P.FLANGE_T, "body") for i, (x, z) in enumerate(P.ARM_BOLTS)]
    out += [Screw(f"s_foot_l{i}", (P.X_L, y, z), RIGHT, "M2x8", "csk", "body", P.ARM_L_T, "foot_l") for i, (y, z) in enumerate(P.FOOT_L_BOLTS)]
    ends = (("s_shaft_r", P.ARM_R_X + P.ARM_T, LEFT, "arm_r", 0.0), ("s_shaft_l", P.X_L, RIGHT, "body", 0.0))
    return out + [Screw(i, (x, P.SHAFT_Y, P.SHAFT_Z), d, "M3x8", "cap", part, cb + P.SCREW_FLOOR, "shaft", insert=False, cbore=cb,
                        why="axial screw in the shaft's tapped end, exactly where the photos show it: clamps the arm on the shaft")
                  for i, x, d, part, cb in ends]


def weapons():
    out = []
    for i in range(P.HUB_BOLTS):
        dy, dz = _polar(P.HUB_BOLT_R, 360 / P.HUB_BOLTS * i + P.RING_PHASE)
        out.append(Screw(f"s_ring{i}", (P.RING_X + P.SHEET / 2, P.SHAFT_Y + dy, P.SHAFT_Z + dz), LEFT, "M2x6", "csk", "ring", P.SHEET, "gear_ring", before=ROTOR))
        out.append(Screw(f"s_bar{i}", (P.BAR_X - P.SHEET / 2, P.SHAFT_Y + dy, P.SHAFT_Z + dz), RIGHT, "M2x6", "csk", "bar", P.SHEET, "gear_bar", before=ROTOR))
    return out


def switch():
    x, y = P.SWITCH_AT
    return [Screw(f"s_switch{i}", (x + s * P.SWITCH_BOLT, y, P.SWITCH_TOP), DOWN, "M2x6", "button", "switch", P.SWITCH_FLANGE, "body", insert=False,
                  why="the ears of its flange lie on the box top and are what the screws clamp; the pocket sides only locate it")
            for i, s in enumerate((-1, 1))]


def all_screws():
    return end_plate() + rear_plate() + horns() + floor() + arms() + weapons() + switch()


def _tool(s, side):
    at = s.at if side == "head" else s.face
    kw = {} if s.cbore is None else {"cbore": s.cbore}
    grip = s.grip if side == "head" else None
    size = s.size if side == "head" else s.size
    into = "insert" if s.insert else "through" if s.into == "motor" else "tapped"
    if side == "thread" and into != "through":
        kw = {"engage": _length(s) - (s.grip - (s.cbore or 0.0))}
    cutter, rec = hole_tool(at, s.axis, size, s.head, into, grip=grip, side=side, **kw)
    if side == "thread" and s.insert:  # round end: a flat one is a sharp inside corner
        end = rec.hole["insert_depth"]
        if s.into == "foot_l":  # too narrow for a blind end
            return cutter + post(rec.hole["insert_d"] / 2, at, s.axis, 2 * P.FOOT_W), rec
        cutter += bd.Pos(*[a + d * end for a, d in zip(at, s.axis)]) * bd.Sphere(rec.hole["insert_d"] / 2)
    return cutter, rec


def _length(s):
    return float(s.size.split("x")[1])


def cut(solid, part):
    """Drill `part` for the screws it clamps or holds."""
    for s in all_screws():
        for name, side in ((s.clamps, "head"), (s.also, "head"), (s.into, "thread")):
            if name == part:
                solid = solid - _tool(s, side)[0]
    return solid


def insert_id(s):
    return "i_" + s.id[2:]


def spec():
    """(fasteners, insert parts, connections)"""
    fasteners, inserts, links = [], [], {}
    for s in all_screws():
        _, rec = _tool(s, "head")
        extra = {"reason": s.why} if s.why else {}
        if s.before:
            extra["access_before"] = list(s.before)
        key = {"M2": "hex1.3" if s.head != "cap" else "hex1.5", "M3": "hex2.5"}[s.size[:2]]
        fasteners.append(rec.to_spec(s.id, through=[s.clamps] + [s.also] * bool(s.also), threads_into=insert_id(s) if s.insert else s.into, tool=key,
                                     material="steel", removable=True, **extra))
        if s.insert:
            mid = [f + a * P.INSERT_L / 2 for f, a in zip(s.face, s.axis)]
            inserts.append((insert_id(s), s.into, mid, s.axis))
        else:
            links.setdefault((s.clamps, s.into), []).append(s)
    return fasteners, inserts, links
