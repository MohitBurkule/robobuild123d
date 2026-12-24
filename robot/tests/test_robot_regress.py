"""tools/robot_regress.py: selection, comparison and restoring what a generator wrote."""

import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("robot_regress", Path(__file__).resolve().parents[2] / "tools" / "robot_regress.py")
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

SHAPE = {"volume": 10.0, "area": 5.0, "bbox": [0, 0, 0, 1, 1, 1], "faces": 6, "edges": 12}


def fp(**part):
    return {"committed": {"spec.json": "a"}, "generated": {"spec.json": "a"}, "parts": {"spec.json:tub": {**SHAPE, **part}}}


def test_differences():
    assert R.differences(fp(), fp()) == []
    assert R.differences(fp(), fp(volume=10.0 * (1 + 1e-12))) == []
    assert R.differences(fp(), fp(volume=10.001, faces=7)) == ["spec.json:tub.faces: 6 -> 7", "spec.json:tub.volume: 10.0 -> 10.001"]
    assert "bbox" in R.differences(fp(), fp(bbox=[0, 0, 0, 1, 1, 1.1]))[0]
    broken = {**fp(), "generated": {"error": "boom"}, "parts": {}}
    assert len(R.differences(fp(), broken)) == 3


def test_part_shapes_skips_catalog_parts_and_repeats():
    box, model = {"type": "box", "size": [1, 1, 1]}, {"model": "m.py", "params": {"part": "a"}}
    raw = {"parts": [{"id": "a", "shape": box}, {"id": "b", "shape": box}, {"id": "c", "catalog": "x"}, {"id": "d", **model}]}
    assert list(R.part_shapes({"spec.json": raw, "spec_b.json": raw})) == ["spec.json:a", "spec.json:d"]


def test_generated_specs_restores_the_folder(tmp_path):
    (tmp_path / "spec.json").write_text('{"a": 1}')
    (tmp_path / "make_spec.py").write_text(
        "from pathlib import Path\nh = Path(__file__).parent\n(h / 'spec.json').write_text('{\"a\": 2}')\n(h / 'spec_b.json').write_text('{}')\n")
    out = R.generated_specs(tmp_path, 60)
    assert out == {"spec.json": R.canonical_hash({"a": 2}), "spec_b.json": R.canonical_hash({})}
    assert json.loads((tmp_path / "spec.json").read_text()) == {"a": 1}
    assert not (tmp_path / "spec_b.json").exists()


def test_generator_error_is_the_fingerprint(tmp_path):
    assert R.generated_specs(tmp_path, 60) == {"error": "no generator"}
    (tmp_path / "make_spec.py").write_text("raise ValueError('no')")
    assert R.generated_specs(tmp_path, 60) == {"error": "ValueError: no"}


def test_unknown_robot_is_an_error():
    with pytest.raises(SystemExit):
        R.robot_homes(["not_a_robot"])


def test_a_generator_that_writes_another_robots_spec_leaves_it_alone(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for d in (a, b):
        d.mkdir()
        (d / "spec.json").write_text("{}")
    (a / "make_spec.py").write_text("from pathlib import Path\n(Path(__file__).parents[1] / 'b' / 'spec.json').write_text('{\"x\": 1}')\n")
    out = dict(R.fingerprints({"a": a, "b": b}, 2, 60, geometry=False))
    assert out["b"] == {"committed": {"spec.json": R.canonical_hash({})}, "generated": {"error": "no generator"}}
    assert (b / "spec.json").read_text() == "{}"
