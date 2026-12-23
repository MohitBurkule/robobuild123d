"""meshq answers what trimesh answers (closest point, inside, first ray hit), with libigl and without it."""

import numpy as np
import pytest
import trimesh

from robot import meshq


def _part():
    """A box with a through bore and a blind pocket: concave, with flat and curved faces."""
    box = trimesh.creation.box((20, 14, 8))
    bore = trimesh.creation.cylinder(3, 20, sections=48)
    pocket = trimesh.creation.box((5, 5, 5)).apply_translation((6.5, 0, 3))
    return trimesh.boolean.difference([box, bore, pocket], engine="manifold")


@pytest.fixture(params=["igl", "trimesh"])
def engine(request, monkeypatch):
    if request.param == "trimesh":
        monkeypatch.setattr(meshq, "igl", None)
    elif meshq.igl is None:
        pytest.skip("libigl not installed")


def test_matches_trimesh(engine):
    m, r = _part(), np.random.default_rng(0)
    P = r.uniform(m.bounds[0] - 1, m.bounds[1] + 1, (400, 3))
    cp, d, tri = meshq.closest(m, P)
    assert np.allclose(d, trimesh.proximity.closest_point(m, P)[1], atol=1e-6)
    assert np.allclose(np.linalg.norm(P - cp, axis=1), d, atol=1e-6) and tri.max() < len(m.faces)
    assert (meshq.contains(m, P) == m.contains(P)).all()
    D = r.normal(size=P.shape)
    D /= np.linalg.norm(D, axis=1)[:, None]
    t, tri = meshq.first_hit(m, P, D)
    assert ((tri >= 0) == m.ray.intersects_any(P, D)).all() and (np.isfinite(t) == (tri >= 0)).all()
    loc, ri, _ = m.ray.intersects_location(P, D, multiple_hits=False)
    assert np.allclose(t[ri], np.linalg.norm(loc - P[ri], axis=1), atol=1e-6)


def test_ray_leaving_a_face_reports_the_next_one(engine):
    m = trimesh.creation.box((4, 4, 4))
    t, tri = meshq.first_hit(m, [[0.3, 0.2, 2.0], [0.3, 0.2, 2.0]], [[0, 0, -1], [0, 0, 1]])
    assert t[0] == pytest.approx(4.0, abs=1e-6) and tri[1] == -1 and np.isinf(t[1])


def test_a_ray_along_the_outline_is_a_hit(engine):
    """Pulling a 4 mm block straight at an equal block 18 mm away is blocked, though only corners and edges line up."""
    m = trimesh.creation.box((4, 4, 4)).apply_translation((20, 0, 0))
    O = [[0, 2, 2], [0, -2, 2], [0, 2, 0], [0, 0, -2], [0, 2.01, 0]]
    t, _ = meshq.first_hit(m, O, np.tile([1.0, 0, 0], (5, 1)))
    assert np.allclose(t[:4], [18, 18, 18, 18], atol=5) and np.isinf(t[4])


def test_side_of_the_nearest_face_agrees_with_the_winding_number():
    if meshq.igl is None:
        pytest.skip("libigl not installed")
    m, r = _part(), np.random.default_rng(1)
    V, F, tree = meshq._arrays(m)
    side = meshq._side(m, V, F, tree)
    P = np.vstack([V + r.normal(0, 1e-3, V.shape) for _ in range(5)]      # around corners and edges
                  + [r.uniform(*m.bounds, (1000, 3))])
    yes, sure = side(P, *tree.squared_distance(V, F, np.ascontiguousarray(P)))
    w = np.rint(meshq.igl.winding_number(V, F, np.ascontiguousarray(P))).astype(int) == 1
    assert sure.mean() > 0.95 and (yes[sure] == w[sure]).all()


def test_side_is_not_used_on_an_open_or_doubled_mesh():
    if meshq.igl is None:
        pytest.skip("libigl not installed")
    box = trimesh.creation.box((4, 4, 4))
    hole = box.copy()
    hole.update_faces(np.arange(12) > 1)
    overlap = trimesh.util.concatenate([box, box.copy().apply_translation((1, 0, 0))])
    for m in (hole, overlap):
        assert meshq._side(m, *meshq._arrays(m)) is None


def test_a_point_on_the_surface_is_not_inside():
    if meshq.igl is None:
        pytest.skip("libigl not installed")
    m = trimesh.creation.box((4, 4, 4))
    g = np.linspace(-2, 2, 5)
    P = np.stack(np.meshgrid(g, g, [2.0]), -1).reshape(-1, 3)
    assert not meshq.contains(m, P).any() and meshq.contains(m, P - [0, 0, 1e-3])[12]


def test_open_mesh_and_edited_mesh():
    m = trimesh.creation.box((4, 4, 4))
    assert meshq.contains(m, [[0, 0, 0]])[0]
    m.apply_translation((10, 0, 0))   # the cached tree follows an edit
    assert not meshq.contains(m, [[0, 0, 0]])[0] and meshq.distance(m, [[0, 0, 0]])[0] == pytest.approx(8.0)
    m.update_faces(np.arange(12) > 1)
    called = []
    meshq.contains(m, [[8.2, 0, 0], [10, 0, 0]], slow=lambda _m, Q: called.append(len(Q)) or np.zeros(len(Q), bool))
    assert called if meshq.igl is not None else True


def test_empty_input(engine):
    m = trimesh.creation.box((4, 4, 4))
    E = np.zeros((0, 3))
    assert len(meshq.distance(m, E)) == len(meshq.contains(m, E)) == len(meshq.first_hit(m, E, E)[0]) == 0
