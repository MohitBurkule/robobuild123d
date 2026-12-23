"""Lid: one bent-looking printed plate, ramp over the electronics bay and flat rear cover between the wells."""
import build123d as bd

from . import params as P
from .shapes import both, poly, prism_x, prism_z, soften


def outline_half():
    """Right half of the lid in plan."""
    corner = 1.5    # clears the rounded root of the guard
    front, side = (0, P.LID_Y0), (P.SHOULDER_X, P.LID_Y0)
    return [front, side, (P.FLANK_X, P.GUARD_Y0 + corner), (P.FLANK_X - corner, P.GUARD_Y0 + P.CLR), (P.WELL_X0, P.GUARD_Y0 - 1.0), (P.REAR_X, P.CREASE_Y),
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
    w, h = (v + 2 * P.CLR for v in P.SWITCH_BODY)
    corner = 0.6
    return on_lid(0, P.SWITCH_Y, bd.extrude(bd.RectangleRounded(w, h, corner), 2 * P.LID_T, both=True))


def eyes(r_scale=1.0):
    """Oval sticker outline (right eye) as a sketch on the lid plane."""
    half_w, half_h = 4.6, 6.0
    x, y = 9.0, -29.5
    at = (x, y)
    return at, bd.Ellipse(half_w * r_scale, half_h * r_scale)


def lid():
    plan = both(prism_z(outline_half(), 0, 2 * P.CAM_Z))
    s = plan & sheet(0, -P.LID_T)
    for x, y in screw_sites():
        s -= on_lid(x, y, bd.Cylinder(P.M2_CLEAR_R, 4 * P.LID_T))
    half, _, z1 = P.motor_box()
    s -= bd.Pos(0, P.CAM_Y, z1 / 2) * bd.Box(2 * P.GEAR_FACE_X, 2 * half, z1)   # beds that hold the gearmotors down
    return soften(s) - switch_window()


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
