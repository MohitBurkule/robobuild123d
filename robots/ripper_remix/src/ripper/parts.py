"""Ripper Remix manufactured parts, built in world coordinates at rest (floor Z = 0)."""
import math
from dataclasses import dataclass
from functools import partial

import build123d as bd

from robot.cad.bay import Box3
from robot.cad.chassis import Chassis, Lid, MotorSeat, Plan, Post, Rails, Shell, Stop
from robot.cad.chassis.fittings import Bay
from robot.cad.parts_lib import (
    BlindBore, both, DShaftWheel, rod_along as rod, side_profile as prism, span as box, x_rod,
)
from robot.cad import rounding
from robot.cad.rounding import at_mid
from robot.shapes import pair

from . import params as P

soften = partial(rounding.soften, min_turn=rounding.NOTCH_TURN)

BIG = 300.0
MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


# ------------------------------------------------------------------------------------------------------- helpers
def post(xy, r, z0, z1):
    return rod((*xy, z0), (0, 0, 1), r, z1 - z0)


def side(xy, s):
    return (s * xy[0], xy[1])


def plane3(a, b, c):
    """(point, outward normal) of the plane through three corners; outward = away from the middle of the robot."""
    a, b, c = (bd.Vector(*q) for q in (a, b, c))
    n = (b - a).cross(c - a).normalized()
    inside = bd.Vector(0, P.WHEEL_Y if a.Y < P.SC_T[1] - 1 else P.SC_T[1], 0)
    return (a, n if n.dot(a - inside) > 0 else -n)


def convex(planes, t=0.0):
    """Solid bounded by the planes, each moved inwards by t, and by the centre plane (a little across it)."""
    solid = box(-P.FUSE, BIG / 2, -BIG, BIG, -BIG, BIG)
    for point, n in planes:
        solid = bd.split(solid, bd.Plane(origin=bd.Vector(*point) - bd.Vector(*n) * t, z_dir=n), keep=bd.Keep.BOTTOM)
    return solid


# -------------------------------------------------------------------------------------------------- outer facets
def pod_planes():
    """(upper body, lower flare) of the faceted pod. Each is convex; the crease between them is the inside corner of the photo."""
    p6, p8, e = P.PD_6, P.PD_8, P.PD_E
    front = ((0, P.CORE_FRONT, 0), (0, 1, 0))
    rear = ((0, P.PD_REAR, 0), (0, -1, 0))
    top = ((0, 0, P.PD_TOP), (0, 0, 1))
    vent = plane3((P.PD_TOP_X, P.PD_TOP_Y, P.PD_TOP), (P.PD_TOP_X, P.PD_REAR, P.PD_TOP), p6)
    ramp = plane3(p6, (0, *p6[1:]), (0, P.PD_TOP_Y, P.PD_TOP))
    upper = [front, rear, top, vent, ramp, ((P.PD_SIDE, 0, 0), (1, 0, 0)), plane3(p6, p8, e)]
    tail_z, tail_y = P.PD_TAIL
    tail = plane3((0, tail_y, 0), (1, tail_y, 0), (0, P.PD_REAR, tail_z))
    tail = (tail[0], tail[1] if tail[1].Z < 0 else -tail[1])
    lower = [front, rear, top, ramp, vent, tail, plane3(p8, (p8[0], P.PD_REAR, p8[2]), P.PD_12), plane3(e, P.PD_G, P.PD_12)]
    return upper, lower, tail


def below(z):
    return box(-BIG, BIG, -BIG, BIG, -BIG, z)


def rail_profile(y0, y1, down=0.0, z0=0.0):
    ys = [y0, P.FL_CREASE, y1]
    return [(y0, z0), *((y, P.flip_z(y, down)) for y in ys), (y1, z0)]


def pods(t=0.0, tail=True):
    upper, lower, sweep = pod_planes()
    lo = convex([p for p in lower if tail or p is not sweep], t)
    up = convex(upper, t) - below(P.PD_8[2] - P.FUSE - t)
    # the straight upper side runs down inside the flare only where the flare is wider
    return both(up + lo)


