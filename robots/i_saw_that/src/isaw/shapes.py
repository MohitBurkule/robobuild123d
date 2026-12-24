"""Small shape helpers."""

from __future__ import annotations

from functools import partial

import build123d as bd

from robot.shapes import both, for_side as mirrored, one, slab_x, slab_z, solid_box as span, solid_rod_x as rod_x  # noqa: F401

solid = partial(one, clean="last")


def slot_y(x, y, z0, z1, r):
    """Upright slot through a wall that faces y, its two bottom corners rounded."""
    b = span(x, y, (z0, z1))
    low = [e for e in b.edges().filter_by(bd.Axis.Y) if e.center().Z < z0 + r]
    return b.fillet(r, low)
