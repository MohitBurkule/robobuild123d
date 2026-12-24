"""Stewie's manufactured parts, built in world coordinates at rest (floor Z = 0).

Tub and top plate come from robot.cad.chassis, with this robot's own arched outside, nose, wheel-guard brackets and hinge posts."""
import math
from dataclasses import dataclass

import build123d as bd

from robot.cad.parts_lib import (
    BlindBore, both, rod_along as rod, span as box, SwitchSeat, x_rod,
)
from robot.cad.chassis import Chassis, Lid, MotorSeat, Plan, Post, Rails, Shell, Stop
from robot.cad.rounding import at_mid, soften
from robot.shapes import pair

from . import params as P

BIG = 200.0
UP = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


# ------------------------------------------------------------------------------------------------------- helpers
def prism(yz, x0, x1):
    """Solid between x0 and x1 with the given (y, z) outline.

    Not parts_lib.side_profile: that one numbers its edges in another order, and `soften` then rounds the arm differently."""
    face = bd.make_face(bd.Polyline(*[(0, y, z) for y, z in yz], close=True))
    return bd.Pos(x0, 0, 0) * bd.extrude(face, amount=x1 - x0, dir=(1, 0, 0))


def bore(at, direction, depth=P.INSERT_L + P.SCREW_ROOM):
    """Insert bore, its blind end rounded so that it is no notch."""
    return BlindBore(P.BORE_D / 2, depth, P.FIL).at(at, direction)


def under_arch(v, x=BIG):
    """Everything below the plate top shifted by v."""
    return x_rod(-x, x, P.ARCH_C, P.ARCH_R + v)


# --------------------------------------------------------------------------------------------------------- tub
def outer():
    """Body outline without the plate: flat belly, arch, 40 deg nose."""
    top = P.arch_z(P.PLATE_Y1)
    y0, y1 = P.PLATE_Y1 + P.SEAM, P.NOSE[0]
    slope = (top - P.NOSE[1]) / (y1 - P.PLATE_Y1)
    start = top - P.SEAM * slope
    # rounded inside corner where the plate butts against the nose, in steps too shallow to be a notch
    r, n = P.COVE_R, P.COVE_STEPS
    turns = [math.pi / 2 * k / n for k in range(n + 1)]
    cove = [(y - r * (1 - math.cos(a)), P.arch_z(y - r * (1 - math.cos(a)), -P.SEAT) + r * (1 - math.sin(a))) for y, a in ((y0, a) for a in turns)]
    body = prism([(P.REAR_Y, P.BELLY_Z), (y0, P.BELLY_Z), (y0, P.TALL), (P.REAR_Y, P.TALL)], -P.HALF_W, P.HALF_W) & under_arch(-P.SEAT)
    nose = prism([(y0 - P.WALL, P.BELLY_Z), (y1, P.BELLY_Z), P.NOSE, (y0 + (start - cove[0][1]) / slope, cove[0][1]), *cove, (y0 - P.WALL, P.arch_z(y0 - P.WALL, -P.SEAT))], -P.HALF_W, P.HALF_W)
    return body + nose


def room():
    """What bounds the hollow: straight walls, the arch, and the roof of the nose one wall thick."""
    y0, y1, roof = P.PLATE_Y1 - P.WALL, P.NOSE[0] - P.WALL, P.WALL * math.sqrt(2)
    slope = (P.arch_z(P.PLATE_Y1) - P.NOSE[1]) / (P.NOSE[0] - P.PLATE_Y1)
    main = box(-P.IN_X, P.IN_X, P.REAR_Y + P.WALL, y0, P.FLOOR_Z, P.TALL)
    z1 = P.NOSE[1] + P.WALL * slope - roof
    cap = P.arch_z(P.PLATE_Y1, -P.SEAT) - P.WALL      # keeps a full wall under the seat of the plate's front edge
    front = prism([(y0 - 1, P.FLOOR_Z), (y1, P.FLOOR_Z), (y1, z1), (y1 - (cap - z1) / slope, cap), (y0 - 1, cap)], -P.IN_X, P.IN_X)
    return (main & under_arch(-P.PLATE_T)) + front


