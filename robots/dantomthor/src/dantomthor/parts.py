"""DanTomThor parts, one function per made part, in world coordinates at rest (wheels: axle frame)."""
import math

import build123d as bd

from robot.cad import gears, rounding
from robot.cad.bay import Box3
from robot.cad.chassis import Chassis, Lid, Rails, Shell
from robot.cad.chassis.fittings import Placed
from robot.cad.parts_lib import both, mirror_of as mirrored, one, rod_x, rod_z, side_profile, span, Tyre

from . import body as B
from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def csk_from_below(x, y, clear, head_d, grip):
    """Clearance hole and flush 90 degree countersink in the underside of the base."""
    r, k = head_d / 2, (head_d - clear) / 2
    cone = bd.Pos(x, y, P.BELLY_Z + k / 2) * bd.Cone(r, r - k, k)
    return rod_z(clear / 2, P.BELLY_Z - P.EPS, P.BELLY_Z + grip + P.EPS, x, y) + cone


def blend(part, where=None):
    """Round every inside corner; edges the kernel refuses together are tried in halves."""
    return rounding.soften_strict(one(part), P.BLEND, where)


def on_floor(x0, x1, y0, y1, z1):
    return span(x0, x1, y0, y1, P.DECK_Z - P.EPS, z1)


# ------------------------------------------------------------------------------------------------ base
def bulkhead():
    """Right side: wall the gearbox is screwed to; the floor stays clear of the motor."""
    return on_floor(P.BULK_X, P.BULK_X + P.BULK_T, P.AXLE_Y - P.BULK_HW, P.AXLE_Y + P.BULK_HW, P.BULK_TOP)


def shaft_slot():
    """U-slot open at the top, narrowing outwards: the motor drops in with its shaft and the round step of its gearbox."""
    def outline(r):
        return disc(r, P.AXLE_Y, P.AXLE_Z) + panel(P.AXLE_Y - r, P.AXLE_Y + r, P.AXLE_Z, P.BULK_TOP + P.RUN)

    wide, narrow = P.MOTOR.collar_r + P.POCKET, P.MOTOR.shaft_r + P.POCKET
    return bd.loft([bd.Plane.YZ.offset(x) * outline(r).faces()[0] for x, r in ((P.BULK_X, wide), (P.BULK_X + P.BULK_T, narrow))], ruled=True)


def bulkhead_holes():
    x0, x1 = P.BULK_X - P.EPS, P.BULK_X + P.BULK_T
    out = shaft_slot()
    k = (P.CSK_M16 - P.M16_CLEAR) / 2
    for y in (P.AXLE_Y + P.FACE_SCREW, P.AXLE_Y - P.FACE_SCREW):
        out += rod_x(P.M16_CLEAR / 2, x0, x1 + P.EPS, y, P.AXLE_Z)
        out += bd.Pos(x1 - k / 2, y, P.AXLE_Z) * bd.Rot(0, 90, 0) * bd.Cone(P.CSK_M16 / 2 - k, P.CSK_M16 / 2, k)
    return out


def wheel_slot():
    """The wheel's bay is open to the side: the shell's skirt closes it."""
    return span(P.BULK_X + P.BULK_T, B.BIG, P.AXLE_Y - P.SKIRT_HY, P.AXLE_Y + P.SKIRT_HY, 0, B.BIG)


# ------------------------------------------------------------------------------------------------ hammer mount
def plate(points):
    """Flat outline, drawn as (y, z) on XY and stood up by `slab_x`."""
    return bd.make_face(bd.Polyline(*points, close=True))


def panel(y0, y1, z0, z1):
    return plate([(y0, z0), (y1, z0), (y1, z1), (y0, z1)])


def disc(r, y, z):
    return bd.Pos(y, z) * bd.Circle(r)


def upright():
    """Outline that carries the hammer pin in its rounded top."""
    return panel(P.PIVOT_Y - P.POST_R, P.PIVOT_Y + P.POST_R, P.MOUNT_Z, P.PIVOT_Z) + disc(P.POST_R, P.PIVOT_Y, P.PIVOT_Z)


