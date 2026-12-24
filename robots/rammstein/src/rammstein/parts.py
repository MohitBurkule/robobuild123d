"""Rammstein: bumper, front pods, ramp, wheels and pads in robot coordinates; wheels and pads round their own middle.

The rear bumper and the two front pods are separate prints, each held by a lug under the plates' wide band. The ramp is
one bent titanium sheet screwed sideways into the front pods.
"""
import math

import build123d as bd

from robot.cad.parts_lib import both, plan_profile as prism_xy, span as slab

from . import core, decals, params as P
from .common import holes, prism_yz, soften

BIG = 60.0                    # past the robot's edge in any direction


def lug(e):
    """Right-hand lug of the bumper (e = -1) or pod (e = +1): it lies between the plates, one bolt through it."""
    section = [(P.HALF_W, -P.CORE_Z), (P.HALF_W, P.CORE_Z), (P.LUG_IN, P.CORE_Z), (P.LUG_IN, P.LUG_BEVEL - P.CORE_Z),
               (P.LUG_IN + P.LUG_BEVEL, -P.CORE_Z)]
    body = bd.extrude(bd.make_face(bd.Polyline(*[(x, 0, z) for x, z in section], close=True)), P.LUG_Y - P.GAP / 2,
                      dir=(0, 1, 0))
    body = bd.Pos(0, P.GAP / 2, 0) * body
    body += slab(P.HALF_W - P.BUMPER_WALL, P.HALF_W, P.GAP / 2, P.LUG_STEP + 1, -P.CORE_Z, P.CORE_Z)
    return body if e > 0 else bd.mirror(body, bd.Plane.XZ)


def leaning(points_low, front_y):
    """Prism whose rear points run back with height while its front edge stays put."""
    def ring(z):
        d = P.LEAN * (z + P.POD_Z)
        return bd.Polyline(*[(x, y if y == front_y else y - d, z) for x, y in points_low], close=True)
    lo, hi = ring(-P.POD_Z), ring(P.POD_Z)
    return bd.loft([bd.make_face(lo), bd.make_face(hi)], ruled=True)


def shifted(points, dy, front_y, z0, z1):
    """Upright prism over the outline with its rear points moved by `dy`."""
    return prism_xy([(x, y if y == front_y else y + dy) for x, y in points], z0, z1)


def bumper():
    f, t = -P.LUG_STEP, core.BUMPER_INSET
    half = [(P.NOTCH_IN, P.NOTCH_Y), (P.LOBE_IN, P.REAR_Y), (P.HALF_W, P.REAR_Y), (P.HALF_W, f)]
    outline = half + [(-x, y) for x, y in reversed(half)]
    outer = leaning(outline, f) & shifted(outline, P.EDGE_LAND - 2 * P.LEAN * P.POD_Z, f, -P.POD_Z, P.POD_Z)
    xi, step = P.HALF_W - P.BUMPER_WALL, P.BUMPER_WALL / 2
    inner = [(P.NOTCH_IN + step, P.NOTCH_Y + t), (P.LOBE_IN + step, P.REAR_Y + t), (xi, P.REAR_Y + t), (xi, f + 1)]
    hollow = inner + [(-x, y) for x, y in reversed(inner)]
    b = outer - leaning(hollow, f + 1) - shifted(hollow, -P.EDGE_LAND, f + 1, -P.POD_Z, 0)
    b = bd.fillet(b.edges().filter_by(lambda e: abs(abs(e.center().X) - P.HALF_W) < 1e-2
                                      and abs(e.tangent_at(0.5).Z) > 0.5 and e.center().Y < f - 1
                                      and e.length > P.EDGE_LAND * 2), P.BUMPER_EDGE_R)
    b = soften(b + both(lug(-1)), r=P.LUG_R)
    return b - holes([p for p in P.BAND_BOLTS if p[1] < 0], P.M2_CLEAR, -P.POD_Z, P.POD_Z)


