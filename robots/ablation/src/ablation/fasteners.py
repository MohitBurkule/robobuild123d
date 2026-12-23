"""Every screw in one table; each part module drills the holes this table asks for."""

from dataclasses import dataclass, replace
from math import cos, pi, radians, sin

from robot.cad.holes import hole

from . import params as P
from .shapes import rod

NUT_POCKET_AF = 5.6                # M3 nut, 5.5 across flats
ACCESS = 9.0                       # head and driver path cut above a seat
TAP_CLEAR_R = 1.2                  # M2 clearance
HEAD_ACCESS_R = 2.0                 # M2 button head plus clearance


@dataclass(frozen=True)
class Screw:
    id: str
    size: str
    at: tuple            # head bearing face
    axis: tuple          # head -> tip
    through: tuple       # clamped parts, head side first
    into: str            # part (or nut / insert id) that takes the thread
    mode: str = "tapped"
    grip: float = 0.0
    tool: str = "hex1.3"
    reason: str = ""
    clear: str = ""      # part with a clearance hole on the head side that also takes the thread
    sunk: float = 0.0    # depth of the head seat below the part surface
    grade: str = ""
    static: bool = False # axle that stands still while the part on it turns

    @property
    def length(self):
        return float(self.size.split("x")[1])


def _ring(r, n, phase=pi / 4):
    return [(r * cos(phase + 2 * pi * k / n), r * sin(phase + 2 * pi * k / n)) for k in range(n)]


def _lid_screws():
    groups = (("lid_r", P.LID_SCREWS_R), ("lid_l", P.LID_SCREWS_L), ("hub_plate", P.PLATE_SCREWS))
    out = [Screw(f"s_{lid}{k}", "M2x8", (x, y, P.LID_Z), P.DOWN, (lid,), "tub", grip=P.LID_T)
           for lid, spots in groups for k, (x, y) in enumerate(spots)]
    x, y, z = P.SWITCH_AT
    seat = z + P.SWITCH_FLANGE_Z + P.SWITCH_SEAT
    return out + [Screw(f"s_sw{k}", "M2x6", (x, y + d, seat), P.DOWN, ("switch",), "lid_r", grip=P.SWITCH_SEAT,
                        reason="The flange lies flat on the lid ledge; the bigger side faces are only the locating recess")
                  for k, d in enumerate(P.SWITCH_SCREWS)]


def _side_screws(side, s, n):
    z = P.AXLE_Z
    out = [Screw(f"s_axle_{side}", "M3x14", (s * P.AXLE_HEAD_X, P.AXLE_Y, z), (-s, 0, 0), (f"pulley_f{side}",), "tub",
                 grip=P.AXLE_HEAD_X - P.COLLAR_X, tool="hex2", sunk=P.HUB_OUT - P.AXLE_HEAD_X,
                 reason="The idler axle runs along the wheel axis and stops on the collar of the side wall", static=True)]
    for k, (x, z) in enumerate(P.FACE_SCREWS):
        out.append(Screw(f"s_wedge_{side}{k}", "M2x6", (s * x, P.FACE_SEAT_Y, z), (0, -1, 0), (f"wedge_{side}",),
                         f"ins_{side}{k}", "insert", P.FACE_SEAT_Y - P.WEDGE_BACK, sunk=P.face_y(z) - P.FACE_SEAT_Y))
    y, z = P.FORK_SCREW
    (xo, xi), (to, ti), w = n.fork_x, n.fork_t, f"wedge_{side}"
    return out + [
        Screw(f"s_fork_{side}o", "M2x12" if to > P.PLATE_FORK else "M2x10", (s * n.hw, y, z), (-s, 0, 0), (f"fork_{side}o",), w, grip=n.hw - xo + to / 2, clear=w),
        Screw(f"s_fork_{side}i", "M2x10", (s * n.fork_seat, y, z), (s, 0, 0), (f"fork_{side}i",), w, grip=xi + ti / 2 - n.fork_seat,
              clear=w, sunk=n.fork_seat - n.cheek_x(z))]


