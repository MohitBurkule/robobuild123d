"""likeness gate: a stock template dropped next to reference photos is blocked."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

from robot import checks, spec as spec_mod, world as world_mod

TPL = Path(__file__).parents[1] / "templates" / "wedge_2wd.json"


def _verify(p):
    r = world_mod.resolve(spec_mod.load(p), fast=True)
    return checks.verify_resolved(r, checks.Options(fast=True, only=["likeness"]))


def test_template_copy_blocked(tmp_path):
    d = tmp_path / "robots" / "x"
    (d / "reference").mkdir(parents=True)
    img = np.full((120, 160, 3), 255, np.uint8)
    img[40:90, 30:130] = 20
    Image.fromarray(img).save(d / "reference" / "p.png")
    (d / "REFERENCE.json").write_text(json.dumps({"robot_type": "vertical_spinner", "wheels": 2}))
    (d / "spec.json").write_text(TPL.read_text())
    ids = {f.id for f in _verify(d / "spec.json").findings if not f.passed}
    assert {"likeness.template_copy", "likeness.type", "likeness.no_reference"} <= ids


def test_inactive_without_photos(tmp_path):
    p = tmp_path / "spec.json"
    p.write_text(TPL.read_text())
    assert not [f for f in _verify(p).findings if f.group == "likeness"]


def test_weapon_facts(tmp_path):
    d = tmp_path / "robots" / "y"
    (d / "reference").mkdir(parents=True)
    (d / "spec.json").write_text((TPL.parent / "vspin_drisk.json").read_text())
    (d / "REFERENCE.json").write_text(json.dumps({"robot_type": "vertical_spinner", "wheels": 2,
                                                  "weapon": {"kind": "drum", "axis": "z", "position": "rear"}}))
    msgs = [f.message for f in _verify(d / "spec.json").findings if f.id == "likeness.weapon" and not f.passed]
    assert len(msgs) == 3
    (d / "REFERENCE.json").write_text(json.dumps({"robot_type": "vertical_spinner", "wheels": 2,
                                                  "weapon": {"kind": "disc", "axis": "x", "position": "front", "teeth": 2}}))
    assert not [f for f in _verify(d / "spec.json").findings if f.id == "likeness.weapon" and not f.passed]


def test_weapon_width_covers_every_part_of_the_rotor(tmp_path):
    d = tmp_path / "robots" / "w"
    (d / "reference").mkdir(parents=True)
    raw = json.loads((TPL.parent / "vspin_drisk.json").read_text())
    (d / "REFERENCE.json").write_text(json.dumps({"weapon": {"kind": "disc", "axis": "x", "width_frac": 0.6}}))
    wpn = next(p for p in raw["parts"] if p["kind"] == "weapon")

    def wrong():
        (d / "spec.json").write_text(json.dumps(raw))
        return [f for f in _verify(d / "spec.json").findings if f.id == "likeness.weapon" and not f.passed]

    assert wrong()   # one thin disc
    raw["parts"] += [{"id": f"side{k}", "kind": "weapon", "parent": wpn["id"], "material": "steel",
                      "shape": {"type": "box", "size": [4, 10, 10]}, "at": at}
                     for k in (0, 1) for at in [[0, 0, 0]]]
    n = len(raw["parts"])
    width = 0.6 * 86 / 2   # the stock robot is 86 mm wide
    ax = np.array([0, 0, 1.0])   # the disc lies on its side: its own z is the robot's x
    raw["parts"][n - 2]["at"], raw["parts"][n - 1]["at"] = (ax * width).tolist(), (-ax * width).tolist()
    assert not wrong()


def test_textured_mask(tmp_path):
    import numpy as np
    from PIL import Image
    from robot.mask import photo_mask
    rng = np.random.default_rng(0)
    H, W = 300, 400
    x = np.mgrid[:H, :W][1]
    a = np.stack([160 + 40 * np.sin(x / 6.0) + rng.normal(0, 15, (H, W))] * 3, -1) * [1, 0.75, 0.5]
    a[100:200, 140:260] = [30, 30, 35]
    a[0:40, 0:60] = [60, 40, 20]  # dark knot in the wood
    p = tmp_path / "wood.png"
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(p)
    gt = np.zeros((H, W), bool)
    gt[100:200, 140:260] = True
    f = photo_mask(p, mode="textured")
    assert (f & gt).sum() / (f | gt).sum() > 0.75


def test_cut_mask_on_glossy_wood(tmp_path):
    """Grain from dark to glare in one floor, a robot with parts as dark as the grain: only the graph cut gets it."""
    from robot.mask import photo_mask
    rng = np.random.default_rng(0)
    H, W = 300, 400
    y, x = np.mgrid[:H, :W]
    wood = np.array([150, 85, 45]) * (0.75 + 0.35 * np.sin(x / 9.0 + np.sin(y / 40.0)))[..., None]
    a = wood + 70 * np.exp(-((x - 60) ** 2 + (y - 5) ** 2) / 6000.0)[..., None] + rng.normal(0, 5, (H, W, 1))
    gt = np.zeros((H, W), bool)
    gt[90:210, 130:290] = True
    a[90:210, 130:290] = [90, 190, 215]
    a[150:210, 130:170] = [35, 35, 38]   # wheel
    a[90:120, 230:290] = [225, 130, 40]  # orange block
    p = tmp_path / "wood.png"
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(p)
    iou = lambda m: (m & gt).sum() / (m | gt).sum()  # noqa: E731
    assert iou(photo_mask(p, mode="cut")) > 0.93 > iou(photo_mask(p))
    assert (photo_mask(p, mode="cut") == photo_mask(p, mode="cut")).all()   # the gate re-runs it


def test_other_objects_named_in_a_photo(tmp_path):
    """A dark neighbour touches a robot with dark parts: naming it frees the outline; a polygon across the robot is caught."""
    from robot.checks.likeness import _others
    from robot.mask import photo_mask

    rng = np.random.default_rng(0)
    H, W = 300, 400
    a = np.array([120.0, 118, 112]) + rng.normal(0, 5, (H, W, 3))
    gt = np.zeros((H, W), bool)
    gt[90:230, 150:310] = True
    a[90:230, 150:310] = [225, 220, 205]
    a[170:230, 150:200] = [35, 35, 38]    # its wheel
    a[50:160, 40:150] = [40, 38, 45]       # the neighbour, touching the robot's left side
    p = tmp_path / "two.png"
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(p)
    iou = lambda m: (m & gt).sum() / (m | gt).sum()  # noqa: E731
    box = lambda x0, y0, x1, y1: [[x0 / W, y0 / H], [x1 / W, y0 / H], [x1 / W, y1 / H], [x0 / W, y1 / H]]  # noqa: E731
    near = {"what": "neighbour robot", "poly": box(35, 45, 149, 165)}

    def named(*entries, mode="cut"):
        return _others({"not_robot": {p.name: list(entries)}}, p, None, mode)

    polys, wrong = named(near)
    assert wrong is None and iou(photo_mask(p, mode="cut", others=polys)) > 0.93 > iou(photo_mask(p, mode="cut"))
    assert "cuts through" in named(near, {"what": "a box", "poly": box(250, 60, 340, 260)})[1]
    assert named({"what": "", "poly": near["poly"]})[1] and named(near, mode="plain")[1]
    assert named() == ([], None)


def test_surroundings_named_all_round(tmp_path):
    """A wheel reaches into the photo's rim and has the colour of the table behind: naming the floor all round finds it."""
    from robot.checks.likeness import _others
    from robot.mask import photo_mask

    rng = np.random.default_rng(0)
    H, W = 300, 400
    a = np.array([150.0, 148, 142]) + rng.normal(0, 5, (H, W, 3))
    a[:70] = [30, 30, 34]                 # dark table behind
    gt = np.zeros((H, W), bool)
    gt[110:230, 60:320] = gt[150:250, 6:60] = True
    a[110:230, 60:320] = [240, 130, 30]
    a[150:250, 6:60] = [32, 32, 36]       # tyre, 6 px from the edge
    p = tmp_path / "rim.png"
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(p)
    iou = lambda m: (m & gt).sum() / (m | gt).sum()  # noqa: E731
    ring = [[0, 0], [1, 0], [1, 1], [0, 1], [0, .87], [.83, .87], [.83, .33], [.12, .33], [.12, .46], [0, .46]]
    polys, wrong = _others({"not_robot": {p.name: [{"what": "table and floor", "poly": ring}]}}, p, None, "cut")
    assert wrong is None and iou(photo_mask(p, mode="cut", others=polys)) > 0.93 > iou(photo_mask(p, mode="cut"))