def cheek():
    """Outline of the servo plate, open below where the left motor sits."""
    hl, hw, hm = P.SERVO_CASE / 2 + P.POCKET, P.SERVO_W / 2 + P.POCKET, P.MOTOR_ROOM
    out = upright() + panel(P.CHEEK_Y0, P.CHEEK_Y1, P.MOUNT_Z, P.SERVO_AXIS_Z + hw + P.MOUNT_BEAM)
    out -= panel(P.SERVO_Y - hl, P.SERVO_Y + hl, P.SERVO_AXIS_Z - hw, P.SERVO_AXIS_Z + hw)
    return rounding.soften_plan(out - panel(P.AXLE_Y - hm, P.SERVO_Y + hl, 0, P.SERVO_AXIS_Z), P.BLEND)


def slab_x(outline, x0, x1):
    return bd.Plane.YZ.offset(x0) * bd.extrude(outline, x1 - x0)


def mount():
    """Grey hammer mount bolted to the base from below: right post, left plate with the servo's ears, foot plate; the pin runs through both."""
    x0, x1, hm, top = -P.CHEEK_OUT, -P.CHEEK_IN, P.MOTOR_ROOM, P.BELLY_Z + P.MOUNT_SCREW_L + P.RUN + P.CHIP
    x, y = P.MOUNT_SCREWS[-1]
    out = span(x0, P.POST_OUT, P.AXLE_Y - hm - 2 * P.POST_R, P.CHEEK_Y1, P.MOUNT_Z, P.MOUNT_Z + P.MOUNT_T)
    out -= span(-B.BIG, P.MOUNT_T - P.CHEEK_IN, P.AXLE_Y - hm, P.SERVO_Y + P.SERVO_CASE / 2 + P.POCKET, 0, B.BIG)
    out += slab_x(upright(), P.POST_IN, P.POST_OUT) + slab_x(cheek(), x0, x1)
    out += span(x - P.MOUNT_BOSS_R, P.POST_OUT, P.PIVOT_Y, P.CHEEK_Y1, P.MOUNT_Z, top)
    out = blend(out)
    for s in (1, -1):
        out -= rod_x(P.M2_TAP / 2, x0, x1, P.SERVO_Y + s * P.SERVO_HOLE, P.SERVO_AXIS_Z)
    for x, y in P.MOUNT_SCREWS:
        out -= rod_z(P.M25_TAP / 2, 0, P.BELLY_Z + P.MOUNT_SCREW_L + P.CHIP, x, y)
    return one(out - rod_x(P.PIN_R + P.PRESS, x0 + P.RUN, P.POST_OUT + P.EPS, P.PIVOT_Y, P.PIVOT_Z))


# ------------------------------------------------------------------------------------------------ base again
def switch_pod():
    """Block round the switch; it also closes the battery's right side and fills the corner beside the wheel bay."""
    hx, hy = P.SW_L / 2 + P.SW_ROOM + P.SW_WALL, P.SW_W / 2 + P.SW_ROOM + P.SW_WALL
    pod = span(P.BAT_X + P.BAT_L / 2 + P.POCKET, B.BIG, P.AXLE_Y + P.SKIRT_HY, P.SW_Y + hy, P.BELLY_Z, P.SW_SEAT + P.SWITCH_SCREW_L + P.CHIP + P.RUN)
    return pod & (B.base_block() + (B.hull(P.WALL + P.POCKET) & span(0, P.SW_X + hx, -B.BIG, B.BIG, 0, B.BIG)))


def switch_cut():
    """Flange seat open downwards, room for the case and pins open upwards; the lever slides sideways."""
    (hx, hy), (cx, cy) = (P.SW_L / 2 + P.SW_ROOM, P.SW_W / 2 + P.SW_ROOM), (P.SW_BODY_L / 2 + P.POCKET, P.SW_W / 2 + P.POCKET)
    x, y = P.SW_X, P.SW_Y
    out = span(x - hx, x + hx, y - hy, y + hy, 0, P.SW_SEAT) + span(x - cx, x + cx, y - cy, y + cy, 0, B.BIG)
    return out


def switch_holes():
    return both_ends(P.SW_X, P.SW_HOLE, lambda x: rod_z(P.M2_TAP / 2, 0, P.SW_SEAT + P.SWITCH_SCREW_L + P.CHIP, x, P.SW_Y))


def both_ends(c, d, fn):
    return fn(c - d) + fn(c + d)


