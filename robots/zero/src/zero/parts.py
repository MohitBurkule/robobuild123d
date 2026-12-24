"""Every made part of Zero as a build123d solid in robot coordinates (the wheel in its own axle frame)."""
import build123d as bd

from robot.cad.clamshell import BOSS_R, CLEAR_D, EPS, ROUND, Clamshell, d_wheel, insert_bore, mirror_plan, poly, screw_line
from robot.cad.parts_lib import both, extrude_z, front_profile, rod_along, span

from .params import *  # noqa: F401,F403

PLAN = mirror_plan([(SIDE_X, FRONT_Y), (SIDE_X, STEP_Y), (STEP_X, STEP_Y), (REAR_X, REAR_Y)])


def shell():
    bay = bd.offset(poly(PLAN), -WALL, kind=bd.Kind.INTERSECTION)
    return Clamshell(outer=poly(PLAN, PLAN_R), bay=bd.Sketch() + bd.fillet(bay.vertices(), BAY_R), z0=Z0, z1=Z1, motors=MOTORS,
                     battery=BATTERY, esc=ESC, switch=SWITCH, lid_screws=LID_SCREWS, front_screws=FRONT_SCREWS, front_y=FRONT_Y)


def tub():
    """The clamshell tub, one block behind each pair of scoop screws and one over the tail skid."""
    c = shell()
    inner, top = min(x for x, _ in FRONT_SCREWS if x > 0), max(z for _, z in FRONT_SCREWS)
    block = both(span(inner - BOSS_R, SIDE_X - EPS, FRONT_Y - c.front_depth, FRONT_Y - EPS, c.in_z - EPS, top + BOSS_R))
    (x, y), up, top = SKID, (0, 0, 1), Z0 + SKID_IN
    hx, hy = SKID_X + SKID_GAP + SKID_WALL, SKID_Y + SKID_GAP + SKID_WALL
    post = span(x - hx, x + hx, y - hy, y + hy, c.in_z - EPS, top + 2 * BOSS_R)
    room = _skid_box(SKID_GAP, Z0 - 1, top).solid()
    return c.tub(add=[block, post], cut=[room.fillet(ROUND, room.edges().group_by(bd.Axis.Z)[-1]), insert_bore((x, y, top), up)],
                 loads=screw_line((x, y, top), up))


def _skid_box(grow, z0, z1):
    (x, y), hx, hy = SKID, SKID_X + grow, SKID_Y + grow
    return extrude_z(bd.Pos(x, y) * bd.RectangleRounded(2 * hx, 2 * hy, SKID_R), z0, z1)


def skid():
    x, y = SKID
    top = Z0 + SKID_IN
    block = _skid_box(0, SKID_Z, top).solid()
    block = block.chamfer(SKID_BEVEL, None, block.edges().group_by(bd.Axis.Z)[-1])     # clears the round of the pocket
    head = rod_along((x, y, top - SKID_WEB), (0, 0, -1), HEAD_R, 2 * SKID_IN)
    block -= head.fillet(ROUND, [head.edges().sort_by(bd.Axis.Z)[-1]])
    return block - rod_along((x, y, SKID_Z), (0, 0, 1), CLEAR_D / 2, 2 * SKID_IN)


def lid():
    return shell().lid()


def scoop():
    """Upright band, wide bend and floor blade: a side profile extruded across the front."""
    face_y = FRONT_Y + PLATE_T
    line = bd.Plane.YZ * bd.FilletPolyline((face_y, TOP_Z), (face_y, CORNER_Z), TIP, radius=CURVE_R)
    faces = [bd.make_face(bd.offset(line, PLATE_T, side=s)) for s in (bd.Side.LEFT, bd.Side.RIGHT)]
    plate = bd.Pos(-HALF_W, 0, 0) * bd.extrude(min(faces, key=lambda f: f.center().Y), 2 * HALF_W, dir=(1, 0, 0))
    plate -= both(front_profile([(TOP_X, TOP_Z), (HALF_W, TOP_Z - TOP_CUT), (HALF_W + 1, TOP_Z - TOP_CUT), (HALF_W + 1, TOP_Z + 1), (TOP_X, TOP_Z + 1)],
                                FRONT_Y - 1, TIP[0] + 1))
    for x, z in FRONT_SCREWS:
        plate -= rod_along((x, FRONT_Y - 1, z), (0, 1, 0), CLEAR_D / 2, PLATE_T + 2)
    return plate


PARTS = {"tub": tub, "lid": lid, "scoop": scoop, "skid": skid,
         "wheel": lambda: d_wheel(MOTORS[0], WHEEL_X, WHEEL_R, WHEEL_W, dish=(RIM_R, RIM_DEPTH))}
