"""Small solid helpers shared by the Dragoon part builders (world frame)."""

import build123d as bd


def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1))
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def slab(yz, x0, x1, fillet=0.0):
    """Outline in (y, z) extruded from x0 to x1."""
    x0, x1 = sorted((x0, x1))
    sk = bd.Plane.YZ.offset(x0) * bd.Polygon(*yz, align=None)
    if fillet:
        sk = bd.fillet(sk.vertices(), fillet)
    return bd.extrude(sk, x1 - x0, dir=(1, 0, 0)).solid()


def rod(at, axis, r, length):
    return bd.Solid.make_cylinder(r, length, bd.Plane(origin=at, z_dir=axis))


def fuse(*solids):
    out = solids[0]
    for s in solids[1:]:
        out = out.fuse(s)
    return out


def flip(solid):
    """The robot-left twin of a robot-right part."""
    return bd.mirror(solid, about=bd.Plane.YZ)


def one(shape):
    """A boolean result as its single solid."""
    s = shape.clean().solids()
    if len(s) != 1:
        raise ValueError(f"expected one solid, got {len(s)} (volumes {[round(x.volume, 1) for x in s]})")
    return s[0]
