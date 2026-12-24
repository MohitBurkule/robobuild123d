"""One function per made part. Wheels and brackets are in their own frame, all else in world coordinates.

Body and belly plate are a tub and its lid (robot.cad.chassis) that stand on their head: the deck is the tub's floor, as it
is printed, and everything goes in from the belly. `chassis()` and the functions that say so are in that frame, the robot
turned over about its X axis; `turned` goes there and back."""
import math
from functools import lru_cache, partial

import build123d as bd
import numpy as np
from scipy.spatial import ConvexHull

from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Plan, Post, Shell, Stop
from robot.cad.chassis.fittings import span as span3
from robot.cad.parts_lib import BlindBore, both, mirror_of as mirrored, one, rod_x, rod_z, span, Tyre
from robot.cad.rounding import along, at_mid, closed_mesh, soften_chains

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
soft = partial(soften_chains, order="first", nudges=P.NUDGES, checks=(closed_mesh(),))


def planes_of(points):
    """Planes (nx, ny, nz, d), n.p + d <= 0 inside, of the convex hull of `points`, one per flat face."""
    out = []
    for p in ConvexHull(np.asarray(points, float)).equations:
        if not any(np.allclose(p, q, atol=1e-6) for q in out):
            out.append(p)
    return out


def convex(planes):
    """Solid bounded by half spaces."""
    part = bd.Box(*[4 * P.WHEEL_OUT] * 3)
    for *n, d in planes:
        part = bd.split(part, bd.Plane(tuple(-d * c for c in n), z_dir=tuple(n)), keep=bd.Keep.BOTTOM)
    return part


def inset(planes, gaps):
    """The same planes moved inwards by gaps(normal)."""
    return [(*n[:3], n[3] + gaps(n[:3])) for n in planes]


# ------------------------------------------------------------------------------------------------ outer shape
def block_points():
    """Front end block, right and left: deck corners, belly corners."""
    out_x, front_x, front_y = P.BLOCK_TOP
    low_x, mid, tip = P.BLOCK_LOW
    h = P.HALF_H
    ys = (P.NOTCH_Y, P.NOTCH_Y + P.BLUNT)
    right = [(out_x, y, h) for y in ys] + [(low_x, y, -h) for y in ys] + [(front_x, front_y, h), (*mid, -h)]
    # the lip: the ramp ends in a small upright face, not a knife edge
    y0, z0 = P.ramp(1 - P.LIP / (2 * h))
    edge = (y0 - tip[1]) / (mid[1] - tip[1])
    x0 = tip[0] + (mid[0] - tip[0]) * edge
    right += [(x0, y0, -h), (tip[0] + (front_x - tip[0]) * P.LIP / (2 * h), y0, z0)]
    return right + [(-x, y, z) for x, y, z in right]


def is_ramp(n):
    return n[1] > 0.3 and n[2] > 0.3


def end_cavity():
    """Room inside the front end block, open to the belly."""
    def gaps(n):
        if n[2] < -0.9:
            return -P.EPS
        return P.DECK_T if n[2] > 0.9 else P.RAMP_T if is_ramp(n) else P.WALL
    return convex(inset(planes_of(block_points()), gaps))


def ramp_limit():
    """Everything behind the inside of the ramp: keeps the waist cavity and the posts under the skin."""
    y0, z0 = P.ramp(0)
    y1, z1 = P.ramp(1)
    back = P.RAMP_T / math.sin(math.radians(P.RAMP_DEG))
    pts = [(-P.NOTCH_Y, z0), (y0 - back, z0), (y1 - back, z1), (-P.NOTCH_Y, z1)]
    face = bd.Plane.YZ * bd.make_face(bd.Polyline(*pts, close=True))
    return bd.Pos(-P.WHEEL_OUT, 0, 0) * bd.extrude(face, 2 * P.WHEEL_OUT)


def turned(part):
    """The rear end is the front end turned over about the X axis."""
    return bd.Rot(180, 0, 0) * part


def outer():
    h = P.HALF_H
    block = convex(planes_of(block_points()))
    y = P.NOTCH_Y + P.EPS
    return span(-P.WAIST, P.WAIST, -y, y, -h, h) + block + turned(block)


