"""One table for every screw: the spec records and the holes in the parts come from the same rows."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from robot.cad.fastener_catalog import tap_drill
from robot.cad.holes import hole_tool

from . import params as P
from .cad import cyl


CSK_SINK = 0.2                     # countersunk heads sit this deep, so they never stand proud
DRIVER_LONG = 40.0                 # driver path over the wedge screws, out through the ramp
STATOR_BOLTS = ((8, -1, 1), (8, 1, -1), (6, 1, 1), (6, -1, -1))    # BE1806: 16 and 12 mm pairs, (radius, sign y, sign z)
FOOT_RUN_OUT = 0.5                 # the feet are deeper than their screws
EAR_TOP, EAR_T = 2.25, 0.5         # switch ears: top above the switch centre, thickness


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
    run_out: float = 1.5   # the thread hole runs on out of the end of its boss, so it has no blind square bottom
    clear: float = 10.0    # straight driver path cut over the head


def front_part(side):
    """Id of the bolt-on front part on one side."""
    return {"aws72": f"wedge_{side}", "aws74": f"horn_{side}", "aws76": "wedge"}[P.FRONT]


def screws():
    out = []
    for s, t in ((1, "r"), (-1, "l")):
        for k, (x, z) in enumerate(P.WEDGE_SCREWS):
            out.append(Screw(f"f_wedge_{t}{k}", "M2x8", (s * x, P.WEDGE_GRIP, z), (0, -1, 0), (front_part(t),), "tub", P.WEDGE_GRIP, clear=DRIVER_LONG))
        for k, (y, z) in enumerate(P.PLATE_SCREWS[s]):
            out.append(Screw(f"f_plate_{t}{k}", "M2x8", (s * P.HALF_W, y, z), (-s, 0, 0), (f"side_plate_{t}",), "tub", P.PLATE_T))
    for k, (x, y) in enumerate(P.LID_SCREWS):
        out.append(Screw(f"f_lid_{k}", "M2x8", (x, y, P.Z_TOP), (0, 0, -1), ("lid",), "tub", P.LID_T))
    for part, x, dys in (("tower", P.TOWER_X0 + P.FOOT_SCREW, P.TOWER_FOOT_DY), ("post", P.POST_X0 + P.FOOT_SCREW, P.POST_FOOT_DY)):
        for k, dy in enumerate(dys):
            out.append(Screw(f"f_{part}_{k}", "M2x8", (x, P.AXLE_Y + dy, P.Z_BOT), (0, 0, 1), ("tub",), part, P.Z_PAD - P.Z_BOT, head="csk", run_out=FOOT_RUN_OUT,
                             reason="the feet stand on the floor pads and are pulled down onto them; the slot wall beside them only steadies the upright"))
    x, y, z = P.SWITCH_AT
    for k, dy in enumerate((-P.SWITCH_EAR, P.SWITCH_EAR)):
        out.append(Screw(f"f_switch_{k}", "M2x6", (x, y + dy, z + EAR_TOP), (0, 0, -1), ("switch",), "lid", EAR_T,
                         reason="the ears lie on top of the two bosses under the lid and are clamped straight down"))
    if P.FRONT == "aws76":
        from .front import blade_screws

        for k, (at, axis) in enumerate(blade_screws()):
            out.append(Screw(f"f_blade_{k}", "M2x8", at, axis, ("blade",), "wedge", P.BLADE_T, head="csk"))
    # stator: two pairs on 16 and 12 mm, rolled 45 degrees as in the photo
    c = math.sqrt(0.5)
    for k, (r, sy, sz) in enumerate(STATOR_BOLTS):
        out.append(Screw(f"f_stator_{k}", "M2x5", (P.TOWER_X0, P.AXLE_Y + sy * r * c, P.AXLE_Z + sz * r * c), (1, 0, 0), ("tower",),
                         "weapon_motor_stator", P.TOWER_T, mode="through"))
    a = math.radians(P.WM_ROLL)
    for k, (u, v) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        y0, z0 = u * P.BELL_HOLE, v * P.BELL_HOLE
        y, z = y0 * math.cos(a) - z0 * math.sin(a), y0 * math.sin(a) + z0 * math.cos(a)
        out.append(Screw(f"f_bell_{k}", "M2x5", (P.HUB_X1, P.AXLE_Y + y, P.AXLE_Z + z), (-1, 0, 0), ("hub",), "weapon_motor_can", P.HUB_T, mode="through", before=("post", "bearing"),
                         reason="hub goes on the bell before the bearing post is slid over the shaft"))
    from .weapon import lug_points

    for k, (y, z) in enumerate(lug_points()):
        out.append(Screw(f"f_disc_{k}", "M2x8", (P.HUB_X1, P.AXLE_Y + y, P.AXLE_Z + z), (-1, 0, 0), ("hub", "disc"), f"nut_{k}",
                         P.HUB_T + P.DISC_T, mode="through", before=("post", "bearing", "lid", "tub", "weapon_motor_can", "weapon_motor_stator", "tower"),
                         reason="disc and hub are clamped together on the bench, before the hub goes on the bell"))
    return out


# parts modelled about the axle instead of in robot coordinates
AXLE_FRAME = {"hub", "disc"}


def drill(part_id, solid):
    off = np.array([0.0, P.AXLE_Y, P.AXLE_Z]) if part_id in AXLE_FRAME else np.zeros(3)
    for s in screws():
        at, ax = np.asarray(s.at, float), np.asarray(s.axis, float)
        if part_id in s.through:
            sink = CSK_SINK * ax if s.head == "csk" else 0 * ax
            tool, _ = hole_tool(tuple(at + sink - off), s.axis, s.size, s.head, "through", side="head", head_clear=s.clear, **({"cbore": 0.0} if s.head != "csk" else {}))
        elif part_id == s.into and s.mode == "tapped":
            engage = float(s.size.split("x")[1]) - s.grip
            tool, _ = hole_tool(tuple(at + s.grip * ax - off), s.axis, s.size, s.head, "tapped", side="thread", engage=engage)
            tip = at + (s.grip + engage) * ax - off
            tool += cyl(tap_drill(2.0) / 2, tip, tip + s.run_out * ax)
        else:
            continue
        solid = solid - tool
    return solid


def records():
    out = []
    for s in screws():
        _, rec = hole_tool(s.at, s.axis, s.size, s.head, "tapped" if s.mode == "tapped" else "through", grip=s.grip)
        d = rec.to_spec(s.id, through=list(s.through), threads_into=s.into, tool="hex1.3", removable=True, material="titanium")
        if s.before:
            d["access_before"] = list(s.before)
        if s.reason:
            d["reason"] = s.reason
        out.append(d)
    return out