def pod_corners(z, t=0.0):
    """Where the pod's lower flare, moved in by t, turns in the plan at height z: outer side to front corner to front."""
    *_, outer, corner = pod_planes()[1]
    lines = [(n.X, n.Y, n.dot(bd.Vector(*p)) - t - n.Z * z) for p, n in (outer, corner)] + [(0.0, 1.0, P.CORE_FRONT - t)]
    out = []
    for (a, b, c), (d, e, f) in zip(lines, lines[1:]):
        k = a * e - b * d
        out.append(((c * e - b * f) / k, (a * f - c * d) / k))
    return out


def vents():
    """Three parallel slots through the pod's upper outer facet, running down the slope."""
    (_, n) = pod_planes()[0][3]
    mid_x = (P.PD_TOP_X + P.PD_SIDE) / 2
    mid_z = P.PD_TOP - (mid_x - P.PD_TOP_X) * n.X / n.Z
    cut = None
    for i in range(P.VENT_N):
        pl = bd.Plane(origin=(mid_x, P.VENT_Y - i * P.VENT_PITCH, mid_z), x_dir=(n.Z, 0, -n.X), z_dir=n)
        s = bd.extrude(pl * bd.SlotOverall(P.VENT_L, P.VENT_W), amount=P.VENT_THROUGH, both=True)
        cut = s if cut is None else cut + s
    return both(cut)


# --------------------------------------------------------------------------------------------------------- shell
def shell_screws():
    return [side(xy, s) for xy in (P.FRONT_BOSS, P.MID_BOSS, P.REAR_BOSS) for s in (1, -1)]


def scoop_screws():
    return [(x * P.SCOOP_BOSS_X, P.SCOOP_BOSS_Y) for x in (0, 1, -1)]


def insert_bore(xy):
    """Heat-set bore from below with a rounded blind end."""
    return BlindBore(P.BORE_D / 2, P.INSERT_L + P.BORE_ROOM, P.FIL, lead=P.CROSS).at((*xy, P.FLOOR_Z), (0, 0, 1))


def _sharp(*points):
    return tuple((x, y, 0.0) for x, y in points)


ROOF = P.FL_TOP - P.FL_T                # the flipper's flat panel closes the robot like a lid
# round all the way: grown into the slanted facets they would leave slivers that no fillet closes
POSTS = tuple(Post(*side(xy, s), P.BOSS_R, min_gap=-P.BOSS_R) for xy in (P.FRONT_BOSS, P.MID_BOSS) for s in (1, -1))


def _shell_plan():
    """Rails and the pods beside them, at the lower edge where the flare is widest."""
    outer = pod_corners(P.BELLY_Z)
    return Plan(_sharp((P.RAIL_OUT, P.CORE_REAR), (P.RAIL_OUT, P.PD_REAR), (outer[0][0], P.PD_REAR), *outer))


SHELL_PLAN = _shell_plan()
# open below: the floor plate closes it
SHELL = Chassis(Shell(SHELL_PLAN, P.SKIN, P.BELLY_Z, P.BELLY_Z, P.PD_TOP, POSTS, corner_r=0.0, notch_r=0.0), Lid(SHELL_PLAN, ROOF, P.FL_TOP))


def body():
    """Two faceted pods and two rails with the hinge knuckles, all solid."""
    rail = prism(rail_profile(P.CORE_REAR, P.CORE_FRONT), 0, P.RAIL_OUT)
    return pods() + both(rail + x_rod(0, P.RAIL_OUT, (P.PIN_Y, P.PIN_Z), P.HINGE_R + P.KNUCKLE))


def room():
    """Inside of the pods, and the lower room under the rails."""
    w = P.RAIL_OUT - P.SKIN
    return pods(P.SKIN, tail=False) + box(-w, w, P.CORE_REAR + P.SKIN, P.WHEEL_Y, 0, P.PD_TOP - P.SKIN - P.ROOF_DROP)


