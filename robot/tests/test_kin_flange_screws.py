"""A stator screw that ends inside its motor's own base flange cannot rub the bell; one that pokes out of it can."""
import numpy as np
import pytest

from robot import catalog, geom, world, xform
from robot.checks.kinematics import in_base_flange


def _screw(tip_past_back, M, cat):
    """An M2 screw from behind the motor whose tip is this far past the back of the base."""
    g = geom.geom_for(world.fastener_shape(2.0, 6.0), None, geom.FAST).mesh.copy()   # runs along +z from its head seat
    g.apply_transform(xform.rotation_about(np.zeros(3), np.array([0, 1.0, 0]), 90.0))
    g.apply_translation([cat.props["body_x"][0] + tip_past_back - 6.0, 4.5, 0])
    return g.apply_transform(M)


@pytest.mark.parametrize("M", [np.eye(4), xform.rotation_about(np.array([3.0, 1, 2]), np.array([0, 0, 1.0]), 70.0)])
def test_only_a_screw_that_stays_in_the_flange(M):
    cat = catalog.find("tc1404_3800kv") or next(c for c in catalog.catalog() if "1404" in c.id and (c.props or {}).get("base_h"))
    h = cat.props["base_h"]
    assert in_base_flange(_screw(h - 0.2, M, cat), M, cat)
    assert not in_base_flange(_screw(h + 0.2, M, cat), M, cat)


def test_unknown_flange_gives_no_exemption():
    cat = next(c for c in catalog.catalog() if c.kind == "weapon_motor" and "base_h" not in (c.props or {}))
    assert not in_base_flange(geom.geom_for(world.fastener_shape(2.0, 6.0), None, geom.FAST).mesh, np.eye(4), cat)