def brackets():
    """Wheel-guard carriers: block ahead of the wheel, arm with a 45 deg underside behind it."""
    x0, x1 = P.HALF_W - P.FUSE, P.GUARD_X
    front = box(x0, x1, *P.FRONT_BR_Y, P.BELLY_Z, P.FRONT_BR_Z)
    y0, y1, (z0, z1) = P.REAR_Y, P.REAR_BR_Y1, P.REAR_BR_Z
    reach = P.GUARD_X - P.HALF_W
    rib_y = P.WHEEL_Y - P.AXLE_Z - P.RUN
    head = prism([(y0, z0 - 1), (rib_y, z0 - 1), (rib_y, z0), (y1, z0 + P.STEEP * (y1 - rib_y)), (y1, z1), (y0, z1)], x0, x1)
    face = bd.make_face(bd.Polyline((x0, y0, z0 - reach - P.FUSE), (x1, y0, z0), (x1, y0, z0 + 1), (x0, y0, z0 + 1), close=True))
    return front + head + bd.extrude(face, amount=rib_y - y0, dir=(0, 1, 0))


def boss_spans():
    """(x0, x1, y0, y1) of the column round each plate screw, run into the walls beside it."""
    r, out = P.BOSS_D / 2, []
    for x, y in P.PLATE_SCREWS:
        lean = P.arch(y, -P.SEAT - P.INSERT_L - P.SCREW_ROOM)[0]      # the bore follows the plate normal
        ys = (P.REAR_Y, P.WHEEL_Y - P.MOT.width / 2 - P.POCKET_GAP) if y < 0 else (min(y, lean) - r, P.PLATE_Y1)
        out.append((x - r, P.HALF_W, *ys) if x > 0 else (-P.HALF_W, x + r, *ys))
    return tuple(out)


def cheek_walls():
    """The cheeks of the right motor's saddles run on as walls; the front one ties into the servo's post."""
    b, z0, z1 = MOTOR.body, P.FLOOR_Z - P.FUSE, P.AXLE_Z - P.CHEEK_LOW
    y0, y1, x1 = b.lo[1] - P.POCKET_GAP, b.hi[1] + P.POCKET_GAP, P.IN_X + P.FUSE
    return box(P.EAR_FACE + P.POST_W - P.FUSE, x1, y1, y1 + P.RIB, z0, z1) + box(b.lo[0] - P.GAP - P.RIB, x1, y0 - P.RIB, y0, z0, z1)


def wire_hood():
    """Shelf between the motor stops: the wires under the open rear end of the arm slot stay covered."""
    x, top, y = MOTOR.body.lo[0] - P.GAP - P.RIB / 2, P.HOOD_Z, P.MOT.width / 2 + P.POCKET_GAP
    return box(-x, x, P.WHEEL_Y - y, P.WHEEL_Y + y - 1, top - P.HOOD_T, top)


def idler_post():
    """Post with an open-topped seat: the hinge dowel clicks in from above together with the arm."""
    x1, x0 = P.IDLER_X
    y, z, r = P.HINGE_Y, P.HINGE_Z, P.IDLER_R
    post = box(x0, x1, y - r, y + r, P.FLOOR_Z - P.FUSE, z + P.IDLER_HORN)
    post -= x_rod(x0 - 1, x1 + 1, (y, z), P.IDLER_D / 2 + P.HOLD_CLEAR)
    return post - box(x0 - 1, x1 + 1, y - P.IDLER_NECK / 2, y + P.IDLER_NECK / 2, z, z + r + P.IDLER_HORN)


def servo_posts():
    """Posts behind the two servo ears."""
    h = P.SERVO_L / 2 + P.GAP
    rear, front = P.SERVO_Y - h, P.SERVO_Y + h
    z = P.HINGE_Z + P.SERVO_W / 2 - 1
    x0, x1 = P.EAR_FACE + P.HOLD_CLEAR / 2, P.EAR_FACE + P.POST_W
    return box(x0, x1, P.WHEEL_Y + P.MOT.width / 2 + P.POCKET_GAP, rear, P.FLOOR_Z - P.FUSE, z) + box(x0, x1, front, front + P.POST_T, P.FLOOR_Z - P.FUSE, z)


