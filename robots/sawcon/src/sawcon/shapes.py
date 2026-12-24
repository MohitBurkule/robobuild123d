"""Small shape helpers shared by the Sawcon parts."""

from __future__ import annotations

from functools import partial

from robot.shapes import convex, one, slab_x, solid_box as span, solid_rod_x as rod_x, solid_rod_z as rod_z  # noqa: F401

solid = partial(one, clean="last")