def rear_corner(x, y, lean=0.0):
    """Solid corner round a rear screw: plan block from the screw out to the wall behind and beside it."""
    x0, y0 = x - P.COLUMN_R - P.RUN, y + P.COLUMN_R + P.WALL
    shift = y0 * math.tan(math.radians(lean))       # leaning, the block runs into the rear wall at a blunter angle
    return B.prism_z([(x0, y0), (B.BIG, y0), (B.BIG, 2 * y0 + P.STERN[1]), (x0 + shift + P.STERN[1] * shift / y0, 2 * y0 + P.STERN[1])], 0, B.BIG)


def chassis():
    """The tub as `robot.cad.chassis` data. The flat floor of the red shell's front pocket is its lid; the motors hang on bulkheads
    of the robot's own, so their room, with the way up out of it, is only kept free."""
    plan, low = B.base_plan(), P.DECK_Z + P.LIFT
    x, y = P.SHELL_SCREWS[1]
    x0, y0 = x - P.COLUMN_R - P.RUN, y + P.COLUMN_R + P.WALL
    corners = (x0, B.BIG, -B.BIG, y0), (-B.BIG, -x0, -B.BIG, y0)          # solid round the rear shell screws, out to the walls
    shell = Shell(plan, P.WALL, P.BELLY_Z, P.DECK_Z, P.SEAM_Z, keep=corners, corner_r=0, notch_r=0)      # `finish` rounds it
    walls = {"t": P.RIB, "up": P.LIFT + P.RIB_UP, "gap": P.POCKET, "share": 1 / 3}
    # the switch block and the tub's front wall close the battery's other sides, a rib to the rear wall the ESC's
    bays = (Rails("battery", P.BATTERY.at(P.BAT_X, P.BAT_Y, low), skip=("+x", "+y"), **walls),
            Rails("rx_esc", P.ESC.at(P.ESC_X, P.ESC_Y, low), skip=("-y",), **walls))
    right = Placed("motor", P.MOTOR, P.MOTOR_X, P.AXLE_Y, P.AXLE_Z).room
    left = Box3((-right.hi[0], *right.lo[1:]), (-right.lo[0], *right.hi[1:]))
    return Chassis(shell, Lid(plan, P.POCKET_Z - P.WALL, P.POCKET_Z), bays=bays, loose=(("motor_r", right), ("motor_l", left)))


def base():
    """Black tub: floor, low walls and bays from `chassis`; the robot's own scoop bed, motor bulkheads, patch under the hammer mount, switch pod."""
    third = (P.ESC_W / 2 + P.POCKET) / 3
    adds = [span(-P.BED_HW, P.BED_HW, P.SEAM_END_Y, P.BED_Y1, P.BELLY_Z, P.BED_Z) - outside_scoop(), both(bulkhead()), switch_pod(),
            on_floor(-P.CHEEK_OUT - P.RUN, P.ESC_X - P.ESC_W / 2 - P.POCKET, P.CHEEK_Y0 - P.RUN, P.BAT_Y - P.BAT_W / 2 - P.POCKET, P.MOUNT_Z),
            on_floor(P.ESC_X - third, P.ESC_X + third, P.STERN[1] + P.WALL / 2, P.ESC_Y - P.ESC_L / 2 - P.POCKET, P.DECK_Z + P.LIFT + P.RIB_UP)]
    front, (x, y) = P.SHELL_SCREWS
    cuts = [both(bulkhead_holes()), switch_holes(), both(csk_from_below(x, y, P.M25_CLEAR, P.CSK_M25, P.SEAM_Z - P.BELLY_Z))]
    cuts += [both(csk_from_below(*at, P.M25_CLEAR, P.CSK_M25, P.BED_T)) for at in (front, *P.SCOOP_SCREWS)]
    cuts += [csk_from_below(*at, P.M25_CLEAR, P.CSK_M25, P.MOUNT_Z - P.BELLY_Z) for at in P.MOUNT_SCREWS]
    # the switch sits in its pod from below, the wheels in bays that are open to the side
    return chassis().tub(adds, cuts, block=B.base_block(), finish=lambda body: blend(body - both(wheel_slot()) - switch_cut()))


