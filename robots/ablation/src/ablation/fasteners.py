"""Every screw in one table; each part module drills the holes this table asks for."""

from dataclasses import dataclass
from math import cos, pi, sin

from robot.cad.holes import hole

from . import params as P
from .shapes import rod


@dataclass(frozen=True)
class Screw:
    id: str
    size: str
    at: tuple            # head bearing face
    axis: tuple          # head -> tip
    through: tuple       # clamped parts, head side first
    into: str            # part (or nut / insert id) that takes the thread
    mode: str = "tapped"
    head: str = "button"
    grip: float = 0.0
    tool: str = "hex1.3"
    reason: str = ""
    clear: str = ""      # part with a clearance hole on the head side that also takes the thread


def _ring(r, n, phase):
    return [(r * cos(phase + 2 * pi * k / n), r * sin(phase + 2 * pi * k / n)) for k in range(n)]


def table():
    out = []
    down = (0, 0, -1)
    rear_y, front_y = P.BODY_Y0 + 2.2, P.BODY_Y1 - 2.2
    for side, s in (("r", 1), ("l", -1)):
        lid = f"lid_{side}"
        out += [Screw(f"s_{lid}_r", "M2x8", (s * 31, rear_y, P.LID_Z), down, (lid,), "tub", grip=P.LID_T),
                Screw(f"s_{lid}_f", "M2x8", (*(((25.0, front_y) if s > 0 else (-31.8, 8.0))), P.LID_Z), down, (lid,), "tub", grip=P.LID_T)]
        out.append(Screw(f"s_axle_{side}", "M3x16", (s * P.AXLE_HEAD_X, P.AXLE_Y, P.AXLE_Z), (-s, 0, 0),
                         (f"pulley_f{side}", f"jam_{side}"), "tub", "tapped", "button",
                         P.AXLE_HEAD_X - P.BODY_HW, "hex2",
                         "The idler axle runs along the wheel axis; the jam nut locks it against the side wall"))
        for k, (x, z) in enumerate(P.FACE_SCREWS):
            out.append(Screw(f"s_wedge_{side}{k}", "M2x6", (s * x, P.FACE_SEAT_Y, z), (0, -1, 0), (f"wedge_{side}",),
                             f"ins_{side}{k}", "insert", "button", P.FACE_SEAT_Y - P.WEDGE_BACK))
        y, z = P.FORK_SCREW
        out += [Screw(f"s_fork_{side}o", "M2x10", (s * P.WEDGE_HW, y, z), (-s, 0, 0), (f"fork_{side}o",),
                      f"wedge_{side}", clear=f"wedge_{side}", grip=P.WEDGE_HW - P.FORK_X[0] + P.FORK_T / 2),
                Screw(f"s_fork_{side}i", "M2x10", (s * fork_inner_face(), y, z), (s, 0, 0), (f"fork_{side}i",),
                      f"wedge_{side}", clear=f"wedge_{side}", grip=P.FORK_X[1] + P.FORK_T / 2 - fork_inner_face())]
        for k, dy in enumerate((-7.5, 7.5)):
            if side == "r":
                out.append(Screw(f"s_sw{k}", "M2x6", (P.SWITCH_AT[0], P.SWITCH_AT[1] + dy, P.SWITCH_AT[2] + 2.25), down,
                                 ("switch",), "lid_r", grip=0.5))
    for k, (x, y) in enumerate(((-14.0, -6.0), (7.5, -11.4), (0.4, front_y), (-7.0, front_y))):
        out.append(Screw(f"s_plate{k}", "M2x8", (x, y, P.LID_Z), down, ("hub_plate",), "tub", grip=P.LID_T))
    out.append(Screw("s_pivot", "M3x20", (-P.BEAR_X1, P.ARM_Y, P.ARM_Z), (1, 0, 0), ("hub_plate", "arm"), "nut_pivot",
                     "nut", "button", 2 * P.BEAR_X1 - 2.4, "hex2", "The pivot screw is the arm's axle"))
    wx, wy, wz = P.WPN
    for k, (u, v) in enumerate(_ring(4.5, 4, pi / 4)):
        out.append(Screw(f"s_base{k}", "M2x4", (P.HEAD_X0 + P.HEAD_T, wy + u, wz + v), (-1, 0, 0), ("head_plate",), "wmotor", "through",
                         grip=P.HEAD_T))
    for k, d in enumerate(P.TONGUE_SCREWS):
        out.append(Screw(f"s_head{k}", "M2x8", (P.HEAD_X0 + P.HEAD_T, *P.on_arm(d)), (-1, 0, 0), ("head_plate", "arm"),
                         f"nut_head{k}", "nut", grip=P.HEAD_T + P.HEAD_X0 - P.ARM_X0))
    for k, (u, v) in enumerate(_ring(2.5, 2, pi / 4)):
        out.append(Screw(f"s_cup{k}", "M2x3", (P.CUP_END - P.CUP_CAP, wy + u, wz + v), (1, 0, 0), ("cup",), "wmotor",
                         "through", grip=P.CUP_CAP))
    for k, (u, v) in enumerate(_ring(P.EAR_R, 4, pi / 4)):
        out.append(Screw(f"s_disc{k}", "M2x6", (P.FLANGE_X1, wy + u, wz + v), (-1, 0, 0), ("cup", "disc"), f"nut_disc{k}",
                         "nut", grip=P.FLANGE_X1 - P.FLANGE_X0 + P.DISC_T))
    return out


def fork_inner_face():
    """x of the wedge's inner cheek seat for the inner fork screw (a flat spot milled into the slanted cheek)."""
    return P.WEDGE_IN_TOE + 0.8


def drill(part_id, solid):
    """Cut every hole of the table that passes through or threads into `part_id`."""
    for s in table():
        ax, at = s.axis, s.at
        if part_id in s.through:
            solid, _ = hole(solid, at, ax, s.size, head=s.head, into="through", side="head")
        elif part_id == s.into and s.mode == "tapped":
            p = tuple(a + s.grip * d for a, d in zip(at, ax))
            solid, _ = hole(solid, p, ax, s.size, head=s.head, into="tapped", side="thread",
                            engage=float(s.size.split("x")[1]) - s.grip)
            if s.clear:
                r = 1.2
                solid = solid.cut(rod(r, at, ax, s.grip), rod(2.1, tuple(a - 9 * d for a, d in zip(at, ax)), ax, 9))
    return solid


def records():
    import build123d as b

    out, blank = [], b.Solid.make_box(1, 1, 1)
    for s in table():
        _, rec = hole(blank, s.at, s.axis, s.size, head=s.head, into=s.mode, grip=s.grip)
        d = rec.to_spec(s.id, through=[s.clear] * bool(s.clear) + list(s.through), threads_into=s.into, tool=s.tool, removable=True)
        if s.reason:
            d["reason"] = s.reason
        out.append(d)
    return out
