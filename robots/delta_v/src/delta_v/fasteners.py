"""One table for every screw: the spec records and the holes in the parts come from the same rows."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from robot.cad.holes import hole_tool

from . import params as P


@dataclass(frozen=True)
class Screw:
    id: str
    size: str
    at: tuple          # outer surface under the head
    axis: tuple
    through: tuple
    into: str          # part id it threads into
    grip: float
    head: str = "button"
    mode: str = "tapped"
    reason: str | None = None
    before: tuple = ()     # parts fitted after this screw
    clear: float = 10.0    # straight driver path cut over the head


def screws():
    out = []
    for s, t in ((1, "r"), (-1, "l")):
        for k, (x, z) in enumerate(P.WEDGE_SCREWS):
            out.append(Screw(f"f_wedge_{t}{k}", "M2x6", (s * x, P.WEDGE_GRIP, z), (0, -1, 0), (f"wedge_{t}",), "tub", P.WEDGE_GRIP, clear=40.0))
        for k, (y, z) in enumerate(P.PLATE_SCREWS):
            out.append(Screw(f"f_plate_{t}{k}", "M2x6", (s * P.HALF_W, y, z), (-s, 0, 0), (f"side_plate_{t}",), "tub", P.PLATE_T))
    for k, (x, y) in enumerate(P.LID_SCREWS):
        out.append(Screw(f"f_lid_{k}", "M2x6", (x, y, P.Z_TOP), (0, 0, -1), ("lid",), "tub", P.LID_T))
    for k, dy in enumerate(P.FOOT_DY):
        for part, x in (("tower", P.TOWER_X0 + P.FOOT / 2), ("post", P.POST_X0 + P.FOOT / 2)):
            out.append(Screw(f"f_{part}_{k}", "M2x8", (x, P.AXLE_Y + dy, P.Z_BOT), (0, 0, 1), ("tub",), part, P.Z_PAD - P.Z_BOT, head="csk"))
    x, y, z = P.SWITCH_AT
    for k, dy in enumerate((-P.SWITCH_EAR, P.SWITCH_EAR)):
        out.append(Screw(f"f_switch_{k}", "M2x6", (x, y + dy, z + 2.25), (0, 0, -1), ("switch",), "tub", 0.5))
    # stator: two pairs on 16 and 12 mm, rolled 45 degrees as in the photo
    c = math.sqrt(0.5)
    for k, (r, sy, sz) in enumerate(((8, -1, 1), (8, 1, -1), (6, 1, 1), (6, -1, -1))):
        out.append(Screw(f"f_stator_{k}", "M2x5", (P.TOWER_X0, P.AXLE_Y + sy * r * c, P.AXLE_Z + sz * r * c), (1, 0, 0), ("tower",),
                         "weapon_motor", P.TOWER_T, mode="through"))
    a = math.radians(P.WM_ROLL)
    for k, (u, v) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        y0, z0 = u * P.BELL_HOLE, v * P.BELL_HOLE
        y, z = y0 * math.cos(a) - z0 * math.sin(a), y0 * math.sin(a) + z0 * math.cos(a)
        out.append(Screw(f"f_bell_{k}", "M2x6", (P.HUB_X1, P.AXLE_Y + y, P.AXLE_Z + z), (-1, 0, 0), ("hub",), "weapon_bell", P.HUB_T, mode="through", before=("post", "bearing"),
                         reason="hub goes on the bell before the bearing post is slid over the shaft"))
    from .weapon import lug_points

    for k, (y, z) in enumerate(lug_points()):
        out.append(Screw(f"f_disc_{k}", "M2x8", (P.HUB_X1, P.AXLE_Y + y, P.AXLE_Z + z), (-1, 0, 0), ("hub", "disc"), f"nut_{k}",
                         P.HUB_T + P.DISC_T, mode="through", before=("post", "bearing")))
    return out


# parts modelled about the axle instead of in robot coordinates
AXLE_FRAME = {"hub", "disc"}


def drill(part_id, solid):
    off = np.array([0.0, P.AXLE_Y, P.AXLE_Z]) if part_id in AXLE_FRAME else np.zeros(3)
    for s in screws():
        at, ax = np.asarray(s.at, float), np.asarray(s.axis, float)
        if part_id in s.through:
            tool, _ = hole_tool(tuple(at - off), s.axis, s.size, s.head, "through", side="head", head_clear=s.clear, **({"cbore": 0.0} if s.head != "csk" else {}))
        elif part_id == s.into and s.mode == "tapped":
            engage = float(s.size.split("x")[1]) - s.grip
            tool, _ = hole_tool(tuple(at + s.grip * ax - off), s.axis, s.size, s.head, "tapped", side="thread", engage=engage)
        else:
            continue
        solid = solid - tool
    return solid


def records():
    out = []
    for s in screws():
        _, rec = hole_tool(s.at, s.axis, s.size, s.head, "tapped" if s.mode == "tapped" else "nut" if s.into.startswith("nut") else "through", grip=s.grip)
        d = rec.to_spec(s.id, through=list(s.through), threads_into=s.into, tool="hex1.3", removable=True, material="titanium")
        if s.before:
            d["access_before"] = list(s.before)
        if s.reason:
            d["reason"] = s.reason
        out.append(d)
    return out