def rear_cavity():
    """Room inside the rear block, closed by the turned-over ramp below."""
    def gaps(n):
        if n[2] < -0.9:                      # becomes the deck
            return P.DECK_T
        return P.WALL if n[2] > 0.9 else P.RAMP_T if is_ramp(n) else P.WALL
    blunt = (0, 1, 0, -P.REAR_IN)             # cuts the sharp corner between deck and ramp square, so it can be rounded
    return turned(convex(inset(planes_of(block_points()), gaps) + [blunt]))


def waist_cavity():
    w, h = P.WAIST - P.WALL, P.HALF_H
    deep = P.NOTCH_Y + P.WALL + P.EPS
    front = span(-w, w, 0, deep, -h - P.EPS, P.DECK_Z) & ramp_limit()
    front += span(-w, w, 0, P.NOTCH_IN, -h - P.EPS, -h + P.EPS)
    rear = turned(span(-w, w, 0, deep, -P.DECK_Z, h) & ramp_limit())
    return front + rear + span(-w, w, -P.NOTCH_IN, 0, -h - P.EPS, 0)


# ------------------------------------------------------------------------------------------------ body
def bracket_screws():
    return [(sx * P.DECK_SCREW_X, sy * P.AXLE_Y + e * P.BRACKET_PITCH / 2)
            for sx in (1, -1) for sy in (1, -1) for e in (1, -1)]


def switch_screws():
    return [(P.SWITCH_X + s * P.SW_PITCH / 2, P.SWITCH_Y) for s in (1, -1)]


def outline():
    """The body seen from above, both end blocks at their widest."""
    low_x, mid, tip = P.BLOCK_LOW
    ahead = [(P.WAIST, P.NOTCH_Y), (low_x, P.NOTCH_Y), (low_x, P.NOTCH_Y + P.BLUNT), mid, tip]
    return Plan(tuple((x, y, 0) for x, y in [(x, -y) for x, y in reversed(ahead)] + ahead))


def opening():
    """The belly opening that the plate sinks into, turned over."""
    low_x, mid, tip = P.BLOCK_LOW
    w, gap, step = P.WAIST - P.WALL, P.BASE_INSET, P.NOTCH_Y + P.WALL
    turn = (mid[0] - gap, mid[1] - gap / 2)
    far = low_x - gap
    cut = far - P.PLATE_CORNER
    slant = step + (turn[1] - step) / (turn[0] - far) * (cut - far)
    ahead = [(w, -P.NOTCH_IN, 0), (w, step, P.BLEND), (cut, step, 0), (cut, slant, 0), (*turn, 0), (tip[0] - gap, tip[1] - gap, 0)]
    return Plan(tuple((x, -y, r) for x, y, r in reversed(ahead)))


def ends(half, up, axis=1, off=0.0):
    """A post against both ends of a part."""
    return tuple(Stop(s, half, P.RIB, up, P.FIT, off, axis) for s in (1, -1))


def motor_seat(y):
    """Two ribs under the motor (the outer one joins the two screw bosses) and a stop behind it, beside its terminals."""
    m, half = P.MOT, P.RIB / 2
    ribs = tuple((x - half, x + half) for x in (P.MOTOR_X + m.back + 2.75 * P.STOP_W, P.DECK_SCREW_X))
    stop = Stop(-1, P.STOP_W / 2, P.RIB, 0.75 * m.height, m.tail - m.back + P.FIT, P.STOP_W / 2)
    return MotorSeat("motor", m, P.MOTOR_X, y, 0, ribs, cheek=0, gap=P.FIT, slip=P.FIT, stop=stop, slot_gap=P.SHAFT_GAP, grip=0)