def switch_seat():
    """Raised pad under the switch and the belly window that shows its slider."""
    return SwitchSeat(P.SW_L, P.SW_W, P.SW_SLOT, P.SW_RELIEF, P.SW_LIFT, P.FUSE).at(P.SW_X, P.SW_Y, P.FLOOR_Z)


@dataclass(frozen=True)
class ArchedLid(Lid):
    """The top plate: a sheet bent to the arch over the plan, its front edge bevelled below."""

    def plate(self):
        (_, y0, _), (_, y1, _) = self.plan.half
        p = (under_arch(0) - under_arch(-P.PLATE_T)) & box(-P.HALF_W, P.HALF_W, y0, y1, 0, P.TALL)
        y, z = P.arch(y1, -P.PLATE_T)       # bevel: clears the rounded corner behind the nose ridge
        c = P.PLATE_BEVEL
        return p - prism([(y - c, z - c), (y + 2 * c, z - c), (y + 2 * c, z + 2 * c)], -BIG, BIG)


MOTOR = MotorSeat(
    "motor", P.MOT, P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z, ribs=tuple((x, x + P.RIB) for x in (P.EAR_FACE + P.POST_W + 1, P.IN_X - P.POST_T)),
    cheek=P.RIB, gap=P.POCKET_GAP, under=P.CRADLE_GAP, grip=P.MOT.height / 2 - P.CHEEK_LOW,
    stop=Stop(-1, P.MOT.width / 2 + P.POCKET_GAP - P.FUSE, P.RIB, P.MOT.height / 2 - P.CRADLE_LOW, P.GAP, -P.FUSE),
    slot_gap=P.SHAFT_D / 2 + P.SHAFT_CLEAR - P.MOT.collar_r, way=0.0)
BATTERY = Rails("battery", P.PACK.at(P.BAT_X, P.BAT_Y, P.FLOOR_Z), P.FENCE_T, P.FENCE_H, P.FENCE_GAP, lap="ring")
SWITCH = Rails("switch", P.TOGGLE.at(P.SW_X, P.SW_Y, P.FLOOR_Z + P.SW_LIFT), P.FENCE_T, P.SW_LIFT + 2, P.FENCE_GAP, lap="ring")
CHASSIS = Chassis(
    # `soften` rounds the inside corners all together, so the plan leaves them square
    Shell(Plan.rect(P.HALF_W, P.REAR_Y, P.NOSE[0]), P.WALL, P.BELLY_Z, P.FLOOR_Z, P.CROWN - P.PLATE_T,
          posts=tuple(Post(x, y, P.BOSS_D / 2, square=True) for x, y in P.PLATE_SCREWS), keep=boss_spans(), corner_r=0.0, notch_r=0.0),
    ArchedLid(Plan.rect(P.HALF_W, P.REAR_Y, P.PLATE_Y1), P.CROWN - P.PLATE_T, P.CROWN),
    motors=(MOTOR,), bays=(BATTERY, SWITCH),
    loose=(("receiver", P.BOARD.at(P.ESC_X, P.ESC_Y, P.FLOOR_Z)),
           *((f"servo{part}", b) for part, b in P.LIFT_SERVO.at(P.SERVO_X, P.SERVO_Y, P.HINGE_Z).items())))


def railed(p):
    """Whether a point is on the fence of the battery or the switch, whose feet stay square."""
    for bay in (BATTERY, SWITCH):
        b = bay.body.grown(bay.gap + bay.t + P.HOLD_CLEAR)
        if b.lo[0] < p.X < b.hi[0] and b.lo[1] < p.Y < b.hi[1] and p.Z < P.FLOOR_Z + bay.up + P.HOLD_CLEAR:
            return True
    return False