def shell_openings():
    """The bay for the flipper between the rails, and the seat of the floor plate."""
    y0, y1, under = P.CORE_REAR, P.CORE_FRONT, P.PIN_Z - P.HINGE_R - P.RUN
    wall = y1 - P.SKIN
    over_front = [(y, P.flip_z(y, P.FL_T + 2 * P.GAP)) for y in (y1, wall)]
    bay = prism([(y0 + P.SKIN, -1), (y0 + P.SKIN, under), (y0 - P.TALL, under), (y0 - P.TALL, P.TALL), (y1 + P.TALL, P.TALL),
                 (y1 + P.TALL, over_front[0][1]), *over_front, (wall, -1)], -P.BAY, P.BAY)
    # walls stand on the floor plate where it runs out under them
    sill = wall - P.PIN_RUN
    ramp = prism([(sill - P.SILL_RUN, 0), (sill, P.FLOOR_Z), (y1 + P.CROSS, P.FLOOR_Z), (y1 + P.CROSS, 0)], -BIG, BIG)
    rear = box(-P.RAIL_OUT - P.CROSS, P.RAIL_OUT + P.CROSS, -BIG, P.PD_REAR + P.SKIN, 0, P.FLOOR_Z)
    return [bay, ramp, rear, below(P.BELLY_Z), room() & below(P.FLOOR_Z)]


def shell_fittings():
    """Rear screw blocks, hold-downs on the motors, and a strap over the battery hung from the rails; right half."""
    xr, yr = P.REAR_BOSS
    xf, yf = P.FRONT_BOSS
    y0, y1 = P.BAT_Y - P.STRAP_W / 2, P.BAT_Y + P.STRAP_W / 2
    hold = P.AXLE_Z + P.MOT.height / 2 + P.HOLD_CLEAR
    return [box(xr - P.BOSS_R, P.RAIL_OUT, P.CORE_REAR, yr + P.BOSS_R, P.FLOOR_Z, P.FLOOR_Z + P.REAR_BLOCK_H),
            box(P.BAY + P.FUSE, P.RAIL_OUT - P.FUSE, P.WHEEL_Y - P.HOLD_L / 2, P.WHEEL_Y + P.HOLD_L / 2, hold, P.PD_TOP),
            box(xf - P.STRAP_T, xf + P.STRAP_T, y0, yf, P.STRAP_Z, P.TALL),
            box(-P.FUSE, xf, y0, y1, P.STRAP_Z, P.STRAP_Z + P.STRAP_T)]


def shell():
    """One printed shell: faceted pods, two rails with the hinge knuckles, rear and front wall; open below and over the bay."""
    outside = body()
    cuts = [insert_bore(xy) for xy in shell_screws()] + [vents()]
    cuts.append(x_rod(-BIG / 2, BIG / 2, (P.PIN_Y, P.PIN_Z), P.HINGE_D / 2 - P.PIN_PRESS))
    adds = [half for f in shell_fittings() for half in pair(f & outside)]
    return SHELL.tub(adds, cuts, outside - shell_openings(), room(), partial(soften, r=P.FIL))


# --------------------------------------------------------------------------------------------------------- floor
@dataclass(frozen=True)
class EarFrame(Bay):
    """Window frame that an upright servo slides into along X; both ears screw on to its face at x = `face`."""

    name: str
    servo: object
    at: tuple
    face: float
    t: float
    legs: tuple             # thickness of the rear and of the front leg
    gap: float

    def boxes(self):
        return {self.name + part: b for part, b in self.servo.at(*self.at).items()}

    def ways(self, top):
        return []

    def blocks(self, floor):
        body, _, ear = self.boxes().values()
        window, (rear, front) = body.grown(self.gap), self.legs
        (_, y0, z0), (_, y1, z1), root, top = window.lo, window.hi, floor - P.FUSE, ear.hi[2]
        spans = [(y0 - rear, y0, root, top), (y1, y1 + front, root, top), (y0 - rear, y1 + front, root, z0), (y0 - rear, y1 + front, z1, top)]
        return [Box3((self.face - self.t, a, c), (self.face, b, d)) for a, b, c, d in spans]


