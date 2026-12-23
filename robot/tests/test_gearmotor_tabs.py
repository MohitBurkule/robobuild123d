"""A catalog gearmotor's wire port lies on one of its modelled solder tabs, not in the gap between them."""

import numpy as np
import pytest

from robot import catalog, geom


@pytest.mark.parametrize("cid", ["bbb_n10_600rpm", "bbb_n10_1000rpm"])
def test_terminal_port_is_on_a_tab(cid):
    e = catalog.find(cid)
    mesh = geom.geom_for(e.shape, ".", geom.FAST).mesh
    port = np.asarray(e.ports["terminals"], float)
    on_axis = port * [1, 0, 1]   # the old port
    d = mesh.nearest.on_surface([port, on_axis])[1]
    assert d[0] < 0.2 < d[1]
