"""Every made part of Stagnant as a build123d solid in robot coordinates (the wheel in its own axle frame)."""
import build123d as bd

from robot.cad.clamshell import CLEAR_D, CLEAR_D3, ROUND, Clamshell, d_wheel, insert_bore, screw_line
from robot.cad.parts_lib import both, extrude_z, front_profile, rect, rod_along, span

from .params import *  # noqa: F401,F403


def shell():
    bay = rect(-SIDE_X + WALL, SIDE_X - WALL, REAR_Y + WALL, FRONT_Y - WALL)
    corner = rect(HORN_X - BLOCK_HALF, HORN_X + BLOCK_HALF, BLOCK_Y0, FRONT_Y)          # solid under a horn block
    pad = rect(ARM_PAD_X, SIDE_X, ARM_Y - ARM_PAD, ARM_Y + ARM_PAD)        # and behind an arm
    for solid in (corner, pad):
        bay = bay - solid - bd.mirror(solid, bd.Plane.YZ)
    bay = bay.faces()[0]
    return Clamshell(outer=rect(-SIDE_X, SIDE_X, REAR_Y, FRONT_Y), bay=bd.Sketch() + bd.fillet(bay.vertices(), BAY_R), z0=Z0, z1=Z1,
                     motors=MOTORS, battery=BATTERY, esc=ESC, switch=SWITCH, lid_screws=LID_SCREWS, front_screws=FRONT_SCREWS,
                     front_y=FRONT_Y,
                     front_tapped=True, front_depth=FRONT_SCREW_DEPTH)


def _horn_slot():
    """Slot for the blade, its bottom a full round."""
    half = HORN_T / 2 + HORN_FIT
    return span(HORN_X - half, HORN_X + half, 0, FRONT_Y + 1, SLOT_Z, BLOCK_TOP + 1) + \
        rod_along((HORN_X, 0, SLOT_Z), (0, 1, 0), half, FRONT_Y + 1)


def _bolt_holes(half):
    return [rod_along((HORN_X - half, y, BOLT_Z), (1, 0, 0), CLEAR_D / 2, 2 * half) for y in BOLT_YS]


def tub():
    """The clamshell tub with the horn blocks on its front corners."""
    plan = rect(HORN_X - BLOCK_HALF, HORN_X + BLOCK_HALF, BLOCK_Y0, FRONT_Y)
    block = extrude_z(bd.fillet(plan.vertices().group_by(bd.Axis.Y)[0], BAY_R), Z0 + WALL, BLOCK_TOP)
    bore = insert_bore((ARM_ROOT, ARM_Y, ARM_Z), (-1, 0, 0), depth=ARM_BORE)
    seats = [p for s in (-1, 1) for p in screw_line((s * ARM_ROOT, ARM_Y, ARM_Z), (-s, 0, 0))]
    return shell().tub(add=[both(block)], cut=[both(bore), both(_arm_block(ARM_FIT)), both(_horn_slot()), *map(both, _bolt_holes(BLOCK_HALF + 1))], loads=seats)


def lid():
    return shell().lid()


def front_plate():
    """Sheet bent round the vertical edges: its plan extruded upwards, then cut to the arched top edge."""
    y = FRONT_Y + PLATE_T
    line = bd.FilletPolyline((PLATE_X, GUARD_Y), (PLATE_X, y), (-PLATE_X, y), (-PLATE_X, GUARD_Y), radius=BEND_R + PLATE_T)
    plan = max((bd.make_face(bd.offset(line, PLATE_T, side=s)) for s in (bd.Side.LEFT, bd.Side.RIGHT)), key=lambda f: -f.area)
    plate = extrude_z(plan, PLATE_Z0, PLATE_TOP)
    side = PLATE_X + 1
    plate -= both(front_profile([(TOP_X, PLATE_TOP), (PLATE_X - BEND_R - PLATE_T, GUARD_TOP), (side, GUARD_TOP), (side, PLATE_TOP + 1), (TOP_X, PLATE_TOP + 1)],
                                GUARD_Y - 1, y + 1))
    plate -= both(span(HORN_X - NOTCH_W / 2, HORN_X + NOTCH_W / 2, FRONT_Y - 1, y + 1, SLOT_Z, PLATE_TOP + 1))
    for x, z in FRONT_SCREWS:
        plate -= rod_along((x, FRONT_Y - 1, z), (0, 1, 0), CLEAR_D3 / 2, PLATE_T + 2)
    return plate - both(rod_along((ARM_X - 1, ARM_Y, ARM_Z), (1, 0, 0), CLEAR_D / 2, PLATE_T + 2))


def _arm_block(grow=0.0):
    """The arm, or its pocket when grown: root edges rounded in the pocket, bevelled on the arm."""
    h = ARM_HALF + grow
    section = bd.Plane(origin=(ARM_ROOT, ARM_Y, ARM_Z), z_dir=(1, 0, 0)) * bd.RectangleRounded(2 * h, 2 * h, ARM_R)
    block = bd.extrude(section, ARM_X + grow - ARM_ROOT, dir=(1, 0, 0)).solid()
    root = block.edges().group_by(bd.Axis.X)[0]
    return block.fillet(ROUND, root) if grow else block.chamfer(ROUND, None, root)


def arm():
    """Right-hand spacer between tub and side guard."""
    return _arm_block() - rod_along((ARM_ROOT - 1, ARM_Y, ARM_Z), (1, 0, 0), CLEAR_D / 2, ARM_X - ARM_ROOT + 2)


def horn():
    """Right-hand horn blade, a flat plate in the (y, z) plane."""
    edge = bd.Polyline(HORN_HOLLOW[-1], HORN_FOOT, *HORN_BACK, *HORN_TIP)
    face = bd.make_face([edge, bd.Spline(HORN_TIP[-1], *HORN_HOLLOW, tangents=[(-2, -1), (0, -1)])])      # runs smoothly into the foot
    corners = [v for v in face.vertices() if (bd.Vector(v.X, v.Y) - bd.Vector(*HORN_HOLLOW[-1])).length > HORN_R]
    face = bd.fillet(corners, HORN_R)
    plate = bd.Pos(HORN_X - HORN_T / 2, 0, 0) * bd.extrude(bd.Plane.YZ * face, HORN_T, dir=(1, 0, 0))
    for h in _bolt_holes(BLOCK_HALF):
        plate -= h
    return plate


PARTS = {"tub": tub, "lid": lid, "front_plate": front_plate, "horn_r": horn, "horn_l": lambda: bd.mirror(horn(), bd.Plane.YZ),
         "arm_r": arm, "arm_l": lambda: bd.mirror(arm(), bd.Plane.YZ),
         "wheel": lambda: d_wheel(MOTORS[0], WHEEL_X, WHEEL_R, WHEEL_W, tread=TREAD)}
