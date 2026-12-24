"""Opt-out sharp internal corner check (robot.checks.sharp_corner)."""

from types import SimpleNamespace as NS

import numpy as np
import trimesh
from shapely.geometry import Point, Polygon

from robot.checks import sharp_corner as S
from robot.finding import BLOCKER, WARNING

L = Polygon([(0, 0), (20, 0), (20, 3), (3, 3), (3, 20), (0, 20)])   # L bracket, inside corner along z at (3, 3)


def bracket(r=0.0, seg=16):
    g = L if r == 0 else L.union(Polygon([(3, 3), (3 + r, 3), (3, 3 + r)]).difference(Point(3 + r, 3 + r).buffer(r, seg)))
    return trimesh.creation.extrude_polygon(g, 10)


def _body(id, m, kind="structure", fastener=False):
    return NS(id=id, mesh=m, kind=kind, fastener=fastener, is_wire=False, aabb=m.bounds,
              inside=lambda P, m=m: m.contains(np.atleast_2d(P)))


def _ctx(m, part_extra=None, raw=None, others=(), material="pla"):
    p = NS(id="br", catalog=None, process="fdm", kind="structure", material=material, _extra=part_extra or {})
    bodies = [_body("br", m)] + list(others)
    world = NS(bodies=bodies, body=lambda i: next((b for b in bodies if b.id == i), None))
    spec = NS(raw=raw or {}, base_dir=".", fasteners=[], connections=[], part=lambda i: None)
    parts = [NS(part=p)] + [NS(part=NS(id=b.id, catalog=None, process="fdm", kind=b.kind, material="pla", _extra={}))
                            for b in others if not b.fastener]
    return NS(r=NS(spec=spec, parts=parts), world=world, metrics={}, not_checked=[])


def _fails(out):
    return [(f.id, f.severity) for f in out if not f.passed]


def test_radius_estimate():
    for r in (0.0, 0.6, 1.0, 2.0):
        m = bracket(r, 4)
        rs = {round(S.local_radius(m, p, t, 4.0)[0], 1) for p, t in S.concave_samples(m)}
        assert rs == {r}


def test_sharp_bracket_fails():
    assert (S.CID, WARNING) in _fails(S.run(_ctx(bracket(0))))


def test_filleted_bracket_passes():
    out = S.run(_ctx(bracket(1.2)))
    assert not _fails(out) and any(f.id == S.CID + ".ok" for f in out)


def test_sharp_with_reason_passes():
    assert not _fails(S.run(_ctx(bracket(0), {"sharp_corners_ok": "soft TPU bumper, it flexes instead of cracking"})))
    raw = {"sharp_ok": [{"part": "br", "near": [3, 3, 5], "r_mm": 6, "reason": "relief slot that carries no load"}]}
    assert not _fails(S.run(_ctx(bracket(0), raw=raw)))


def test_opt_out_without_reason_fails():
    f = _fails(S.run(_ctx(bracket(0), {"sharp_corners_ok": ""})))
    assert ("mfg.sharp_ok_reason", BLOCKER) in f and (S.CID, WARNING) in f
    f = _fails(S.run(_ctx(bracket(0), raw={"sharp_ok": [{"part": "br", "near": [3, 3, 5], "r_mm": 6}]})))
    assert ("mfg.sharp_ok_reason", BLOCKER) in f and (S.CID, WARNING) in f


def test_load_joint_escalates():
    # 0.7 mm fillet: fine as a plain corner (>= 0.5), a blocker beside a fastener seat (< 1.0)
    m = bracket(0.7)
    assert not _fails(S.run(_ctx(m)))
    screw = trimesh.creation.cylinder(1.5, 8)
    screw.apply_translation((5, 5, 5))
    assert (S.CID, BLOCKER) in _fails(S.run(_ctx(m, others=[_body("f1", screw, "fastener", True)])))
    raw = {"sharp_corner_loads": [{"part": "br", "near": [3, 3, 5], "r_mm": 6}]}
    assert (S.CID, BLOCKER) in _fails(S.run(_ctx(bracket(0), raw=raw)))
    deck = trimesh.creation.box((20, 20, 2))
    deck.apply_translation((10, 10, -1))
    assert (S.CID, BLOCKER) in _fails(S.run(_ctx(bracket(0), others=[_body("deck", deck)])))


def test_reference_match_downgrades(tmp_path):
    ref = bracket(0)
    ref.export(tmp_path / "ref.stl")
    raw = {"reference_cad": {"dir": str(tmp_path), "ref_to_world": np.eye(4).tolist(),
                             "parts": [{"part": "br", "file": "ref.stl"}]}}
    out = S.run(_ctx(bracket(0), raw=raw))
    assert not _fails(out) and any("matches original" in f.message for f in out)
    raw["reference_cad"]["parts"][0]["file"] = "ref2.stl"
    bracket(2.0).export(tmp_path / "ref2.stl")
    assert (S.CID, WARNING) in _fails(S.run(_ctx(bracket(0), raw=raw)))


def test_intent_fillet_corner_not_double_reported():
    # the intent rule probes only the section at h: it owns the corner there, not along the whole line (review #11)
    short = trimesh.creation.extrude_polygon(L, 2)
    raw = {"intent": [{"rule": "fillet", "part": "br", "axis": "z", "h": 1, "at": [[3, 3]]}]}
    assert not _fails(S.run(_ctx(short, raw=raw)))
    assert (S.CID, WARNING) in _fails(S.run(_ctx(bracket(0), raw=raw)))   # 10 mm tall: corner far above h=1 is unowned


