import trimesh

from robot import geom, world
from robot.checks.drive_recess import recess_depth


def _mesh(head, drive=True):
    g = geom.geom_for(world.fastener_shape(3, 10, head=head), None, geom.FINE)
    return trimesh.Trimesh(g.mesh.vertices, g.mesh.faces) if hasattr(g, "mesh") else g


def test_every_head_style_has_a_recess():
    for head in (None, "countersunk", "button"):
        assert recess_depth(_mesh(head), [0, 0, 0], [0, 0, 1]) > 0.3, head


def test_plain_disc_head_has_none():
    m = trimesh.creation.cylinder(radius=3, height=2)
    m.apply_translation([0, 0, -1])
    assert recess_depth(m, [0, 0, 0], [0, 0, 1]) < 0.01


def test_m3_countersunk_socket_is_din_7991_2mm_af_by_1p9_deep():
    from robot.cad import fastener_catalog as fc
    assert fc.drive_key(3.0, "csk") == (2.0, 1.9)
    assert recess_depth(_mesh("countersunk"), [0, 0, 0], [0, 0, 1]) >= 1.8


def test_unmodelled_head_style_is_measured_as_the_cap_screw_it_is_drawn_as():
    from types import SimpleNamespace

    from robot.checks.drive_recess import expected_depth
    pan, cap = (SimpleNamespace(designation="M2x6", head=h) for h in ("pan", None))
    assert expected_depth(pan) == expected_depth(cap) > 0.3
