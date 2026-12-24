"""Everything seen from above: carbon shell, titanium plate, clear lip, tapes and the team sticker."""

from math import cos, radians, sin

import build123d as bd

from robot.shapes import one as solid, pair as both

from . import fasteners as F
from . import params as P


def _rear_curl(r):
    """End of the rear arc for the given radius about the shared centre."""
    a = radians(P.REAR_TURN)
    cy, cz = P.REAR_Y + P.REAR_R * sin(a), P.TOP - P.REAR_R
    return (cy, cz + r), (cy - r * sin(a / 2), cz + r * cos(a / 2)), (cy - r * sin(a), cz + r * cos(a))


def _sheet_profile():
    """Side view of the shell: rear curl, flat deck, big front radius, straight slope."""
    t = P.SHELL_T

    def skin(depth):
        top = P.TOP - depth
        flat, mid, end = _rear_curl(P.REAR_R - depth)
        low = P.slope(P.SHELL_S0, -depth)
        high = P.slope(4 * P.PLATE_S[1], -depth)
        k = (high[1] - top) / (high[1] - low[1])
        corner = (high[0] + k * (low[0] - high[0]), top)
        path = bd.Polyline(flat, corner, low)
        path = bd.fillet(path.vertices().sort_by(bd.Axis.X)[1], P.FRONT_R - depth)
        return bd.Curve() + [bd.ThreePointArc(end, mid, flat), path], end, low

    outer, o_end, o_low = skin(0)
    inner, i_end, i_low = skin(t)
    edges = [*outer.edges(), *inner.edges(), bd.Line(o_end, i_end), bd.Line(o_low, i_low)]
    return bd.Plane.YZ * bd.make_face(edges)


def _plan():
    """Top view with the four wheel notches; the flaps are added separately."""
    y1 = P.LIP_Y
    s = bd.Pos(0, (P.REAR_Y - P.EPS + y1) / 2) * bd.Rectangle(2 * P.DECK_HX, y1 - P.REAR_Y + P.EPS)
    s += bd.Pos(0, (P.BAND_Y + y1) / 2) * bd.Rectangle(2 * P.BAND_HX, y1 - P.BAND_Y)
    s += bd.Pos(0, (P.FLAP_Y0 + P.FLAP_Y1) / 2) * bd.Rectangle(
        2 * (P.FLAP_HX - P.FLAP_R), P.FLAP_Y1 - P.FLAP_Y0
    )
    inner = [v for v in s.vertices() if abs(abs(v.X) - P.DECK_HX) < P.LAP and P.REAR_Y < v.Y]
    return bd.fillet(inner, P.CUT_R)


def _flap():
    """Side flap: a tight bend off the deck edge, then straight down."""
    r, t = P.FLAP_R, P.SHELL_T
    x0 = P.FLAP_HX - r
    c = (x0, P.TOP - r)
    ring = bd.Pos(*c) * (bd.Circle(r) - bd.Circle(r - t))
    quarter = ring & bd.Pos(x0 + r / 2, P.TOP - r / 2) * bd.Rectangle(r, r)
    leg_h = P.TOP - r - P.FLAP_Z
    leg = bd.Pos(P.FLAP_HX - t / 2, P.FLAP_Z + leg_h / 2) * bd.Rectangle(t, leg_h)
    prof = bd.Plane.XZ * (quarter + leg)
    return bd.extrude(prof, -(P.FLAP_Y1 - P.FLAP_Y0)).moved(bd.Pos(0, P.FLAP_Y0, 0))


def build_shell():
    sheet = bd.extrude(_sheet_profile(), P.FLAP_HX, both=True)
    s = sheet & bd.extrude(_plan(), P.TOP + P.EPS)
    return solid(F.cut("shell", s + both(_flap())))


def _slab(hx, s0, s1, n0, n1):
    """Flat sheet lying on the slope."""
    prof = bd.Polyline(P.slope(s0, n0), P.slope(s1, n0), P.slope(s1, n1), P.slope(s0, n1), close=True)
    return bd.extrude(bd.Plane.YZ * bd.make_face(prof), hx, both=True)


def build_lip():
    return solid(F.cut("lip", _slab(P.BAND_HX + P.EPS, 0, P.LIP_S1, 0, P.LIP_T)))


def build_plate():
    return solid(F.cut("plate", _slab(P.PLATE_HX, *P.PLATE_S, P.LIP_T, P.LIP_T + P.PLATE_T)))


def _gear():
    x, y = P.GEAR_AT
    body = bd.Circle(P.GEAR_R - 1) + bd.PolarLocations(P.GEAR_R - 1, P.GEAR_TEETH) * bd.Rectangle(2, 2)
    body = bd.fillet(body.vertices(), P.STICKER_CUT_R)
    return bd.Pos(x, y) * body


def _dot():
    return bd.Pos(*P.GEAR_AT) * bd.Circle(P.GEAR_HOLE)


def _on_deck(sketch):
    return solid(bd.extrude(bd.Pos(0, 0, P.TOP) * sketch, P.STICKER_T))


def _field(y0, y1):
    return bd.Pos(0, (y0 + y1) / 2) * bd.Rectangle(2 * P.STICKER_HX, y1 - y0)


def build_sticker_blue():
    return _on_deck(_field(P.STICKER_Y[0], P.STICKER_RED[0]) - _gear())


def build_sticker_gear():
    return _on_deck(_gear() - _dot())


def build_sticker_dot():
    return _on_deck(_dot())


def build_sticker_red():
    return _on_deck(_field(*P.STICKER_RED))


def build_sticker_green():
    return _on_deck(_field(P.STICKER_RED[1], P.STICKER_Y[1]))


def under():
    """The space below the shell and lip, used to trim the nose ribs."""
    a = bd.make_face(
        bd.Polyline(
            P.slope(-P.EPS, -P.LAP),
            P.slope(P.SHELL_S0 - P.SHELL_END_GAP, -P.LAP),
            P.slope(P.SHELL_S0 - P.SHELL_END_GAP, -P.SHELL_T - P.LAP),
            P.slope(4 * P.PLATE_S[1], -P.SHELL_T - P.LAP),
            (0, -P.EPS),
            close=True,
        )
    )
    return bd.extrude(bd.Plane.YZ * a, 2 * P.FLAP_HX, both=True)