@lru_cache(maxsize=None)
def chassis():
    board = P.BOARD.at(0, 0, -P.ESC_TOP)
    esc = Cradle("rx_esc", board, (), stops=(*ends(P.STOP_W / 2, P.ESC_TOP - P.BAT_TOP - P.FIT),
                                             *ends(P.STOP_W, P.ESC_H / 2, axis=0)))
    switch = span3(P.SWITCH_X - P.SW_L / 2, P.SWITCH_X + P.SW_L / 2, -P.SWITCH_Y - P.SW_W / 2, -P.SWITCH_Y + P.SW_W / 2,
                   -P.SW_SEAT, -P.SW_Z - P.SW_BACK)
    shell = Shell(outline(), P.WALL, -P.HALF_H, -P.DECK_Z, P.HALF_H, tuple(Post(x, -y, P.BOSS_R) for x, y in P.BASE_SCREWS),
                  corner_r=0, notch_r=0)
    return Chassis(shell, Lid(opening(), -P.BASE_Z, P.HALF_H, P.FIT), motors=(motor_seat(P.AXLE_Y), motor_seat(-P.AXLE_Y)), bays=(esc,),
                   loose=(("battery", P.PACK.at(0, 0, -P.BAT_TOP)), ("switch", switch)))


def at_wheel(p):
    """In the notch round a pair of wheels: rounded no more than the tyres have room for."""
    return abs(p.X) > P.WAIST - P.FIT and abs(p.Y) < P.NOTCH_Y + P.FIT


def round_body(body):
    body = soft(body, P.BLEND, along("Z", at_wheel))
    body = soft(body, P.BLEND * P.BLEND_UP, along("Z", lambda p: not at_wheel(p)))
    return soft(body, P.BLEND, at_mid(lambda p: abs(p.Z + P.DECK_Z) < P.FIT))


def body():
    """Deck, walls, ramps and end blocks in one print, deck down on the bed. Open below for the base plate."""
    root, top = -P.DECK_Z - P.EPS, P.HALF_H + P.EPS
    adds = [rod_z(P.BOSS_R, root, -P.LEG_TOP, x, y) for x, y in bracket_screws()]
    half, edge = P.SW_L / 2 + P.EPS, P.BOARD.size[1] / 2 + P.FIT
    adds.append(span(P.SWITCH_X - half, P.SWITCH_X + half, -P.BLOCK_TOP[2], P.SW_W / 2 + P.EPS - P.SWITCH_Y, root, -P.SW_SEAT))
    adds += [span(-P.STOP_W / 2, P.STOP_W / 2, s * (edge - P.RIB), s * (edge + P.EPS), root, -P.ESC_TOP - P.FIT) for s in (1, -1)]
    cuts = [bd.Pos(P.SWITCH_X, -P.SWITCH_Y, -top) * bd.extrude(bd.RectangleRounded(*P.SW_SLOT, 1.0), top)]
    cuts += [rod_z(P.M2_CLEAR / 2, -top, 0, x, y) for x, y in bracket_screws() + [(x, -y) for x, y in switch_screws()]]
    insert = BlindBore(P.INSERT_R, P.BASE_SCREW_L, P.BLEND)
    cuts += [insert.at((x, -y, -P.BASE_Z), (0, 0, -1)) for x, y in P.BASE_SCREWS]
    corner = BlindBore(P.BLEND + P.FIT, P.BASE_T + P.FIT + P.BLEND, P.BLEND)     # room for the belly plate's rounded inside corners
    cuts.append(both(corner.at((P.WAIST - P.WALL, -P.NOTCH_Y - P.WALL, P.HALF_H), (0, 0, -1))))
    room = turned(one(end_cavity() + rear_cavity() + waist_cavity()))
    return turned(chassis().tub(adds, cuts, block=turned(outer()), room=room, finish=round_body))