def test_joint_axis_obj():
    from robot.checks.likeness import _jaxis
    from robot.spec import Joint
    assert list(_jaxis(Joint({"axis": [0, 1, 0]}))) == [0, 1, 0]
    assert _jaxis({"axis": [1, 0, 0]}) == [1, 0, 0]


def test_declared_view():
    from robot.checks import likeness as L
    rj = {"view": {"a.jpg": "rear"}, "elevation": {"a.jpg": 35}}
    assert L.photo_view(rj, {"image": "reference/a.jpg"}) == ("rear", 35, True)
    assert L.photo_view({}, {"image": "reference/b.jpg", "view": "iso"}) == (None, None, False)


def _photographed(tmp_path, cam, shape=None):
    """A robot folder whose one photo shows the stock wedge (or `shape` triangles) from the pinhole camera `cam`."""
    from robot.checks import photocam as pc
    d = tmp_path / "robots" / "z"
    (d / "reference").mkdir(parents=True)
    spec = json.loads(TPL.read_text())
    spec["reference"] = [{"image": "reference/p.png", "mask": "reference/p_mask.png", "view": "iso", "approximate": True}]
    (d / "spec.json").write_text(json.dumps(spec))
    T = shape
    if T is None:
        T = pc.triangles(world_mod.World.build(world_mod.resolve(spec_mod.load(TPL), fast=True)))
    m = np.pad(pc.Search(T, np.ones((4, 4), bool)).mask(cam, 300), 40)
    Image.fromarray(np.where(m, 20, 255).astype(np.uint8)).convert("RGB").save(d / "reference" / "p.png")
    Image.fromarray((m * 255).astype(np.uint8)).save(d / "reference" / "p_mask.png")
    return d


