"""Vector: the made parts (build123d). Units mm; every size is in src/vector_bot/params.py.

Frame: x across (robot right = +x, the belt side, near side in the photo), y forward from the wheel axle, z up from the
floor; make_spec.py moves everything down by the wheel radius so the axle sits at z = 0.
"""

from __future__ import annotations

import math
import sys
from functools import partial
from pathlib import Path

from build123d import (
    Align, Axis, Circle, Cone, Cylinder, Plane, PolarLocations, Polygon, Pos, Rectangle, Rot, extrude, fillet,
)

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from robot.cad import fastener_catalog as FC  # noqa: E402
from robot.cad import rounding  # noqa: E402
from robot.cad.bay import Box3  # noqa: E402
from robot.cad.chassis import Chassis, Clamp, Cradle, Lid, MotorSeat, Plan, Press, Shell, Stop  # noqa: E402
from robot.cad.holes import hole_plan  # noqa: E402
from robot.cad.parts_lib import both, mirrored as flip, polar, rod_x as cx, single as one, span as bx  # noqa: E402
from vector_bot import params as P  # noqa: E402

M2_CLR, M2_TAP, M3_CLR = FC.clearance(2) / 2, FC.tap_drill(2) / 2, FC.clearance(3) / 2


def record(name):
    return hole_plan((0, 0, 0), (0, 0, 1), **P.SCREWS[name])[1].hole


def screw_len(name):
    return FC.parse(P.SCREWS[name]["fastener"]).length


# ---------------------------------------------------------------- helpers
def pxy(pts, z0, z1, r=0.0):
    s = Polygon(*pts, align=None)
    return Pos(0, 0, z0) * extrude(fillet(s.vertices(), r) if r else s, z1 - z0, dir=(0, 0, 1))