def _arm_screws():
    wx, wy, wz = P.WPN
    face = P.HEAD_X0 + P.HEAD_T
    out = [Screw("s_pivot", "M3x20", (-P.BEAR_X1, P.ARM_Y, P.ARM_Z), (1, 0, 0), ("hub_plate", "arm"), "nut_pivot",
                 "through", 2 * P.BEAR_X1 - P.PIVOT_NUT_T, "hex2", "The pivot screw is the arm's axle")]
    out += [Screw(f"s_base{k}", "M2x4", (face, wy + u, wz + v), (-1, 0, 0), ("head_plate",), "wmotor", "through", P.HEAD_T)
            for k, (u, v) in enumerate(_ring(P.BASE_PCR, 4))]
    out += [Screw(f"s_head{k}", "M2x8", (P.ARM_X0, *P.on_arm(d)), (1, 0, 0), ("arm", "head_plate"), f"nut_head{k}", "through", face - P.ARM_X0)
            for k, d in enumerate(P.TONGUE_SCREWS)]
    out += [Screw(f"s_cup{k}", "M2x3", (P.CUP_END - P.CUP_CAP, wy + u, wz + v), (1, 0, 0), ("cup",), "wmotor", "through", P.CUP_CAP,
                  grade="12.9") for k, (u, v) in enumerate(_ring(P.CAP_PCR, 4))]
    return out + [Screw(f"s_disc{k}", "M2x6", (P.FLANGE_X1, wy + u, wz + v), (-1, 0, 0), ("cup", "disc"), f"nut_disc{k}",
                        "through", P.FLANGE_X1 - P.FLANGE_X0 + P.DISC_T) for k, (u, v) in enumerate(_ring(P.EAR_R, 4))]


def table(n):
    return _lid_screws() + _side_screws("r", 1, n) + _side_screws("l", -1, n) + _arm_screws()


def _posed(s, n):
    """Screws on the swinging arm, moved to the joint angles of build `n` (the spec only moves parts)."""
    if s.id.startswith(("s_disc", "s_cup")):
        s = _turned(s, P.WPN, n.hook_pose)
    return _turned(s, (0, P.ARM_Y, P.ARM_Z), n.arm_pose) if s.id.startswith(("s_disc", "s_cup", "s_base", "s_head")) else s


def _turned(s, about, deg):
    c, k = cos(radians(deg)), sin(radians(deg))
    y, z = s.at[1] - about[1], s.at[2] - about[2]
    return replace(s, at=(s.at[0], about[1] + y * c - z * k, about[2] + y * k + z * c))


def _along(p, axis, d):
    return tuple(a + d * n for a, n in zip(p, axis))


def drill(part_id, solid, n):
    """Cut every hole of the table that passes through or threads into `part_id`."""
    for s in table(n):
        surface, deep = _along(s.at, s.axis, -s.sunk), _along(s.at, s.axis, s.grip)
        if part_id in s.through:
            solid, _ = hole(solid, surface, s.axis, s.size, head="button", into="through", side="head", cbore=s.sunk)
        elif part_id == s.into and s.mode == "tapped":
            solid, _ = hole(solid, deep, s.axis, s.size, head="button", into="tapped", side="thread", engage=s.length - s.grip)
            if s.clear:
                r = HEAD_ACCESS_R
                solid = solid.cut(rod(TAP_CLEAR_R, s.at, s.axis, s.grip), rod(r, _along(s.at, s.axis, -ACCESS), s.axis, ACCESS))
        elif part_id == "tub" and s.mode == "insert":
            solid, _ = hole(solid, deep, s.axis, s.size, head="button", into="insert", side="thread")
            solid = solid.cut(rod(TAP_CLEAR_R, deep, s.axis, s.length))
    return solid


def records(n):
    import build123d as b

    out, blank = [], b.Solid.make_box(1, 1, 1)
    for s in (_posed(q, n) for q in table(n)):
        _, rec = hole(blank, _along(s.at, s.axis, -s.sunk), s.axis, s.size, head="button", into=s.mode, grip=s.grip + s.sunk * (s.mode == "insert"), cbore=s.sunk)
        d = rec.to_spec(s.id, through=[s.clear] * bool(s.clear) + list(s.through), threads_into=s.into, tool=s.tool, removable=True)
        d.update({k: getattr(s, k) for k in ("reason", "grade") if getattr(s, k)})
        if s.static:
            d["rotates_with"] = "fixed"
        out.append(d)
    return out