def pod():
    """Right front pod: outer wall of the front wheel well, cut to the ramp's back face."""
    xi = P.HALF_W - P.POD_WALL
    y_top, z_top = P.ramp_point(0, P.SHEET_T + P.FIT)

    def on_ramp(z):
        return y_top + (z_top - z) / math.tan(math.radians(P.RAMP_DEG))
    toe = P.POD_TOE - P.POD_Z
    pts = [(P.LUG_STEP, -P.POD_Z), (P.LUG_STEP, P.POD_Z - P.POD_CHAMFER), (P.LUG_STEP + P.POD_CHAMFER, P.POD_Z), (on_ramp(P.POD_Z), P.POD_Z),
           (on_ramp(toe), toe), (on_ramp(toe), -P.POD_Z)]
    p = prism_yz(pts, xi, P.HALF_W)
    # the outer edge along the ramp follows the sheet's bend
    p = bd.fillet(p.edges().filter_by(lambda e: abs(e.center().X - P.HALF_W) < 1e-2 and e.center().Y > P.RAMP_TOP_Y
                                      and min(abs(e.tangent_at(0.5).Y), abs(e.tangent_at(0.5).Z)) > 1e-1), P.SHEET_R)
    p += lug(1)
    # inner tab ahead of the wheel, screwed to the core's front wall
    y1 = P.TAB_Y + P.TAB_T
    p += slab(P.TAB_X - P.BOSS_R, xi, P.TAB_Y, y1, P.TAB_BOTTOM, P.TAB_TOP)
    p += slab(P.TAB_X - P.BOSS_R, P.TONGUE, P.FRONT_Y, y1, P.TAB_BOTTOM, P.TAB_TOP)
    p = soften(p, r=P.LUG_R)
    p -= holes([(P.BAND_BOLT_X, P.BAND_BOLT_Y)], P.M2_CLEAR, -P.POD_Z, P.POD_Z)
    p -= bd.Pos(P.TAB_X, y1, P.TAB_Z) * bd.Rot(90, 0, 0) * bd.Cylinder(P.M2_CLEAR, BIG)
    for y, z in P.RAMP_BOLTS:
        p -= bd.Pos(P.HALF_W - P.INSERT_L / 2 + 0.5, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(P.INSERT_R, P.INSERT_L + 1)
    return p


def ramp():
    """One titanium sheet: a full-width face, both edges folded back along the pods."""
    t, r = P.SHEET_T, P.SHEET_R
    x_out = P.HALF_W + P.RAMP_FIT + t
    with bd.BuildPart() as bp:
        with bd.BuildSketch():                                  # x across, y = -depth behind the outer face
            with bd.BuildLine():
                bd.Polyline((-x_out, -P.FLANGE), (-x_out, 0), (x_out, 0), (x_out, -P.FLANGE))
                bd.fillet(bd.vertices().filter_by(lambda v: abs(v.Y) < 1e-6), r + t)
                bd.offset(amount=t, side=bd.Side.RIGHT)
            bd.make_face()
        bd.extrude(amount=P.RAMP_LEN)
    s = bp.part
    # the flanges stop above the floor; a relief slot ends each bend and the lip runs flat to the full width
    cut, relief = P.FLANGE_END * P.RAMP_LEN, P.RELIEF
    s -= slab(-x_out - 1, x_out + 1, -P.FLANGE - 1, 1, cut, P.RAMP_LEN + 1)
    lip = slab(-x_out + r + t, x_out - r - t, -t, 0, cut, cut + relief) + slab(-x_out, x_out, -t, 0, cut + relief, P.RAMP_LEN)
    lip = bd.fillet(lip.edges().filter_by(bd.Axis.Y).group_by(bd.Axis.Z)[-1], P.LIP_R)
    s += lip
    # local z runs down the ramp, local y is its outward normal
    a = math.radians(P.RAMP_DEG)
    pl = bd.Plane(origin=(0, P.RAMP_TOP_Y, P.RAMP_TOP_Z), x_dir=(1, 0, 0), z_dir=(0, math.cos(a), -math.sin(a)))
    s = pl * s if (pl.y_dir.Z > 0) else bd.Plane(origin=pl.origin, x_dir=(-1, 0, 0), z_dir=pl.z_dir) * s
    for y, z in P.RAMP_BOLTS:
        s -= bd.Pos(0, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(P.M2_CLEAR, 2 * x_out + 2)
    return s


def wheel():
    """Ribbed TPU wheel on the x axis: rim, web and D-bored hub in one print; +x is the outside."""
    w = bd.extrude(bd.Circle(P.WHEEL_R), P.WHEEL_W / 2, both=True)
    pocket = bd.Circle(P.WHEEL_R - P.RIM) - bd.Circle(P.HUB_R)
    for z in (P.WEB / 2, -P.WHEEL_W / 2):
        w -= bd.Pos(0, 0, z) * bd.extrude(pocket, (P.WHEEL_W - P.WEB) / 2)
    w -= bd.PolarLocations(P.WHEEL_R, P.TREAD_N) * bd.Box(2 * P.TREAD_DEPTH, P.TREAD_GAP, 2 * P.WHEEL_W)
    flat = P.MOT.flat + P.BORE_FIT
    bore = bd.Circle(P.MOT.shaft_r + P.BORE_FIT) - bd.Pos(0, flat + P.WHEEL_R / 2) * bd.Rectangle(P.WHEEL_R, P.WHEEL_R)
    w -= bd.Pos(0, 0, -P.WHEEL_W) * bd.extrude(bore, 2 * P.WHEEL_W)
    # local z -> +x, local y (flat side) -> +z
    return bd.Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * w


def pad():
    """TPU strip clamped between a motor and the top plate."""
    return bd.Box(P.MOT.length - 2, P.MOT.width - 1, P.PAD_T)


PARTS = {
    "core": core.core, "top_plate": core.top_plate, "bottom_plate": core.bottom_plate,
    "bumper": bumper, "pod_r": pod, "pod_l": lambda: bd.mirror(pod(), bd.Plane.YZ), "ramp": ramp, "wheel": wheel, "pad": pad,
    "logo": lambda: decals.sticker_back("logo"), "logo_ink": lambda: decals.sticker_ink("logo"),
    "title": lambda: decals.sticker_back("title"), "title_ink": lambda: decals.sticker_ink("title"),
}
