"""Lid: one bent-looking printed plate, ramp over the electronics bay and flat rear cover between the wells."""
import build123d as bd

from . import params as P
from .shapes import both, poly, prism_x, prism_z


def outline_half():
    """Right half of the lid in plan."""
    front, side = (0, P.LID_Y0), (P.SHOULDER_X, P.LID_Y0)
    return [front, side, (P.FLANK_X, P.GUARD_Y0), (P.WELL_X0, P.GUARD_Y0 - 1.0), (P.REAR_X, P.CREASE_Y),
            (P.REAR_X, P.REAR_Y), (0, P.REAR_Y)]


def sheet(z_top_off, z_bot_off):
    """Slab that follows the lid's side profile between two vertical offsets from its top face."""
    st = sorted(P.LID_Z)
    top = [(y, P.lid_top(y) + z_top_off) for y in st]
    bottom = [(y, P.lid_top(y) + z_bot_off) for y in reversed(st)]
    return prism_x(top + bottom, -2 * P.FLANK_X, 2 * P.FLANK_X)


def screw_sites():
    return [(sx * x, y) for x, y in (P.LID_SCREWS_FRONT, P.LID_SCREWS_REAR) for sx in (1, -1)]


def on_lid(x, y, shape):
    """Place a shape built round the origin on the lid's top face, normal to it."""
    return bd.Pos(x, y, P.lid_top(y)) * bd.Rot(P.lid_slope(y), 0, 0) * shape


def switch_window():
    body = (11.8 + 2 * 0.25, 3.8 + 2 * 0.25)
    return on_lid(0, P.SWITCH_Y, bd.Box(*body, 4 * P.LID_T))


def eyes(r_scale=1.0):
    """Oval sticker outline (right eye) as a sketch on the lid plane."""
    size = (4.6, 6.0)
    at = (9.0, -29.5)
    return at, bd.Ellipse(size[0] * r_scale, size[1] * r_scale)


def lid():
    plan = both(prism_z(outline_half(), 0, 2 * P.CAM_Z))
    s = plan & sheet(0, -P.LID_T)
    clearance = 1.1
    for x, y in screw_sites():
        s -= on_lid(x, y, bd.Cylinder(clearance, 4 * P.LID_T))
    half, _, z1 = P.motor_box()
    s -= bd.Pos(0, P.CAM_Y, z1 / 2) * bd.Box(2 * P.GEAR_FACE_X, 2 * half, z1)   # beds that hold the gearmotors down
    return s - switch_window()


STICKER_T = 0.2


def eye():
    """White oval sticker with the pupil's shape left out."""
    (x, y), sk = eyes()
    return on_lid(x, y, bd.extrude(sk - _pupil_sketch(), STICKER_T))


def pupil():
    (x, y), _ = eyes()
    return on_lid(x, y, bd.extrude(_pupil_sketch(), STICKER_T))


def _pupil_sketch():
    """D-shaped pupil: a disc cut off by the front rim of the oval."""
    _, sk = eyes(0.93)
    drop = 4.0
    return sk & (bd.Pos(0, drop) * bd.Circle(drop * 0.7))
