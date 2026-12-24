"""Runtime Exception parts, one function per made part, in world coordinates at rest (wheels: axle frame).
The tub and the clear plate come from robot.cad.chassis with this robot's open nose bay, hinge lugs and guard blocks."""
import math

import build123d as bd

from robot.cad.parts_lib import both, mirrored, one, plan_profile as slab, rod_x, rod_y, rod_z, side_profile, span, Tyre
from robot.cad.bay import Face
from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Plan, Post, ServoSeat, Shell, Stop
from robot.cad.chassis.fittings import swept_up
from robot.cad.rounding import along, round_inside, soften_chains

from . import params as P

YZ = bd.Plane.YZ


# ------------------------------------------------------------------------------------------------ helpers
def halves(points):
    """Close a right-half outline (front to rear) with its mirror image."""
    return points + [(-x, y) for x, y in reversed(points)]


# ------------------------------------------------------------------------------------------------ slope frame
def slope_plane(depth=0.0):
    """Origin on the plough's top edge, X across, Z down the slope, Y into the robot."""
    o = (0, P.FRONT_Y - P.NY * depth, P.FRONT_Z - P.NZ * depth)
    return bd.Plane(origin=o, x_dir=(1, 0, 0), z_dir=(0, P.SY, P.SZ))


def slope_point(s, depth):
    return P.FRONT_Y + P.SY * s - P.NY * depth, P.FRONT_Z + P.SZ * s - P.NZ * depth


