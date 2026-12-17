"""Fork mount blocks for thwack_attack.

Small nylon blocks that hold the fork tangs. The slot is a through-cut with a
2D-rounded trapezoid profile so concave slot edges are filleted.
"""
from __future__ import annotations

import build123d as bd

# Mount block (mm)
BLOCK_W = 11.9
BLOCK_D = 9.0
BLOCK_H = 7.0
BLOCK_Y = 34.0
BLOCK_Z = -2.76

# Fork slot (trapezoid profile, through-cut)
SLOT_Z_OFFSET = -6.0
SLOT_DEPTH = 12.0
SLOT_Y0 = 0.0
SLOT_Y1 = 42.0
SLOT_HALF_W_BOTTOM = 4.8
SLOT_HALF_W_TOP = 1.5
SLOT_TILT_X_DEG = -6.0
SLOT_TILT_Z_DEG = -10.0
SLOT_AT_Y = 37.0
SLOT_AT_Z = -2.760178350870177

OUTER_EDGE_FILLET = 0.8
SKETCH_FILLET_TRIES = (1.2, 1.0, 0.9, 0.8, 0.7, 0.6)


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


def build(part: str = "dt_mount_fork_0", fillet_r: float = 1.2):
    side = -1.0 if part.endswith("_0") else 1.0
    x = 27.0 * side
    base = _place(bd.Box(BLOCK_W, BLOCK_D, BLOCK_H), (x, BLOCK_Y, BLOCK_Z))

    # Through-cut slot with a 2D-rounded trapezoid profile. Rounding the
    # sketch corners removes sharp concave edges in the resulting cut.
    pts = [
        (-SLOT_HALF_W_BOTTOM, SLOT_Y0),
        (SLOT_HALF_W_BOTTOM, SLOT_Y0),
        (SLOT_HALF_W_TOP, SLOT_Y1),
        (-SLOT_HALF_W_TOP, SLOT_Y1),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY.offset(SLOT_Z_OFFSET)) as sk:
            bd.Polygon(*pts)
            for rr in SKETCH_FILLET_TRIES:
                try:
                    bd.fillet(sk.vertices(), rr)
                    break
                except Exception:
                    pass
        bd.extrude(amount=SLOT_DEPTH)
    prism = bp.part
    prism = prism.rotate(bd.Axis.X, SLOT_TILT_X_DEG)
    rz = SLOT_TILT_Z_DEG * side
    prism = _place(prism, (x, SLOT_AT_Y, SLOT_AT_Z), (0, 0, rz))

    result = _largest_solid((base - prism).clean())

    # Round outer vertical edges (convex, print-friendly).
    try:
        result = bd.fillet(result.edges().filter_by(bd.Axis.Z), OUTER_EDGE_FILLET).clean()
        result = _largest_solid(result)
    except Exception:
        pass
    return result
