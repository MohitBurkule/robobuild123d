"""Liftoff manufactured parts, built in world coordinates at rest (floor Z = 0).
Tub and lids come from robot.cad.chassis with this robot's own outside (two pods under wedges) and screw bosses."""
import math
from functools import partial

import build123d as bd

from robot.cad.chassis import Bracket, Chassis, ChassisUnfit, Cradle, Lid, MotorSeat, Plan, Press, Rails, ServoSeat, Shell, Stop
from robot.cad.parts_lib import (
    BlindBore, both, mirrored as flip, rod_along as rod, side_profile as prism, span as box, SwitchSeat, x_rod,
)
from robot.cad import rounding
from robot.cad.rounding import somewhere
from robot.shapes import pair

from . import params as P

soften = partial(rounding.soften, refind=True)

BIG = 200.0
MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


# ------------------------------------------------------------------------------------------------------- helpers
def bar(xz, y0, y1):
    """Solid between y0 and y1 with the given (x, z) outline."""
    face = bd.make_face(bd.Polyline(*[(x, y0, z) for x, z in xz], close=True))
    return bd.extrude(face, amount=y1 - y0, dir=(0, 1, 0))


def csk_holes(part, seats, direction, length=P.INSERT_L):
    """M2 clearance holes with a flush countersink at each seat."""
    r0, r1, over = P.CSK_SEAT_D / 2, P.CLEAR_D / 2, P.CSK_OVER
    cone = bd.Pos(0, 0, -over) * bd.Cone(r0 + over, r1, r0 - r1 + over, align=MIN)
    for at in seats:
        part -= rod(at, direction, r1, length, back=1) + bd.Plane(origin=at, z_dir=direction) * cone
    return part


def blind(at, direction, depth):
    """Insert bore, its blind end rounded so that it is no notch."""
    return BlindBore(P.BORE_D / 2, depth, P.BORE_FIL).at(at, direction)


HINGE = (P.HINGE_Y, P.HINGE_Z)
DOWN, UP, BACK_IN = (0, 0, -1), (0, 0, 1), (0, 1, 0)


# --------------------------------------------------------------------------------------------------- screw tables
def wedge_pt(x, y, drop=0.0):
    """World point `drop` under the wedge face, straight in from the face point at (x, y)."""
    return (x, y + drop * P.WEDGE_IN[1], P.wedge_z(y) + drop * P.WEDGE_IN[2])


def columns():
    return [(s * P.COL_X, P.COL_Y) for s in (1, -1)]


def skirt_screws():
    """Head seats of the two screws through the cover's rear skirt."""
    return [(s * P.SKIRT_SCREW_X, P.TAIL_Y, P.SKIRT_SCREW_Z) for s in (1, -1)]


# --------------------------------------------------------------------------------------------------------- tub
PLAN = Plan((       # one floor under both pods and the strip between them, which is shorter at both ends
    (P.POD_X0, P.TAIL_Y, 0), (P.POD_X0, P.REAR_Y, 0), (P.REAR_X1, P.REAR_Y, 0), (P.REAR_X1, P.JOG_Y, 0),
    (P.POD_X1, P.JOG_Y, 0), (P.POD_X1, P.NOSE_Y, 0), (P.POD_X0, P.NOSE_Y, 0), (P.POD_X0, P.FLOOR_FRONT, 0)))


def lid_plan():
    """Seat of both lids, with the rounded jog behind the ribbed strip; each lid is one side of it."""
    g = P.GAP / 2
    return Plan(((P.LID_XR + P.GAP, P.REAR_Y - P.GAP, 0), (P.LID_XR + P.GAP, P.JOG_Y + g, 0), (P.LID_X + P.GAP, P.JOG_Y + g, P.JOG_R),
                 (P.LID_X + P.GAP, g, 0)))


def solid_parts():
    """What of the plan stays solid from the floor up: inner pod walls, crest walls, outer cheeks, the lid posts that also stop
    the motors, and the rear wall."""
    x0, x1, w, post = P.POD_X0, P.POD_X1, P.WALL, P.LID_SCREWS[1][0] - P.R_BOSS
    right = [(x0, x0 + w, P.REAR_Y, P.NOSE_Y), (x0, x1, -w, 0), (P.CAV_X1, x1, 0, P.NOSE_Y), (post, P.REAR_X1, P.REAR_Y, P.WIN_Y[0])]
    return (*right, *((-b, -a, y0, y1) for a, b, y0, y1 in right), (-x0, x0, P.TAIL_Y, P.BAY_REAR_Y + w))