def slope_hole(r, depth0, depth1, x):
    """Bore square to the slope at the front screw line."""
    a, b = slope_point(P.FRONT_SCREW_S, depth0), slope_point(P.FRONT_SCREW_S, depth1)
    mid = (x, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return bd.Plane(origin=mid, z_dir=(0, P.NY, P.NZ)) * bd.Cylinder(r, depth1 - depth0)


def front_holes(r, depth0, depth1):
    out = None
    for x in P.FRONT_SCREW_X:
        for s in (1, -1):
            h = slope_hole(r, depth0, depth1, s * x)
            out = h if out is None else out + h
    return out


# ------------------------------------------------------------------------------------------------ tub
def nose_bead():
    """Round stiffener on the low front edge."""
    return rod_x(P.WALL, -P.NOSE_X, P.NOSE_X, P.NOSE_Y - P.WALL, P.BELLY_Z + P.WALL)


def post(x0, x1, y0, y1, top):
    """Rib or post standing on the floor."""
    return span(x0, x1, y0, y1, P.DECK_Z - P.ROOT, top)


def hinge_lugs():
    """On the floor and against the front wall, one each side of the arm."""
    z0, back, r = P.DECK_Z - P.ROOT, P.FRONT_WALL - P.ROOT, P.BARREL_R
    side = [(back, z0), (P.PIVOT_Y + r + P.WALL, z0), (P.PIVOT_Y + r, P.PIVOT_Z), (P.PIVOT_Y + r / 2, P.PIVOT_Z + r), (back, P.PIVOT_Z + P.LUG_TOP)]
    return both(side_profile(side, P.LUG_X0, P.LUG_X1))


def in_front_wall():
    """Inner face of the wall behind the hinge."""
    return P.FRONT_WALL - P.WALL


def gearbox_zone():
    """(x0, x1, y0, y1) of the clearance box round the right gearbox."""
    x1 = P.MOTOR_X + P.MOT.face
    return x1 - P.GEARBOX_L - P.SNUG, x1 + P.SNUG, P.MOTOR_Y0 - P.SNUG, P.MOTOR_Y1 + P.SNUG


class ShoulderSeat(MotorSeat):
    """A seat whose rear saddle closes round the can: the square shoulders of the gearbox stand against it."""

    def cuts(self, outside, top):
        x0, x1, y0, y1 = gearbox_zone()
        z, slot, can = self.z, self.slot_half, self.motor.width / 2 + self.gap
        wall = x0 - P.WALL - 1
        return [span(x0, x1, y0, y1, self.body.lo[2] - self.under, top),
                rod_x(can, wall, x0 + 1, self.y, z), span(wall, x0 + 1, self.y - can, self.y + can, z, top),
                rod_x(slot, x1 - 1, outside + 1, self.y, z), span(x1 - 1, outside + 1, self.y - slot, self.y + slot, z, top)]


class WindowChassis(Chassis):
    """The motors stand up through windows in the plate, under straps of their own: only what is below the plate has to fit."""

    def boxes(self):
        lid, motors = self.lid_plate.bottom, tuple(m.name for m in self.motors)
        return {n: b.with_coord(Face(2, 1), min(b.hi[2], lid)) if n.startswith(motors) else b for n, b in super().boxes().items()}


def motor_seat():
    x0, x1, _, _ = gearbox_zone()
    return ShoulderSeat("motor", P.MOT, P.MOTOR_X, P.AXLE_Y, P.AXLE_Z, ((x0 - P.WALL, x0 + P.WALL), (x1 - P.WALL, x1)), P.WALL, P.SNUG,
                        P.SNUG, slot_gap=P.FIT, grip=P.PLATE_Z0 - P.AXLE_Z + P.MOT.height / 2, under=P.LIFT)


def gearbox_walls():
    """Close the seat between its two saddles, and fill the rear one up: its bore is then cut to the round can."""
    x0, x1, y0, y1 = gearbox_zone()
    sides = (y0 - P.WALL, y0), (y1, y1 + P.WALL)
    return [both(post(x0 - P.WALL, x0, y0 - P.WALL, y1 + P.WALL, P.PLATE_Z0)), *(both(post(x0, x1, *ys, P.PLATE_Z0)) for ys in sides)]


def servo_seat():
    return ServoSeat("servo", P.SERVO_BOX, (P.SERVO_X, P.SERVO_Y, P.SERVO_Z), (P.POST_T, P.POST_T), P.SERVO_W, P.SNUG, P.SERVO_LIFT)


def servo_post_roots():
    """The rear posts of the servo run back to the motor's seat and to the front edge of the board, which they stop."""
    seat = servo_seat()
    ear, back = seat.boxes()["servo ear low"], seat.body.lo[1] - P.SNUG
    x0, x1 = ear.lo[0] - P.SNUG, ear.hi[0] + P.SNUG
    return [post(x0 - P.POST_T, x0, P.MOTOR_Y1 + P.SNUG, back, seat.body.hi[2]), post(x1, x1 + P.POST_T, P.SW_BLOCK_Y0, back, seat.body.hi[2])]


BATTERY = P.BAT_PACK.at(P.BAT_X, P.BAT_Y, P.DECK_Z + P.LIFT)
RECEIVER = P.RX_PACK.at(P.ESC_X, P.ESC_Y, P.DECK_Z + P.LIFT)


def battery_stops():
    """Left wall up to the plate (nothing sees the pack past it), right stop, front stops; the switch block is the rear stop."""
    half, side = P.BAT_W / 2 + P.SNUG, P.BAT_W / 6
    front = in_front_wall() + P.ROOT - BATTERY.hi[1] - P.SNUG
    ribs = P.BAT_L / 4 - P.SNUG, P.BAT_L * 2 / 3 + P.SNUG           # from the left end of the pack
    return (Stop(-1, half, P.WALL, P.PLATE_Z0 - BATTERY.lo[2], P.SNUG), Stop(1, side, P.WALL, P.BAT_H / 2, P.SNUG, side - half),
            *(Stop(1, P.WALL / 2, front, P.BAT_H / 2, P.SNUG, x - P.BAT_L / 2, axis=1) for x in ribs))


def receiver_stops():
    """Side stops grown out of the rear wall, which is the back stop; they end under the motors."""
    half = (P.ESC_Y - P.TUB_REAR) / 2
    up = P.AXLE_Z - P.MOT.height / 2 - P.SNUG - P.EPS - RECEIVER.lo[2]
    return tuple(Stop(end, half, P.WALL, up, P.SNUG, -half) for end in (-1, 1))


def kept():
    """Right-hand rectangles of the plan that stay solid up to the plate: guard blocks and the column of the strap's screw."""
    _, _, y0, y1 = gearbox_zone()
    return [(P.TUB_HW - P.SIDE_BLOCK, P.TUB_HW, P.WELL_Y, P.GUARD_SIDE[0] + P.BOSS_R + P.WALL),
            (P.GUARD_REAR[0] - P.BOSS_R, P.WAIST_HW, P.TUB_REAR, y0), (P.CAP_SCREW_X - P.CAP_COL, P.WAIST_HW, y1, P.WELL_Y + P.WALL)]


PLAN = Plan(((P.WAIST_HW, P.TUB_REAR, 0), (P.WAIST_HW, P.WELL_Y, 0), (P.TUB_HW, P.WELL_Y, 0), (P.TUB_HW, P.SHOULDER_Y, 0),
             (P.NOSE_X, P.NOSE_Y, 0)))
PLATE_Y1 = P.FRONT_WALL - P.CUT_GAP
PLATE_PLAN = Plan(((P.WAIST_HW, P.TUB_REAR, 0), (P.WAIST_HW, P.WELL_Y, 0), (P.TUB_HW - P.FIT, P.WELL_Y, 0),
                   (P.TUB_HW - P.FIT, P.SHOULDER_Y - P.CUT_GAP, 0), (P.chamfer_x(PLATE_Y1, P.CUT_GAP), PLATE_Y1, 0)))
CHASSIS = WindowChassis(
    # `round_inside` rounds the finished tub, so the plan leaves its corners square; everything ahead of the front wall stays solid
    Shell(PLAN, P.WALL, P.BELLY_Z, P.DECK_Z, P.PLATE_Z0,
          posts=tuple(Post(s * x, y, P.BOSS_R, min_gap=-P.BOSS_R) for x, y in P.PLATE_SCREWS[:1] for s in (1, -1)),
          keep=((-P.TUB_HW, P.TUB_HW, in_front_wall(), P.NOSE_Y), *kept(), *((-b, -a, c, d) for a, b, c, d in kept())),
          corner_r=0.0, notch_r=0.0),
    Lid(PLATE_PLAN, P.PLATE_Z0, P.PLATE_Z1),
    motors=(motor_seat(),),
    bays=(servo_seat(), Cradle("battery", BATTERY, (), stops=battery_stops()), Cradle("receiver", RECEIVER, (), stops=receiver_stops())),
    loose=P.BAT_PACK.leads("battery", BATTERY),
)


def outside():
    """The hull with its nose bay, which is open to the front, its bead and the hinge lugs."""
    bay = span(-P.LUG_X1, P.LUG_X1, P.FRONT_WALL, P.NOSE_Y + 1, P.DECK_Z, P.PLATE_Z0 + 1)
    return one(CHASSIS.shell.block() - bay + nose_bead() + hinge_lugs())


def screw_bores():
    top, y, z = P.PLATE_Z0 + 1, *P.GUARD_SIDE
    out = [rod_z(P.INSERT_R, P.PLATE_Z0 - deep, top, *at)
           for spots, deep in ((P.PLATE_SCREWS, P.INSERT_BORE), (P.CAP_SCREWS, P.CAP_BORE)) for at in spots]
    out.append(rod_x(P.INSERT_R, P.TUB_HW - P.INSERT_BORE, P.TUB_HW + 1, y, z))
    x, z = P.GUARD_REAR
    out.append(rod_y(P.INSERT_R, P.TUB_REAR - 1, P.TUB_REAR + P.INSERT_BORE, x, z))
    return [both(b) for b in out]


def switch_block():
    """The switch drops onto this from inside, its lever hangs in the slot."""
    x0, x1 = P.SW_X - P.SW_FLANGE_L / 2 - P.SW_MARGIN, P.SW_X + P.SW_FLANGE_L / 2 + P.SW_MARGIN + P.ROOT
    (l, w), z0 = P.SW_SLOT, P.BELLY_Z - 1
    cuts = [span(P.SW_X - l / 2, P.SW_X + l / 2, P.SW_Y - w / 2, P.SW_Y + w / 2, z0, P.SW_SEAT + 1)]
    for s in (1, -1):
        cuts.append(rod_z(P.INSERT_R, z0, P.SW_SEAT + 1, P.SW_X + s * P.SW_HOLE, P.SW_Y))
    return post(x0, x1, P.SW_BLOCK_Y0, P.SW_BLOCK_Y1, P.SW_SEAT), cuts


def plough_room(gap=P.CUT_GAP):
    """Everything outside the plough's inner skin moved in by `gap`."""
    pl, big = slope_plane(P.PLOUGH_T + gap), P.FAR
    face = bd.Pos(0, -big / 2, 0) * bd.Box(2 * big, big, 2 * big)
    return pl * face + both(pl * bd.Pos(P.FOLD_X, 0, 0) * bd.Rot(0, 0, P.FOLD_DEG) * face)


def fin_window():
    """The lever fin crosses the front wall here."""
    g = P.FIN_WINDOW
    return span(P.LEVER_X0 - g, P.LEVER_X1 + g, P.FRONT_WALL - 2 * P.WALL, P.FRONT_WALL + 1, P.LEVER_Z - g, P.PLATE_Z0 + 1)


def tub():
    block, slots = switch_block()
    room = [swept_up(b, P.PLATE_Z0 + 1, P.SNUG, P.LIFT) for b in (BATTERY, RECEIVER)]     # the screw columns give way to them
    pin = rod_x(P.PIN_R + P.EPS / 2, -P.LUG_X1 - P.EPS, P.TUB_HW, P.PIVOT_Y, P.PIVOT_Z)
    body = CHASSIS.tub([block, *gearbox_walls(), *servo_post_roots()], [*screw_bores(), *room, *slots, pin, fin_window(), plough_room()], outside())
    return one(round_inside(body, P.ROOT_R, r_along=P.BLEND, axis="Z"))


# ------------------------------------------------------------------------------------------------ clear plate, caps, guard
def plate():
    """Clear cover: open over the lever slot, the motors and the wheels."""
    z0, z1 = P.PLATE_Z0 - 1, P.PLATE_Z1 + 1
    windows = [span(P.LEVER_X0 - P.RUN, P.LEVER_X1 + P.RUN, P.ESC_Y + P.ESC_W / 2, P.NOSE_Y, z0, z1),
               both(span(P.MOTOR_X + P.MOT.back - P.CUT_GAP, P.TUB_HW, P.MOTOR_Y0 - P.CUT_GAP, P.MOTOR_Y1 + P.CUT_GAP, z0, z1))]
    holes = [both(rod_z(P.M2_CLEAR / 2, z0, z1, x, y)) for x, y in P.PLATE_SCREWS + P.CAP_SCREWS]
    return CHASSIS.lid(cuts=holes, finish=lambda body: soften_chains(one(body - windows), P.BLEND, along("Z")))


def hold_down(x, y, size, below):
    """Soft block between a part's top face and the plate."""
    z0, z1 = below + P.EPS, P.PLATE_Z0
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Box(*size, z1 - z0)


def bat_pad():
    return hold_down(P.BAT_X, P.BAT_Y, P.BAT_PAD, P.BAT_Z + P.BAT_H / 2)


def esc_pad():
    return hold_down(P.ESC_X, P.ESC_PAD_Y, P.ESC_PAD, P.ESC_Z + P.ESC_H / 2)


def cap_r():
    """Printed strap that holds a gearbox down; its two screws also hold the clear plate."""
    z, t = P.PLATE_Z1, P.CAP_T
    top, half = P.MOTOR_TOP + P.CAP_GAP, P.MOT.width / 2 + P.CAP_GAP
    ya, yb = P.CAP_SCREW_YR - P.CAP_EAR, P.CAP_SCREW_YF + P.CAP_EAR
    a, b = P.AXLE_Y - half, P.AXLE_Y + half
    body = side_profile([(ya, z), (a, z), (a, top), (b, top), (b, z), (yb, z), (yb, z + t), (b + t, z + t), (b + t, top + t),
                         (a - t, top + t), (a - t, z + t), (ya, z + t)], P.CAP_X0, P.CAP_X1)
    for x, y in P.CAP_SCREWS:
        body -= rod_z(P.M2_CLEAR / 2, z - 1, z + P.REACH, x, y)
    return one(soften_chains(one(body), P.ROOT_R, along("X")))


def guard():
    """Clear strip bent round the rear: outboard of both wheels and across the back."""
    w, r = P.BODY_HW, P.GUARD_BEND
    y0, y1, t = P.REAR_Y, P.GUARD_Y1, P.GUARD_T
    outer = bd.make_face(bd.FilletPolyline((-w, y1), (-w, y0), (w, y0), (w, y1), radius=r + t, close=False).edges() + [bd.Line((w, y1), (-w, y1))])
    inner = bd.make_face(bd.FilletPolyline((-w + t, y1), (-w + t, y0 + t), (w - t, y0 + t), (w - t, y1), radius=r, close=False).edges()
                         + [bd.Line((w - t, y1), (-w + t, y1))])
    body = bd.Pos(0, 0, P.GUARD_Z0) * bd.extrude(outer - inner, P.GUARD_Z1 - P.GUARD_Z0)
    gy, gz = P.GUARD_SIDE
    body -= both(rod_x(P.M2_CLEAR / 2, w - 2 * t, w + 1, gy, gz))
    gx, gz = P.GUARD_REAR
    body -= both(rod_y(P.M2_CLEAR / 2, y0 - 1, y0 + 2, gx, gz))
    return one(body)


# ------------------------------------------------------------------------------------------------ flipper arm
def arm():
    """Two rails with raised tails, sloped front pads, hinge barrel and the lever fin, one print."""
    top = P.PLOUGH_T
    low = top + P.PAD_T
    a, b, c = slope_point(0, top), slope_point(P.PAD_LEN, top), slope_point(P.PAD_LEN, low)
    neck, waist = P.FRONT_WALL + P.RUN, P.PIVOT_Z + P.BARREL_R / 2
    py, pz, r = P.PIVOT_Y, P.PIVOT_Z, P.BARREL_R
    outline = [(P.TAIL_Y, P.RAIL_Z0), (P.TAIL_Y, P.TAIL_TOP), (P.TAIL_Y + P.TAIL_FLAT, P.TAIL_TOP), (P.RAIL_KINK, P.RAIL_TOP),
               (P.RAIL_FRONT, P.RAIL_TOP), a, b, c, (py + r, pz), (py, pz), (neck, waist), (neck, P.RAIL_Z0)]
    rail = side_profile(outline, P.RAIL_X0, P.RAIL_X1)
    rail -= span(0, P.RAIL_X1 + 1, P.MOTOR_Y0 - P.RUN, P.MOTOR_Y1 + P.RUN, P.PLATE_Z0, P.MOTOR_TOP + P.FIT)
    for y in P.SHEET_ROW_Y:
        rail -= rod_z(P.INSERT_R, P.RAIL_Z0 - 1, P.RAIL_TOP + 1, P.SHEET_ROW_X, y)
    d0, d1 = slope_point(P.WEB_S, top), slope_point(P.WEB_S, low)
    web = side_profile([d0, b, c, (py + r, pz), (py, pz), (neck, waist), d1], -P.RAIL_X0 - P.ROOT, P.RAIL_X0 + P.ROOT)
    fin = side_profile([(P.LEVER_REAR, P.LEVER_Z), (P.LEVER_REAR, P.FIN_TOP), (P.RAIL_FRONT, P.FIN_TOP), d0, (py, pz), (neck, waist),
                        (neck, P.LEVER_Z)], P.LEVER_X0 - P.ROOT, P.LEVER_X1)
    body = both(rail) + web + fin + rod_x(r, -P.RAIL_X1, P.RAIL_X1, py, pz)
    body = one(body - rod_x(P.PIN_R + P.EPS, -P.RAIL_X1 - 1, P.RAIL_X1 + 1, py, pz))
    return one(round_inside(one(body - front_holes(P.INSERT_R, 0, top + P.INSERT_BORE)), P.ROOT_R, r_along=P.BLEND, axis="X"))


def hinge_pin():
    return rod_x(P.PIN_R, -P.LUG_X1, P.LUG_X1, P.PIVOT_Y, P.PIVOT_Z)


def horn():
    """Servo horn: hub on the spline, arm with a round end that slides under the lever fin."""
    a = math.radians(P.HORN_REST)
    ty, tz = P.SHAFT_Y - P.HORN_R * math.cos(a), P.SERVO_Z + P.HORN_R * math.sin(a)
    hub = rod_x(P.HORN_HUB_R, P.HORN_X0, P.HORN_X1, P.SHAFT_Y, P.SERVO_Z)
    x0 = P.LEVER_X0
    tip = rod_x(P.HORN_ROLL, x0, P.HORN_X1, ty, tz)
    n = (math.sin(a), math.cos(a))
    w0, w1 = P.HORN_HUB_R - P.FIT, P.HORN_ROLL
    web = side_profile([(P.SHAFT_Y + n[0] * w0, P.SERVO_Z + n[1] * w0), (ty + n[0] * w1, tz + n[1] * w1),
                        (ty - n[0] * w1, tz - n[1] * w1), (P.SHAFT_Y - n[0] * w0, P.SERVO_Z - n[1] * w0)], x0, P.HORN_X1)
    return one(hub + tip + web)


# ------------------------------------------------------------------------------------------------ plough, forks, top sheet
def plough_section(t):
    """Region behind the outer (t = 0) or inner (t = thickness) skin, across the slope."""
    a = math.radians(P.FOLD_DEG)
    x = P.FOLD_X - t * math.tan(a / 2)
    far, r = P.FAR, P.BEND_R + P.PLOUGH_T - t
    pts = [(-x - far * math.cos(a), t + far * math.sin(a)), (-x, t), (x, t), (x + far * math.cos(a), t + far * math.sin(a))]
    top = bd.FilletPolyline(*pts, radius=r, close=False)
    return bd.make_face(list(top.edges()) + [bd.Line(pts[-1], pts[0])])


def plough():
    """One titanium sheet: centre face and two folded side faces."""
    a = math.radians(P.FOLD_DEG)
    tang = (P.BEND_R + P.PLOUGH_T) * math.tan(a / 2)
    pl, length = slope_plane(), P.PLOUGH_LEN
    sheet = pl * bd.extrude(plough_section(0) - plough_section(P.PLOUGH_T), length)
    # side faces: trimmed square to their own skin
    side = pl * bd.Pos(P.FOLD_X, 0, 0) * bd.Rot(0, 0, P.FOLD_DEG) * bd.Rot(90, 0, 0)     # local x outward, y down the slope
    keep = bd.make_face(bd.Polyline((-1, 0), (P.SIDE_LEN, 0), (P.SIDE_LEN, P.SIDE_EDGE), (tang, length), (-1, length), close=True))
    waste = bd.Pos(tang + P.FAR / 2, length / 2) * bd.Rectangle(P.FAR, 2 * P.FAR)
    cut = side * bd.extrude(waste - keep, P.REACH, both=True)
    sheet -= both(cut)
    sheet -= front_holes(P.M2_CLEAR / 2, -1, P.PLOUGH_T + 1)
    return one(sheet)


def fork_r():
    """Clear strip on the same two screws as the plough."""
    body = slope_plane() * span(P.FORK_X0, P.FORK_X1, P.PLOUGH_T - P.FORK_T, P.PLOUGH_T, 0, P.FORK_LEN)
    for x in P.FRONT_SCREW_X:
        body -= slope_hole(P.M2_CLEAR / 2, -P.FORK_T, P.PLOUGH_T + 1, x)
    return one(body)


def top_sheet():
    out = halves([(P.SHEET_FRONT_X, P.SHEET_FRONT_Y), (P.SHEET_WING_X, P.SHEET_WING_Y), (P.SHEET_WING_X, P.SHEET_NOTCH_Y),
                  (P.SHEET_HW, P.SHEET_NOTCH_Y), (P.SHEET_HW, P.SHEET_REAR)])
    body = slab(out, P.RAIL_TOP, P.RAIL_TOP + P.SHEET_T)
    for y in P.SHEET_ROW_Y:
        body -= both(rod_z(P.M2_CLEAR / 2, P.RAIL_TOP - 1, P.RAIL_TOP + 2, P.SHEET_ROW_X, y))
    return one(soften_chains(one(body), P.BLEND, along("Z")))


# ------------------------------------------------------------------------------------------------ wheels (axle frame)
def hub_r():
    """Printed ring hub, web on the motor side, D bore pressed on the shaft."""
    half = P.WHEEL_W / 2
    body = rod_x(P.HUB_R, -half, half) - rod_x(P.HUB_R - P.RIM_T, -half + P.WEB_T, half + 1)
    body += rod_x(P.HUB_BOSS_R, -half, half - 1.0)
    return one(body - P.MOT.d_bore(-half - 1, half + 1, 0, 0))


def tyre():
    return Tyre(P.WHEEL_R, P.WHEEL_W, P.HUB_R, edge_r=P.TYRE_EDGE).build()


PARTS = {"tub": tub, "plate": plate, "cap_r": cap_r, "cap_l": lambda: one(mirrored(cap_r())), "guard": guard, "bat_pad": bat_pad, "esc_pad": esc_pad, "arm": arm,
         "hinge_pin": hinge_pin, "horn": horn, "plough": plough, "fork_r": fork_r, "fork_l": lambda: one(mirrored(fork_r())),
         "top_sheet": top_sheet, "hub_r": hub_r, "hub_l": lambda: one(mirrored(hub_r())), "tyre": tyre}