# ------------------------------------------------------------------------------------------------ shell
def arm_slot():
    """Cut for the arm: slot through the towers, shallower at the rear wall, and the flat pocket in front."""
    y0, y1 = P.POCKET_Y0, P.TOWER_REAR[1] - B.BIG
    out = span(-P.SLOT_HW, P.SLOT_HW, y0, B.BIG, P.POCKET_Z, B.BIG)
    out += span(-P.SLOT_HW, P.SLOT_HW, y1, y0 + P.EPS, P.arm_point(-P.TOWER_REAR[1])[1] - P.ARM_HT - P.WALL, B.BIG)
    return out + span(-P.SLOT_HW, P.SLOT_HW, P.PIVOT_Y - 3 * P.POST_R, y0, P.POCKET_Z, B.BIG)


def slot_liner():
    """Walls down both sides of the arm slot and a floor under the resting arm: nothing inside can be seen past them."""
    w, y1 = P.WALL, P.POCKET_Y0 + P.WALL
    out = both(span(P.SLOT_HW, P.SLOT_HW + w, -B.BIG, y1, P.LINER_Z, B.BIG))
    out += span(P.POST_OUT + P.GAP, P.SLOT_HW + w, -B.BIG, y1, P.LINER_Z, P.POCKET_Z)     # covers the right motor's leads
    out += span(-P.SLOT_HW - w, P.SLOT_HW + w, -B.BIG, P.LINER_Y, P.POCKET_Z - w, P.POCKET_Z)
    return out + span(-P.SLOT_HW, P.SLOT_HW + w, P.LINER_Y - w, P.LINER_Y, P.LINER_Z, P.POCKET_Z)


def mount_room():
    """What the shell leaves free round the servo plate, its rounded top and the gear."""
    x0, x1 = -P.CHEEK_OUT - P.GAP, P.GAP - P.CHEEK_IN
    top = P.SERVO_AXIS_Z + P.SERVO_W / 2 + P.MOUNT_BEAM + P.RUN
    out = span(x0, x1, P.CHEEK_Y0 - P.GAP, P.CHEEK_Y1 + P.GAP, 0, top)
    out = out.solids()[0].fillet(P.BLEND, out.edges().filter_by(bd.Axis.Z))
    r = P.POST_R + P.GAP
    out += rod_x(r, x0, x1, P.PIVOT_Y, P.PIVOT_Z) + span(x0, x1, P.PIVOT_Y - r, P.PIVOT_Y + r, 0, P.PIVOT_Z)
    return out + span(-P.CHEEK_IN, P.GEAR_X1 + P.GAP, P.PIVOT_Y, P.PIVOT_Y + P.GEAR_R + P.RUN, 0, P.PIVOT_Z)


def servo_room():
    """Lets the servo's outer corners into the skin a little."""
    hy, hz = P.SERVO_CASE / 2 + P.POCKET, P.SERVO_W / 2 + P.POCKET
    return span(P.SERVO_X - P.SERVO_TOP_Z - P.POCKET, -P.CHEEK_OUT, P.SERVO_Y - hy, P.SERVO_Y + hy, P.SERVO_AXIS_Z - hz, P.SERVO_AXIS_Z + hz)


def hold_downs():
    """Ribs that stop just over the battery and the ESC."""
    bat = span(-P.BAT_L / 4, P.BAT_L / 4, P.BAT_Y - P.RIB / 2, P.BAT_Y + P.RIB / 2, P.BAT_Z + P.BAT_H / 2 + P.FIT, P.POCKET_Z - P.FIT)
    return bat + span(P.SLOT_HW, P.ESC_X, P.ESC_Y - P.RIB / 2, P.ESC_Y + P.RIB / 2, P.ESC_Z + P.ESC_H / 2 + P.FIT, P.POCKET_Z)


def blunt(plane, floor):
    """Cut that turns the knife edge between a sloped face and the surface it stands on into a square one, TOE_T high."""
    (n, d), (up, level) = plane, floor
    n, up = bd.Vector(*n), bd.Vector(*up)
    side = n - up * n.dot(up)
    return B.half_space((tuple(side.normalized()), (d - n.dot(up) * (level + P.TOE_T)) / side.length))


def level_at(z):
    return (0.0, 0.0, 1.0), z


def seam_slope():
    """Plane of the sloping stretch of the seam, facing up."""
    n, d = B.level((0.0, P.HIP[1], P.SEAM_Z), (0.0, P.SEAM_END_Y, P.BED_Z))
    up = math.copysign(1, n[2])
    return tuple(up * c for c in n), up * d


