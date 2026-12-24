"""A slotted cheese head (ISO 1207) is drawn with its slot and carries a drive the checks can read."""
import numpy as np

from robot import catalog, geom
from robot.cad import fastener_catalog
from robot.checks.drive_recess import recess_depth
from robot.world import fastener_shape


def test_m3_cheese_head_has_its_size_and_a_slot_right_across():
    shape = fastener_shape(3.0, 10.0, head="cheese")
    assert catalog.has_drive_recess(shape)
    mesh = geom.geom_for(shape, None).mesh
    lo, hi = mesh.bounds
    dk, k = fastener_catalog.head(3.0, "cheese")
    assert np.allclose([hi[0] - lo[0], -lo[2], hi[2]], [dk, k, 10.0], atol=0.05)
    for x in (0.0, 0.4 * dk):                    # as deep near the rim as in the middle
        assert abs(recess_depth(mesh, (x, 0, 0), (0, 0, 1)) - fastener_catalog.drive_key(3.0, "cheese")[1]) < 0.05
    assert recess_depth(mesh, (0, 1.5, 0), (0, 0, 1)) < 0.01


def test_a_plain_disc_still_counts_as_no_drive():
    assert not catalog.has_drive_recess(catalog.at(catalog.cyl(2.75, 2.0), 0, 0, 0))
