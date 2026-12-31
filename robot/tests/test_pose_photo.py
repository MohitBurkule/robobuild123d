"""`robot pose-photo` solves the frame, build and joint pose that REFERENCE.json gives a photo (synthetic, no depth model)."""
import json

import numpy as np
import pytest
from PIL import Image

from robot import pose_photo as pp

CROP = [0.5, 0, 1, 1]
SIZE = (400, 200)  # the robot is in the right half
NAME = "two.png"


def _box(size, at):
    x = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]) - 0.5
    f = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return (x * size + at)[np.array(f)]


def _spec(boxes, arm=None):
    parts = [{"id": f"b{i}", "kind": "structure", "shape": {"type": "box", "size": s}, "at": a} for i, (s, a) in enumerate(boxes)]
    if arm:
        parts.append({"id": "arm", "kind": "structure", "shape": {"type": "box", "size": arm[0]}, "at": arm[1],
                      "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, 0, 20], "min": 0, "max": 90}})
    return {"name": "t", "parts": parts}


@pytest.fixture
def robot(tmp_path, monkeypatch):
    (tmp_path / "reference").mkdir()
    main = _spec([([100, 80, 20], [0, 0, 10])], arm=([20, 70, 6], [0, 35, 24]))
    tall = _spec([([100, 80, 20], [0, 0, 10]), ([60, 8, 70], [0, 0, 55])])
    (tmp_path / "spec.json").write_text(json.dumps(main))
    (tmp_path / "spec_tall.json").write_text(json.dumps(tall))
    Image.new("RGB", SIZE, "white").save(tmp_path / "reference" / NAME)
    Image.fromarray(np.full((100, 100), 255, np.uint8)).save(tmp_path / "reference" / "two_mask.png")
    monkeypatch.setattr(pp, "depth_map", lambda im: np.zeros(im.size[::-1], np.float32))
    return tmp_path


def _ref(d, **kw):
    (d / "REFERENCE.json").write_text(json.dumps({"photos": [NAME], **kw}))
    return d / "spec.json"


def _height(T):
    return np.ptp(T[..., 2])


def test_mask_belongs_to_the_crop(robot):
    im, m = Image.open(robot / "reference" / NAME), robot / "reference" / "two_mask.png"
    mask, box = pp.framed(im, m, CROP)
    assert box == (200, 0, 400, 200) and mask.shape == (200, 200)
    with pytest.raises(ValueError, match="not the mask of that frame"):
        pp.framed(im, m)  # never stretched over the whole photo


def test_camera_of_a_cropped_photo_is_in_full_photo_pixels():
    """The robot is drawn by a known camera into the right half; the solved camera, used on the full photo, draws it there."""
    T = np.concatenate([_box([100, 80, 20], [0, 0, 0]), _box([20, 30, 40], [30, 20, 30])])
    true = np.array([50.0, 30.0, 0.0, 450.0, 500.0, 300.0, 100.0])
    full, inv = pp.render(T, true, SIZE[::-1])
    depth = (inv / inv.max()).astype(np.float32)
    x0, y0, x1, y1 = box = (200, 0, 400, 200)
    assert full.any() and not full[:, :x0].any()
    res, scale, _ = pp.solve(T, Image.new("RGB", SIZE), full[y0:y1, x0:x1], box, depth, top=2)
    c = pp._cam_json(res[0]["p"], scale, SIZE, box[:2])
    K = c["intrinsics_px"]
    assert (K["width"], K["height"], K["frame"]) == (*SIZE, "full photo")
    p = [c["azimuth"], c["elevation"], c["roll"], c["distance_mm"], K["fx"], K["cx"], K["cy"]]
    back, _ = pp.render(T, np.array(p), SIZE[::-1])
    assert (back & full).sum() / (back | full).sum() > 0.93
    assert abs(c["azimuth"] - 50) < 8 and abs(c["elevation"] - 30) < 8


def test_joint_pose_and_build_of_the_photo(robot):
    flat = _height(pp.model_triangles(_ref(robot))[0])
    up = _height(pp.model_triangles(_ref(robot, pose={NAME: {"arm": 90}}), photo=NAME)[0])
    assert flat == pytest.approx(27, abs=0.5) and up > 80
    spec = _ref(robot, build={NAME: {"spec": "spec_tall.json", "why": "mast"}})
    assert _height(pp.model_triangles(spec, photo=NAME)[0]) == pytest.approx(90, abs=0.5)
    # the same photo asked for from the sibling, and a photo of the main build asked for from there
    assert _height(pp.model_triangles(robot / "spec_tall.json", photo=NAME)[0]) == pytest.approx(90, abs=0.5)
    assert _height(pp.model_triangles(robot / "spec_tall.json", photo="other.png")[0]) == pytest.approx(27, abs=0.5)


def _fake_fit(seen):
    def fit(T, mask, depth, top=5, progress=None, long_side=None):
        seen.update(height=_height(T), shape=mask.shape, long_side=long_side)
        return [{"loss": 0.3, "iou": 0.66, "depth_corr": 0.9, "p": pp.init_params(T, 40, 20, mask)}]
    return fit


@pytest.mark.parametrize("photo", [NAME, f"reference/{NAME}", f"/somewhere/{NAME}", None])
def test_run_uses_crop_pose_and_a_path(robot, monkeypatch, photo):
    seen = {}
    monkeypatch.setattr(pp, "fit", _fake_fit(seen))
    got = pp.run(_ref(robot, crop={NAME: CROP}, pose={NAME: {"arm": 90}}), photo, log=lambda s: None)[NAME]
    assert seen["shape"] == (200, 200) and seen["long_side"] == 400 and seen["height"] > 80
    assert got["crop"] == CROP and got["model"] == {"spec": "spec.json", "joints": {"arm": 90}}
    assert got["confidence"] == "low" and got["camera"]["intrinsics_px"]["cx"] > 200
    assert json.loads((robot / "pose" / "two.pose.json").read_text()) == got


@pytest.mark.parametrize("kw, said", [({}, "not the mask of that frame"), ({"crop": {NAME: CROP}, "pose": {NAME: {"arm": 120}}}, "outside its joint"),
                                      ({"crop": {NAME: CROP}, "build": {NAME: {"spec": "gone.json", "why": "x"}}}, "gone.json")])
def test_a_photo_that_cannot_count_is_reported(robot, kw, said):
    lines = []
    assert pp.run(_ref(robot, **kw), log=lines.append) == {}
    assert len(lines) == 1 and said in lines[0] and "skipped" in lines[0]


def test_missing_photo_is_named(robot):
    lines = []
    assert pp.run(_ref(robot), "x/gone.png", log=lines.append) == {}
    assert "no photo at" in lines[0]


def test_poor_outline_is_never_high():
    assert pp.confidence(0.66, 0.5) == pp.confidence(0.66, None) == pp.confidence(pp.IOU_MIN - 0.001, 0.5) == "low"
    assert pp.confidence(0.9, 0.5) == pp.confidence(0.9, None) == "high" and pp.confidence(0.9, 0.01) == "ambiguous"
