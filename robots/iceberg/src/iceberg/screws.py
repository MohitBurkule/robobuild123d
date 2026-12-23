"""Every screw in one table; each part drills the holes this table asks for, and the spec's fasteners come from it."""

from dataclasses import dataclass
from math import cos, radians, sin

import build123d as b
from robot.cad.holes import hole

from . import params as P

UP, DOWN = (0, 0, 1), (0, 0, -1)
CSK_SINK = 0.0


@dataclass(frozen=True)
class Screw:
    id: str
    size: str
    at: tuple            # head bearing face
    axis: tuple          # head -> tip
    through: tuple       # clamped parts, head side first
    into: str            # part or nut id that takes the thread
    grip: float
    reason: str
    mode: str = "tapped"
    sunk: float = 0.0    # depth of the head seat below the part surface
    tool: str = "hex1.3"
    static: bool = False # axle that stands still while the part on it turns
    extra: tuple = ()    # more spec keys, as (key, value) pairs

    @property
    def length(self):
        return float(self.size.split("x")[1])


def ring(r, n, phase):
    return [(r * cos(radians(phase + k * 360 / n)), r * sin(radians(phase + k * 360 / n))) for k in range(n)]


def bolt_circle(local, roll):
    """(y, z) of catalogue motor holes given as angles in the motor frame, after turning the motor round (see WM_ROT)."""
    r, n, phase = local
    turn = b.Location((0, 0, 0), wm_rot(roll))
    return [((turn * b.Pos(0, y, z)).position.Y, (turn * b.Pos(0, y, z)).position.Z) for y, z in ring(r, n, phase)]


WM_ROLL = 45.0


def wm_rot(roll=WM_ROLL):
    return (roll, 0, 180)


def _plates():
    spots = [("rear", P.REAR_POST, "frame", "")] + [(f"side_{n}", (s * P.SIDE_POST[0], P.SIDE_POST[1]), "frame", "") for n, s in SIDES]
    spots += [(f"wing_{n}{k}", (s * x, y), f"guard_{n}", "the guard hangs between the two plates on these four screws") for n, s in SIDES for k, (x, y) in enumerate(P.WING_POSTS)]
    spots += [(f"pod_{n}{k}", (s * x, y), f"pod_{n}", "the pod foot is sandwiched between the plates") for n, s in SIDES for k, (x, y) in enumerate(P.POD_POSTS)]
    out = []
    for name, (x, y), into, why in spots:
        out.append(Screw(f"s_top_{name}", "M2x6", (x, y, P.DECK_Z), DOWN, ("deck",), into, P.PLATE_T, why or "deck to frame post"))
        out.append(Screw(f"s_bot_{name}", "M2x6", (x, y, P.FLOOR_Z0), UP, ("floor",), into, P.PLATE_T, why or "floor to frame post"))
    return out


SIDES = (("r", 1), ("l", -1))


def _fork_side(n, s):
    cheek = (P.CLIP_X1 - P.CLIP_X0 - P.FORK_T) / 2
    seat = P.CLIP_X1 - HEAD_SUNK
    out = [Screw(f"s_axle_{n}", f"M3x{P.AXLE_LEN:.0f}", (s * P.AXLE_HEAD_X, P.FRONT_Y, P.AXLE_Z), (-s, 0, 0), (f"pulleyf_{n}",), f"pod_{n}",
                 P.AXLE_HEAD_X - P.DOME_X1, "the idler axle: runs along the wheel axis and is threaded into the barrel", tool="hex2",
                 sunk=P.WHEEL_X1 - P.AXLE_HEAD_X, static=True)]
    for k, (y, z) in enumerate(P.FORK_BOLTS):
        out.append(Screw(f"s_fork_{n}{k}", "M2x6", (s * seat, y, z), (-s, 0, 0), (f"clip_{n}", f"fork_{n}"), f"nut_fork_{n}{k}",
                         2 * cheek + P.FORK_T - HEAD_SUNK - NUT_SUNK, "pins the fork root in the slot of the clip", "through", HEAD_SUNK))
    top = P.CLIP[-1][1] - JAW_SUNK
    out.append(Screw(f"s_jaw_{n}", "M2x16", (s * P.FORK_X, P.CLIP_SCREW_Y, top), DOWN, (f"clip_{n}",), f"nut_jaw_{n}",
                     top - P.CLIP[0][1] - NUT_SUNK, "closes the open jaw of the clip behind the barrel neck", "through", JAW_SUNK))
    return out