# ------------------------------------------------------------------------------------------------ base plate
def base():
    """Flat belly plate inside the walls, countersunk M2 screws into the body's posts, ribs either side of the battery."""
    pack = P.PACK.at(0, 0, P.BASE_Z + P.FIT)
    beside = [s for off in (1, -1) for s in ends(0.75 * P.STOP_W, P.BAT_H / 2, 0, off * 2.75 * P.STOP_W)]
    fence = Cradle("battery", pack, (), stops=(*beside, *ends(P.STOP_W, P.BAT_H / 2)))
    clear = pack.grown(2 * P.FIT)
    feet = at_mid(lambda p: abs(p.Z + P.BASE_Z) < P.FIT and (abs(p.X) > clear.hi[0] or abs(p.Y) > clear.hi[1]))    # not under the pack
    cuts, k = [], (P.CSK_D - P.M2_CLEAR) / 2
    for x, y in P.BASE_SCREWS:
        cuts.append(rod_z(P.M2_CLEAR / 2, -P.HALF_H - P.EPS, P.BASE_Z + P.EPS, x, y))
        cuts.append(bd.Pos(x, y, -P.HALF_H + k / 2) * bd.Cone(P.CSK_D / 2, P.M2_CLEAR / 2, k))
    return turned(chassis().lid([turned(b.solid()) for b in fence.blocks(P.BASE_Z)], [turned(c) for c in cuts],
                                finish=lambda plate: soft(plate, P.BLEND, feet)))


# ------------------------------------------------------------------------------------------------ small parts
def bracket():
    """Motor clamp, motor axis at the origin along X: a U under the gearbox, legs up to the deck bosses."""
    low = -P.LEG_TOP
    leg = None
    for s in (1, -1):
        y = s * P.BRACKET_PITCH / 2
        part = rod_z(P.BOSS_R, low - P.RIB, P.LEG_TOP, 0, y)
        part += span(-P.BOSS_R, P.BOSS_R, s * P.BRACKET_SIDE, y, low - P.RIB, P.LEG_TOP)
        leg = part if leg is None else leg + part
    leg += span(-P.BOSS_R, P.BOSS_R, -P.BRACKET_PITCH / 2, P.BRACKET_PITCH / 2, low - P.RIB, low)
    leg -= span(-P.DECK_SCREW_X, P.DECK_SCREW_X, -P.BRACKET_SIDE, P.BRACKET_SIDE, low, P.HALF_H)
    for s in (1, -1):
        leg -= rod_z(P.INSERT_R, -P.HALF_H, P.LEG_TOP + P.EPS, 0, s * P.BRACKET_PITCH / 2)
    return one(leg)


def ramp_skin():
    """Clear polycarbonate sheet taped on the front ramp."""
    (y0, z0), (y1, z1) = P.ramp(P.SKIN_TOP), P.ramp(1)
    n = (math.sin(math.radians(P.RAMP_DEG)), math.cos(math.radians(P.RAMP_DEG)))
    pts = [(y0, z0), (y1, z1), (y1 + n[0] * P.SKIN_T, z1 + n[1] * P.SKIN_T), (y0 + n[0] * P.SKIN_T, z0 + n[1] * P.SKIN_T)]
    return one(bd.Pos(-P.SKIN_X, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*pts, close=True)), 2 * P.SKIN_X))


# ------------------------------------------------------------------------------------------------ wheels (axle on X, outside at +X)
def hub():
    """Red three-spoke hub, D bore pressed on the motor shaft."""
    half = P.WHEEL_W / 2
    part = rod_x(P.HUB_R, -half, half) - rod_x(P.HUB_R - P.RIM_T, -half - P.EPS, half + P.EPS)
    part += rod_x(P.BOSS_HUB_R, -half, half - P.SPOKE_IN)
    x1 = half - P.SPOKE_IN
    spoke = span(x1 - P.SPOKE_T, x1, -P.SPOKE_W / 2, P.SPOKE_W / 2, 0, P.HUB_R - P.RIM_T / 2)
    for k in range(3):
        part += bd.Rot(120 * k, 0, 0) * spoke
    part = soft(one(part), P.SPOKE_FLARE, along("X"))
    r = P.MOT.shaft_r + P.BORE_FIT
    return one(part - (rod_x(r, -half - P.EPS, half) & span(-half - P.EPS, half, -r, P.MOT.flat + P.BORE_FIT, -r, r)))


def tyre():
    return Tyre(P.WHEEL_R, P.WHEEL_W, P.HUB_R).build()


PARTS = {"body": body, "base": base, "bracket": bracket, "ramp_skin": ramp_skin, "hub_r": hub, "hub_l": mirrored(hub), "tyre": tyre}
