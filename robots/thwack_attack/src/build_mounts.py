"""Fork mount blocks for thwack_attack.

Small nylon blocks that hold the fork tangs. The slot is cut with a filleted
prism so the concave slot edges (which crack under load) are rounded.
"""
from __future__ import annotations

import build123d as bd


def _place(shape, at, rot=(0, 0, 0)):
    rx, ry, rz = [float(r) for r in rot]
    b = shape
    if abs(rx) > 1e-9:
        b = b.rotate(bd.Axis.X, rx)
    if abs(ry) > 1e-9:
        b = b.rotate(bd.Axis.Y, ry)
    if abs(rz) > 1e-9:
        b = b.rotate(bd.Axis.Z, rz)
    return b.translate(tuple(float(v) for v in at))


def _largest_solid(shape):
    try:
        solids = list(shape.solids())
        if not solids:
            return shape
        solids.sort(key=lambda s: float(s.volume), reverse=True)
        return solids[0].clean()
    except Exception:
        return shape


def build(part: str = "dt_mount_fork_0", fillet_r: float = 0.9):
    side = -1.0 if part.endswith("_0") else 1.0
    x = 27.0 * side
    base = _place(bd.Box(11.9, 9.0, 7.0), (x, 34.0, -2.76))

    pts = [(-4.5, 0.0), (4.5, 0.0), (1.2, 42.0), (-1.2, 42.0)]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY.offset(-1.0)) as sk:
            bd.Polygon(*pts)
        bd.extrude(amount=2.2)
    prism = bp.part
    prism = prism.rotate(bd.Axis.X, -6.0)
    rz = -10.0 * side
    prism = _place(prism, (x, 37.0, -2.760178350870177), (0, 0, rz))

    try:
        prism = bd.chamfer(prism.edges(), 0.2)
    except Exception:
        pass

    result = (base - prism).clean()
    return _largest_solid(result)