def loaded(edge):
    """Where a notch in the shell matters: round the screws, along the arm slot, at the seam. Other creases of the thin skin stay."""
    p, z, reach = edge @ 0.5, edge.bounding_box().min.Z, P.COLUMN_R + 2 * P.WALL
    x, y = abs(p.X), p.Y
    bolted = any(math.hypot(x - sx, y - sy) < reach and z < P.BELLY_Z + length + P.WALL for (sx, sy), length in zip(P.SHELL_SCREWS, P.SHELL_SCREW_LS))
    return bolted or x < P.CHEEK_OUT + P.WALL or z < P.SEAM_Z + 2 * P.WALL


def shell():
    """Red faceted cover: 1.5 mm skin, lined arm slot, pocket in front of the arm, screw columns, hold-down ribs."""
    outer, w = B.hull(), P.WALL
    room = B.hull(w) - span(-P.SLOT_HW - w, P.SLOT_HW + w, P.POCKET_Y0, B.BIG, P.POCKET_Z - w, B.BIG)
    skin = outer - room
    front, rear = P.SHELL_SCREWS
    skin += both(rod_z(P.COLUMN_R, 0, B.BIG, *front) + rear_corner(*rear, P.CORNER_LEAN)) & outer
    skin += (slot_liner() + hold_downs()) & (outer + B.base_block(w + P.POCKET))
    planes = B.hull_planes()
    skin -= servo_room()
    skin -= arm_slot() + mount_room() + blunt(planes["slope"], level_at(P.BED_Z))
    skin -= both(blunt(planes["fore"], level_at(P.BED_Z)) + blunt(planes["fore"], seam_slope()))
    skin = blend(skin, loaded)
    for (x, y), length in zip(P.SHELL_SCREWS, P.SHELL_SCREW_LS):
        skin -= both(rod_z(P.M25_TAP / 2, 0, P.BELLY_Z + length + P.CHIP, x, y))
    return one(skin)


def skirt():
    """Black panel beside the right wheel, one print with the shell: off with the shell, the wheels pull straight off."""
    half = P.SKIRT_HY - P.FIT
    side = span(P.WHEEL_OUT, B.BIG, P.AXLE_Y - half, P.AXLE_Y + half, 0, P.SEAM_Z)
    board = (B.base_block() - B.base_block(P.WALL, 0)) & side
    y1, up = P.AXLE_Y + half / 2, 2 * P.WALL
    tongue = side_profile([(P.AXLE_Y - half, P.SEAM_Z), (P.AXLE_Y - half, P.SEAM_Z + P.WALL), (y1 - up, P.SEAM_Z + P.WALL), (y1, P.SEAM_Z)], P.WHEEL_OUT, B.BIG)
    upward = bd.extrude(board.faces().sort_by(bd.Axis.Z)[-1], up)
    return one(board + (upward & tongue & B.hull()))


# ------------------------------------------------------------------------------------------------ scoop
def scoop_planes():
    face = B.level(P.SCOOP_TOP, P.TIP)
    wing = B.through(P.SCOOP_TOP, P.WING, P.TIP)
    return face, wing, ((-wing[0][0], *wing[0][1:]), wing[1])


def scoop_plan():
    right = [P.SCOOP_TOP[:2], P.WING[:2], (P.WING[0], P.WING_FOOT_Y), P.TIP[:2]]
    return [*right, *(B.flip(p) for p in reversed(right))]


def scoop_block(inset=0.0):
    """Wedge under the three sloped faces; with an inset, the room behind the skin, open at the rear and below."""
    plan = bd.make_face(bd.Polyline(*scoop_plan(), close=True))
    if inset:
        plan = bd.offset(plan, -inset, kind=bd.Kind.INTERSECTION)
        plan += bd.Pos(0, P.WING[1]) * bd.Rectangle(2 * (P.WING[0] - inset), 4 * P.WALL + P.EPS)
    block = bd.extrude(bd.Pos(0, 0, -P.EPS if inset else P.RIDE) * plan, B.BIG)
    for n, d in scoop_planes():
        block -= B.half_space((n, d - inset))
    return block - span(-B.BIG, B.BIG, -B.BIG, B.BIG, P.SCOOP_TOP[2] - P.SCOOP_FLAT, B.BIG)