def pyz(f, x0, x1):
    s = Polygon(*f, align=None) if isinstance(f, (list, tuple)) else f
    return Plane((x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * extrude(s, x1 - x0, dir=(0, 0, 1))


def cy(r, x, y0, y1, z):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, y1 - y0)


def cz(r, x, y, z0, z1):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def near(sk, pt, r):
    """Round the one corner of a sketch nearest to pt."""
    v = min(sk.vertices(), key=lambda q: math.hypot(q.X - pt[0], q.Y - pt[1]))
    return fillet(v, r)


def coned(x0, r0, x1, r1):
    """Cone along x, radius r0 at x0 and r1 at x1."""
    return Pos((x0 + x1) / 2, 0, 0) * Rot(0, 90, 0) * Cone(r0, r1, x1 - x0)


def union(items):
    out = None
    for i in items:
        out = i if out is None else out + i
    return out


# ---------------------------------------------------------------- white tub
def upright_face():
    s = near(near(Polygon(*P.UPRIGHT, align=None), P.UPRIGHT[3], P.UP_R_TOP), P.UP_BOTTOM, P.UP_R_TOP)
    return near(s, P.UP_NOSE, P.UP_R_NOSE)


class WallSeat(MotorSeat):
    """A seat close to the rear wall, which stands in for the rear cheek."""

    def blocks(self, floor):
        return [b for b in super().blocks(floor) if b.hi[1] > self.y]


def motor_seat():
    """Seat of the right gearmotor: two pedestals between long cheeks, and a stop behind its inner end."""
    x0, half = P.DRIVE_X + P.MOT.tail, P.MOT.width / 2 + P.SNUG + P.CRADLE_T
    ribs = tuple((x0 + x, x0 + x + P.CRADLE_T) for x in P.PEDESTALS)
    stop = Stop(-1, (half - P.CRADLE_Y0) / 2, P.CRADLE_T, P.MOT.height / 2 - P.STOP_DROP, P.SNUG, (half + P.CRADLE_Y0) / 2)
    return WallSeat("drive", P.MOT, P.DRIVE_X, 0.0, P.WHEEL_R, ribs, P.CRADLE_T, P.SNUG, P.SNUG, stop, slot_gap=P.CLEAR,
                     grip=P.MOT.height / 2 + P.GRIP_UP, under=P.SNUG / 2, way=0.0, walls=(ribs[0][0], P.W_IN))


def pack_stops():
    """Low ribs round the pack: one at each end, a wide one in front and two behind."""
    up, across = P.STOP_H - P.PACK_GAP, P.STOP_X + P.STOP_W / 2
    ends = tuple(Stop(k, P.STOP_L, P.CRADLE_T, up, P.PACK_GAP) for k in (1, -1))
    rear = tuple(Stop(-1, P.STOP_W / 2, P.CRADLE_T, up, P.PACK_GAP, k * across, axis=1) for k in (1, -1))
    return *ends, Stop(1, P.STOP_FRONT, P.CRADLE_T, up, P.PACK_GAP, axis=1), *rear


def motor_ribs():
    """One lid rib along the back of each gearmotor."""
    (x0, y0, z0), (x1, y1, z1) = SEAT.body.lo, SEAT.body.hi
    return tuple(Press("drive", b, P.LID_RIB_L, P.CRADLE_T, P.SLIP, 0.0) for b in (SEAT.body, Box3((-x1, y0, z0), (-x0, y1, z1))))


SEAT = motor_seat()
BAY_LEFT = P.BAY_X0 - P.BAY_WALL                  # left face of the wall that carries the weapon motor
INNER_Y = P.UP_Y0 - P.WALL                        # inner face of the step in the tub's side walls
CHASSIS = Chassis(
    # the closed compartment; what lies right of the bay wall is the open motor bay, cut from the outside in `outside`
    Shell(Plan.tee(P.W_OUT, P.UP_IN, P.Y_REAR, P.UP_Y0, P.Y_FRONT, 0, 0, 0), P.WALL, P.ZB, P.ZF, P.ZT,
          keep=((BAY_LEFT, P.FAR, INNER_Y, 2 * P.FAR),), corner_r=P.FIL, notch_r=P.FIL),
    # the plate over drives and pack; its front part, the ears and the seat in the rim are this robot's own
    Lid(Plan.rect(P.W_IN, P.Y_REAR + P.WALL, INNER_Y, P.FIL), P.ZL, P.ZT, P.SNUG),
    motors=(SEAT,),
    bays=(Cradle("battery", P.BATTERY_BOX, (), stops=pack_stops()),),
    presses=(Press("battery", P.BATTERY_BOX, P.PACK_RIB_T, P.PACK_RIB_L, P.PACK_TOP, 1 / 2 - P.PACK_RIB_END / P.PACK.size[0]), *motor_ribs()),
    clamp=Clamp(0.0, 0.0, min_rib=P.FAR, over=P.CLEAR + P.SNUG),      # only the tabs that close the shaft slots
    loose=(("receiver", P.RX_BOX), ("weapon ESC", P.WESC_BOX)),
)


def outside():
    """The tub's block with the floor in front of it, less the motor bay and the left side, which the upright plate closes."""
    bay = [(P.BAY_X0, P.UP_Y0), (P.FAR, P.UP_Y0), (P.FAR, P.FAR + P.FLOOR_Y1), (P.BAY_X0, P.FAR + P.FLOOR_Y1)]
    nose = bx(-P.UP_IN, P.UP_IN, P.Y_FRONT - 1, P.FLOOR_Y1, P.ZB, P.ZF)
    left = bx(-P.FAR, -P.UP_IN + P.WALL + 2 * P.FIL, shoulder(0), P.Y_FRONT - P.WALL, P.ZF, P.FAR)
    return one(CHASSIS.shell.block() + nose - pxy(bay, P.ZF, P.FAR, P.FIL) - left)


def shoulder(g):
    """Front face of the wall across the left side, behind the upright plate."""
    return INNER_Y + g + 2 * P.ROUND + P.SNUG


def compartment(g, r):
    """Plan of the closed compartment out to the left upright plate, shrunk by g, outer corners rounded by r: what the lid covers."""
    y0, ys, y1 = P.Y_REAR + P.WALL + g, INNER_Y - g, P.Y_FRONT - P.WALL - g
    x, xi, xm, left, yl = P.W_IN - g, P.UP_IN - P.WALL - g, BAY_LEFT - g, P.UP_IN - g, shoulder(g)
    s = Polygon((-x, y0), (x, y0), (x, ys), (xm, ys), (xm, y1), (-left, y1), (-left, yl), (-xi, yl), (-xi, ys), (-x, ys), align=None)
    s = fillet([v for v in s.vertices() if abs(v.X + xi) > P.SNUG and math.hypot(v.X - xm, v.Y - ys) > P.SNUG], r)      # the short step is under the plate block
    return near(s, (xm, ys), P.FIL)


def leaning(post, wall, out, z):
    """The part of a post above a plane that starts at height z on its wall and rises outwards, steeper than 45 degrees, so
    it prints without support. `out` is the unit vector (x, y) away from the wall."""
    rise = math.tan(math.radians(P.UNDERSIDE))
    pl = Plane((*wall, z), x_dir=(*out, 0), z_dir=(out[1], -out[0], 0))
    return post & (pl * Pos(0, 0, -P.FAR) * extrude(Polygon((-1, -rise), (P.FAR, P.FAR * rise), (-1, P.FAR * rise), align=None), 2 * P.FAR, dir=(0, 0, 1)))


def lid_posts():
    """Posts under the four lid screws: two outside the rear wall, one through the right skin, one on the front wall."""
    pilot, r = screw_len("lid") - P.LID_T + P.EAT, P.EAR_R
    z = P.ZL - pilot - P.LID_T - 2 * r * math.tan(math.radians(P.UNDERSIDE))
    x, y = P.LID_REAR
    rear = leaning(cz(r, x, y, P.ZB, P.ZL) + bx(x - r, x + r, y, P.Y_REAR + P.EAT, P.ZB, P.ZL), (x, P.Y_REAR), (0, -1), z)
    x, y = P.LID_RF
    s = both(rear) + leaning(cz(r, x, y, P.ZB, P.ZL) & bx(P.W_IN + P.EAT, P.FAR, 0, P.FAR, 0, P.FAR), (P.W_OUT, y), (1, 0), P.ZL - P.POST_H)
    x, y = P.LID_LF
    yw = P.Y_FRONT - P.WALL
    s += leaning(cz(r, x, y, P.ZF, P.ZL) + bx(x - r, x + r, y, yw + P.EAT, P.ZF, P.ZL), (x, yw), (0, -1), z)
    return s, [(k * P.LID_REAR[0], P.LID_REAR[1]) for k in (-1, 1)] + [P.LID_RF, P.LID_LF], pilot


def lid_seat():
    """Room for the lid in the rim. Round each post the rim is cut wider, so its corner can be rounded clear of the lid."""
    s = Pos(0, 0, P.ZL) * extrude(lid_outline(0), 2 * P.LID_T, dir=(0, 0, 1))
    r, (xf, yf), inn = P.EAR_R + 2 * P.ROUND + P.SNUG, P.LID_LF, 2 * P.ROUND
    wide = [(-P.LID_REAR[0] - r, -P.LID_REAR[0] + r, -P.FAR, P.Y_REAR + P.WALL + inn), (P.LID_REAR[0] - r, P.LID_REAR[0] + r, -P.FAR, P.Y_REAR + P.WALL + inn),
            (P.W_IN - inn, P.FAR, P.LID_RF[1] - r, P.FAR), (xf - r, xf + r, yf - r, 2 * P.FAR), (-P.FAR, -P.UP_IN + P.WALL + inn, P.UP_Y0 - P.WALL - r, P.UP_Y0 + 2 * P.WALL)]
    for x0, x1, y0, y1 in wide:
        b = bx(x0, x1, y0, y1, P.ZL, P.ZT + 2 * P.ROUND)
        s += fillet(b.edges().group_by(Axis.Z)[0], P.ROUND)
    return s


def plate_blocks():
    """Corner blocks the upright plates are screwed to, and their pilot holes (right side)."""
    y, _ = P.UP_SCREWS[0]
    back = bx(P.UP_IN - P.UP_BLOCK_L, P.UP_IN, P.UP_Y0 - P.WALL, y + P.UP_BLOCK_E, P.ZF - P.EAT, P.ZL)
    back -= cx(P.R_SMALL + P.BELT_CS / 2 + P.BELT_ROOM, 0, P.FAR, P.MY, P.MZ)
    y, z = P.UP_SCREWS[2]
    lip = bx(P.UP_IN - P.UP_BLOCK_L, P.UP_IN, y - P.UP_LIP_W, y + P.UP_LIP_W, P.ZF - P.EAT, z + P.UP_BLOCK_E)
    return back + lip, union(cx(M2_TAP, P.W_OUT - screw_len("plate") - P.EAT, P.W_OUT, y, z) for y, z in P.UP_SCREWS)


def switch_bosses():
    """Bosses behind the rear wall for the switch's two screws, standing on the floor; and their pilots."""
    y1 = P.Y_REAR + P.SW_BOSS_L
    r, x = P.SW_BOSS_R, P.SW_PITCH / 2
    return both(cy(r, x, P.Y_REAR, y1, P.SW_Z) + bx(x - r, x + r, P.Y_REAR + P.EAT, y1, P.ZF - P.EAT, P.SW_Z)), both(cy(M2_TAP, x, P.Y_REAR - 1, y1 - 1, P.SW_Z))


def skin_boss():
    y, r = P.SKIN_SCREWS[0], P.SKIN_BOSS_R
    plan = Pos((P.SKIN_SCREW_X - r + P.W_IN + P.EAT) / 2, y) * Rectangle(P.W_IN + P.EAT - P.SKIN_SCREW_X + r, 2 * r)
    inner = [v for v in plan.vertices() if v.X < P.SKIN_SCREW_X]
    return Pos(0, 0, P.ZF - P.EAT) * extrude(fillet(inner, P.FIL), P.SKIN_BOSS_H + P.EAT, dir=(0, 0, 1))


def motor_wall_holes():
    """Weapon motor: base screws with a driver lane from the left, shaft end, phase leads."""
    x0, x1 = P.BAY_X0 - P.BAY_WALL - 1, P.BAY_X0 + 1
    s = cx(P.BASE_BORE, x0, x1, P.MY, P.MZ)
    for a in P.BASE_ANG:
        y, z = polar(P.BASE_PCD / 2, a)
        s += cx(M2_CLR, x0, x1, P.MY + y, P.MZ + z) + cx(P.DRIVER_R, -P.UP_IN, x0 - P.EAT, P.MY + y, P.MZ + z)
    y0, y1, h = P.LEAD_HOLE
    lead = Polygon((P.UP_Y0 + y0, P.MZ - h), (P.UP_Y0 + y1, P.MZ - h), (P.UP_Y0 + y1, P.MZ + h), (P.UP_Y0 + y0, P.MZ + h), align=None)
    return s + pyz(fillet(lead.vertices(), P.FIL), x0, x1)


def rounded(body):
    """Inside corners of the tub, and its lower outside edges, which leave room for the rounded seam of the skins."""
    ribs = [b.grown(P.PRESS) for b in CHASSIS.fitted()]          # low ribs carry nothing at their roots and stay square
    s = rounding.soften_strict(one(body), P.ROUND, rounding.at_mid(lambda p: not any(b.contains(Box3(tuple(p), tuple(p))) for b in ribs)))
    low = [e for e in s.edges() if abs(e.center().Z - P.ZB) < P.SNUG and abs(abs(e.center().X) - P.W_OUT) < P.SNUG]
    return fillet(low, P.ROUND)


def switch_hole():
    """Way in for the switch's square body: the corners are rounded outwards."""
    hole = Rectangle(*P.SW_BODY)
    for v in Rectangle(*P.SW_BODY).vertices():
        hole += Pos(*(c - math.copysign(P.FIL / math.sqrt(2), c) for c in (v.X, v.Y))) * Circle(P.FIL)
    hole &= Pos(0, P.FAR + P.ZF - P.SW_Z) * Rectangle(P.FAR, 2 * P.FAR)     # not into the floor
    y = P.SW_BOSS_L + 2 * P.ROUND
    return Plane((0, P.Y_REAR + y, P.SW_Z), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * extrude(hole, y + 1, dir=(0, 0, 1))


def tub():
    blocks, pilots = plate_blocks()
    posts, pts, pilot = lid_posts()
    bosses, switch_pilots = switch_bosses()
    adds = [both(blocks), posts, both(skin_boss()), bosses]
    cuts = [lid_seat(), switch_pilots, switch_hole(), motor_wall_holes(), both(pilots),
            both(cz(M2_TAP, P.SKIN_SCREW_X, P.SKIN_SCREWS[0], P.ZB - 1, P.ZA + screw_len("skin") + P.EAT)),
            *(cz(M2_TAP, x, y, P.ZL - pilot, P.ZL + 1) for x, y in pts)]
    return CHASSIS.tub(adds, cuts, block=outside(), finish=rounded)


# ---------------------------------------------------------------- uprights: 3.6 mm nylon plates, printed flat
def upright_r():
    s = pyz(upright_face(), P.UP_IN, P.W_OUT)
    low = [e for e in s.edges() if abs(e.center().X - P.W_OUT) < P.SNUG and e.center().Z < P.UP_NOSE[1]]
    root = [e for e in s.edges() if abs(e.center().X - P.UP_IN) < P.SNUG and abs(e.center().Y - P.UP_Y0) < P.SNUG]
    s = fillet(low + root, P.ROUND + P.SNUG)                         # room for the rounded seams of the skin and of the tub
    window = Polygon(*P.UP_WINDOW, align=None)
    s -= cx(P.SHAFT_R + P.SNUG / 3, 0, P.FAR, P.AY, P.AZ) + cx(P.WINDOW_R, 0, P.FAR, P.MY, P.MZ) + pyz(fillet(window.vertices(), P.FIL), 0, P.FAR)
    for y, z in P.HORN_SCREWS:
        s -= cx(P.INS_R, 0, P.FAR, y, z)                             # the insert sits flush under the horn, which it pulls against
    rec = record("plate")
    for y, z in P.UP_SCREWS:
        s -= cx(M2_CLR, 0, P.FAR, y, z) + Pos(0, y, z) * coned(P.W_OUT - rec["csk_depth"], M2_CLR, P.W_OUT, rec["csk_d"] / 2)
    return s - union(cz(M2_TAP, P.SKIN_SCREW_X, y, P.ZB - 1, P.ZA + screw_len("skin") + P.EAT) for y in P.SKIN_SCREWS[1:])


def upright_l():
    return flip(upright_r()) - cx(P.PIN_R + P.SNUG, -P.FAR, 0, P.AY + P.PIN_AT[0], P.AZ + P.PIN_AT[1])


# ---------------------------------------------------------------- amber skins with the forks
def guard():
    """Wheel guard: flares out in plan, hollow, cut out by the wheel's circle."""
    def flare(t, y0, z1):
        y1 = P.GUARD_FRONT - t * (P.GUARD_FRONT - P.GUARD_Y1) / (P.GUARD_X - P.SKIN_X)
        return pxy([(P.W_OUT - t, y0), (P.GUARD_X - t, y0), (P.GUARD_X - t, P.GUARD_Y1), (P.W_OUT, y1), (P.W_OUT - t, y1)], P.ZA, z1)
    wheel = pyz(Pos(0, P.WHEEL_R) * Circle(P.GUARD_R), P.W_OUT - 1, P.GUARD_X + 1)
    y, z = P.GUARD_LIP
    s = flare(0, P.GUARD_Y0, P.SKIN_TOP) & bx(P.W_OUT, P.GUARD_X, 0, P.GUARD_FRONT, 0, P.FAR)
    return s, wheel + bx(P.W_OUT - 1, P.FAR, 0, y, z, P.FAR), flare(P.GUARD_T, P.SKIN_Y0 + 2 * P.GUARD_T, P.SKIN_TOP - P.GUARD_T) & bx(0, P.FAR, 0, P.GUARD_HOLLOW, P.ZB, P.FAR)


def tongue():
    """Plate under tub and upright for the three skin screws; it steps back at an angle before the drum's teeth."""
    y1, x1 = P.SKIN_SCREWS[-1] + P.TONGUE_END, P.FORK_IN
    return pxy([(P.TONGUE_IN, P.FORK_Y0), (P.W_OUT, P.FORK_Y0), (P.W_OUT, y1 + P.WALL), (x1, y1 + P.WALL), (P.TONGUE_IN, y1)], P.ZA, P.ZB)


def skin_r(post=True):
    slope = [(P.SKIN_KNEE, P.SKIN_TOP), P.SKIN_NOSE, (P.TIP_Y, P.ZA + P.TIP_T), (P.TIP_Y, P.ZA)]
    side = near(Polygon((P.SKIN_Y0, P.ZA), (P.SKIN_Y0, P.SKIN_TOP), *slope, align=None), (P.SKIN_KNEE, P.SKIN_TOP), P.KNEE_R)
    fork = [(P.FORK_Y0, P.ZA), (P.FORK_Y0, P.ZB), P.UP_BOTTOM, (P.UP_BOTTOM[0] + P.SKIN_NOSE[1] - P.ZB, P.SKIN_NOSE[1]), *slope[1:]]
    full, wheel, hollow = guard()
    s = pyz(side, P.W_OUT, P.SKIN_X) + pyz(fork, P.FORK_IN, P.SKIN_X) + tongue() + full - wheel - hollow
    s = rounding.soften_strict(one(s), P.ROUND, lambda e: abs(e.center().X - P.W_OUT) < P.SNUG)
    rec = record("skin")
    for y in P.SKIN_SCREWS:
        s -= cz(M2_CLR, P.SKIN_SCREW_X, y, P.ZA - 1, P.ZB + 1)
        s -= Pos(P.SKIN_SCREW_X, y, P.ZA + rec["csk_depth"] / 2) * Cone(rec["csk_d"] / 2, M2_CLR, rec["csk_depth"])
    if post:                                     # the lid post and its rounded root stand through the skin
        r = P.EAR_R + P.ROUND + P.SNUG
        hole = cz(r, *P.LID_RF, P.ZL - P.POST_H - P.EAR_R, P.FAR)
        s -= fillet(hole.edges().group_by(Axis.Z)[0], r / 2)
    return s


def skin_l():
    """Mirror of the right skin, without the post hole."""
    return flip(skin_r(post=False))


# ---------------------------------------------------------------- lid
def lid_outline(g=P.SNUG):
    """The lid in plan: the compartment less a gap g, and the ears over the posts outside it. g = 0 is its seat in the rim."""
    s, r = compartment(g, P.LID_FIL), P.EAR_R + P.SNUG - g
    for x, y in ((-P.LID_REAR[0], P.LID_REAR[1]), P.LID_REAR):
        s += Pos(x, y) * Circle(r) + Pos(x, y / 2) * Rectangle(2 * r, -y)
    w = P.MOT.collar_r + P.CLEAR - g                # tabs that close the slots over the gearmotor bosses
    s += Rectangle(2 * (P.W_OUT + (1 if g == 0 else 0)), 2 * w)
    x, y = P.LID_RF
    return rounding.soften_plan(s + Pos(x, y) * Circle(r) + Pos(x - P.EAR_R, y) * Rectangle(2 * P.EAR_R, 2 * r) + Pos(x - 2 * P.EAR_R, y) * Rectangle(2 * P.EAR_R, 2 * r), P.ROUND)


def lid():
    plate = Pos(0, 0, P.ZL) * extrude(lid_outline(), P.LID_T, dir=(0, 0, 1))
    holes = [cz(M2_CLR, x, y, P.ZL - 1, P.ZT + 1) for x, y in ((-P.LID_REAR[0], P.LID_REAR[1]), P.LID_REAR, P.LID_RF, P.LID_LF)]
    inlays = [Pos(0, 0, P.INLAY_KEY) * black() for black in (panel, *LETTERS)]     # the black prints melt INLAY_KEY into the amber
    return CHASSIS.lid([plate], [*holes, *inlays], finish=lambda body: rounding.soften_strict(one(body), P.ROUND))


def panel():
    (x0, y0), (x1, y1) = P.PANEL
    return pxy([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], P.ZT - P.INLAY_T, P.ZT, P.ROUND)


def letters():
    """Block capitals from bars, one sketch per letter, origin at the letter's centre."""
    w, h, t = P.LETTER_W / 2, P.LETTER_H / 2, P.STROKE

    def bar(x0, x1, y0, y1):
        return Pos((x0 + x1) / 2, (y0 + y1) / 2) * Rectangle(x1 - x0, y1 - y0)
    frame, stem = bar(-w, w, -h, h) - bar(-w + t, w - t, -h + t, h - t), bar(-w, -w + t, -h, h)
    v = Polygon((-w, h), (-w + t, h), (0, -h + 2 * t), (w - t, h), (w, h), (t / 2, -h), (-t / 2, -h), align=None)
    e = stem + bar(-w, w, h - t, h) + bar(-w, w - P.LETTER_SLIM, -t / 2, t / 2) + bar(-w, w, -h, -h + t)
    c = frame - bar(0, w + 1, -h + P.LETTER_OPEN * t, h - P.LETTER_OPEN * t)
    r = stem + bar(-w, w, 0, h) - bar(-w + t, w - t, t, h - t) + Polygon((w - t, -h), (w, -h), (t, t / 2), (-t / 2, t / 2), align=None)
    return v, e, c, bar(-w, w, h - t, h) + bar(-t / 2, t / 2, -h, h), frame, r


def letter(i):
    """Letter i of the name, in place in the lid."""
    x = (i - (len(NAME) - 1) / 2) * P.NAME_PITCH
    return Pos(*P.NAME_AT, P.ZT - P.INLAY_T) * Rot(0, 0, -90) * Pos(x, 0, 0) * extrude(letters()[i], P.INLAY_T, dir=(0, 0, 1))


NAME = "VECTOR"
LETTERS = [partial(letter, i) for i in range(len(NAME))]


# ---------------------------------------------------------------- horns
def washer():
    return cx(P.WASHER_R, 0, P.WASHER_T) - cx(M3_CLR, -1, P.WASHER_T + 1)


def horn():
    """Aluminium plate, outline and slot traced from the photo. x = 0 at the inner face."""
    s = Polygon(*P.HORN, align=None)
    s = fillet(s.vertices(), P.HORN_R)
    s -= fillet(Polygon(*P.HORN_SLOT, align=None).vertices(), P.SLOT_R)
    for y, z in P.HORN_SCREWS:
        s -= Pos(y, z) * Circle(M2_CLR)
    s -= Pos(P.AY, P.AZ) * Circle(M3_CLR)
    return pyz(s, 0, P.HORN_T)


# ---------------------------------------------------------------- rotor (x as in the robot, y/z from the axle, teeth at PHI)
def tooth_x(i):
    return P.TOOTH_X1 - P.TOOTH / 2 - i * (P.TOOTH + P.TOOTH_GAP)


def spun(s):
    return Rot(P.PHI, 0, 0) * s


def drum():
    """Hub with two opposite tooth rows (one row alone is far out of balance), ledge behind each row, hollow core."""
    w = P.LOBE_W / 2
    lobe = Polygon((0, -w - P.LEDGE_W), (P.SEAT_R + P.LEDGE_DROP, -w - P.LEDGE_W), (P.SEAT_R + P.LEDGE_DROP, -w), (P.SEAT_R, -w), (P.SEAT_R, w), (0, w), align=None)
    prof = Circle(P.HUB_R) + lobe + Rot(0, 0, 180) * lobe
    prof = fillet([v for v in prof.vertices() if math.hypot(v.X, v.Y) < P.HUB_R + P.EAT], P.LOBE_FIL)
    s = spun(pyz(prof, -P.ROT_END, P.JOINT_X))
    (x0, x1), r = P.CORE_X, P.BEAR["ro"]
    s -= cx(r, -P.FAR, P.FAR) + cx(P.CORE_R, x0, x1) + coned(x1, P.CORE_R, x1 + P.CORE_RUN, r) + coned(x0 - P.CORE_RUN, r, x0, P.CORE_R)
    s -= Pos(P.SNUG, 0, 0) * spigot(2 * P.SNUG)
    depth = screw_len("tooth") - P.TOOTH_T + P.EAT
    for i in range(P.TEETH):
        for k in (1, -1):
            s -= spun(Pos(tooth_x(i), k * (P.SEAT_R - depth / 2 + P.EAT), 0) * Rot(90, 0, 0) * Cylinder(FC.tap_drill(3) / 2, depth + 1))
    for a in P.JOIN_ANG:
        s -= cx(M2_TAP, P.JOINT_X - (screw_len("join") - P.BPUL_WEB + P.EAT), P.JOINT_X + 1, *polar(P.JOIN_R, a))
    r = P.PIN_R + P.SNUG
    return s - cx(r, -P.FAR, P.PIN_IN, *P.PIN_AT) - Pos(0, *P.PIN_AT) * coned(P.PIN_IN, r, P.PIN_IN + P.PIN_TIP, 0)


def spigot(g):
    """Cone on the pulley's face, grown by g for its seat in the drum."""
    return coned(P.JOINT_X - P.SPIG_L, P.SPIG_R + g, P.JOINT_X, P.SPIG_R + P.SPIG_RUN + g)


def tooth():
    """13.5 mm square of 2 mm steel, countersunk M3. Flat in xy, outer face up, centred."""
    rec = record("tooth")
    s = extrude(Rectangle(P.TOOTH, P.TOOTH) - Circle(M3_CLR), P.TOOTH_T, dir=(0, 0, 1))
    return s - Pos(0, 0, P.TOOTH_T - (rec["csk_depth"] + P.CSK_DEEPER) / 2) * Cone(M3_CLR, rec["csk_d"] / 2, rec["csk_depth"] + P.CSK_DEEPER)


def groove(r, x):
    from build123d import Torus
    return Pos(x, 0, 0) * Rot(0, 90, 0) * Torus(r, P.BELT_CS / 2 + 0.05)


def pulley():
    x1 = P.ROT_END
    s = cx(P.R_BIG, P.JOINT_X, x1) - cx(P.BPUL_RIM_IN, P.JOINT_X + P.BPUL_WEB, x1 + 1) + cx(P.BPUL_BOSS, P.JOINT_X + 1, x1)
    s = rounding.soften_strict(one(s), P.ROUND) + spigot(0)
    s -= cx(P.BEAR["ro"], -P.FAR, P.FAR) + groove(P.R_BIG, P.BELT_X)
    return s - union(cx(M2_CLR, 0, P.JOINT_X + P.BPUL_WEB + 1, *polar(P.JOIN_R, a)) for a in P.JOIN_ANG)


def motor_pulley():
    """Cup bolted on the bell; x = 0 at the bell face."""
    l = P.SPUL_X1 - P.BELL_X
    s = cx(P.R_SMALL, 0, l) - cx(P.SPUL_BORE, P.SPUL_WEB, l + 1) - groove(P.R_SMALL, P.BELT_X - P.BELL_X) - cx(P.BELL_BORE, -1, l)
    for k in range(4):
        s -= cx(M2_CLR, -1, l, *polar(P.BELL_PCD / 2, 45 + 90 * k))
    return s


def belt():
    """O-ring stretched round both pulleys (robot coordinates)."""
    c, r1, r2 = math.hypot(P.AY - P.MY, P.AZ - P.MZ), P.R_SMALL, P.R_BIG
    th, off = math.degrees(math.atan2(P.AZ - P.MZ, P.AY - P.MY)), math.degrees(math.asin((r2 - r1) / c))
    from build123d import Line, ThreePointArc, Wire, sweep
    M, A = (P.MY, P.MZ), (P.AY, P.AZ)

    def on(o, r, a):
        return (o[0] + polar(r, a)[0], o[1] + polar(r, a)[1])
    up, dn = th + 90 + off, th - 90 - off
    path = Wire([Line(on(M, r1, up), on(A, r2, up)), ThreePointArc(on(A, r2, up), on(A, r2, th), on(A, r2, dn)),
                 Line(on(A, r2, dn), on(M, r1, dn)), ThreePointArc(on(M, r1, dn), on(M, r1, th + 180), on(M, r1, up))])
    pl = Plane((P.BELT_X, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    path = pl * path
    return sweep(Plane(path @ 0, z_dir=path % 0) * Circle(P.BELT_CS / 2), path=path)


def shaft():
    """Solid through the bearings, M3 thread in both ends."""
    return cx(P.SHAFT_R, -P.W_OUT, P.W_OUT) - both(cx(FC.tap_drill(3) / 2, P.AXLE_CORE, P.W_OUT + 1))


def bearing():
    """x = 0 at the outer face of the flange, body towards -x."""
    b = P.BEAR
    return cx(b["flange_r"], -b["flange_t"], 0) + cx(b["ro"], -b["w"], 0) - cx(b["ri"], -9, 9)


def shim():
    return cx(P.SHIM_R, 0, P.SHIM_T) - cx(P.SHAFT_R + 0.05, -1, 1)


# ---------------------------------------------------------------- wheels
def hub():
    h = P.WHEEL_W / 2
    bar = Rot(P.PEG_ANG[0], 0, 0) * bx(-h + P.BAR_IN, h, -P.RIM_IN - P.EAT, P.RIM_IN + P.EAT, -P.BAR_W / 2, P.BAR_W / 2)
    s = cx(P.RIM_R, -h, h) - cx(P.RIM_IN, -h - 1, h + 1) + bar + cx(P.BOSS_R, -h, h)
    s += union(cx(P.PEG_R, 0, h + P.PEG_L, *polar(P.RIM_R - P.PEG_R - P.PEG_IN, a)) for a in P.PEG_ANG)
    return s - P.MOT.d_bore(-P.FAR, P.FAR, 0, 0, -P.PRESS)      # its flat towards the rear, as the gearbox stands


def tyre():
    c = Circle(P.WHEEL_R) - Circle(P.RIM_R) - PolarLocations(P.WHEEL_R, P.RIBS) * Rectangle(*P.RIB_CUT)
    return Rot(0, 90, 0) * extrude(c, P.WHEEL_W / 2, both=True)


PARTS = {f.__name__: f for f in (tub, upright_r, upright_l, skin_r, skin_l, lid, panel, horn, washer, drum, tooth, pulley, motor_pulley, belt, shaft, bearing, shim, hub, tyre)}
PARTS.update({f"letter_{i}": f for i, f in enumerate(LETTERS)})


def build(part):
    s = PARTS[part]()
    sol = s.solids()
    if len(sol) != 1:
        raise ValueError(f"{part}: {len(sol)} solids, volumes {[round(x.volume, 1) for x in sol]}")
    return sol[0]


if __name__ == "__main__":
    import time
    for k in sys.argv[1:] or PARTS:
        t = time.time()
        try:
            b = build(k)
            bb = b.bounding_box()
            print(f"{k:12s} vol {b.volume:8.0f} valid {b.is_valid} {tuple(round(v, 1) for v in bb.min)} {tuple(round(v, 1) for v in bb.max)} {time.time() - t:.1f}s")
        except Exception as ex:  # noqa: BLE001
            print(k, "FAIL", type(ex).__name__, ex)
