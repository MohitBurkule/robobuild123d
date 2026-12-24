"""The caches may save time, never change an answer: what a cached result depends on must be in its key."""

import json
from types import SimpleNamespace as NS

import numpy as np
import pytest
import trimesh

from robot import cache, geom, measure, spec as spec_mod, world
from robot.checks import Options, integrity, robust, verify

BOX = {"type": "box", "size": [10, 8, 6]}


@pytest.mark.parametrize("keep", [0.5, 0.0])
def test_a_damaged_part_file_is_rebuilt(tmp_path, monkeypatch, keep):
    monkeypatch.setenv("ROBOT_CACHE", str(tmp_path))
    monkeypatch.setattr(geom, "_MEM", {})
    whole = geom.geom_for(BOX, None)
    f = tmp_path / f"{whole.key}.npz"
    f.write_bytes(f.read_bytes()[: int(f.stat().st_size * keep)])
    monkeypatch.setattr(geom, "_MEM", {})
    assert geom.geom_for(BOX, None).volume == pytest.approx(480)


def test_rules_data_is_part_of_the_code_hash(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(cache, "source_hash", lambda *f: seen.extend(str(x) for x in f) or "x")
    getattr(cache.code_hash, "cache_clear", lambda: None)()
    monkeypatch.setattr(cache, "_CODE", None, raising=False)
    cache.code_hash()
    assert any(x.endswith("profiles/aws2025.json") for x in seen)


def test_a_model_loaded_from_another_robots_folder_counts():
    f = cache.ROBOTS / "verty_big_secret"
    model = next(p for p in sorted(f.rglob("*.py")) if "verty_little_secret" in p.read_text() and p.name != "make_spec.py")
    assert cache.ROBOTS / "verty_little_secret" / "vls.py" in [p for _, p in cache.model_closure(model)]


def test_two_routes_of_one_wire_are_two_shapes():
    keys = {world.route_geom(NS(points=[[0, y, 0], [30, y, 0]], od_mm=1.5)).key for y in (0, 50)}
    assert len(keys) == 2


def test_a_fix_in_the_query_code_drops_old_answers(monkeypatch):
    old = measure._qv()
    monkeypatch.setattr(measure, "_QSRC", None)
    real = cache.source_hash
    monkeypatch.setattr(cache, "source_hash", lambda *f: real(*f) + ("changed" if any(str(x).endswith("meshq.py") for x in f) else ""))
    assert measure._qv() != old


def test_volume_baseline_does_not_creep(tmp_path, monkeypatch):
    monkeypatch.setenv("ROBOT_CACHE", str(tmp_path))

    def bad(height, folder="a"):
        m = trimesh.creation.box([40, 30, height])
        ctx = NS(r=NS(spec=NS(raw={}, base_dir=str(tmp_path / folder), name="t"), parts=[NS(part=NS(id="p", _extra={}), geom=NS(mesh=m, volume=m.volume))]),
                 not_checked=[], metrics={})
        return [f.id for f in integrity.run(ctx) if not f.passed]

    assert not bad(10)
    assert bad(7) and bad(7), "the second run of the same change must say the same"
    assert not bad(7, folder="b"), "another folder has its own baseline"
    assert not bad(10)


def _plan(*stages):
    results = {str(i): (NS(target="x"), {"stage": s}, {"broken": False, "build_error": None, "new": [], "fixed": [], "timeout": s == "timeout", "infra": s if s == "infra" else None})
               for i, s in enumerate(stages)}
    return list(results), [], {"results": results, "baseline": {}, "not_run": [], "seconds": 1.0}


def test_a_sweep_in_which_nothing_finished_is_no_pass(tmp_path, monkeypatch):
    (tmp_path / "spec.json").write_text("{}")
    monkeypatch.setattr(robust, "model_file", lambda raw: "m.py")
    monkeypatch.delenv("ROBOT_ROBUST", raising=False)
    ctx = lambda: NS(r=NS(spec=NS(raw={}, base_dir=str(tmp_path))), not_checked=[], metrics={})
    for stages, passed in ((("timeout", "infra"), False), (("done", "timeout"), True)):
        monkeypatch.setattr(robust, "sweep", lambda *a, s=stages, **k: _plan(*s))
        c = ctx()
        assert robust.run(c)[-1].passed is passed and c.not_checked


def test_inner_tier_judges_a_moved_wire_in_full(tmp_path, monkeypatch):
    monkeypatch.setenv("ROBOT_CACHE", str(tmp_path))
    monkeypatch.setenv("ROBOT_AUTOHELP", "0")
    tpl = json.loads((spec_mod.Path(spec_mod.__file__).parent / "templates" / "wedge_2wd.json").read_text())
    full = verify(spec_mod.Spec(tpl, tmp_path), Options(only=["wiring", "assembly"]))
    if any(g["blockers"] for g in full.groups.values()):
        pytest.skip("the template itself has wiring blockers")
    next(p for p in tpl["parts"] if p["kind"] == "battery")["at"][0] += 0.4
    inner = Options()
    inner.tier = "inner"
    rep = verify(spec_mod.Spec(tpl, tmp_path), inner)
    assert rep.groups["wiring"]["how"] != "proxy" and not [f for f in rep.findings if f.id == "proxy.wiring" and not f.passed]