def test_flexible_capped_at_warning(tmp_path):
    screw = trimesh.creation.cylinder(1.5, 8)
    screw.apply_translation((5, 5, 5))
    f = [_body("f1", screw, "fastener", True)]
    out = _fails(S.run(_ctx(bracket(0), others=f, material="tpu")))
    assert (S.CID, WARNING) in out and (S.CID, BLOCKER) not in out
    bracket(2.0).export(tmp_path / "ref.stl")
    raw = {"reference_cad": {"dir": str(tmp_path), "ref_to_world": np.eye(4).tolist(),
                             "parts": [{"part": "br", "file": "ref.stl"}]}}
    assert (S.CID, BLOCKER) in _fails(S.run(_ctx(bracket(0), raw=raw, others=f, material="tpu")))


def test_rounder_reference_must_show_in_the_sections():
    import numpy as np
    import trimesh
    from shapely.geometry import Point, Polygon
    from robot.checks import sharp_corner as S

    L = Polygon([(0, 0), (10, 0), (10, 2), (2, 2), (2, 10), (0, 10)])   # inside corner at (2, 2)
    sharp = trimesh.creation.extrude_polygon(L, 5)
    fil = trimesh.creation.extrude_polygon(L.union(Polygon([(2, 2), (3, 2), (2, 3)]).difference(Point(3, 3).buffer(1, 64))), 5)
    p, t = np.array([2.0, 2.0, 2.5]), np.array([0, 0, 1.0])
    assert S.ref_rounder_shown(sharp, fil, p, t, 0.0, 1.0, 90.0)              # STEP r1 where ours is sharp: real
    assert not S.ref_rounder_shown(sharp, sharp.copy(), p, t, 0.0, 1.25, 90.0)  # same corner, estimate said 1.25: finder


def _pocket(r, depth=5):
    """20 mm cube with a 10 x 10 pocket in its top, every pocket edge below the rim rounded to r."""
    import build123d as b

    from robot import geom

    cut = b.Pos(0, 0, 10 - depth / 2 + 5) * b.Box(10, 10, depth + 10)
    if r:
        cut = b.fillet([e for e in cut.edges() if e.center().Z < 19], r)
    s = b.Box(20, 20, 20) - cut
    V, F = s.tessellate(geom.FINE.lin, geom.FINE.ang)
    return trimesh.Trimesh([tuple(v) for v in V], F)


def test_shallow_pocket_reads_the_fillet_not_the_rim():
    for depth in (2.0, 3.0, 5.0):   # rim inside the 4 mm window
        assert not S.scan(_pocket(1.1, depth), 1.0)
        assert S.scan(_pocket(0, depth), 1.0) and S.scan(_pocket(0.4, depth), 1.0)


def test_thread_pilot_is_not_a_corner():
    m = trimesh.boolean.difference([trimesh.creation.box((12, 12, 8)), trimesh.creation.cylinder(0.8, 20, sections=48)], engine="manifold")
    assert not S.scan(m, 1.0)


def test_floor_of_a_screw_pilot_is_not_a_corner_but_the_same_pocket_without_a_screw_is():
    from types import SimpleNamespace

    from robot.checks.sharp_corner import in_pilot
    screw = SimpleNamespace(designation="M2x6", at=[0, 0, 10], dir=[0, 0, -1], threads_into="deck")
    floor = [0.8, 0, 3.0]
    assert in_pilot([screw], "deck", floor)
    assert not in_pilot([], "deck", floor) and not in_pilot([screw], "tub", floor)
    assert not in_pilot([screw], "deck", [1.6, 0, 3.0])    # beside the hole
    assert not in_pilot([screw], "deck", [0.8, 0, -1.0])   # far below it


def test_triangles_near_a_point_are_the_same_as_by_testing_them_all():
    """TriBoxes looks triangles up by cell; it must find exactly those whose box comes within the window."""
    m = trimesh.creation.icosphere(subdivisions=3, radius=9.0)
    boxes = S.tri_boxes(m)
    T = np.asarray(m.triangles)
    lo, hi = T.min(axis=1), T.max(axis=1)
    for p in np.random.default_rng(1).uniform(-11, 11, (60, 3)):
        for w in (1.0, 3.0):
            want = T[((lo <= p + w) & (hi >= p - w)).all(axis=1)]
            assert np.array_equal(boxes.near(p, w), want)


def _with_record(tmp_path, m, at, ref_r=0.0):
    import json

    (tmp_path / "corners.json").write_text(json.dumps({"br": {"reference": "ref.stl", "corners": [{"ref_r_mm": ref_r, "at": at}]}}))
    screw = trimesh.creation.cylinder(1.5, 8)
    screw.apply_translation((5, 5, 5))
    c = _ctx(m, raw={"reference_cad": {"corners": "corners.json"}}, others=[_body("f1", screw, "fastener", True)])
    c.r.spec.base_dir = str(tmp_path)
    return _fails(S.run(c))


def test_recorded_reference_corner_stands_in_for_the_file(tmp_path):
    line = [[3, 3, z] for z in range(0, 11, 2)]
    assert _with_record(tmp_path, bracket(0), line) == [(S.CID, WARNING)]              # sharp in the original too
    assert (S.CID, BLOCKER) in _with_record(tmp_path, bracket(0), line, ref_r=1.0)      # the original is round there
    assert (S.CID, BLOCKER) in _with_record(tmp_path, bracket(0), line[:2])             # our corner runs on past the recorded one
    assert (S.CID, BLOCKER) in _with_record(tmp_path, bracket(0), [[9, 9, 5]])          # another place
