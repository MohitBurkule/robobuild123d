"""The one table of screws. Holes in the parts and the spec's fastener records both come from it."""

from dataclasses import dataclass

import build123d as bd
import numpy as np

from robot.cad.holes import hole

from . import params as P
from .front import fork_grip, fork_screws, tip_screw
from .weapon import bell_holes


@dataclass(frozen=True)
class Screw:
    id: str
    size: str
    at: tuple
    axis: tuple
    through: tuple
    into: str
    grip: float
    head: str = "button"
    kind: str = "tapped"
    reason: str = ""
    before: tuple = ()


def screws():
    out = []
    for n, s in (("l", -1), ("r", 1)):
        post, px = ("motor_pod", P.LEG_X) if s < 0 else ("cheek", P.CHEEK_X)
        pod, guard = f"front_pod_{n}", f"guard_{n}"
        lx, ly = P.LID_SIDE
        out += [
            Screw(f"f_lid_{n}", "M2x8", (s * lx, ly, P.DECK_Z), (0, 0, -1), ("lid",), "tub", P.LID_T),
            Screw(f"f_pod_{n}_in", "M2x10", (px + P.SCREW_SPLIT, P.PLATE_Y1, P.POD_SCREW_Z), (0, -1, 0), (pod, "tub"), post, P.PLATE_T + P.WALL + P.FIT),
            Screw(f"f_pod_{n}_out", "M2x10", (s * P.POD_SCREW_X, P.PLATE_Y1, P.POD_SCREW_Z), (0, -1, 0), (pod,), "tub", P.PLATE_T),
            Screw(f"f_foot_{n}", "M2x10", (px - P.SCREW_SPLIT, P.FOOT_Y, P.FLOOR_Z), (0, 0, 1), ("tub",), post, P.POST_Z0 - P.FLOOR_Z, head="csk",
                  reason="pulls the post down on the socket floor; the socket walls, not this screw, carry the weapon side loads"),
            Screw(f"f_sw_{n}", "M2x6", (s * P.SWITCH_EAR, P.REAR_Y - P.SWITCH_FLANGE_T, P.SWITCH_Z), (0, 1, 0), ("switch",), "tub",
                  P.SWITCH_FLANGE_T, reason="screws clamp the switch ears flat on the rear wall"),
        ]
        for k, (y, z) in enumerate(P.GUARD_SCREWS):
            out.append(Screw(f"f_guard_{n}{k}", "M2x8", (s * (P.GUARD_X0 + P.GUARD_T), y, z), (-s, 0, 0), (guard,), "tub", P.GUARD_T))
        if P.FRONT != "tines":
            heads, ax = fork_screws(s)
            out += [Screw(f"f_fork_{n}{k}", P.FORK_BOLT, at, ax, (pod, f"fork_{n}"), f"nut_{n}{k}", fork_grip(), kind="cross")
                    for k, at in enumerate(heads)]
            continue
        for k, x in enumerate(P.TINE_X):
            at, ax = tip_screw(s * x)
            out.append(Screw(f"f_tip_{n}{k}", "M2x5", at, ax, (f"tip_{n}{k}", pod), f"nut_{n}{k}", P.TIP_T + P.TIP_NUT_GRIP,
                             head="csk", kind="nut"))
    x, y = P.LID_REAR
    out.append(Screw("f_lid_rear", "M2x8", (x, y, P.DECK_Z), (0, 0, -1), ("lid",), "tub", P.LID_T))
    for k, (dy, dz) in enumerate(((0, 1), (1, 0), (0, -1))):
        at = (P.POD_X0, P.AXLE_Y + dy * P.BASE_HOLE_R, P.AXLE_Z + dz * P.BASE_HOLE_R)
        out.append(Screw(f"f_motor_{k}", "M2x5", at, (1, 0, 0), ("motor_pod",), "weapon_motor_stator", P.POD_CAP_T, kind="through"))
    for k, (y, z) in enumerate(bell_holes()):
        at = (P.CAP_X + P.DISC_T, P.AXLE_Y + y, P.AXLE_Z + z)
        out.append(Screw(f"f_disc_{k}", "M2x6", at, (-1, 0, 0), ("ring",), "weapon_motor_can", P.DISC_T, kind="through", before=("cheek", "wbearing")))
    return out


def _stack(s):
    """[(part, thickness)] under the head, in order."""
    first = s.grip if len(s.through) == 1 else P.TIP_T if s.kind == "nut" else P.PLATE_T
    return [(s.through[0], first)] + [(q, s.grip - first) for q in s.through[1:]]


def drill(part, solid):
    """Cut every screw hole that belongs to `part` (world frame)."""
    for s in screws():
        ax, start = np.asarray(s.axis, float), np.asarray(s.at, float)
        kw = dict(axis=s.axis, fastener=s.size, head=s.head)
        if s.kind == "cross":                          # one straight bore through rib, fork and rib
            if part in s.through:
                solid = solid.cut(bd.Solid.make_cylinder(P.M2_CLEAR_R + P.FIT / 4, s.grip + 2 * P.EPS, bd.Plane(origin=tuple(start - ax * P.EPS), z_dir=s.axis)))
            if part == s.through[0] and P.FRONT == "wedge":        # the key reaches the head through the outer web
                solid = solid.cut(bd.Solid.make_cylinder(P.DRIVER_R, P.PLATE_HW, bd.Plane(origin=tuple(start - ax * P.RUN), z_dir=tuple(-ax))))
            continue
        depth = 0.0
        for q, t in _stack(s):
            at = tuple(start + ax * (depth - (P.EPS if depth else 0.0)))
            if q == part and depth == 0.0:
                solid, _ = hole(solid, at=at, into="through", side="head", grip=t if s.head == "csk" or len(s.through) > 1 else None,
                                csk_clear=P.CSK_CLEAR, **kw)
            elif q == part and s.kind == "nut":
                solid, _ = hole(solid, at=at, into="nut", side="thread", nut_offset=t, nut_fit="drop", **kw)
            elif q == part:
                solid = solid.cut(bd.Solid.make_cylinder(P.M2_CLEAR_R + P.FIT / 4, t + 2 * P.EPS, bd.Plane(origin=at, z_dir=s.axis)))
            depth += t
        if part == s.into:
            solid, _ = hole(solid, at=tuple(start + ax * s.grip), into=s.kind, side="thread",
                            engage=float(s.size.split("x")[1]) - s.grip, **kw)
    return solid


def records():
    blank = bd.Solid.make_box(1, 1, 1)
    out = []
    for s in screws():
        _, rec = hole(blank, at=s.at, axis=s.axis, fastener=s.size, head=s.head, into="through" if s.kind in ("nut", "cross") else s.kind, grip=s.grip, csk_clear=P.CSK_CLEAR)
        if s.kind == "cross":
            rec.hole["nut_fit"] = "surface"            # nut on the outside of the rib, no pocket
        d = rec.to_spec(s.id, through=list(s.through), threads_into=s.into, tool="hex1.3", removable=True)
        if s.before:
            d["access_before"] = list(s.before)
        if s.reason:
            d["reason"] = s.reason
        out.append(d)
    return out