def outside_scoop():
    """What the scoop bed must stay clear of."""
    return span(-B.BIG, B.BIG, P.WING[1], B.BIG, 0, B.BIG) - scoop_block(P.WALL + P.GAP)


def notch():
    """V notch in the scoop's upper edge, cut square to its face."""
    n, _ = scoop_planes()[0]
    fall = math.hypot(n[1], n[2]) / n[1]        # length along the face per mm of height
    face = bd.Plane(origin=(0, *P.SCOOP_TOP[1:]), x_dir=(-1, 0, 0), z_dir=tuple(n))
    low, high = (P.NOTCH_Z - P.SCOOP_TOP[2]) * fall, B.BIG
    right = [(P.NOTCH_LOW, low), (P.NOTCH_TOP, 0.0), (P.NOTCH_TOP, high)]
    return bd.extrude(face * bd.make_face(bd.Polyline(*right, *(B.flip(p) for p in reversed(right)), close=True)), 2 * P.RUN + P.WALL, both=True)


def scoop_nose():
    """Solid front of the scoop: it sits on the bed's front edge and fills the toe in front of it, so a hit bends no thin skin."""
    y0 = P.BED_Y1 - P.NOSE_LAP
    return span(-B.BIG, B.BIG, y0, B.BIG, P.BED_Z, B.BIG) + span(-B.BIG, B.BIG, P.BED_Y1 + P.GAP, B.BIG, 0, B.BIG)


def scoop_body():
    solid = scoop_block()
    skin = solid - scoop_block(P.WALL) + (scoop_nose() & solid)
    for x, y in P.SCOOP_SCREWS:
        skin += both(rod_z(P.COLUMN_R, P.BED_Z, B.BIG, x, y)) & solid
    face, right, left = scoop_planes()
    for plane in (face, right, left):
        skin -= blunt(plane, level_at(P.RIDE))
    skin = blend(one(skin - notch()))
    for x, y in P.SCOOP_SCREWS:
        skin -= both(rod_z(P.M25_TAP / 2, P.BED_Z - P.EPS, P.BELLY_Z + P.SCOOP_SCREW_L + P.CHIP, x, y))
    return skin


def tape_zone(seam=0.0):
    """Front band of the central face: scuffed pale tape in the photos, printed here in a second colour. Its rear edge is square to the face, then drops
    upright in front of the bed."""
    (x0, y0, _), (x1, y1, _) = P.SCOOP_TOP, P.TIP
    grow = (x1 - x0) / (y1 - y0)
    right = [(x0 + (y - y0) * grow, y) for y in (y0, y1 + P.RUN)]
    band = bd.Pos(0, 0, -P.RUN) * bd.extrude(bd.make_face(bd.Polyline(*right, *(B.flip(p) for p in reversed(right)), close=True)), B.BIG)
    (_, ny, nz), d = scoop_planes()[0]
    y, z = P.TAPE_Y - seam, (d - ny * (P.TAPE_Y - seam)) / nz                 # rear edge on the face
    (yo, zo), (yi, zi) = ((y + s * P.WALL * ny, z + s * P.WALL * nz) for s in (1, -1))
    return band & side_profile([(yi, -P.RUN), (yi, zi), (yo, zo), (B.BIG, zo), (B.BIG, -P.RUN)], -B.BIG, B.BIG)


def scoop():
    return one(scoop_body() - tape_zone())


def scoop_lip():
    return one(scoop_body() & tape_zone(P.SEAM))


# ------------------------------------------------------------------------------------------------ hammer
def on_arm(shape):
    """Arm frame (x along the arm, y across it, z along robot +X) to world at rest."""
    a = math.radians(P.REST)
    return bd.Plane(origin=(0, P.PIVOT_Y, P.PIVOT_Z), x_dir=(0, -math.cos(a), math.sin(a)), z_dir=(1, 0, 0)) * shape


def flat_box(u0, u1, v0, v1, half):
    return bd.Pos((u0 + u1) / 2, (v0 + v1) / 2) * bd.Box(u1 - u0, v1 - v0, 2 * half)


