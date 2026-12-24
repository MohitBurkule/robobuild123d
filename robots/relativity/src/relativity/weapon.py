"""Weapon stack, top to bottom: MR52 bearing in the nose, 1806 (bell down), asymmetric steel blade, hub disc / skid."""
import math
from functools import lru_cache

import build123d as bd

from . import params as P
from .shapes import rod_z


def _bell_holes(r):
    return bd.Sketch() + bd.PolarLocations(P.BELL_PCD / 2, 4, start_angle=45) * bd.Circle(r)


def _long_arm():
    """12 mm bar that flares to the fishtail; the end is slightly concave."""
    half, tip, flare = P.ARM_W / 2, P.FISH_W / 2, P.ARM_R - P.FISH_FLARE
    top = bd.Line((0, half), (flare, half)) + bd.RadiusArc((flare, half), (P.ARM_R, tip), P.FISH_FLARE * 1.4)
    bottom = bd.mirror(top, about=bd.Plane.XZ)
    end = bd.ThreePointArc((P.ARM_R, tip), (P.ARM_R - P.FISH_SAG, 0), (P.ARM_R, -tip))
    return bd.make_face(top + end + bottom + bd.Line((0, half), (0, -half)))


def _crescent(hole_r):
    """Axe-shaped short end: round outer edge, two swept-back horns, one large hole that sets the balance."""
    tx, ty = P.CRES_TIP
    neck = P.BLADE_NECK / 2
    root = (neck, neck)
    side = bd.TangentArc(root, (tx, ty), tangent=(1, 0))
    outer = bd.ThreePointArc((tx, ty), (P.CRES_R, 0), (tx, -ty))
    body = bd.make_face(bd.Line((0, neck), root) + side + outer + bd.mirror(side, about=bd.Plane.XZ)
                        + bd.Line((neck, -neck), (0, -neck)) + bd.Line((0, -neck), (0, neck)))
    return bd.Rot(0, 0, 180) * (body - bd.Pos(P.CRES_HOLE_X, 0) * bd.Circle(hole_r) if hole_r else body)


def _profile(hole_r):
    outline = _long_arm() + _crescent(0) + bd.Circle(P.BLADE_NECK / 2)
    inner_r = 1.0   # laser-friendly inside corners: grow then shrink rounds only the concave ones
    face = bd.offset(bd.offset(outline, inner_r), -inner_r)
    tip_r = 0.6     # no knife edge on the crescent's horns
    face = bd.offset(bd.offset(face, -tip_r), tip_r)
    face -= bd.Pos(-P.CRES_HOLE_X, 0) * bd.Circle(hole_r)
    for r in P.ARM_HOLES:
        face -= bd.Pos(r, 0) * bd.Circle(P.ARM_HOLE_D / 2)
    return face - _bell_holes(1.1) - bd.Circle(P.SHAFT_R + 0.1)


@lru_cache(maxsize=1)
def balance_hole_r():
    """Radius of the crescent's hole that puts the blade's mass centre on the spin axis (secant on the first moment)."""
    def moment(r):
        f = _profile(r)
        return f.center(bd.CenterOf.MASS).X * f.area
    r0, r1 = P.CRES_R / 5, P.CRES_R / 4
    m0, m1 = moment(r0), moment(r1)
    while abs(m1) > 0.01:
        r0, r1, m0 = r1, r1 - m1 * (r1 - r0) / (m1 - m0), m1
        m1 = moment(r1)
    return r1


def blade():
    """Laser-cut 3 mm plate, local frame: underside z = 0, long arm along +x."""
    return bd.extrude(_profile(balance_hole_r()), P.BLADE_T)


def hub():
    """Turned black disc under the blade: clamps it to the bell, spins, and is the front skid. Top face z = 0."""
    edge = 1.0
    disc = bd.Pos(0, 0, -P.HUB_H / 2) * bd.Cylinder(P.HUB_R, P.HUB_H)
    disc = bd.chamfer(disc.edges().group_by(bd.Axis.Z)[0], edge)
    holes = bd.extrude(_bell_holes(1.1), -P.HUB_H)
    heads = bd.extrude(bd.Pos(0, 0, -P.HUB_GRIP) * _bell_holes(2.1), -P.HUB_H)
    return disc - holes - heads - rod_z(P.SHAFT_R + 0.05, P.SHAFT_Z0 - P.HUB_H, 0, 0, 0)


def shaft():
    """Motor's own 2 mm shaft, long enough to reach the nose bearing. World frame."""
    return rod_z(P.SHAFT_R, P.SHAFT_Z0, P.NOSE_TOP - P.SKIN, 0, 0)


def bearing():
    b = P.BEARING
    z0 = P.NOSE_TOP - P.NOSE_T
    return rod_z(b["od"] / 2, z0, z0 + b["w"], 0, 0) - rod_z(b["bore"] / 2, z0, z0 + b["w"], 0, 0)