def servo_screws():
    return [(P.SERVO_X + P.EAR_X1, P.SERVO_Y, P.SERVO_Z + s * P.EAR_PITCH) for s in (1, -1)]


def _floor_plan():
    """The plate inside the shell's walls, cut out round the wheels, and a tongue through the scoop's rear wall to a wide pad."""
    in_shell = P.SKIN + P.GAP
    core, rear, axle, pod = P.RAIL_OUT - in_shell, P.PD_REAR + P.SKIN - P.GAP, P.WHEEL_Y, pod_corners(P.FLOOR_Z, in_shell)
    seat, well = P.MOT.width / 2 + P.POCKET_GAP + P.CRADLE_T, P.WHEEL_Y + P.WHEEL_D / 2 + P.RUN
    (x0, y0), (x1, y1) = pod
    # the wheel well may take the pod's outer corner with it
    beside = [(x0, well), (x0, y0)] if y0 > well else [(x0 + (x1 - x0) * (well - y0) / (y1 - y0), well)]
    return Plan(_sharp((P.RAIL_OUT, P.CORE_REAR), (P.RAIL_OUT, rear), (core, rear), (core, axle - seat), (P.MOTOR_WALL, axle - seat),
                       (P.MOTOR_WALL, well), *beside, (x1, y1), (P.TONGUE_X, y1), (P.TONGUE_X, P.PAD_Y),
                       (P.PAD_X, P.PAD_Y), (P.PAD_X, P.TONGUE_Y)))


FLOOR_PLAN = _floor_plan()
_face, _tail = P.MOTOR_X + P.MOT.face, P.MOTOR_X + P.MOT.tail
_bed_tail, _bed_face = P.SADDLE
FLOOR = Chassis(
    Shell(FLOOR_PLAN, 0.0, P.BELLY_Z, P.FLOOR_Z, P.FLOOR_Z, POSTS, corner_r=0.0, notch_r=0.0),
    Lid(FLOOR_PLAN, ROOF, P.FL_TOP),
    motors=(MotorSeat("motor", P.MOT, P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z, ((_tail - P.PIN_RUN - P.CRADLE_T, _tail + _bed_tail), (_face - _bed_face, P.MOTOR_WALL)),
                      P.CRADLE_T, P.POCKET_GAP, P.PIN_RUN, Stop(-1, P.MOT.width / 2, P.CRADLE_T, P.MOT.height / 2 - P.TAIL_DROP, P.PIN_RUN),
                      slot_gap=P.NECK_GAP, grip=P.MOT.height / 2 + P.CRADLE_RISE, under=0.0, walls=(_face - P.CRADLE_BLOCK, P.MOTOR_WALL)),),
    bays=(Rails("battery", P.BATT.at(0, P.BAT_Y, P.FLOOR_Z), P.FENCE_T, P.BAT_FENCE, P.FENCE_GAP, skip=("+y", "-y")),
          Rails("board", P.ESC.at(0, P.ESC_Y, P.FLOOR_Z), P.FENCE_T, P.ESC_FENCE, P.FENCE_GAP, lap=P.ESC_LAP),
          Rails("switch", P.SWITCH.at(P.SW_X, P.SW_Y, P.FLOOR_Z + P.SW_LIFT), P.FENCE_T, P.SW_FENCE, P.FENCE_GAP, lap="ring"),
          EarFrame("servo", P.ARM, (P.SERVO_X, P.SERVO_Y, P.SERVO_Z), P.SERVO_X + P.EAR_X0 - P.PIN_PRESS, P.FRAME_T, P.FRAME_LEGS, P.FRAME_GAP)),
)


def clear_of_parts(p):
    """No fillet may reach into the room of a bought part."""
    keep = {"board": P.ESC_KEEP}
    return all(p.X < b.lo[0] - g or p.X > b.hi[0] + g or p.Y < b.lo[1] - g or p.Y > b.hi[1] + g
               for name, b in FLOOR.boxes().items() if not name.startswith("servo") for g in (keep.get(name, P.POCKET_KEEP),))


