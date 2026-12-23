"""Slow groups judged in their own processes give what one process gives, and a failing worker never loses a verdict."""
from pathlib import Path

import pytest

from robot import spec, world
from robot.checks import Options, sidework, verify_resolved

TPL = Path(__file__).parents[1] / "templates" / "wedge_2wd.json"
ONLY = ["mass", "sharp_corner", "support"]


def _report(monkeypatch, side, jobs=3):
    monkeypatch.setenv("ROBOT_SIDE", side)
    monkeypatch.setattr(world, "JOBS", jobs)
    monkeypatch.setattr("robot.cache._enabled", False)
    return verify_resolved(world.resolve(spec.load(TPL)), Options(only=ONLY))


def _key(rep):
    return [(f.id, f.severity, f.passed, f.message) for f in rep.findings], rep.metrics, rep.not_checked


def test_same_report_as_one_process(monkeypatch, capfd):
    assert _key(_report(monkeypatch, "1")) == _key(_report(monkeypatch, "0"))
    assert "[side]" not in capfd.readouterr().out   # no fallback was needed


def test_a_dead_worker_is_judged_here(monkeypatch, capfd):
    want = _key(_report(monkeypatch, "0"))

    class Dead:
        def result(self, timeout=None):
            raise RuntimeError("worker died")

    def start(self, r, opts, names):
        self.jobs, self.took, self.pool = {n: Dead() for n in names}, {}, None

    monkeypatch.setattr(sidework.SideWork, "__init__", start)
    assert _key(_report(monkeypatch, "1")) == want
    assert "worker died" in capfd.readouterr().out


@pytest.mark.parametrize("name", sidework.SIDE)
def test_side_groups_do_not_read_other_groups(name):
    """They may add metrics and notes, never read routes, captive parts, assembly or another group's metrics."""
    text = (Path(sidework.__file__).parent / f"{name}.py").read_text()
    for word in ("ctx.routes", "ctx.captive", "ctx.assembly", "metrics.get("):
        assert word not in text, f"{name} reads {word}"
