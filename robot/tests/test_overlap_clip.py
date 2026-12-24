"""Overlaps on solids cut down to the neighbourhood give the same answer as on the whole solids."""

from types import SimpleNamespace

import numpy as np
import pytest
import trimesh
from scipy.spatial import QhullError

from robot import measure
from robot.checks import contain
from robot.world import Body


def _body(mesh, at=(0, 0, 0)):
    M = np.eye(4)
    M[:3, 3] = at
    return Body("b", "part", SimpleNamespace(mesh=mesh), M, None)


@pytest.fixture
def plate():
    """A 90 mm ring wall with enough vertices to be clipped."""
    return _body(trimesh.creation.annulus(r_min=40, r_max=45, height=30, sections=720))


def _whole(a, b, shift):
    inter = a.manifold.translate(tuple(shift)) ^ b.manifold
    return float(inter.volume())


def test_clipped_overlap_equals_the_whole(plate):
    pin = _body(trimesh.creation.cylinder(radius=1.0, height=12, sections=32))
    seen = 0
    for x in np.arange(30, 52, 0.7):
        for z in (0.0, 9.3, 20.0):
            sh = np.array([x, 0.0, z])
            o = measure._overlap(pin, plate, sh, pin.aabb + sh, None)
            assert o.volume == pytest.approx(_whole(pin, plate, sh), abs=1e-3)
            seen += o.volume > 0.1
    assert seen > 10 and len(plate._clips[1]) < 20   # real overlaps, and neighbouring steps share a clip


def test_clip_follows_a_body_that_moves(plate):
    pin = _body(trimesh.creation.cylinder(radius=1.0, height=12, sections=32), (42.5, 0, 0))
    z = np.zeros(3)
    assert measure._overlap(pin, plate, z, pin.aabb, None).volume > 30
    plate.M = plate.M.copy()
    plate.M[0, 3] = 20.0
    plate._mesh = plate._man = None
    assert measure._overlap(pin, plate, z, pin.aabb, None).volume == 0.0


def test_containment_hull_survives_a_qhull_failure(plate, monkeypatch):
    real, calls = contain.Delaunay, []

    def flaky(V, **kw):
        calls.append(kw)
        if not kw:
            raise QhullError("QH6417 qhull precision error (qh_merge_twisted)")
        return real(V, **kw)

    monkeypatch.setattr(contain, "Delaunay", flaky)
    hull, V = contain._hull([plate])
    assert len(calls) == 2 and len(V) == len(plate.mesh.vertices)
    assert list(hull.find_simplex([[0, 0, 0], [60, 0, 0]]) >= 0) == [True, False]


def test_teardown_with_a_record_of_tried_slides_takes_the_same_steps(monkeypatch):
    from robot import spec
    from robot.checks import Options, assembly, verify

    def box(id, kind, size, at):
        return {"id": id, "kind": kind, "shape": {"type": "box", "size": size}, "at": at, "material": "steel", "process": "cnc"}

    # a closed box: the core is tried again and again until the walls and the roof have gone
    d = {"name": "t", "parts": [box("base", "structure", [40, 40, 3], [0, 0, 0]), box("core", "other", [8, 8, 8], [0, 0, 6]),
                                box("roof", "other", [40, 40, 2], [0, 0, 20])]
         + [box(f"w{i}", "other", s, a) for i, (s, a) in enumerate((([2, 40, 16], [-19, 0, 10]), ([2, 40, 16], [19, 0, 10]),
                                                                    ([34, 2, 16], [0, -19, 10]), ([34, 2, 16], [0, 19, 10])))]}

    def steps():
        rep = verify(spec.Spec(d), Options(fast=True, only=["assembly"]))
        return [vars(s) for s in rep.assembly], [f.message for f in rep.findings if f.group == "assembly"]

    kept = steps()
    fresh = lambda ctx, members, d, base, offs, present: {"k": 0, "last": {}}  # noqa: E731
    monkeypatch.setattr(assembly, "_resume", fresh)
    assert kept == steps() and len(kept[0]) == 6