def switch_window():
    """Slot for the slider and thumbnail relief at the switch end."""
    end, back, m = P.SW_X + P.SWITCH.size[0] / 2, *P.SW_RELIEF
    slot = bd.Pos(P.SW_X, P.SW_Y, 0) * bd.extrude(bd.Rectangle(*P.SW_SLOT), amount=P.TALL)
    half = P.SWITCH.size[1] / 2 + m
    return slot + box(end + m - back, end + m, P.SW_Y - half, P.SW_Y + half, 0, P.TALL)


def csk(xy):
    r0, r1 = P.CSK_SEAT_D / 2, P.CLEAR_D / 2
    over = P.CSK_OVER
    cone = bd.Cone(r0 + over, r1, r0 - r1 + over, align=MIN)
    return bd.Pos(*xy, P.BELLY_Z - over) * cone + post(xy, r1, 0, P.TALL / 2)


def floor():
    """Flat printed floor plate; every inner part stands on it and the shell and scoop bolt down to it from below."""
    root, reach = P.FLOOR_Z - P.FUSE, P.MOT.width / 2 + P.POCKET_GAP + P.CRADLE_T
    end_wall = box(P.MOTOR_WALL - P.CRADLE_T, P.MOTOR_WALL, P.WHEEL_Y - reach, P.WHEEL_Y + reach, root, P.AXLE_Z + P.CRADLE_RISE)
    lx, ly = (v / 2 + P.FENCE_GAP + P.FUSE for v in P.SWITCH.size[:2])      # seat runs into the fence: no thin strip beside the slot
    seat = box(P.SW_X - lx, P.SW_X + lx, P.SW_Y - ly, P.SW_Y + ly, root, P.FLOOR_Z + P.SW_LIFT)
    c, y, z = P.PAD_BEVEL, P.TONGUE_Y, P.FLOOR_Z
    cuts = [prism([(y - c, z), (y + c, z + c), (y + c, z - c), (y, z - c)], -BIG, BIG), switch_window()]
    # the flipper's hinge bar passes over the servo frame
    cuts.append(x_rod(-P.BAY, P.BAY, (P.PIN_Y, P.PIN_Z), P.HINGE_R + P.RUN))
    cuts += [rod(at, (-1, 0, 0), P.TAP_D / 2, P.TAP_DEEP) for at in servo_screws()]
    cuts += [csk(xy) for xy in shell_screws() + scoop_screws()]
    return FLOOR.tub([*pair(end_wall), seat], cuts, finish=partial(soften, r=P.FIL, pick=at_mid(clear_of_parts)))


# --------------------------------------------------------------------------------------------------------- scoop
def scoop():
    """Full-width hollow scoop: ramp, steeper-lit lip, angled ends (photos AWS70 / 72 / 77)."""
    t, uu, v, c, b = P.SC_T, P.SC_U, P.SC_V, P.SC_C, P.SC_B
    along = bd.Vector(*b) - bd.Vector(*v)
    flank = bd.Vector(-along.Y, along.X, 0).normalized()
    flank = flank if flank.X > 0 else -flank
    ends = [plane3(t, uu, v), (bd.Vector(*v) - flank * P.END_BLUNT, flank), ((uu[0], 0, 0), bd.Vector(1, 0, 0)), ((0, 0, 0), bd.Vector(0, 1, 0)), ((0, t[1], 0), bd.Vector(0, -1, 0)),
            ((0, 0, t[2] - P.EDGE_BLUNT), bd.Vector(0, 0, 1))]
    ramp, lip = plane3(t, (0, *t[1:]), c), plane3(c, (0, *c[1:]), b)
    # the lip is flatter than the ramp, so the crease between them is an inside corner: two convex bodies
    outer = both(convex([ramp, *ends])) + both(convex([lip, *ends])) - below(P.LIP_GROUND)
    hollow = both(convex([ramp, *ends], P.SCOOP_SKIN)) & box(-BIG, BIG, -BIG, P.NOSE_Y, -P.CROSS, P.TALL)
    for x, y in scoop_screws():     # broad webs from the rear wall to the solid nose carry the screws
        hollow -= box(x - P.BOSS_R, x + P.BOSS_R, -BIG, P.NOSE_Y + P.CROSS, P.FLOOR_Z, P.TALL)
    neck = P.TONGUE_X + P.GAP + P.FIL
    hollow += box(-neck, neck, t[1] - P.CROSS, P.NOSE_Y, -P.CROSS, P.FLOOR_Z)
    s = soften(outer - hollow, P.FIL)
    for xy in scoop_screws():
        s -= insert_bore(xy)
    return s


