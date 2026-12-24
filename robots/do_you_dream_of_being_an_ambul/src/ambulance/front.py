"""Purple front module: a beam across the tub with two sloping prongs, one side profile for all of it."""

import build123d as bd

from robot.shapes import box as bx, one as solid, pair as both, yz_face

from . import fasteners as F, params as P


def _slope():
    """Fall of the main ramp per mm forward."""
    y1, z1 = P.PROFILE[0]
    return (P.PEAK_Z - z1) / (y1 - P.BODY_Y1)


def _facet(ridge, foot):
    """Wedge that takes a prong side from its foot in to its ridge along the main slope (+x side, x > 0)."""
    slope = _slope()
    out = 1 if foot > ridge else -1
    k = (P.FACET_H + P.EPS * 10) / P.FACET_H  # run the plane past the ridge
    y0, far = P.BODY_Y1 - P.EPS, P.PROFILE[-1][0] + P.EPS
    if out < 0:
        y0 = P.WALL_Y

    def section(y):
        top = P.PEAK_Z - slope * (y - P.BODY_Y1)
        low = top - P.FACET_H
        x_up = foot + (ridge - foot) * k
        side = foot + out * 10 * P.EPS
        z_up = low + P.FACET_H * k
        pts = [(foot, low), (x_up, z_up), (side, z_up), (side, low)]
        return bd.Plane(origin=(0, y, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * bd.make_face(bd.Polyline(*pts, close=True))

    return bd.loft([section(y0), section(far)], ruled=True)


def build():
    blunt = P.PEAK_Z - _slope() * P.PEAK_FLAT
    pts = [
        (P.BODY_Y1, P.MOD_Z0),
        (P.BODY_Y1, blunt),
        (P.BODY_Y1 + P.PEAK_FLAT, blunt),
        *P.PROFILE,
        (P.PROFILE[-1][0], P.MOD_Z0),
    ]
    m = bd.extrude(yz_face(bd.Polyline(*pts, close=True)), P.FOOT_OUT, both=True)
    recess = bx(-P.FOOT_IN, P.FOOT_IN, P.WALL_Y, P.PROFILE[-1][0] + P.EPS * 10, P.MOD_Z0 - P.EPS, P.PEAK_Z + P.EPS)
    recess = bd.fillet(recess.edges().filter_by(bd.Axis.Z), P.RECESS_R)
    m -= recess
    for cutter in (_facet(P.RIDGE_OUT, P.FOOT_OUT), _facet(P.RIDGE_IN, P.FOOT_IN)):
        for c in both(cutter):
            m -= c
    m += both(key(0.0))
    return solid(F.cut("module", m))


def key(grow):
    """Square key on the back of the module (grow > 0: its pocket in the tub wall)."""
    hx, hz = P.KEY_HX + grow, P.KEY_HZ + grow
    return bx(
        P.KEY_X - hx,
        P.KEY_X + hx,
        P.BODY_Y1 - P.KEY_L - grow,
        P.BODY_Y1 + P.EPS,
        P.KEY_Z - hz,
        P.KEY_Z + hz,
    )