def rounded_corners(t):
    """The arm's way out through the nose, all inside corners round, then what stands with square feet."""
    y1 = P.PLATE_Y1 - P.WALL
    t = t - box(-P.SLOT_HALF, P.SLOT_HALF, y1, P.NOSE[0] + 1, P.BELLY_Z + P.WALL * 2, P.TALL)
    y = P.MOT.width / 2 + P.POCKET_GAP

    def pocket(p):
        return abs(p.Y - P.WHEEL_Y) < y + P.FUSE and MOTOR.body.lo[0] - P.RIB - P.GAP < abs(p.X) < P.IN_X + P.FUSE

    def bracket_arm(p):
        return p.Y < P.REAR_BR_Y1 + P.FUSE and abs(p.X) > P.HALF_W + P.FUSE

    def outside_pocket(p):
        return not pocket(p) and not bracket_arm(p) and not railed(p)
    # the tall corner behind the gearbox takes only a small radius
    t = soften(t, P.POCKET_FIL, at_mid(lambda p: pocket(p) and p.Y < P.WHEEL_Y and p.Z > P.AXLE_Z))
    for r in (P.FIL, P.FIL_TIGHT):
        t = soften(t, r, at_mid(outside_pocket))
    return t + idler_post() + wire_hood() + switch_seat()[0]


def tub():
    cuts = [x_rod(P.EAR_FACE - 1, P.EAR_FACE + P.POST_W + 1, (y, P.HINGE_Z), P.TAP_D / 2) for y in P.SERVO_SCREWS]
    cuts += [bore((x, *P.arch(y, -P.SEAT)), P.neg(P.arch_normal(y))) for x, y in P.PLATE_SCREWS]
    cuts += [half for y, z in P.GUARD_SCREWS for half in pair(bore((P.GUARD_X, y, z), (-1, 0, 0)))]
    return CHASSIS.tub([*pair(brackets()), servo_posts(), *pair(cheek_walls())], [*cuts, switch_seat()[1]], outer(), room(), rounded_corners)


# --------------------------------------------------------------------------------------------------------- plate
def hold_down(x, y, z):
    """Round peg from the plate down to height z."""
    return rod((x, y, z), (0, 0, 1), P.PEG_R, P.TALL) & under_arch(-P.FUSE)


def slot_curtain():
    """Side wall of the slot's open rear end (deep in the photo too): hides the motor behind it."""
    y1 = P.WHEEL_Y + P.MOT.width / 2 + P.POCKET_GAP
    return box(P.SLOT_HALF, P.SLOT_HALF + P.CURTAIN_T, P.SLOT_Y0 - P.WALL, y1, P.CURTAIN_Z, P.TALL) & under_arch(-P.FUSE)


def plate(ink=True):
    """Green arched top plate with the arm slot; pegs under it clamp motors and battery."""
    adds = [*pair(hold_down(P.MOTOR_X + P.PEG_R, P.WHEEL_Y, P.AXLE_Z + P.MOT.height / 2 + P.HOLD_CLEAR)),
            hold_down(P.BAT_X, P.BAT_Y, P.FLOOR_Z + P.BAT_H + P.HOLD_CLEAR), *pair(slot_curtain())]
    slot = bd.fillet(bd.Rectangle(2 * P.SLOT_HALF, P.TALL + P.PLATE_Y1 - P.SLOT_Y0).vertices(), P.FIL)
    cuts = [bd.extrude(bd.Pos(0, (P.TALL + P.PLATE_Y1 + P.SLOT_Y0) / 2, 0) * slot, amount=P.TALL)]
    cuts += [rod((x, *P.arch(y)), P.neg(P.arch_normal(y)), P.CLEAR_D / 2, P.BOSS_D, back=1) for x, y in P.PLATE_SCREWS]
    cuts += [sticker(name, 0) for name in INKS] if ink else []
    return CHASSIS.lid(adds, cuts, lambda p: soften(p, P.FIL))


# param: organic devil sticker drawn by eye from the photo: (x, y) round its middle, forward is down
def _sticker_shapes():
    red = bd.Pos(1.0, 3.0) * bd.Ellipse(5.4, 4.2) + bd.Pos(-0.8, -3.0) * bd.Ellipse(3.0, 3.4)
    red = bd.fillet([v for v in red.vertices() if -2 < v.Y < 1], 1.5)
    yellow = bd.offset(red, 1.8) - red
    eyes = bd.Pos(-1.2, 2.6) * bd.Circle(1.4) + bd.Pos(3.2, 2.6) * bd.Circle(1.4)
    return {"yellow": yellow, "red": red - eyes, "eye_a": bd.Pos(-1.2, 2.6) * bd.Circle(1.4), "eye_b": bd.Pos(3.2, 2.6) * bd.Circle(1.4)}
