"""A photo that shows another build of the robot is scored on that build, never dropped."""
import json

import numpy as np
import pytest
from PIL import Image

from robot import spec as spec_mod, world as world_mod
from robot.checks import photocam as pc
from robot.tests.test_likeness import TPL, _verify


def _tris(p):
    return pc.triangles(world_mod.World.build(world_mod.resolve(spec_mod.load(p), fast=True)))


def _shoot(d, name, spec_file):
    """Write a photo of `spec_file` and its mask."""
    S = pc.Search(_tris(d / spec_file), np.ones((4, 4), bool))
    m = np.pad(S.mask((40.0, 25.0, 0.0, 0.0), 300), 40)
    Image.fromarray(np.where(m, 20, 255).astype(np.uint8)).convert("RGB").save(d / "reference" / f"{name}.png")
    Image.fromarray((m * 255).astype(np.uint8)).save(d / "reference" / f"{name}_mask.png")
    return {"image": f"reference/{name}.png", "mask": f"reference/{name}_mask.png", "view": "iso", "approximate": True}


@pytest.fixture
def robot(tmp_path):
    """spec.json, and spec_tall.json with a tall mast bolted on; one photo of each."""
    d = tmp_path / "robots" / "z"
    (d / "reference").mkdir(parents=True)
    raw = json.loads(TPL.read_text())
    (d / "spec.json").write_text(json.dumps(raw))
    tall = json.loads(json.dumps(raw))
    tall["parts"].append({"id": "mast", "kind": "cover", "shape": {"type": "box", "size": [60, 8, 70]}, "at": [0, 0, 60]})
    (d / "spec_tall.json").write_text(json.dumps(tall))
    refs = [_shoot(d, "plain", "spec.json"), _shoot(d, "mast", "spec_tall.json")]
    for f, r in (("spec.json", raw), ("spec_tall.json", tall)):
        (d / f).write_text(json.dumps({**r, "reference": refs}))
    return d


def _fails(d, build, spec="spec.json"):
    (d / "REFERENCE.json").write_text(json.dumps({"photos": ["plain.png", "mast.png"], **({"build": build} if build else {})}))
    return [f for f in _verify(d / spec).findings
            if not f.passed and f.id in ("likeness.silhouette", "likeness.view", "likeness.build")]


GOOD = {"mast.png": {"spec": "spec_tall.json", "why": "camera mast fitted"}}


def test_other_build_photo_passes_on_its_own_spec(robot):
    assert any("mast.png" in f.message for f in _fails(robot, None))   # one model cannot match both
    assert not _fails(robot, GOOD)
    assert not _fails(robot, GOOD, "spec_tall.json")                   # and seen from the other build


def test_a_variant_of_the_robot_shows_the_photos_of_spec_json():
    from types import SimpleNamespace

    from robot.checks import photobuild

    rj = {"build": GOOD}
    assert photobuild.is_variant(SimpleNamespace(path="spec.variant.json")) and not photobuild.is_variant(SimpleNamespace(path="spec_tall.json"))
    owns = lambda file, photo: photobuild.is_own(SimpleNamespace(path=file), rj, photo)  # noqa: E731
    assert owns("spec.variant.json", "plain.png") and not owns("spec.variant.json", "mast.png")


def test_build_needs_a_reason_and_a_spec(robot):
    assert [f.id for f in _fails(robot, {"mast.png": "spec_tall.json"})] == ["likeness.build"]
    assert [f.id for f in _fails(robot, {"mast.png": {"spec": "gone.json", "why": "x"}})] == ["likeness.build"]
    assert [f.id for f in _fails(robot, {"mast.png": {"spec": "../z/../../spec.json", "why": "x"}})] == ["likeness.build"]


def test_every_spec_needs_a_photo_of_its_own(robot):
    both = {n: {"spec": "spec_tall.json", "why": "x"} for n in ("plain.png", "mast.png")}
    assert "No photo shows this build" in [f.title for f in _fails(robot, both)]


def test_another_robot_is_not_another_build(robot):
    other = json.loads((TPL.parent / "vspin_drisk.json").read_text())
    (robot / "spec_tall.json").write_text(json.dumps(other))
    f = _fails(robot, GOOD)
    assert any(x.id == "likeness.build" and "parts are the same" in x.message for x in f)


def test_a_build_may_carry_another_weapon():
    from types import SimpleNamespace as NS

    from robot.checks.photobuild import weapon
    rj = {"weapon": {"kind": "disc"}, "build": {
        "axe.webp": {"spec": "spec_axe.json", "why": "axe fitted", "weapon": {"kind": "lifter"}},
        "main.webp": {"spec": "spec.json", "why": "x", "weapon": {"kind": "bar"}}}}
    assert weapon(NS(path="r/spec_axe.json"), rj) == {"kind": "lifter"}
    assert weapon(NS(path="r/spec.json"), rj) == {"kind": "disc"}         # the main build cannot be re-declared
    assert weapon(NS(path="r/spec_other.json"), rj) == {"kind": "disc"}