def motor_seat():
    """Two saddles and a rib ahead of the motor; the lid post is behind it, the pod walls close both ends, the lid the top."""
    m, half = P.MOTOR, (P.REAR_X1 - P.WALL + P.FUSE - P.MOTOR_X) / 2
    outer = P.REAR_X1 - P.WALL - 2 * P.SADDLE_W
    return MotorSeat("motor", m, P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z, ((P.MOTOR_X - P.SADDLE_W, P.MOTOR_X), (outer, outer + P.SADDLE_W)),
                     0, P.SIDE_GAP, P.MOTOR_SLIP, Stop(1, half, P.WALL, P.MOTOR_GRIP, P.SIDE_GAP, half - (m.face + m.tail) / 2, axis=1),
                     slot_gap=P.COLLAR_GAP, under=P.HOLD)


def servo_seat():
    """The servo drops into the left pod from above, its ears between the pod's inner wall and two posts up to the lid."""
    g = P.POST_GAP
    return ServoSeat("servo", P.SERVO, (-P.SERVO_X, P.SERVO_Y, P.HINGE_Z), (P.WALL, P.EAR_IN - g - P.POD_X0 - P.FUSE),
                     P.LID_Z - P.HINGE_Z + P.SERVO_W / 2, g, P.SERVO_UNDER, P.WALL)


def battery_ribs():
    """One low rib along each side of the pack; those at its ends stay clear of the screw posts ahead of them."""
    body, half = P.BATTERY.at(0, P.BAT_Y, P.FLOOR_Z), P.BAT_RIB / 2
    ends = tuple(Stop(end, half, P.FENCE_T, P.FENCE_BAT, P.FENCE_GAP, half - P.BAT_W / 2) for end in (-1, 1))
    return Cradle("battery", body, ((-P.BAT_RIB, P.BAT_RIB),), P.FENCE_T, P.FENCE_BAT, P.FENCE_GAP, stops=ends)


def lid_bracket():
    """Boss of the front lid screw, on 45 degrees off the crest wall."""
    (x, y), r = P.LID_SCREWS[0], P.R_BOSS
    return Bracket((x - r, x + r, y - r, -P.WALL / 2), P.LID_Z - P.INSERT_L - P.SCREW_ROOM - 1, "+y")


SERVO_SEAT = servo_seat()
CHASSIS = Chassis(
    # `soften` rounds the loaded corners all together, so the plan leaves them square
    Shell(PLAN, P.WALL, P.BELLY_Z, P.FLOOR_Z, P.DECK_Z, keep=solid_parts(), corner_r=0.0, notch_r=0.0),
    Lid(lid_plan(), P.LID_Z, P.DECK_Z, P.GAP),
    motors=(motor_seat(),),
    bays=(SERVO_SEAT,
          battery_ribs(),
          Rails("esc", P.ESC.at(P.ESC_X, P.ESC_Y, P.FLOOR_Z), P.FENCE_T, P.FENCE_ESC, P.FENCE_GAP, P.ESC_SHARE),
          Rails("switch", P.SWITCH.at(0, P.SW_Y, P.FLOOR_Z + P.SW_LIFT), P.FENCE_T, P.FENCE_SW, P.FENCE_GAP, P.SW_SHARE)),
    presses=(Press("servo", SERVO_SEAT.body, P.HOLD_W, P.LID_RIB_L, P.HOLD),),
    brackets=(lid_bracket(),),
)


