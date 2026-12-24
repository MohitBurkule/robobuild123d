"""Every screw in one table; each part drills the holes this table asks for, and the spec's fasteners come from it."""

from functools import partial

import build123d as b

from robot.cad import fastener_catalog as fc
from robot.cad.fastener_catalog import ScrewRow as Screw

from . import params as P

UP, DOWN = (0, 0, 1), (0, 0, -1)


def bolt_circle(local, roll):
    """(y, z) of catalogue motor holes given as angles in the motor frame, after turning the motor round (see WM_ROT)."""
    r, n, phase = local
    turn = b.Location((0, 0, 0), wm_rot(roll))
    return [((turn * b.Pos(0, y, z)).position.Y, (turn * b.Pos(0, y, z)).position.Z) for y, z in fc.bolt_circle(r, n, phase)]


WM_ROLL = -45.0


def wm_rot(roll=WM_ROLL):
    return (roll, 0, 180)


def _plates():
    spots = [("rear", P.REAR_POST, "frame", "")] + [(f"side_{n}", (s * P.SIDE_POST[0], P.SIDE_POST[1]), "frame", "") for n, s in SIDES]
    spots += [(f"wing_{n}{k}", (s * x, y), f"guard_{n}", "the guard hangs between the two plates on these four screws") for n, s in SIDES for k, (x, y) in enumerate(P.WING_POSTS)]
    spots += [(f"pod_{n}{k}", (s * x, y), f"pod_{n}", "the pod foot is sandwiched between the plates") for n, s in SIDES for k, (x, y) in enumerate(P.POD_POSTS)]
    out = []
    for name, (x, y), into, why in spots:
        out.append(Screw(f"s_top_{name}", "M2x6", (x, y, P.DECK_Z), DOWN, ("deck",), into, P.PLATE_T, reason=why or "deck to frame post"))
        out.append(Screw(f"s_bot_{name}", "M2x6", (x, y, P.FLOOR_Z0), UP, ("floor",), into, P.PLATE_T, reason=why or "floor to frame post"))
    return out


SIDES = (("r", 1), ("l", -1))


def _fork_side(n, s):
    cheek = (P.CLIP_X1 - P.CLIP_X0 - P.FORK_T) / 2
    seat = P.CLIP_X1 - HEAD_SUNK
    out = [Screw(f"s_axle_{n}", f"M3x{P.AXLE_LEN:.0f}", (s * P.AXLE_HEAD_X, P.FRONT_Y, P.AXLE_Z), (-s, 0, 0), (f"pulleyf_{n}",), f"pod_{n}",
                 P.AXLE_HEAD_X - P.DOME_X1, reason="the idler axle: runs along the wheel axis and is threaded into the barrel",
                 sunk=P.WHEEL_X1 - P.AXLE_HEAD_X, before=(f"guard_{n}",), extra={"rotates_with": "fixed"})]
    for k, (y, z) in enumerate(P.FORK_BOLTS):       # driven from opposite sides, so each nut has room for a spanner
        x, way = (P.CLIP_X0 + HEAD_SUNK, 1) if k else (seat, -1)
        out.append(Screw(f"s_fork_{n}{k}", "M2x6", (s * x, y, z), (s * way, 0, 0), (f"clip_{n}", f"fork_{n}"), f"nut_fork_{n}{k}",
                         2 * cheek + P.FORK_T - HEAD_SUNK - NUT_SUNK, "through", reason="pins the fork root in the slot of the clip", sunk=HEAD_SUNK))
    return out


HEAD_SUNK, NUT_SUNK = 1.4, 1.7


def _weapon():
    x, wy, wz = P.WPN
    face = P.GAP_X + P.UP_T
    out = [Screw(f"s_stator{k}", "M2x5", (face, wy + y, wz + z), (-1, 0, 0), ("pod_r",), "weapon_motor_stator", P.UP_T, "through",
                 reason="GR1507 base cross to the right upright")
           for k, (y, z) in enumerate(bolt_circle((P.BASE_PCR, 4, 0.0), WM_ROLL))]
    out += [Screw(f"s_cup{k}", "M2x5", (P.CUP_X0, wy + y, wz + z), (1, 0, 0), ("cup",), "weapon_motor_can", P.CUP_CAP, "through",
                  reason="cup cap to the bell's own four taps", before=("pod_l", "bearing"), extra={"grade": "12.9"})
            for k, (y, z) in enumerate(bolt_circle((P.CAP_PCR, 4, P.CAP_PHASE), WM_ROLL))]
    out += [Screw(f"s_disc{k}", "M2x8", (P.DISC_X0 - P.CUP_FLANGE, wy + y, wz + z), (1, 0, 0), ("cup", "disc", "ring"), f"nut_disc{k}",
                  P.RING_T + P.DISC_T + P.CUP_FLANGE, "through", reason="clamps cup flange, disc and ring together", before=("pod_l", "bearing"))
            for k, (y, z) in enumerate(ear_spots())]
    y, z = P.KNOB
    return out + [Screw("s_rod", "M2x30", (face, y, z), (-1, 0, 0), ("pod_r", "rod", "pod_l"), "nut_rod", 2 * face, "through", reason="ties the tops of the uprights over the spacer tube")]


def ear_spots():
    return fc.bolt_circle(P.EAR_PCR, P.EARS, P.TOOTH_ANGLE + P.EAR_PHASE)


def table():
    return _plates() + [q for n, s in SIDES for q in _fork_side(n, s)] + _weapon()


def _passing(part_id, s):
    """The head recess in the part under the head, a plain clearance hole in the ones behind it."""
    if part_id == s.through[0]:
        return s.head_cutter()
    return b.Solid.make_cylinder(fc.clearance(s.diameter) / 2, 2 * s.length, b.Plane(origin=s.at, z_dir=s.axis))


def drill(part_id, solid):
    """Cut every hole of the table that passes through or threads into `part_id`."""
    return fc.drill(solid, part_id, table(), passing=partial(_passing, part_id))


def records():
    return fc.spec_records(table())