def _failed(d, view):
    (d / "REFERENCE.json").write_text(json.dumps({"view": {"p.png": view}}))
    return {f.id: f.message for f in _verify(d / "spec.json").findings if not f.passed}


def test_close_up_photo_of_the_same_robot_passes_and_a_wrong_view_does_not(tmp_path):
    d = _photographed(tmp_path, (52.0, 33.0, 4.0, 0.3))
    ids = _failed(d, "front_right_iso")
    assert "likeness.silhouette" not in ids and "likeness.view" not in ids and "likeness.mask_source" not in ids
    ids = _failed(d, "rear_left_iso")
    assert {"likeness.silhouette", "likeness.view"} & set(ids)


def test_photo_of_another_shape_fails(tmp_path):
    import trimesh
    tall = trimesh.util.concatenate([trimesh.creation.box((60, 60, 20)),
                                     trimesh.creation.box((12, 12, 90)).apply_translation((0, 0, 50))])
    ids = _failed(_photographed(tmp_path, (52.0, 33.0, 0.0, 0.2), tall.triangles), "front_right_iso")
    assert "likeness.silhouette" in ids


def test_shipped_template_data_is_current():
    """A template edited without `python -m robot.checks.likeness --rebuild` would be built in every verify."""
    from robot.checks import likeness as L, photocam as pc
    have = np.load(L.DATA, allow_pickle=True)["data"].item()
    for p in L.TEMPLATES.glob("*.json"):
        assert have[p.stem]["hash"] == f"{L._thash(p)}-t{pc.COARSE_MM:g}-v{L.VOX_GRID}", p.stem


def test_see_through_parts_are_left_out_of_the_outline(tmp_path):
    d = _photographed(tmp_path, (52.0, 33.0, 0.0, 0.2))      # the photo shows the robot without its clear fin
    spec = json.loads((d / "spec.json").read_text())

    def ids(height, listed=("fin",), material="pc"):
        s = json.loads(json.dumps(spec))
        s["parts"].append({"id": "fin", "kind": "armor", "material": material, "at": [0, -20, 12 + height / 2],
                           "shape": {"type": "box", "size": [60, 1, height]}})
        (d / "spec.json").write_text(json.dumps(s))
        (d / "REFERENCE.json").write_text(json.dumps({"view": {"p.png": "front_right_iso"}, "see_through": {"p.png": list(listed)}}))
        found = _verify(d / "spec.json").findings
        return {f.id: f.message for f in found}, {f.id for f in found if not f.passed}

    msgs, bad = ids(14)
    assert "Clear parts left out" in msgs["likeness.silhouette"] and "likeness.silhouette" not in bad
    assert "likeness.see_through" in ids(120)[1]                   # a part that big would show
    assert "likeness.see_through" in ids(14, material="aluminium")[1]
    assert "likeness.see_through" in ids(14, listed=("gone",))[1]


def test_only_the_robot_a_template_came_from_is_spared(tmp_path):
    from types import SimpleNamespace as N
    from robot.checks import likeness as L
    root = Path(L.__file__).resolve().parents[2]
    here = lambda f: N(r=N(spec=spec_mod.load(f)))      # noqa: E731
    copy = tmp_path / "robots" / "wedge_2wd" / "spec.json"      # the folder name alone clears nothing
    copy.parent.mkdir(parents=True)
    copy.write_text((root / "robots/wedge_2wd/spec.json").read_text())
    assert L._source_of(here(root / "robots/wedge_2wd/spec.json"), "wedge_2wd")
    assert not L._source_of(here(root / "robots/wedge_2wd/spec.json"), "revron")
    assert not L._source_of(here(copy), "wedge_2wd")