def pod():
    """Outside of the right pod: wide front block under the wedge and the ribbed strip, narrow rear beside the wheel."""
    x0, x1, z0 = P.POD_X0, P.POD_X1, P.BELLY_Z
    front = bar([(x0, z0), (x1, z0), (x1, P.DECK_Z - P.CHAMFER_H), (P.RIB_X, P.DECK_Z), (x0, P.DECK_Z)], P.JOG_Y, 0)
    nose = prism([(-1, z0), (P.NOSE_Y, z0), (P.NOSE_Y, P.wedge_z(P.NOSE_Y, P.PLATE_T)), (0, P.wedge_z(0, P.PLATE_T)), (-1, P.wedge_z(0, P.PLATE_T))], x0, x1)
    d = (0, math.cos(P.W), -math.sin(P.W))      # the side chamfer runs on down the wedge
    tri = bd.make_face(bd.Polyline((x1 + 1, 0, 1), (x1 + 1, 0, -P.CHAMFER_H), (x1, 0, -P.CHAMFER_H), (P.RIB_X, 0, 0), (P.RIB_X, 0, 1), close=True))
    nose -= bd.Pos(0, 0, P.wedge_z(0, P.PLATE_T)) * bd.extrude(tri, amount=P.TALL, dir=d)
    return front + nose + box(x0, P.REAR_X1, P.REAR_Y, P.JOG_Y + 1, z0, P.LID_Z)


def outside():
    """Both pods, the floor between them and the room over it up to the rear wall's top."""
    x = P.POD_X0 + 1
    return both(pod()) + box(-x, x, P.TAIL_Y, P.FLOOR_FRONT, P.BELLY_Z, P.FLOOR_Z) + box(-x, x, P.BAY_REAR_Y, 0, P.BELLY_Z, P.BAY_REAR_Z)


def room():
    """All of the hollow but the ledge that follows the side chamfer under each lid's outer edge."""
    x1, top, lx = P.POD_X1, P.LID_Z, P.LID_X - P.LID_REST
    ledge = bar([(x1, top - P.CHAMFER_H), (x1 - P.WALL, top - P.CHAMFER_H), (x1 - P.WALL - P.LEDGE, top - P.LEDGE), (lx, top - P.LEDGE),
                 (lx, P.TALL), (x1, P.TALL)], P.JOG_Y + P.WALL, 0)
    return box(-BIG, BIG, -BIG, BIG, 0, P.TALL) - both(ledge)


def wedge_bosses():
    """Bosses of the right wedge plate's screws, on the inner side wall."""
    out, w, r = [], P.WALL, P.R_BOSS
    under = prism([(-w, 0), (P.TOE_Y, 0), (P.TOE_Y, P.wedge_z(P.TOE_Y, P.PLATE_T)), (-w, P.wedge_z(-w, P.PLATE_T))], 0, BIG)
    for x, y in P.WEDGE_SCREWS[:2]:
        out.append(under & box(P.POD_X0 + P.FUSE, x + r, max(y - r - P.BORE_LEAN, -w / 2), y + r, P.FLOOR_Z - P.FUSE, P.TALL))
    return out


def bay_posts():
    """Right-hand posts in the bay between the pods: for the cap's front screw and for the screw in its rear skirt."""
    r, x1, yb = P.R_BOSS, P.POD_X0 + P.FUSE, P.BAY_REAR_Y
    return [box(P.COL_X - r, x1, P.COL_Y - r, P.COL_Y + r, P.BELLY_Z, P.COL_Z),
            box(P.SKIRT_SCREW_X - r, x1, yb, yb + P.SKIRT_LAND, P.BELLY_Z, P.BAY_REAR_Z)]


def switch_seat():
    """Raised pad under the switch and the belly window that shows its slider."""
    return SwitchSeat(P.SW_L, P.SW_W, P.SW_SLOT, P.SW_RELIEF, P.SW_LIFT, P.FUSE).at(0, P.SW_Y, P.FLOOR_Z)


def servo_pads():
    """Two pads under the servo, which stands over the rounded foot of its pocket."""
    return [box(-P.PAD_X1, -P.PAD_X0, y - P.HOLD_W / 2, y + P.HOLD_W / 2, P.FLOOR_Z - P.FUSE, P.FLOOR_Z + P.SERVO_LIFT)
            for y in (P.SERVO_Y - P.PAD_PITCH / 2, P.SERVO_Y + P.PAD_PITCH / 2)]


def servo_lead():
    """Points of the servo lead: over the pack's rear, into the left pod, forward outboard of the servo."""
    x = -(P.SERVO_X + P.SERVO_H / 2 + P.HUB_R)
    return [(-P.POD_X0 - P.WALL / 2, P.WIN_Y[1] - 1, P.AXLE_Z), (x, P.JOG_Y + P.HUB_R, P.HINGE_Z), (x, P.SERVO_Y, P.HINGE_Z)]


