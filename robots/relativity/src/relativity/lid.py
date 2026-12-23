"""Lid: one bent-looking printed plate, ramp over the electronics bay and flat rear cover between the wells."""
import build123d as bd

from . import params as P
from .shapes import both, box, poly, prism_x, prism_z, soften


def outline_half():
    """Right half of the lid in plan."""
    corner = 3.0    # clears the rounded root of the guard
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


def _motor_stop():
    """Block under the lid between the two motor tails, above their terminals: keeps both drives pushed outboard."""
    length, bite = 8.0, 3.2
    half = P.MOTOR_TAIL_X - P.CLR
    return box(-half, half, P.CAM_Y - length / 2, P.CAM_Y + length / 2, P.motor_box()[2] - bite, 2 * P.CAM_Z)


def switch_window():
    w, h = (v + 2 * P.CLR for v in P.SWITCH_BODY)
    corner = 0.6
    return on_lid(0, P.SWITCH_Y, bd.extrude(bd.RectangleRounded(w, h, corner), 2 * P.LID_T, both=True))


def eyes(r_scale=1.0):
    """Oval sticker outline (right eye) as a sketch on the lid plane."""
    at = P.EYE_AT
    return at, bd.Ellipse(P.EYE_SIZE[0] * r_scale, P.EYE_SIZE[1] * r_scale)


def lid():
    plan = both(prism_z(outline_half(), 0, 2 * P.CAM_Z))
    s = plan & sheet(0, -P.LID_T)
    for x, y in screw_sites():
        s -= on_lid(x, y, bd.Cylinder(P.M2_CLEAR_R, 4 * P.LID_T))
    s += _motor_stop() & prism_x([(y, 0) for y in (P.REAR_Y, P.LID_Y0)] + [(y, P.lid_top(y) - P.LID_T / 2) for y in sorted(P.LID_Z, reverse=True)], -P.FLANK_X, P.FLANK_X)
    return soften(s) - switch_window()


STICKER_T = 0.2


def eye():
    """White oval sticker."""
    (x, y), sk = eyes()
    return on_lid(x, y, bd.extrude(sk, STICKER_T))


def pupil():
    """Black pupil stuck on the white oval."""
    (x, y), _ = eyes()
    return on_lid(x, y, bd.extrude(bd.Pos(0, 0, STICKER_T) * _pupil_sketch(), STICKER_T))


def _pupil_sketch():
    """D-shaped pupil: a disc cut off by the front rim of the oval."""
    _, sk = eyes(0.93)
    drop = 4.0
    return sk & (bd.Pos(0, drop) * bd.Circle(drop * 0.7))