@pytest.mark.parametrize("width, lo, hi", [(80, 0.99, 1.0), (72, 0.85, 0.95), (30, 0.3, 0.45)])
def test_sheet_body_is_compared_at_its_own_thickness(width, lo, hi):
    """A 1 mm carbon plate has no cell on the usual 2 mm grid: identical plates used to overlap 0."""
    from robot.checks.photobuild import _body_overlap
    from robot.spec import Spec

    def build(w):
        r = world_mod.resolve(Spec({"name": "p", "parts": [{"id": "plate", "kind": "structure", "at": [0, 0, 3], "shape":
                                    {"type": "box", "size": [w, 60, 1]}}]}), fast=True)
        return r, world_mod.World.build(r)

    assert lo <= _body_overlap(*build(80), *build(width)) <= hi


def test_thin_walled_tub_overlaps_by_its_true_volume():
    """1.2 mm walls on a 2 mm grid were hit or missed by chance."""
    from robot.checks.photobuild import _body_overlap
    from robot.spec import Spec

    def build(length, y=0.0):
        box = lambda *s, z=0.0: {"type": "place", "shape": {"type": "box", "size": list(s)}, "at": [0, 0, z]}  # noqa: E731
        tub = {"type": "subtract", "base": box(80, length, 20), "cut": [box(77.6, length - 2.4, 20, z=1.2)]}
        r = world_mod.resolve(Spec({"name": "p", "parts": [{"id": "tub", "kind": "structure", "at": [0, y, 10], "shape": tub}]}), fast=True)
        return r, world_mod.World.build(r)

    def walls(length):   # floor plus rim
        return 80 * length * 1.2 + (80 * length - 77.6 * (length - 2.4)) * 18.8

    for y in (0.0, 0.3, 1.0):   # both builds moved together: the same answer wherever they stand
        a, b = build(70, y), build(60, y)
        shared = 80 * 60 * 1.2 + 2 * 60 * 1.2 * 18.8   # floor and side walls of the shorter one; its end walls stand free
        assert _body_overlap(*a, *b) == pytest.approx(shared / (walls(70) + walls(60) - shared), abs=0.01)


def test_voxels_of_neighbouring_cells_stay_apart():
    from types import SimpleNamespace as NS

    from robot.checks.likeness import _vox
    for lo in (0.0, 0.25, 0.5):
        b = NS(aabb=np.array([[lo] * 3, [lo + 5.0] * 3]), inside=lambda P, lo=lo: ((P > lo) & (P < lo + 5)).all(axis=1))
        assert len(_vox([b], 0.5)) in (1000, 729)   # 10 cells a side; 9 when the box starts in the middle of a cell


def test_photo_with_a_joint_moved(robot):
    """The mast is hinged and lies flat in spec.json; the photo shows it up."""
    raw = json.loads((robot / "spec_tall.json").read_text())
    mast = raw["parts"][-1]
    mast.update(at=[0, 0, 0], joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, 0, 25], "min": 0, "max": 90, "default": 0},
                shape={"type": "box", "size": [60, 90, 8]})
    mast["shape"] = {"type": "place", "shape": mast["shape"], "at": [0, 50, 0]}
    (robot / "spec.json").write_text(json.dumps(raw))
    up = json.loads(json.dumps(raw))
    up["start_pose"] = {"mast": 80}
    (robot / "spec_tall.json").write_text(json.dumps(up))
    raw["reference"] = [_shoot(robot, "mast", "spec_tall.json")]
    (robot / "spec.json").write_text(json.dumps(raw))

    def fails(pose):
        (robot / "REFERENCE.json").write_text(json.dumps({"photos": ["mast.png"], "pose": {"mast.png": pose} if pose else {}}))
        return {f.id for f in _verify(robot / "spec.json").findings
                if not f.passed and f.id in ("likeness.silhouette", "likeness.pose", "likeness.build")}

    assert fails(None) == {"likeness.silhouette"}
    assert fails({"mast": 80}) == set()
    assert fails({"mast": 120}) == fails({"base": 10}) == fails(80) == {"likeness.pose"}


def test_screws_go_with_the_part_a_photo_turns(robot):
    from robot import spec as spec_mod, world as world_mod
    from robot.checks import photobuild
    raw = json.loads((robot / "spec.json").read_text())
    raw["parts"].append({"id": "lever", "kind": "structure", "material": "nylon", "shape": {"type": "box", "size": [10, 60, 4]}, "at": [0, 30, 40],
                         "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, 0, 40], "min": 0, "max": 90, "default": 0}})
    raw["fasteners"] = [{"id": "s_lever", "designation": "M3x8", "at": [0, 50, 42], "dir": [0, 0, -1], "through": ["lever"]}]
    (robot / "spec.json").write_text(json.dumps(raw))
    r = world_mod.resolve(spec_mod.load(robot / "spec.json"), fast=True)
    w = world_mod.World.build(r)
    up, _, wrong = photobuild.posed(r, w, {"pose": {"x.png": {"lever": 90}}}, "x.png")
    assert wrong is None
    assert np.allclose(up.body("s_lever").M[:3, 3], [0, -2, 90], atol=1e-6)
    assert np.allclose(w.body("s_lever").M[:3, 3], [0, 50, 42])