# param: end


INKS = ("yellow", "red", "eye_a", "eye_b")


def sticker(name, key=P.KEY):
    """One colour of the sticker, inlaid flush in the plate and keyed a little into it."""
    shape = bd.Pos(*P.STICKER, 0) * _sticker_shapes()[name]
    return bd.extrude(shape, amount=P.TALL) & (under_arch(0) - under_arch(-P.INK - key))


# --------------------------------------------------------------------------------------------------------- flipper
def arm_outline(inset=0.0):
    """Side view of the arm: hugs the plate arch, widens round the hinge, ends in a pad under the scoop."""
    y0, sink = P.ARM_REAR
    n, y1 = P.ARM_POINTS, P.ARM_TOP_Y1
    step = (y1 - y0 - inset) / n
    top = [P.arch(y1 - k * step, -sink - inset) for k in range(n + 1)]
    end, face, back = P.SCOOP_L - P.PAD_L + inset, -P.SHEET_T - inset, -P.SHEET_T - P.PAD_T + inset
    pad = [P.scoop(end, back), P.scoop(end, face), P.scoop(P.SCOOP_L, face)]
    r, mid = P.HUB_R - inset, P.HINGE_Y + P.ARM_WAIST
    return [*pad, *top, (y0 + inset, P.arch_z(y0) - P.ARM_TAIL + inset), (P.HINGE_Y - r, P.HINGE_Z), (P.HINGE_Y, P.HINGE_Z - r),
            (mid, P.arch_z(mid) - P.ARM_DEPTH + inset), P.scoop(P.SCOOP_L - 2, back)]


def arm():
    h = P.ARM_HALF
    axis = (P.HINGE_Y, P.HINGE_Z)

    # C section: web on the idler side, solid only at the hub and under the scoop
    pocket = prism(arm_outline(P.ARM_SKIN), P.ARM_WEB - h, h + 1)
    d0, d1, v = -P.TALL, P.SCOOP_L + 1, P.TALL
    keep = x_rod(-h, h + 1, axis, P.HUB_R) + prism([P.scoop(d0, -v), P.scoop(d1, -v), P.scoop(d1, v), P.scoop(d0, v)], -h, h + 1)
    a = prism(arm_outline(), -h, h) - (pocket - keep) + x_rod(-h, h, axis, P.HUB_R)
    a = soften(a, P.FIL)
    a -= x_rod(-h - 1, 0, axis, P.IDLER_D / 2 - P.SHAFT_FIT)
    for x, d in P.SCOOP_SCREWS:
        a -= bore((x, *P.scoop(d, -P.SHEET_T)), P.neg(P.SCOOP_N))
    return a


def idler_pin():
    return x_rod(P.IDLER_X[1], -P.ARM_HALF + 6, (P.HINGE_Y, P.HINGE_Z), P.IDLER_D / 2)


def _clip(corners, line_at, inward, setback, normal):
    """Sheet panel: polygon with everything closer than `setback` to the fold line removed, thickness against `normal`."""
    face = bd.make_face(bd.Polyline(*corners, close=True))
    slab = bd.extrude(face, amount=P.SHEET_T, dir=-normal)
    keep = bd.Plane(origin=line_at + inward * (setback + BIG / 2), z_dir=inward) * bd.Box(BIG, BIG, BIG)
    return slab & keep


