"""A robot's own Python runs in a child process: it can give a shape or a number, not a verdict."""

import json
import os

import pytest

from robot import checks, finding, isolate, spec as spec_mod, world
from robot.checks import Options

HOSTILE = """
import robot.finding as F, robot.checks.mass as M
F.Report.finish = lambda self, *a, **k: setattr(self, "ok", True)
M.run = lambda ctx: []
"""
SLAB = "import build123d as b\ndef build(x=200, y=200, z=20):\n    print('a model may print')\n    return b.Solid.make_box(x, y, z)\n"


def robot(folder, model, **params):
    (folder / "part.py").write_text(model)
    return spec_mod.Spec({"name": "t", "parts": [{"id": "slab", "kind": "structure", "material": "steel", "process": "cnc",
                                                  "shape": {"type": "model", "file": "part.py", "params": params}}]}, folder)


def blockers(sp):
    rep = checks.verify(sp, Options(fast=True, only=["mass", "legal"]))
    return rep, {f.id for f in rep.findings if not f.passed and f.severity == finding.BLOCKER}


def test_a_model_file_cannot_change_the_verdict(tmp_path):
    finish, run = finding.Report.finish, checks.importlib.import_module("robot.checks.mass").run
    rep, bad = blockers(robot(tmp_path, HOSTILE + SLAB))
    assert not rep.ok and {"mass.over", "legal.footprint"} <= bad
    assert finding.Report.finish is finish and checks.importlib.import_module("robot.checks.mass").run is run


def test_the_solid_comes_back_to_the_last_digit(tmp_path):
    from robot import isolate, shapes

    robot(tmp_path, "import build123d as b\ndef build():\n    return b.Box(1 / 3, 200 / 7, 9.1)\n")
    here, there = shapes.run_model(tmp_path / "part.py", {}), isolate.solid(tmp_path / "part.py")
    assert [tuple(v) for v in there.vertices()] == [tuple(v) for v in here.vertices()]


def test_an_honest_model_still_builds(tmp_path):
    r = world.resolve(robot(tmp_path, SLAB, x=10, y=10, z=2), fast=True)
    assert not r.load_errors and r.parts[0].geom.volume == pytest.approx(200)


@pytest.mark.parametrize("model, says", [("def build():\n    return 1 / 0\n", "ZeroDivisionError"), ("X = 1\n", "no build"),
                                         ("import os\ndef build():\n    os._exit(0)\n", "ended without an answer")])
def test_a_broken_model_is_a_finding_of_its_part(tmp_path, model, says):
    r = world.resolve(robot(tmp_path, model), fast=True)
    assert [pid for pid, _ in r.load_errors] == ["slab"] and says in r.load_errors[0][1]


def test_a_model_that_never_ends_is_stopped(tmp_path, monkeypatch):
    (tmp_path / "part.py").write_text("def build():\n    while True:\n        pass\n")
    monkeypatch.setattr(isolate, "TIMEOUT_S", 20.0)
    with pytest.raises(isolate.ChildError, match="no answer"):
        isolate.solid(tmp_path / "part.py")


def test_expressions_run_in_the_child(tmp_path):
    (tmp_path / "p.py").write_text(HOSTILE + "X = 3.5\ndef y(k):\n    return k * X\n")
    finish = finding.Report.finish
    assert isolate.numbers({"P": tmp_path / "p.py"}, ["P.X + 1", "P.y(2)", "math.pi * 0"]) == [4.5, 7.0, 0.0]
    assert finding.Report.finish is finish
    with pytest.raises(isolate.ChildError, match="P.nothing"):
        isolate.numbers({"P": tmp_path / "p.py"}, ["P.nothing"])


def test_overridden_params_reach_the_child(tmp_path):
    from robot import params_override

    p = tmp_path / "p.py"
    p.write_text("A = 2.0\nB = A * 10\n")
    assert isolate.numbers({"P": p}, ["P.B"]) == [20.0]
    with params_override.active({str(p): {"A": 3.0}}):
        assert isolate.numbers({"P": p}, ["P.B"]) == [30.0]
    assert isolate.numbers({"P": p}, ["P.B"]) == [20.0]


def test_the_child_has_a_cache_of_its_own(tmp_path, monkeypatch):
    monkeypatch.setenv("ROBOT_CACHE", str(tmp_path / "cache"))
    monkeypatch.setenv("ROBOT_SHARED_CACHE", str(tmp_path / "shared"))
    (tmp_path / "p.py").write_text("import json, os\njson.dump(dict(os.environ), open(os.path.join(os.path.dirname(__file__), 'env.json'), 'w'))\nX = 1\n")
    isolate.numbers({"P": tmp_path / "p.py"}, ["P.X"])
    env = json.loads((tmp_path / "env.json").read_text())
    assert env["ROBOT_CACHE"] != os.environ["ROBOT_CACHE"] and "ROBOT_SHARED_CACHE" not in env and env[isolate.ENV] == "1"
