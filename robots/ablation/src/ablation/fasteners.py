"""Every screw in one table; each part module drills the holes this table asks for."""

from dataclasses import dataclass, replace
from math import cos, radians, sin

from robot.cad import fastener_catalog as fc

from . import params as P
from .shapes import rod

NUT_POCKET_AF = 5.6                # M3 nut, 5.5 across flats
FIXED = {"rotates_with": "fixed"}   # an axle stands still while the part on it turns
ACCESS = 9.0                       # head and driver path cut above a seat
RING_PHASE = 45.0
TAP_CLEAR_R = fc.clearance(2.0) / 2
HEAD_ACCESS_R = 2.0                 # M2 button head plus clearance


@dataclass(frozen=True)
class Screw(fc.ScrewRow):
    clear: str = ""      # part with a clearance hole on the head side that also takes the thread

    def record(self):
        # the grip of an insert screw is counted from the surface its head is sunk into
        return super().record(self.grip + self.sunk * (self.thread == "insert"))

    def to_spec(self, record=None, **more):
        return super().to_spec(record, through=[self.clear] * bool(self.clear) + list(self.through), **more)


def _ring(r, n):
    return fc.bolt_circle(r, n, RING_PHASE)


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
                 grip=P.AXLE_HEAD_X - P.COLLAR_X, sunk=P.HUB_OUT - P.AXLE_HEAD_X,
                 reason="The idler axle runs along the wheel axis and stops on the collar of the side wall", extra=FIXED)]
    for k, (x, z) in enumerate(P.FACE_SCREWS):
        out.append(Screw(f"s_wedge_{side}{k}", "M2x6", (s * x, P.FACE_SEAT_Y, z), (0, -1, 0), (f"wedge_{side}",),
                         f"ins_{side}{k}", P.FACE_SEAT_Y - P.WEDGE_BACK, "insert", sunk=P.face_y(z) - P.FACE_SEAT_Y))
    y, z = P.FORK_SCREW
    (xo, xi), (to, ti), w = n.fork_x, n.fork_t, f"wedge_{side}"
    return out + [
        Screw(f"s_fork_{side}o", f"M2x{P.FORK_SCREW_L:g}", (s * (n.hw - n.fork_sink), y, z), (-s, 0, 0), (f"fork_{side}o",), w,
              grip=n.hw - n.fork_sink - xo + to / 2, clear=w, sunk=n.fork_sink),
        Screw(f"s_fork_{side}i", f"M2x{P.FORK_SCREW_L:g}", (s * n.fork_seat, y, z), (s, 0, 0), (f"fork_{side}i",), w, grip=xi + ti / 2 - n.fork_seat,
              clear=w, sunk=n.fork_seat - n.cheek_x(z))]


def _arm_screws():
    wx, wy, wz = P.WPN
    face = P.HEAD_X0 + P.HEAD_T
    out = [Screw("s_pivot", "M3x20", (-P.BEAR_X1, P.ARM_Y, P.ARM_Z), (1, 0, 0), ("hub_plate", "arm"), "nut_pivot",
                 2 * P.BEAR_X1 - P.PIVOT_NUT_T, "through", reason="The pivot screw is the arm's axle")]
    out += [Screw(f"s_base{k}", "M2x4", (face, wy + u, wz + v), (-1, 0, 0), ("head_plate",), "wmotor", P.HEAD_T, "through")
            for k, (u, v) in enumerate(_ring(P.BASE_PCR, 4))]
    out += [Screw(f"s_head{k}", "M2x5", (face, *P.on_arm(d)), (-1, 0, 0), ("head_plate",), f"ins_head{k}", P.HEAD_T, "insert")
            for k, d in enumerate(P.TONGUE_SCREWS)]
    out += [Screw(f"s_cup{k}", "M2x3", (P.CUP_END - P.CUP_CAP, wy + u, wz + v), (1, 0, 0), ("cup",), "wmotor", P.CUP_CAP, "through",
                  extra={"grade": "12.9"}) for k, (u, v) in enumerate(_ring(P.CAP_PCR, 4))]
    return out + [Screw(f"s_disc{k}", "M2x6", (P.FLANGE_X1, wy + u, wz + v), (-1, 0, 0), ("cup", "disc"), f"nut_disc{k}",
                        P.FLANGE_X1 - P.FLANGE_X0 + P.DISC_T, "through") for k, (u, v) in enumerate(_ring(P.EAR_R, 4))]


def table(n):
    return _lid_screws() + _side_screws("r", 1, n) + _side_screws("l", -1, n) + _arm_screws()


def raised(y, z, deg):
    """A point (y, z) of the lying arm after the arm has turned by `deg` about its pivot."""
    c, k, dy, dz = cos(radians(deg)), sin(radians(deg)), y - P.ARM_Y, z - P.ARM_Z
    return P.ARM_Y + dy * c - dz * k, P.ARM_Z + dy * k + dz * c


def _posed(s, n):
    """Screws on the swinging arm, moved to the start angle of build `n` (the spec only moves parts)."""
    if not (n.arm_pose and s.id.startswith(("s_disc", "s_cup", "s_base", "s_head"))):
        return s
    c, k = cos(radians(n.arm_pose)), sin(radians(n.arm_pose))
    x, y, z = s.axis
    return replace(s, at=(s.at[0], *raised(*s.at[1:], n.arm_pose)), axis=(x, y * c - z * k, y * k + z * c))


def _tapped(s):
    """The thread; a part that also holds the head side gets its clearance hole and the room for head and driver."""
    if s.clear:
        return [s.thread_cutter(), rod(TAP_CLEAR_R, s.at, s.axis, s.grip), rod(HEAD_ACCESS_R, s.point(-ACCESS), s.axis, ACCESS)]
    return s.thread_cutter()


def _insert_bore(s):
    """The insert's bore in the joint face, run on so the screw tip has room."""
    return [s.thread_cutter(engage=s.length), rod(TAP_CLEAR_R, s.point(s.grip), s.axis, s.length)]


def drill(part_id, solid, n):
    """Cut every hole of the table that passes through or threads into `part_id`."""
    rows = table(n)
    hosted = [s.into for s in rows if s.thread == "insert" and ("arm" if "head_plate" in s.through else "tub") == part_id]
    return fc.drill(solid, part_id, rows, hosted, passing=Screw.head_cutter, threaded=_tapped, hosting=_insert_bore)


def records(n):
    return fc.spec_records(_posed(s, n) for s in table(n))