HEAD_SUNK, NUT_SUNK, JAW_SUNK = 1.4, 1.7, 0.6


def _weapon():
    x, wy, wz = P.WPN
    face = P.GAP_X + P.UP_T
    out = [Screw(f"s_stator{k}", "M2x5", (face, wy + y, wz + z), (-1, 0, 0), ("pod_r",), "wm_stator", P.UP_T, "GR1507 base cross to the right upright", "through")
           for k, (y, z) in enumerate(bolt_circle((P.BASE_PCR, 4, 0.0), WM_ROLL))]
    out += [Screw(f"s_cup{k}", "M2x3", (P.CUP_X0, wy + y, wz + z), (1, 0, 0), ("cup",), "wm_bell", P.CUP_CAP, "cup cap to the bell's own four taps",
                  "through", extra=(("grade", "12.9"), ("access_before", ["pod_l", "bearing"])))
            for k, (y, z) in enumerate(bolt_circle((P.CAP_PCR, 4, P.CAP_PHASE), WM_ROLL))]
    out += [Screw(f"s_disc{k}", "M2x8", (P.DISC_X0 + P.DISC_T + P.RING_T, wy + y, wz + z), (-1, 0, 0), ("ring", "disc", "cup"), f"nut_disc{k}",
                  P.RING_T + P.DISC_T + P.CUP_FLANGE, "clamps ring, disc and cup flange together", "through")
            for k, (y, z) in enumerate(ear_spots())]
    y, z = P.KNOB
    return out + [Screw("s_rod", "M2x30", (face, y, z), (-1, 0, 0), ("pod_r", "rod", "pod_l"), "nut_rod", 2 * face, "ties the tops of the uprights over the spacer tube", "through")]


def ear_spots():
    return ring(P.EAR_PCR, P.EARS, P.TOOTH_ANGLE + P.EAR_PHASE)


def table():
    return _plates() + [q for n, s in SIDES for q in _fork_side(n, s)] + _weapon()


def _along(p, axis, d):
    return tuple(a + d * n for a, n in zip(p, axis))


def drill(part_id, solid):
    """Cut every hole of the table that passes through or threads into `part_id`."""
    for s in table():
        if part_id in s.through:
            solid, _ = hole(solid, _along(s.at, s.axis, -s.sunk), s.axis, s.size, head="button", into="through", side="head", cbore=s.sunk) \
                if part_id == s.through[0] else (solid - b.Solid.make_cylinder(CLEAR_R[s.size[:2]], 2 * s.length, b.Plane(origin=s.at, z_dir=s.axis)), None)
        elif part_id == s.into and s.mode == "tapped":
            solid, _ = hole(solid, _along(s.at, s.axis, s.grip), s.axis, s.size, head="button", into="tapped", side="thread", engage=s.length - s.grip)
    return solid


CLEAR_R = {"M2": 1.2, "M3": 1.7}


def records():
    out, blank = [], b.Solid.make_box(1, 1, 1)
    for s in table():
        _, rec = hole(blank, _along(s.at, s.axis, -s.sunk), s.axis, s.size, head="button", into=s.mode, grip=s.grip, cbore=s.sunk)
        d = rec.to_spec(s.id, through=list(s.through), threads_into=s.into, tool=s.tool, removable=True)
        d["reason"] = s.reason
        d.update(dict(s.extra))
        if s.static:
            d["rotates_with"] = "fixed"
        out.append(d)
    return out