def pin_post():
    """Open-topped seat on the right pod wall: the hinge pin clicks in from above together with the lifter."""
    r, (y, z) = P.HUB_R, HINGE
    post = box(P.POD_X0 + P.FUSE, P.POST_X1, y - r, y + r, P.FLOOR_Z - P.FUSE, P.LID_Z)
    slot = x_rod(P.POD_X0 - 1, P.POST_X1 + 1, HINGE, P.PIN_D / 2 + P.HOLD)
    return post, slot + box(P.POD_X0 - 1, P.POST_X1 + 1, y - P.PIN_NECK / 2, y + P.PIN_NECK / 2, z, P.TALL)


def loaded(p):
    """Corners in a load path: round the screw bosses and where the floor meets the pods."""
    screws = [*P.WEDGE_SCREWS, *P.LID_SCREWS, (P.COL_X, P.COL_Y), (P.SKIRT_SCREW_X, P.BAY_REAR_Y)]
    return (p.Z < P.LID_Z and math.isclose(p.Y, -P.WALL, abs_tol=P.HOLD) or min(math.hypot(abs(p.X) - x, p.Y - y) for x, y in screws) < P.LOAD_R
            or math.isclose(abs(p.X), P.POD_X0, abs_tol=P.HOLD) and p.Z < P.FLOOR_Z + P.HOLD)


def rounded_corners(body):
    """The way through the pod walls behind the motors, then the loaded corners round, then what stands inside the roundings."""
    x0, x1, half = P.POD_X0 - 1, P.POD_X0 + P.WALL + P.HOLD, P.MOTOR.tab_gap / 2 - P.SIDE_GAP
    tongue = box(x0, x1, P.WHEEL_Y - half, P.WHEEL_Y + half, 0, P.TONGUE_Z)     # stops the motor between its solder tabs
    body = body - both(box(x0, x1, *P.WIN_Y, *P.WIN_Z) - tongue)
    # the other order crashes the kernel on the feet of the bay posts
    return soften(bd.Part(body.solids()), P.FIL, somewhere(loaded), order="first") + servo_pads() + switch_seat()[0]


def check_bay():
    """The chassis does not know the posts between the pods: refuse a pack or a switch that stands in one of them."""
    clashes = []
    for name in ("battery", "switch"):
        part = CHASSIS.boxes()[name].solid()
        clashes += [f"{name} stands in the screw post at y = {post.center().Y:.1f}" for post in bay_posts()
                    if (deep := part & post) is not None and deep.solids()]
    if clashes:
        raise ChassisUnfit(clashes)


def screw_bores():
    deep = P.INSERT_L + P.SCREW_ROOM
    out = [half for x, y in P.WEDGE_SCREWS for half in pair(blind(wedge_pt(x, y, P.PLATE_T), P.WEDGE_IN, deep))]
    out += [half for x, y in P.LID_SCREWS for half in pair(blind((x, y, P.LID_Z), DOWN, deep))]
    return out + [blind((x, P.BAY_REAR_Y, z), BACK_IN, deep) for x, _, z in skirt_screws()]


def grip_ribs():
    """Grooves across the strips beside the lids."""
    ys = [P.RIB_Y0 - i * P.RIB_PITCH for i in range(P.RIBS)]
    return [half for y in ys for half in pair(box(P.LID_X + P.LEDGE, P.RIB_X, y - P.RIB_PITCH / 2, y, P.DECK_Z - P.RIB_CUT, P.TALL))]


def tub():
    check_bay()
    post, slot = pin_post()
    adds = [half for b in (*wedge_bosses(), *bay_posts()) for half in pair(b)] + [post]
    hy, hz, hd = P.SIDE_HOLE
    side_hole = x_rod(-P.POD_X1 - 1, -P.CAV_X1 + 1, (hy, hz), hd / 2)
    t = CHASSIS.tub(adds, [slot, side_hole, switch_seat()[1], *screw_bores(), *grip_ribs()], outside(), room(), rounded_corners)
    return csk_holes(t, [(x, y, P.BELLY_Z) for x, y in columns()], UP, P.TALL)