def short_teeth(teeth, width, gap=False):
    """Spur gear with its tooth tips turned down to a printable width."""
    return gears.spur(P.MODULE, teeth, width, backlash=P.BACKLASH, gap=gap) & bd.Cylinder(P.MODULE * teeth / 2 + P.TIP_H, width)


def arm():
    """Grey printed arm: rounded root on the pin, 10 tooth gear on its left cheek, slot for the blade."""
    bar = flat_box(0, P.ARM_LEN, -P.ARM_HT, P.ARM_HT, P.ARM_HW) + bd.Cylinder(P.ARM_HT, 2 * P.ARM_HW)
    f = P.BLADE_FIT
    bar -= flat_box(P.BLADE_U0 - f, P.BLADE_U1 + f, -P.BLADE_V, P.BLADE_V, P.BLADE_T / 2 + f)
    bar -= bd.Pos(P.BLADE_U, 0) * bd.Cylinder(P.M2_CLEAR / 2, 4 * P.ARM_HW)
    width = -P.ARM_HW - P.ARM_GEAR_X + P.EPS
    wheel = short_teeth(P.ARM_TEETH, width)
    wheel = bd.Plane(origin=(P.ARM_GEAR_X + width / 2, P.PIVOT_Y, P.PIVOT_Z), x_dir=(0, 0, -1), z_dir=(1, 0, 0)) * wheel
    return one(on_arm(bar) + wheel - rod_x(P.PIN_BORE, -B.BIG, B.BIG, P.PIVOT_Y, P.PIVOT_Z))


def servo_gear():
    """13 tooth gear on the servo spline, hub through the servo window."""
    x0, x1 = P.ARM_GEAR_X, P.GEAR_X1
    wheel = short_teeth(P.SERVO_TEETH, x1 - x0, gap=True)
    wheel = bd.Plane(origin=((x0 + x1) / 2, P.PIVOT_Y, P.SERVO_AXIS_Z), x_dir=(0, 0, 1), z_dir=(1, 0, 0)) * wheel
    return one(wheel + rod_x(P.POST_R, P.GEAR_X0, x0 + P.EPS, P.PIVOT_Y, P.SERVO_AXIS_Z))


def blade():
    """Flat axe blade through the arm, held by one M2 bolt."""
    plate = flat_box(P.BLADE_U0, P.BLADE_U1, -P.BLADE_V, P.BLADE_V, P.BLADE_T / 2)
    return one(on_arm(plate - bd.Pos(P.BLADE_U, 0) * bd.Cylinder(P.M2_CLEAR / 2, 4 * P.BLADE_T)))


def pin():
    return one(rod_x(P.PIN_R, -P.CHEEK_OUT + P.RUN, P.POST_OUT, P.PIVOT_Y, P.PIVOT_Z))


# ------------------------------------------------------------------------------------------------ wheels (axle frame, axle on X)
def hub_r():
    """Printed hub: rim, three spokes, boss with a D bore pressed on the shaft."""
    half = P.WHEEL_W / 2
    web = bd.Circle(P.HUB_R) - bd.Circle(P.HUB_R - P.RIM_T) + bd.Circle(P.BOSS_R)
    reach = P.HUB_R - P.RIM_T / 2
    web += [bd.Rot(0, 0, 360 * k / P.SPOKES) * bd.Pos(reach / 2, 0) * bd.Rectangle(reach, P.SPOKE_W) for k in range(P.SPOKES)]
    body = slab_x(rounding.soften_plan(web, P.BLEND), -half, half)
    r = P.MOTOR.shaft_r + P.BORE_FIT
    bore = rod_x(r, -half - P.EPS, half + P.EPS) & span(-half - P.EPS, half + P.EPS, -r, r, -r, P.MOTOR.flat + P.BORE_FIT)
    return one(body - bore)


def tyre():
    """Ribbed rubber band tyre."""
    return Tyre(P.WHEEL_D / 2, P.WHEEL_W, P.HUB_R, rib_h=P.RIB_H, ribs=P.RIB_N).build()


PARTS = {
    "base": base, "mount": mount, "shell": shell, "skirt_r": skirt, "skirt_l": mirrored(skirt), "scoop": scoop, "scoop_lip": scoop_lip,
    "arm": arm, "servo_gear": servo_gear, "blade": blade, "pin": pin, "hub_r": hub_r, "hub_l": mirrored(hub_r), "tyre": tyre,
}
