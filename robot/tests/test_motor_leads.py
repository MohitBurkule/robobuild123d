"""The phase leads drawn on a catalogue outrunner leave its mount holes open."""
import numpy as np
import pytest

from robot import catalog, cots_alts, geom

IDS = [e.id for e in cots_alts.entries() if e.kind == "weapon_motor" and "base_r" in (e.props or {}) and e.props.get("mount_holes")
       and all(h[0] / 2 + h[2] / 2 < e.props["base_r"] for h in e.props["mount_holes"])]   # holes in the base flange


def test_some_motors_are_covered():
    assert "bbb_be1806_2300kv" in IDS


@pytest.mark.parametrize("cid", IDS)
def test_mount_holes_are_open(cid):
    e = catalog.find(cid)
    mesh = geom.geom_for(e.shape, ".", geom.FAST).mesh
    x0 = e.props["body_x"][0]
    depth = np.linspace(0.2, min(1.5, e.props["base_h"] - 0.2), 8)
    for h in e.props["mount_holes"]:
        pcd, n = h[:2]
        for shape in cots_alts.bolt_circle(pcd, n, h[3] if len(h) > 3 else 45.0):
            y, z = np.asarray(shape, float)[-2:]
            P = np.stack([x0 + depth, np.full(8, y), np.full(8, z)], 1)
            assert not mesh.contains(P).any()
