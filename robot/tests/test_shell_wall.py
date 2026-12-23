import json
import sys

from robot.tools import shell_wall


def _cavity(w):
    box = {"type": "box", "size": [10, 10, 10]}
    return {"type": "intersect", "items": [{"type": "place", "shape": box, "at": a, "rot": [0, 0, 0]}
                                           for a in ([w, 0, 0], [-w, 0, 0], [0, w, 0], [0, -w, 0], [0, 0, w], [0, 0, -w])]}


def _run(tmp_path, monkeypatch, *args):
    spec = {"parts": [{"id": "chassis", "shape": {"type": "subtract", "base": {"type": "box", "size": [10, 10, 10]},
                                                  "cut": [_cavity(2.5)]}}]}
    p = tmp_path / "spec.json"
    p.write_text(json.dumps(spec))
    monkeypatch.setattr(sys, "argv", ["shell_wall", str(p), *args])
    shell_wall.main()
    return json.loads(p.read_text())["parts"][0]["shape"]["cut"][0]["items"]


def test_wall_rewrite(tmp_path, monkeypatch):
    its = _run(tmp_path, monkeypatch, "1.5")
    assert len(its) == 6 and {max(abs(v) for v in it["at"]) for it in its} == {1.5}


def test_corners_keep_wall_and_idempotent(tmp_path, monkeypatch):
    its = _run(tmp_path, monkeypatch, "keep", "--corners")
    diag = [it["at"] for it in its if sum(abs(v) > 0 for v in it["at"]) == 2]
    assert len(its) == 10 and sorted(map(tuple, diag)) == [(-2.5, -2.5, 0), (-2.5, 2.5, 0), (2.5, -2.5, 0), (2.5, 2.5, 0)]
    cav = {"type": "intersect", "items": its}
    assert shell_wall.is_cavity(cav) == 2.5
    found = []
    shell_wall.walk(cav, None, found, corners=True)
    assert len(cav["items"]) == 10
