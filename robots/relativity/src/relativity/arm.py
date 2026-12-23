"""Self-righting arm: L-shaped printed bar over the lid, swung by the servo behind the left well."""
import build123d as bd

from . import params as P
from .shapes import cyl_x

EYE_R = 5.0
HORN_R = 3.0


def _side_arm():
    (x0, x1), h = P.ARM_X, P.ARM_H
    path = bd.Polyline(*P.ARM_PATH)
    sk = bd.trace(path, h)
    plane = bd.Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    arm = bd.extrude(plane * sk, x1 - x0)
    return arm + cyl_x(EYE_R, *P.ARM_PIVOT, x0, x1)


def arm():
    """World frame, stowed. Bore for the servo horn on the pivot axis, screw hole through the eye."""
    x0, x1 = P.ARM_X
    y, z = P.ARM_PATH[-1]
    bar = cyl_x(P.ARM_H / 2, y, z, x0, P.ARM_BAR_X)
    bar += bd.Pos(P.ARM_BAR_X, y, z) * bd.Sphere(P.ARM_H / 2)
    s = _side_arm() + bar
    web = 2.0   # wall left outboard of the horn
    s -= cyl_x(HORN_R, *P.ARM_PIVOT, x0 + web, x1)
    return s - cyl_x(1.1, *P.ARM_PIVOT, x0, x1)


def horn():
    """White nylon servo horn: splined boss from the servo face through the tub wall into the arm's eye."""
    x0 = P.ARM_X[0] + 2.0
    x1 = P.SERVO_X - P.SERVO_SIZE[2] / 2 - 0.05
    pilot = 0.8
    return cyl_x(HORN_R - 0.05, *P.ARM_PIVOT, x0, x1) - cyl_x(pilot, *P.ARM_PIVOT, x0, x0 + 6.0)