def scoop_sheet():
    """Aluminium scoop: flat hexagon with a wing folded down along each side edge."""
    V = bd.Vector
    lip, sh, top = V(P.LIP_HALF, *P.scoop(0)), V(P.SHOULDER_HALF, *P.scoop(P.SHOULDER_D)), V(P.TOP_HALF, *P.scoop(P.SCOOP_L))
    wing, n1 = V(*P.WING), V(*P.SCOOP_N)
    e = (sh - lip).normalized()
    n2 = (sh - lip).cross(wing - lip).normalized()
    n2 = n2 if n2.X > 0 else -n2
    m1, m2 = n1.cross(e), n2.cross(e)
    m1 = m1 if m1.X < 0 else -m1
    m2 = m2 if m2.dot(wing - lip) > 0 else -m2
    fold, ro = math.acos(n1.dot(n2)), P.BEND_R + P.SHEET_T
    back = ro * math.tan(fold / 2)
    mir = [V(-p.X, p.Y, p.Z) for p in (top, sh, lip)]
    sheet = _clip([lip, sh, top, *mir], lip, m1, back, n1)
    sheet &= bd.mirror(sheet, bd.Plane.YZ)
    w = _clip([lip, sh, wing], lip, m2, back, n2)
    # the fold runs only where the wing is wide enough to meet it
    ends = sorted((v.center() - lip).dot(e) for v in w.vertices() if abs((v.center() - lip).dot(m2) - back) < P.SHAFT_FIT)
    face_top = max((v.center() - lip).dot(e) for v in sheet.vertices() if abs((v.center() - lip).dot(m1) - back) < P.SHAFT_FIT)
    a, b = ends[0], min(ends[-1], face_top)
    mid = lip + m1 * back - n1 * ro + e * a
    far = 2 * ro
    ring = bd.Plane(origin=mid, x_dir=n1, z_dir=n1.cross(n2).normalized())
    sector = bd.make_face(bd.Polyline((0, 0), (far, 0), (far, far * math.tan(fold / 2)),
                                      (far * math.cos(fold), far * math.sin(fold)), close=True))
    band = (bd.Circle(ro) - bd.Circle(P.BEND_R)) & sector
    along = 1 if ring.z_dir.dot(e) > 0 else -1
    sheet += both(w + bd.extrude(ring * band, amount=along * (b - a)))
    for x, d in P.SCOOP_SCREWS:
        sheet -= rod((x, *P.scoop(d)), P.neg(P.SCOOP_N), P.CLEAR_D / 2, P.BOSS_D, back=1)
    return sheet


# ------------------------------------------------------------------------------------------------- wheels, guards
def wheel(side):
    """One-piece TPU wheel, five rings cut into the tread, D-bore on the 3 mm shaft."""
    r, d, w = P.WHEEL_D / 2, P.SHAFT_D, P.WHEEL_W
    sk = bd.Circle(r) - bd.PolarLocations(P.WHEEL_HOLE_PCR, P.WHEEL_HOLES) * bd.Circle(P.WHEEL_HOLE_R)
    sk -= bd.Circle(d / 2 + P.SHAFT_FIT) & bd.Pos(0, -P.SHAFT_FLAT) * bd.Rectangle(2 * d, d)
    solid = bd.extrude(bd.Plane.YZ * sk, amount=w)
    pitch = w / (P.GROOVES + 1)
    for i in range(P.GROOVES):
        x = (i + 1) * pitch - P.GROOVE_W / 2
        solid -= x_rod(x, x + P.GROOVE_W, (0, 0), r + 1) - x_rod(x, x + P.GROOVE_W, (0, 0), r - P.GROOVE_D)
    return bd.Pos(side * P.WHEEL_X - w / 2, P.WHEEL_Y, P.AXLE_Z) * solid


def guard(side):
    """Wheel guard sheet: straight front edge, arched top, round lower rear."""
    low, high = P.GUARD_FRONT
    plane = bd.Plane.YZ.offset(P.GUARD_X)
    with bd.BuildPart() as g:
        with bd.BuildSketch(plane):
            with bd.BuildLine():
                bd.Line(low, high)
                bd.ThreePointArc(high, P.GUARD_TOP, P.GUARD_REAR)
                bd.ThreePointArc(P.GUARD_REAR, P.GUARD_LOW, low)
            bd.make_face()
        bd.extrude(amount=P.GUARD_T)
    s = bd.fillet(g.part.edges().filter_by(bd.Axis.X), 1.0)
    for yz in P.GUARD_SCREWS:
        s -= x_rod(P.GUARD_X - 1, P.GUARD_OUT + 1, yz, P.CLEAR_D / 2)
    return s if side > 0 else bd.mirror(s, bd.Plane.YZ)


PARTS = {
    "tub": tub, "plate": plate, "arm": arm, "scoop": scoop_sheet, "idler_pin": idler_pin,
    "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1), "guard_r": lambda: guard(1), "guard_l": lambda: guard(-1),
    **{f"ink_{n}": (lambda n=n: sticker(n)) for n in INKS},
}