# -------------------------------------------------------------------------------------------------- lids and cover
def lid(side):
    """Flat pod lid, one half of the chassis' lid; ribs under the left one hold the servo down."""
    other = box(-side * BIG, side * P.POD_X0, -BIG, BIG, 0, P.TALL)
    return CHASSIS.lid(cuts=[other, *(half for x, y in P.LID_SCREWS for half in pair(rod((x, y, 0), UP, P.CLEAR_D / 2, P.TALL)))])


def cover():
    """Fixed black cap behind the seam, over battery and switch: screwed from the belly, no screws on top."""
    h, w, t = P.COVER_HALF, P.WALL, P.COVER_T
    z, y0, y1 = P.cover_z, P.TAIL_Y, P.COVER_EDGE_Y
    outline = [(y0, P.COVER_Z0), (y0, z(y0)), (y1, z(y1)), (y1, P.COVER_Z0)]
    c = prism(outline, -h, h)
    c -= prism([(y0 + w, 0), (y0 + w, z(y0 + w, t)), (y1 + 1, z(y1 + 1, t)), (y1 + 1, 0)], -h + w, h - w)
    c += prism([(y0, P.SKIRT_Z0), (y0, z(y0, t / 2)), (y0 + P.SKIRT_T, z(y0, t)), (y0 + P.SKIRT_T, P.SKIRT_Z0)], -P.SKIRT_HALF, P.SKIRT_HALF)
    r = P.R_BOSS
    for x, y in columns():
        in_x, low = P.COL_X - r, P.COL_X + r - P.COL_CLEAR
        side = prism([(y - r, P.COL_Z), (y + r, P.COL_Z), (P.BOSS_FRONT_Y, P.COVER_Z0 + 1), (P.BOSS_FRONT_Y, z(P.BOSS_FRONT_Y, t / 2)), (y - r, z(y - r, t / 2))], -h, h)
        lean = bar([(in_x, P.COL_Z), (low, P.COL_Z), (h, P.COVER_Z0), (h, P.TALL), (in_x, P.TALL)], y - P.TALL, 0)
        c += side & (lean if x > 0 else flip(lean))
    top = P.FLOOR_Z + P.BAT_H + P.HOLD      # two ribs down onto the battery
    ya, yb = P.BAT_Y - P.BAT_W / 3, P.BAT_Y + P.BAT_W / 3
    c = soften(c, P.FIL)
    c += both(prism([(ya, top), (yb, top), (yb, z(yb, t / 2)), (ya, z(ya, t / 2))], P.HOLD_BAT_X, P.HOLD_BAT_X + P.HOLD_W))
    c -= x_rod(-BIG / 2, BIG / 2, HINGE, P.SWEEP_R + P.COVER_GAP)
    for x, y in columns():
        c -= blind((x, y, P.COL_Z), UP, P.INSERT_L + P.SCREW_ROOM + 1)
    return csk_holes(c, skirt_screws(), BACK_IN)


# ------------------------------------------------------------------------------------------------------ lifter
def lifter():
    """One extruded section printed on its side: ramp, flat, hinge tube and the web between them."""
    n, back = P.ARM_NOSE_Y, P.SEAM_Y - P.HUB_R
    tan = (P.CREASE_Z - P.ARM_NOSE_Z1) / (n - P.CREASE_Y)
    drop = P.ARM_T * math.hypot(1, tan)
    heel = 2 * P.HUB_R          # the ramp thickens over this length into the rounded nose
    a = prism([(n, P.ARM_NOSE_Z0), (n, P.ARM_NOSE_Z1), (P.CREASE_Y, P.CREASE_Z), (P.SEAM_Y, P.SEAM_Z), (back, P.SEAM_Z),
               (back, P.SEAM_Z - P.ARM_T), (P.SEAM_Y, P.SEAM_Z - P.ARM_T), (P.CREASE_Y, P.CREASE_Z - drop),
               (n - heel, P.ARM_NOSE_Z1 + heel * tan - drop)], -P.ARM_HALF, P.ARM_HALF)
    front = [e for e in a.edges().filter_by(bd.Axis.X) if math.isclose((e @ 0.5).Y, n, abs_tol=P.SHAFT_FIT)]
    a = bd.fillet(front, P.NOSE_R)
    y, z = HINGE
    web = P.HUB_R - P.FUSE
    tube = prism([(y - web, z), (y + web, z), (y + web, P.SEAM_Z - 1), (y - web, P.SEAM_Z - 1)], -P.ARM_HALF, P.ARM_HALF)
    tube += x_rod(-P.ARM_HALF, P.ARM_HALF, HINGE, P.HUB_R)
    tube -= box(-BIG, BIG, y - web + P.WALL, y + web - P.WALL, z + P.HUB_R, P.SEAM_Z - P.ARM_T)
    a = soften(a + tube, P.FIL)
    a -= box(-BIG, BIG, y - P.TALL, y, 0, P.TALL) - x_rod(-BIG / 2, BIG / 2, HINGE, P.SWEEP_R)
    a -= box(-BIG, BIG, back - 1, P.ARM_TAIL_Y, 0, P.TALL)
    a += both(x_rod(P.ARM_HALF - 1, P.HUB_X, HINGE, P.HUB_R))
    return a - x_rod(P.HUB_X - P.PIN_IN, P.HUB_X + 1, HINGE, P.PIN_D / 2 - P.SHAFT_FIT)


