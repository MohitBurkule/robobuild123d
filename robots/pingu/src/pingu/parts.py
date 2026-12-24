"""Every made part of Pingu as a build123d solid in robot coordinates (the wheel in its own axle frame)."""
import build123d as bd

from robot.cad.clamshell import BASE, ROUND, Clamshell, d_wheel
from robot.cad.parts_lib import both, extrude_z, rect, rod_along, span

from .params import *  # noqa: F401,F403


def shell():
    bay = rect(-SIDE_X + WALL, SIDE_X - WALL, REAR_Y + WALL, FRONT_Y - WALL)
    return Clamshell(outer=rect(-SIDE_X, SIDE_X, REAR_Y, FRONT_Y), bay=bd.Sketch() + bd.fillet(bay.vertices(), BAY_R), z0=Z0, z1=Z1,
                     motors=MOTORS, battery=BATTERY, esc=ESC, switch=SWITCH, lid_screws=LID_SCREWS, front_y=FRONT_Y)


def yz_prism(points, x0, x1):
    """A (y, z) polygon extruded from x0 to x1."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0, dir=(1, 0, 0))


def _side_plate():
    plate = yz_prism(PLATE_SIDE, PLATE_IN, PLATE_X)
    (y0, z0), (y1, z1) = BEVEL
    a, b, tip = bd.Vector(PLATE_X, y0, z0), bd.Vector(PLATE_X, y1, z1), bd.Vector(TIP_X, TIP_Y, PLATE_Z0)
    out = (b - a).cross(tip - a).normalized()
    size = 4 * TIP_Y
    return plate - bd.Plane(origin=a, z_dir=out if out.X > 0 else out * -1) * bd.Box(size, size, size, align=BASE)


def _front_wall():
    """Leaning wall between the side plates, its foot and a floor strip back to the tub."""
    (y0, z0), (y1, z1) = WALL_TOP, WALL_FOOT
    lean = (y1 - y0) / (z0 - z1)
    back = FRONT_T * (1 + lean ** 2) ** 0.5
    in_z = shell().in_z
    outline = [(y0 - back, z0), (y0, z0), (y1, z1), (y1, Z0), (y0 - back, Z0), (y0 - back, in_z), (y1 - FRONT_T, in_z), (y1 - FRONT_T, z1)]
    return yz_prism(outline, -PLATE_IN, PLATE_IN)


def fork_x(i):
    return (i - (FORKS - 1) / 2) * PITCH


def _knuckles():
    """Cheeks beside every fork; the outer two reach the side plates."""
    y, z = HINGE
    ends = [fork_x(0) - PITCH / 2 - KNUCKLE_W / 2, *(fork_x(i) + PITCH / 2 - KNUCKLE_W / 2 for i in range(FORKS - 1))]
    out = []
    for i, x in enumerate([*ends, fork_x(FORKS - 1) + PITCH / 2 - KNUCKLE_W / 2]):
        x0, x1 = (-PLATE_IN if i == 0 else x), (PLATE_IN if i == FORKS else x + KNUCKLE_W)
        out.append(span(x0, x1, WALL_FOOT[0] - FRONT_T / 2, y, z - KNUCKLE_R, z + KNUCKLE_R) +
                   rod_along((x0, y, z), (1, 0, 0), KNUCKLE_R, x1 - x0))
    return out


def tub():
    c = shell()
    strut = span(SIDE_X - WALL / 2, PLATE_IN + WALL / 2, STRUT_Y - STRUT_W / 2, STRUT_Y + STRUT_W / 2, PLATE_TOP - STRUT_H, PLATE_TOP)
    foot = span(SIDE_X - WALL / 2, PLATE_IN + WALL / 2, STRUT_Y - FOOT_W / 2, STRUT_Y + FOOT_W / 2, Z0, Z0 + FOOT_H)
    y, z = HINGE
    pin = rod_along((-PLATE_X - 1, y, z), (1, 0, 0), PIN_D / 2 - PIN_PRESS, 2 * PLATE_X + 2)
    top = [bd.Vector(SIDE_X, WALL_TOP[0] - FRONT_T, Z1 - h) for h in range(int(BAY_R + Z1))]      # where the tub's side runs into the leaning wall
    corners = [(s * v.X, v.Y, v.Z) for s in (-1, 1) for v in top]
    return c.tub(add=[both(_side_plate()), _front_wall(), both(strut), both(foot), *_knuckles()], cut=[pin], loads=corners)


def lid():
    return shell().lid()


def fork(i):
    """Fork i in place, lying on the floor: barrel, straight underside to the lip, and the photo's top edge."""
    (y, z), x, tip = HINGE, fork_x(i) - FORK_W / 2, LONG_TIP if i in LONG else SHORT_TIP
    top = LONG_TOP if i in LONG else SHORT_TOP
    body = yz_prism([(y, z + BARREL_R), *top, (tip, FORK_Z0 + LIP), (tip, FORK_Z0), (y, z - BARREL_R)], x, x + FORK_W)
    body += rod_along((x, y, z), (1, 0, 0), BARREL_R, FORK_W)
    if i not in LONG:
        (y1, z1), (width, length, depth, mid) = top[0], RECESS
        slope = bd.Vector(0, y1 - y, z1 - z - BARREL_R).normalized()
        at = bd.Vector(fork_x(i), mid, z + BARREL_R + (mid - y) * slope.Z / slope.Y)
        up = bd.Vector(1, 0, 0).cross(slope)
        seat = bd.Plane(origin=at - up * depth, x_dir=(1, 0, 0), z_dir=up)
        body -= bd.extrude(seat * bd.RectangleRounded(width, length, ROUND), 2 * depth, dir=tuple(up))
    return body - rod_along((x - 1, y, z), (1, 0, 0), PIN_D / 2 + PIN_PLAY, FORK_W + 2)


def hinge_pin():
    return rod_along((-PLATE_X, *HINGE), (1, 0, 0), PIN_D / 2, 2 * PLATE_X)


def wheel():
    w = d_wheel(MOTORS[0], WHEEL_X, WHEEL_R, WHEEL_W, tread=TREAD)
    x = WHEEL_W / 2 - HOLLOW
    ring = rod_along((x, 0, 0), (1, 0, 0), RIM_R, HOLLOW + 1) - rod_along((x - 1, 0, 0), (1, 0, 0), HUB_R, HOLLOW + 3)
    return w - ring.fillet(ROUND, ring.edges().group_by(bd.Axis.X)[0])


PARTS = {"tub": tub, "lid": lid, "wheel": wheel, "hinge_pin": hinge_pin, **{f"fork_{i}": (lambda i=i: fork(i)) for i in range(FORKS)}}