# ------------------------------------------------------------------------------------------------------- flipper
# param: organic stencil lettering traced from photo AWS70, strokes on a 4 x 5 grid
GLYPHS = {
    "R": [((0, 5), (3.4, 5)), ((3.4, 5), (3.4, 2.8)), ((3.4, 2.6), (0, 2.6)), ((0, 2.6), (0, 0)), ((2.0, 2.6), (3.6, 0))],
    "I": [((0, 5), (0, 0))],
    "P": [((0, 5), (3.4, 5)), ((3.4, 5), (3.4, 2.6)), ((3.4, 2.6), (0, 2.6)), ((0, 2.6), (0, 0))],
    "E": [((0, 5), (3.4, 5)), ((0, 2.5), (3.4, 2.5)), ((0, 0), (3.4, 0))],
    "M": [((0, 0), (0, 5)), ((0, 5), (1.8, 2)), ((1.8, 2), (3.6, 5)), ((3.6, 5), (3.6, 0))],
    "X": [((0, 5), (3.4, 0)), ((3.4, 5), (0, 0))],
}
# param: end


def lettering(text, x0, y0, h, stroke, gap):
    """Rounded strokes in the plane of the lower panel, reading left to right for someone in front of the robot."""
    k, x, out = h / P.GLYPH_H, x0, None
    for ch in text:
        for a, b in GLYPHS[ch]:
            pa, pb = ((x + q[0] * k, y0 + q[1] * k) for q in (a, b))
            mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
            ang = math.degrees(math.atan2(pb[1] - pa[1], pb[0] - pa[0]))
            s = bd.Pos(*mid) * bd.Rot(0, 0, ang) * bd.SlotCenterToCenter(math.dist(pa, pb), stroke)
            out = s if out is None else out + s
        x += (max(q[0] for st in GLYPHS[ch] for q in st) + gap) * k
    return out


def flipper():
    y0, y1, t, half = P.PIN_Y, P.CORE_FRONT - P.FLIP_SHORT, P.FL_T, P.FL_HALF
    top = [(y, P.flip_z(y)) for y in (y0, P.FL_CREASE, y1)]
    bottom = [(y, P.flip_z(y, t)) for y in (y1, P.FL_CREASE - P.CREASE_SHIFT, y0)]
    hinge, lug = (P.PIN_Y, P.PIN_Z), (P.PIN_Y + P.CRANK[0], P.PIN_Z + P.CRANK[1])
    f = prism(top + bottom, -half, half) + x_rod(-half, half, hinge, P.HINGE_R)
    # two ears that carry the link pin
    x0, x1 = P.LINK_X - P.LUG_GAP, P.LINK_X + P.LINK_T + P.LUG_GAP
    for a, b in ((x0 - P.LUG_T, x0), (x1, x1 + P.LUG_T)):
        f += x_rod(a, b, lug, P.EYE_R) + box(a, b, lug[0] - P.EYE_R, lug[0] + P.EYE_R, lug[1], P.FL_TOP - t / 2)
    f = soften(f, P.FIL)
    f -= x_rod(-half - P.CROSS, half + P.CROSS, hinge, P.HINGE_D / 2 + P.PIN_RUN)
    f -= x_rod(x0 - P.LUG_T - P.CROSS, x1 + P.LUG_T + P.CROSS, lug, P.LUG_D / 2 - P.PIN_PRESS)
    f -= bd.Pos(0, y0 + P.HINGE_R + P.GRIP_BACK, P.FL_TOP) * bd.extrude(bd.SlotOverall(P.GRIP_W, P.GRIP_SLOT), amount=-P.GRIP_DEPTH)
    # engraved name; letters read from the front, so the drawing's x runs towards robot left
    face = bd.Plane(origin=(0, P.TEXT_Y, P.flip_z(P.TEXT_Y)), x_dir=(-1, 0, 0), z_dir=bd.Vector(0, P.FL_SLOPE, 1).normalized())
    for word in P.WORDS:
        f -= bd.extrude(face * lettering(*word), amount=-P.TEXT_DEPTH)
    return f