def hinge_pin():
    return x_rod(P.HUB_X - P.PIN_IN, P.POD_X0 + P.PIN_OUT, HINGE, P.PIN_D / 2)


# ------------------------------------------------------------------------------------------------- wedge plates
def wedge_plate(side):
    """Screwed wear plate on the pod's wedge. Ahead of the pod it is solid down to toe level, and the back of that toe
    block bears on the pod's nose, so a hit on the toe goes into the pod and does not bend the plate."""
    t, back, nose, low = P.PLATE_T, P.GAP / 2, P.NOSE_Y, P.TIP_Z0
    p = prism([(back, P.wedge_z(back)), (P.TOE_Y, P.TIP_Z1), (P.TOE_Y, low), (nose, low), (nose, P.wedge_z(nose, t)), (back, P.wedge_z(back, t))],
              P.PLATE_X0, P.PLATE_X1)
    p = csk_holes(p, [wedge_pt(x, y) for x, y in (*P.WEDGE_SCREWS, P.WEDGE_OPEN)], P.WEDGE_IN)
    return p if side > 0 else flip(p)


# ------------------------------------------------------------------------------------------------------- wheels
def wheel(side):
    """TPU wheel with fine ribbed tread and three marks on the outer face, D-bore on the 3 mm shaft."""
    r, h = P.WHEEL_D / 2, P.WHEEL_W / 2
    sk = bd.Circle(r) - bd.PolarLocations(r, P.TEETH) * bd.Rectangle(2 * P.TOOTH_D, P.TOOTH_GAP)
    solid = bd.Pos(-h, 0, 0) * bd.extrude(bd.Plane.YZ * sk, amount=P.WHEEL_W) - P.MOTOR.d_bore(-h - 1, P.HUB_DEPTH - h, 0, 0, -P.SHAFT_FIT)
    marks = bd.extrude(bd.Plane.YZ * (bd.Sketch() + bd.PolarLocations(P.FACE_CUT_PCR, 3, 90) * bd.Circle(P.FACE_CUT_R)), amount=P.FACE_CUT)
    solid = bd.Pos(P.WHEEL_X, P.WHEEL_Y, P.AXLE_Z) * (solid - bd.Pos(h - P.FACE_CUT, 0, 0) * marks)
    return solid if side > 0 else flip(solid)


# Parts that lie flat in a tilted frame are handed to the spec in that frame (so they print flat).
TILT = {"wedge_r": -P.WEDGE_DEG, "wedge_l": -P.WEDGE_DEG, "cover": -P.TAIL_DEG}


def local(name):
    """The part in its own print frame; the spec turns it back by TILT about X."""
    return bd.Rot(-TILT.get(name, 0.0), 0, 0) * PARTS[name]()


PARTS = {
    "tub": tub, "cover": cover, "lifter": lifter, "hinge_pin": hinge_pin,
    "lid_r": lambda: lid(1), "lid_l": lambda: lid(-1), "wedge_r": lambda: wedge_plate(1), "wedge_l": lambda: wedge_plate(-1),
    "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1),
}
