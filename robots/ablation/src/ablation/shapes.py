"""Small solid helpers shared by the part modules."""

from functools import partial

from robot.shapes import cut, for_side as flip, one as _one, slab_x as yz, solid_box as box, solid_rod as rod  # noqa: F401

one = partial(_one, clean="first")


def fuse(first, *rest):
    return first.fuse(*rest) if rest else first


def common(a, c):
    """Intersection as a single solid."""
    r = a.intersect(c)
    parts = r.solids() if hasattr(r, "solids") else [q for item in r for q in item.solids()]
    return parts[0] if len(parts) == 1 else parts[0].fuse(*parts[1:])
