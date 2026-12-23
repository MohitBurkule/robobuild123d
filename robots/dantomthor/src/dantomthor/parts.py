"""DanTomThor parts, one function per made part, in world coordinates at rest (wheels: axle frame)."""
import math

import build123d as bd

from robot.cad import gears

from . import body as B
from . import corners
from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def both(part):
    """The part and its mirror image left / right."""
    return part + bd.mirror(part, bd.Plane.YZ)


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def side_profile(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def csk_from_below(x, y, clear, head_d, grip):
    """Clearance hole and flush 90 degree countersink in the underside of the base."""
    r, k = head_d / 2, (head_d - clear) / 2
    cone = bd.Pos(x, y, P.BELLY_Z + k / 2) * bd.Cone(r, r - k, k)
    return rod_z(clear / 2, P.BELLY_Z - P.EPS, P.BELLY_Z + grip + P.EPS, x, y) + cone


def blend(part):
    """Round every inside corner; edges the kernel refuses together are tried in halves."""
    return corners.soften(one(part), P.BLEND)


def on_floor(x0, x1, y0, y1, z1):
    return span(x0, x1, y0, y1, P.DECK_Z - P.EPS, z1)


# ------------------------------------------------------------------------------------------------ base
def bulkhead():
    """Right side: wall the gearbox is screwed to; the floor stays clear of the motor."""
    return on_floor(P.BULK_X, P.BULK_X + P.BULK_T, P.AXLE_Y - P.BULK_HW, P.AXLE_Y + P.BULK_HW, P.BULK_TOP)


def shaft_slot(r, x0, x1):
    """U-slot open at the top: the motor drops in with its shaft."""
    return rod_x(r, x0, x1, P.AXLE_Y, P.AXLE_Z) + span(x0, x1, P.AXLE_Y - r, P.AXLE_Y + r, P.AXLE_Z, P.BULK_TOP + P.EPS)


def bulkhead_holes():
    x0, x1 = P.BULK_X - P.EPS, P.BULK_X + P.BULK_T
    out = shaft_slot(P.COLLAR_R + P.POCKET, x0, P.BULK_X + P.COLLAR_L + P.FIT) + shaft_slot(P.SHAFT_R + P.POCKET, x0, x1 + P.EPS)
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
    return corners.soften_plan(out - panel(P.AXLE_Y - hm, P.SERVO_Y + hl, 0, P.SERVO_AXIS_Z), P.BLEND)


def slab_x(outline, x0, x1):
    return bd.Plane.YZ.offset(x0) * bd.extrude(outline, x1 - x0)


def mount():
    """Grey hammer mount bolted to the base from below: right post, left plate with the servo's ears, foot plate; the pin runs through both."""
    x0, x1, hm, top = -P.CHEEK_OUT, -P.CHEEK_IN, P.MOTOR_ROOM, P.BELLY_Z + P.MOUNT_SCREW_L + P.RUN + P.CHIP
    x, y = P.MOUNT_SCREWS[-1]
    out = span(x0, P.POST_OUT, P.AXLE_Y - hm - 2 * P.POST_R, P.CHEEK_Y1, P.MOUNT_Z, P.MOUNT_Z + P.MOUNT_T)
    out -= span(-B.BIG, P.GAP - P.MOTOR_BACK, P.AXLE_Y - hm, P.AXLE_Y + hm, 0, B.BIG)
    out += slab_x(upright(), P.POST_IN, P.POST_OUT) + slab_x(cheek(), x0, x1)
    out += span(x - P.MOUNT_BOSS_R, P.POST_OUT, y - P.MOUNT_BOSS_R, P.CHEEK_Y1, P.MOUNT_Z, top)
    out = blend(out)
    for s in (1, -1):
        out -= rod_x(P.M2_TAP / 2, x0, x1, P.SERVO_Y + s * P.SERVO_HOLE, P.SERVO_AXIS_Z)
    for x, y in P.MOUNT_SCREWS:
        out -= rod_z(P.M25_TAP / 2, 0, P.BELLY_Z + P.MOUNT_SCREW_L + P.CHIP, x, y)
    return one(out - rod_x(P.PIN_R + P.PRESS, x0 + P.RUN, P.POST_OUT + P.EPS, P.PIVOT_Y, P.PIVOT_Z))


# ------------------------------------------------------------------------------------------------ base again
def switch_pod():
    """Block round the switch; it also closes the battery's right side and runs to the edge of the wheel bay."""
    hx, hy = P.SW_L / 2 + P.POCKET + P.SW_WALL, P.SW_W / 2 + P.POCKET + P.SW_WALL
    pod = span(P.BAT_X + P.BAT_L / 2 + P.POCKET, P.SW_X + hx, P.AXLE_Y + P.SKIRT_HY, P.SW_Y + hy, P.BELLY_Z, P.SW_SEAT + P.SWITCH_SCREW_L + P.CHIP + P.RUN)
    return pod - (pod - B.seam_cut() - B.hull(P.WALL + P.POCKET))


def switch_cut():
    """Flange seat open downwards, room for the case and pins open upwards; the lever slides sideways."""
    hy, x, y = P.SW_W / 2 + P.POCKET, P.SW_X, P.SW_Y
    flange, case = P.SW_L / 2 + P.POCKET, P.SW_BODY_L / 2 + P.POCKET
    out = span(x - flange, x + flange, y - hy, y + hy, 0, P.SW_SEAT) + span(x - case, x + case, y - hy, y + hy, 0, B.BIG)
    return out


def switch_holes():
    return both_ends(P.SW_X, P.SW_HOLE, lambda x: rod_z(P.M2_TAP / 2, 0, P.SW_SEAT + P.SWITCH_SCREW_L + P.CHIP, x, P.SW_Y))


def bay(x, y, length, width):
    """Short walls at the middle of each side of a flat component."""
    a, b, t = length / 2 + P.POCKET, width / 2 + P.POCKET, P.RIB
    z = P.DECK_Z + P.LIFT + P.RIB_UP
    out = on_floor(x - a / 2, x + a / 2, y + b, y + b + t, z) + on_floor(x - a / 2, x + a / 2, y - b - t, y - b, z)
    return out + on_floor(x + a, x + a + t, y - b / 2, y + b / 2, z) + on_floor(x - a - t, x - a, y - b / 2, y + b / 2, z)


def both_ends(c, d, fn):
    return fn(c - d) + fn(c + d)


def corner_block(x, y):
    """Ties a rear screw column to the wall beside it."""
    r = P.COLUMN_R
    return (span(x, B.BIG, y - r, y + r, P.BELLY_Z, P.SEAM_Z) + span(x - r, x + r, -B.BIG, y, P.BELLY_Z, P.SEAM_Z)) & B.base_block(P.FIT)


def base():
    """Black tub: floor, low walls, scoop bed, motor bulkheads, patch under the hammer mount, switch pod, screw posts."""
    tub = B.base_block() - bd.extrude(bd.Pos(0, 0, P.DECK_Z) * B.base_ring(P.WALL), P.SEAM_Z)
    y0 = P.BAT_Y + P.BAT_W / 2 + P.POCKET
    tub += span(-P.BED_HW, P.BED_HW, y0, P.BED_Y1, P.BELLY_Z, P.BED_Z) - outside_scoop()
    tub += both(bulkhead()) + switch_pod()
    tub += on_floor(-P.CHEEK_OUT - P.RUN, P.ESC_X - P.ESC_W / 2 - P.POCKET, P.CHEEK_Y0 - P.RUN, P.BAT_Y - P.BAT_W / 2 - P.POCKET, P.MOUNT_Z)
    x, y = P.SHELL_SCREWS[1]
    tub += both(rod_z(P.COLUMN_R, P.BELLY_Z, P.SEAM_Z, x, y) + corner_block(x, y))
    tub += bay(P.BAT_X, P.BAT_Y, P.BAT_L, P.BAT_W)
    tub += bay(P.ESC_X, P.ESC_Y, P.ESC_W, P.ESC_L)
    tub = blend(tub - both(wheel_slot()) - switch_cut()) - both(bulkhead_holes()) - switch_holes()
    tub -= both(rod_z(P.CSK_M25 / 2 + P.FIT, 0, P.SEAM_Z - P.SHELL_GRIP, x, y) + rod_z(P.M25_CLEAR / 2, 0, B.BIG, x, y))
    for x, y in (P.SHELL_SCREWS[0], *P.SCOOP_SCREWS):
        tub -= both(csk_from_below(x, y, P.M25_CLEAR, P.CSK_M25, P.BED_T))
    for x, y in P.MOUNT_SCREWS:
        tub -= csk_from_below(x, y, P.M25_CLEAR, P.CSK_M25, P.MOUNT_Z - P.BELLY_Z)
    return one(tub)


# ------------------------------------------------------------------------------------------------ shell
def arm_slot():
    """Cut for the arm: slot through the towers, shallower at the rear wall, and the flat pocket in front."""
    y0, y1 = P.POCKET_Y0, P.TOWER_REAR[1] - B.BIG
    out = span(-P.POCKET_HW, P.POCKET_HW, y0, B.BIG, P.POCKET_Z, B.BIG)
    out += span(-P.SLOT_HW, P.SLOT_HW, y1, y0 + P.EPS, P.arm_point(-P.TOWER_REAR[1])[1] - P.ARM_HT - P.WALL, B.BIG)
    return out + span(-P.SLOT_HW, P.SLOT_HW, P.PIVOT_Y - 3 * P.POST_R, y0, P.POCKET_Z, B.BIG)


def slot_liner():
    """Walls down both sides of the arm slot and a floor under the resting arm: nothing inside can be seen past them."""
    w, y1 = P.WALL, P.POCKET_Y0 + P.WALL
    wall = span(P.SLOT_HW, P.SLOT_HW + w, -B.BIG, y1, P.LINER_Z, B.BIG)
    return both(wall) + span(-P.SLOT_HW - w, P.SLOT_HW + w, -B.BIG, P.LINER_Y, P.POCKET_Z - w, P.POCKET_Z)


def mount_room():
    """What the shell leaves free round the servo plate, its rounded top and the gear."""
    x0, x1 = -P.CHEEK_OUT - P.GAP, P.GAP - P.CHEEK_IN
    top = P.SERVO_AXIS_Z + P.SERVO_W / 2 + P.MOUNT_BEAM + P.RUN
    out = span(x0, x1, P.CHEEK_Y0 - P.GAP, P.CHEEK_Y1 + P.GAP, 0, top)
    r = P.POST_R + P.GAP
    out += rod_x(r, x0, x1, P.PIVOT_Y, P.PIVOT_Z) + span(x0, x1, P.PIVOT_Y - r, P.PIVOT_Y + r, 0, P.PIVOT_Z)
    return out + span(-P.CHEEK_IN, P.GEAR_X1 + P.GAP, P.PIVOT_Y, P.PIVOT_Y + P.GEAR_R + P.RUN, 0, P.PIVOT_Z)


def hold_downs():
    """Ribs that stop just over the battery and the ESC."""
    bat = span(-P.BAT_L / 4, P.BAT_L / 4, P.BAT_Y - P.RIB / 2, P.BAT_Y + P.RIB / 2, P.BAT_Z + P.BAT_H / 2 + P.FIT, P.POCKET_Z - P.FIT)
    return bat + span(P.SLOT_HW, P.ESC_X, P.ESC_Y - P.RIB / 2, P.ESC_Y + P.RIB / 2, P.ESC_Z + P.ESC_H / 2 + P.FIT, P.POCKET_Z)


def shell():
    """Red faceted cover: 1.5 mm skin, lined arm slot, pocket in front of the arm, screw columns, hold-down ribs."""
    outer, w = B.hull(), P.WALL
    room = B.hull(w) - span(-P.POCKET_HW - w, P.POCKET_HW + w, P.POCKET_Y0, B.BIG, P.POCKET_Z - w, B.BIG)
    skin = outer - room
    for x, y in P.SHELL_SCREWS:
        skin += both(rod_z(P.COLUMN_R, 0, B.BIG, x, y)) & outer
    skin += (slot_liner() + hold_downs()) & (outer + B.base_block(w + P.POCKET))
    skin -= arm_slot() + mount_room() + span(-B.BIG, B.BIG, P.TOE_Y, B.BIG, 0, B.BIG)
    skin = blend(one(skin))
    for (x, y), z0, grip in zip(P.SHELL_SCREWS, (P.BED_Z, P.SEAM_Z), (P.BED_T, P.SHELL_GRIP)):
        skin -= both(rod_z(P.M25_TAP / 2, z0 - P.EPS, z0 - grip + P.SHELL_SCREW_L + P.CHIP, x, y))
    return one(skin)


def skirt():
    """Black panel beside the right wheel, one print with the shell: off with the shell, the wheels pull straight off."""
    half = P.SKIRT_HY - P.FIT
    side = span(P.WHEEL_OUT, B.BIG, P.AXLE_Y - half, P.AXLE_Y + half, 0, P.SEAM_Z - P.SEAM)
    return one((B.base_block() - B.base_block(P.WALL, 0)) & side)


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


def scoop_body():
    solid = scoop_block()
    skin = solid - scoop_block(P.WALL)
    for x, y in P.SCOOP_SCREWS:
        skin += both(rod_z(P.COLUMN_R, P.BED_Z, B.BIG, x, y)) & solid
    notch = [(-P.NOTCH_TOP, P.SCOOP_TOP[2]), (-P.NOTCH_LOW, P.NOTCH_Z), (P.NOTCH_LOW, P.NOTCH_Z), (P.NOTCH_TOP, P.SCOOP_TOP[2]), (P.NOTCH_TOP, B.BIG), (-P.NOTCH_TOP, B.BIG)]
    skin = blend(one(skin - bd.extrude(bd.Plane.XZ * bd.make_face(bd.Polyline(*notch, close=True)), B.BIG, both=True)))
    for x, y in P.SCOOP_SCREWS:
        skin -= both(rod_z(P.M25_TAP / 2, P.BED_Z - P.EPS, P.BELLY_Z + P.SCOOP_SCREW_L + P.CHIP, x, y))
    return skin


def tape_zone(seam=0.0):
    """Front band of the central face: scuffed pale tape in the photos, printed here in a second colour. Its rear edge is square to the face."""
    (x0, y0, z0), (x1, y1, z1) = P.SCOOP_TOP, P.TIP
    grow, fall = (x1 - x0) / (y1 - y0), (z0 - z1) / (y1 - y0)
    right = [(x0 + (y - y0) * grow, y) for y in (y0, y1 + P.RUN)]
    band = bd.Pos(0, 0, -P.RUN) * bd.extrude(bd.make_face(bd.Polyline(*right, *(B.flip(p) for p in reversed(right)), close=True)), B.BIG)
    at = (0.0, P.TAPE_Y - seam, z0 - (P.TAPE_Y - y0) * fall)
    n = bd.Vector(0, -1, fall).normalized()
    return band - B.half_space((tuple(n), n.dot(bd.Vector(*at))))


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
    ring = rod_x(P.HUB_R, -half, half) - rod_x(P.HUB_R - P.RIM_T, -half - P.EPS, half + P.EPS)
    boss = rod_x(P.BOSS_R, -half, half)
    reach = P.HUB_R - P.RIM_T / 2
    spoke = span(-half + P.RUN, half - P.RUN, -P.SPOKE_W / 2, P.SPOKE_W / 2, 0, reach)
    body = ring + boss
    for k in range(P.SPOKES):
        body += bd.Rot(360 * k / P.SPOKES, 0, 0) * spoke
    r = P.SHAFT_R + P.BORE_FIT
    bore = rod_x(r, -half - P.EPS, half + P.EPS) & span(-half - P.EPS, half + P.EPS, -r, r, -r, P.FLAT_Z + P.BORE_FIT)
    return one(blend(body) - bore)


def tyre():
    """Ribbed rubber band tyre."""
    r1, half = P.WHEEL_D / 2, P.WHEEL_W / 2
    band = rod_x(r1 - P.RIB_H, -half, half)
    width = math.pi * r1 / P.RIB_N
    rib = span(-half, half, -width / 2, width / 2, r1 - 2 * P.RIB_H, r1) & rod_x(r1, -half, half)
    for k in range(P.RIB_N):
        band += bd.Rot(360 * k / P.RIB_N, 0, 0) * rib
    return one(band - rod_x(P.HUB_R, -half - P.EPS, half + P.EPS))


def mirrored(fn):
    return lambda: one(bd.mirror(fn(), bd.Plane.YZ))


PARTS = {
    "base": base, "mount": mount, "shell": shell, "skirt_r": skirt, "skirt_l": mirrored(skirt), "scoop": scoop, "scoop_lip": scoop_lip,
    "arm": arm, "servo_gear": servo_gear, "blade": blade, "pin": pin, "hub_r": hub_r, "hub_l": mirrored(hub_r), "tyre": tyre,
}