def horn():
    a, b = (P.SERVO_Y, P.OUT_Z), (P.SERVO_Y + P.CRANK[0], P.OUT_Z + P.CRANK[1])
    x0, x1 = P.HORN_X, P.HORN_X + P.HORN_T
    return bar(a, b, P.HORN_HUB, P.HORN_TIP, x0, x1) - x_rod(x0 - P.CROSS, x1 + P.CROSS, b, P.CRANK_D / 2 - P.PIN_PRESS)


def bar(a, b, ra, rb, x0, x1):
    """Flat link with round ends."""
    d = math.dist(a, b)
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    sk = bd.make_hull(bd.Circle(ra).edges() + (bd.Pos(d, 0) * bd.Circle(rb)).edges())
    return bd.extrude(bd.Plane((x0, *a), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * bd.Rot(0, 0, ang) * sk, amount=x1 - x0)


def link():
    """Crank pin to lug pin; the upper eye is open on top so the flipper unclips upwards."""
    a = (P.SERVO_Y + P.CRANK[0], P.OUT_Z + P.CRANK[1])
    b = (P.PIN_Y + P.CRANK[0], P.PIN_Z + P.CRANK[1])
    x0, x1 = P.LINK_X, P.LINK_X + P.LINK_T
    c0, c1 = x0 - P.CROSS, x1 + P.CROSS
    k = bar(a, b, P.LINK_R, P.LINK_R, x0, x1)
    k -= x_rod(c0, c1, a, P.CRANK_D / 2 + P.PIN_RUN) + x_rod(c0, c1, b, P.LUG_D / 2 + P.PIN_RUN)
    neck = P.LUG_D / 2 - P.LINK_NECK
    # lips cut flat above the pin so they keep their thickness
    return k - box(c0, c1, b[0] - neck, b[0] + neck, b[1], P.TALL) - box(c0, c1, -BIG, BIG, b[1] + P.LINK_LIP, P.TALL)


def hinge_pin():
    return x_rod(-P.PIN_END, P.PIN_END, (P.PIN_Y, P.PIN_Z), P.HINGE_D / 2)


def crank_pin():
    return x_rod(P.HORN_X, P.LINK_X + P.LINK_T + P.LINK_END, (P.SERVO_Y + P.CRANK[0], P.OUT_Z + P.CRANK[1]), P.CRANK_D / 2)


def lug_pin():
    return x_rod(P.LINK_X - P.LUG_GAP - P.LUG_T, P.LINK_X + P.LINK_T + P.LUG_GAP + P.LUG_T, (P.PIN_Y + P.CRANK[0], P.PIN_Z + P.CRANK[1]), P.LUG_D / 2)


def wheel(s):
    w = DShaftWheel(P.WHEEL_D / 2, P.WHEEL_W, 2 * P.MOT.shaft_r, P.SHAFT_FLAT, P.PIN_PRESS, P.SPOKE_HOLES, P.SPOKE_R, P.SPOKE_PCR)
    return bd.Pos(P.WHEEL_X0 if s > 0 else -P.WHEEL_X1, P.WHEEL_Y, P.AXLE_Z) * w.build()


PARTS = {"shell": shell, "floor": floor, "scoop": scoop, "flipper": flipper, "horn": horn, "link": link, "hinge_pin": hinge_pin,
         "crank_pin": crank_pin, "lug_pin": lug_pin, "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1)}


def local(name):
    return PARTS[name]()
