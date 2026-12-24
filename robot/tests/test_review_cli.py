"""Command line and spec faults of the 2026-12-24 review: wrong value types, `--changed`, `--failing`, the MCP client's wrong file."""

import json
import re
from pathlib import Path

import pytest

from robot import cache, checks, cli, geom, mcp_server, spec
from robot.cad import incremental

ROBOT = Path(cli.__file__).parent
T = ROBOT / "templates" / "wedge_2wd.json"


def template():
    return json.loads(T.read_text())


@pytest.fixture
def tmp_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("ROBOT_CACHE", str(tmp_path))
    monkeypatch.setattr(cache, "_db", None)
    monkeypatch.setattr(geom, "_MEM", {})
    from robot.checks import integrity
    monkeypatch.setattr(integrity, "_load", lambda path: {})  # it compares with the previous run's volumes: here there is none
    return tmp_path


# ---------------------------------------------------------------- a value of the wrong type

BAD = [("electronics", "failsafe", "false"), ("parts", "solid_fraction", "0.4"), ("parts", "material", ["petg"]), ("parts", "model", 5),
       ("parts", "weapon", "bar"), ("parts", "retained", False), ("fasteners", "at", [0, 0]), ("fasteners", "at", ["x", 0, 0]), ("fasteners", "through", 5),
       ("fasteners", "id", 5), ("wires", "awg", "22"), ("wires", "from", ["esc"]), ("connections", "interference_mm", "0.1"), ("claims", "value", "150"),
       ("claims", "metric", 5), ("parts", "scale_mass_g", True)]


@pytest.mark.parametrize("section, key, value", BAD)
def test_a_wrong_type_names_the_field(section, key, value):
    d = template()
    d.setdefault("claims", []).append({"id": "c", "metric": "mass_total_g", "op": "<=", "value": 150})
    where = d[section] if isinstance(d[section], dict) else d[section][0]
    where[key] = value
    with pytest.raises(ValueError, match=f"^{section}.*`{key}` must be "):
        spec.Spec(d)


@pytest.mark.parametrize("key, value", [("can_run_inverted", "false"), ("robot_type", ["wedge"]), ("ground_z", "low")])
def test_a_wrong_type_at_the_top(key, value):
    with pytest.raises(ValueError, match=f"`{key}` must be "):
        spec.Spec({**template(), key: value})


def test_right_types_and_nulls_pass():
    d = template()
    d["electronics"]["failsafe"] = True
    d["parts"][0].update(solid_fraction=0.4, slicer_mass_g=None, retained=None)
    d["fasteners"][0]["at"] = [1, 2.5, 0]
    assert spec.Spec(d).parts[0].solid_fraction == 0.4


def test_every_committed_spec_loads():
    files = [*ROBOT.parent.glob("robots/*/spec*.json"), *ROBOT.glob("templates/*.json")]
    assert len(files) > 100
    for f in files:
        s = spec.load(f)
        assert set(s.raw) - {"overlay", "params"} <= set(s.to_dict()), f


def test_an_unknown_profile_is_an_error_not_a_traceback(tmp_path, capsys):
    p = tmp_path / "spec.json"
    p.write_text(json.dumps({**template(), "profile": "aws2o25"}))
    assert cli.main(["verify", str(p)]) == 1
    assert "unknown rules profile `aws2o25`" in capsys.readouterr().err


# ---------------------------------------------------------------- --changed

@pytest.mark.parametrize("kw", [{"tier": "inner"}, {"only": ["mass", "legal"]}, {"tier": "inner", "skip_groups": ["mass"], "parity": "no"}])
def test_changed_runs_and_reports_what_verify_does(tmp_cache, kw):
    kw = {"fast": True, **kw}
    if kw.get("tier"):          # the cheap half of the tier is enough to compare
        kw["skip_groups"] = [*kw.get("skip_groups", []), "wobble", "fit", "geom", "physics", "tool_access", "dfm", "printability"]
    full = checks.verify(spec.load(T), checks.Options(**kw))
    inc, _ = incremental.verify_incremental(spec.load(T), checks.Options(**kw))
    assert (inc.verdict, inc.exit_code, inc.tier, inc.gate, inc.unjudged) == (full.verdict, full.exit_code, full.tier, full.gate, full.unjudged)
    assert set(inc.groups) == set(full.groups) and inc.not_run == full.not_run
    assert sorted((f.id, f.message) for f in inc.findings) == sorted((f.id, f.message) for f in full.findings)
    assert inc.exit_code != 0                     # a partial run is no pass


def test_changed_sees_an_edited_reference_and_a_copys_relaxed_rules(tmp_cache, monkeypatch, tmp_path):
    from robot.checks import likeness
    seen = []
    monkeypatch.setattr(likeness, "folder_key", lambda s: len(seen))
    monkeypatch.setattr(likeness, "run", lambda ctx: seen.append(1) or [])
    opts = checks.Options(only=["likeness"], fast=True)
    for reran in (["likeness"], ["likeness"]):    # the folder key moved between the two runs, the spec did not
        assert incremental.verify_incremental(spec.load(T), opts)[1]["rerun"] == reran
    monkeypatch.setattr(likeness, "folder_key", lambda s: "same")
    incremental.verify_incremental(spec.load(T), opts)
    assert incremental.verify_incremental(spec.load(T), opts)[1]["reused"] == ["likeness"]
    called = []
    monkeypatch.setattr(checks, "apply_exceptions", lambda s, f: called.append(1) or {})
    incremental.verify_incremental(spec.load(T), opts)
    assert called


def test_changed_takes_the_options_of_verify(tmp_cache, tmp_path, capsys):
    p = tmp_path / "spec.json"
    p.write_text(T.read_text())
    assert cli.main(["verify", str(p), "--changed", "--only", "mass", "--fast", "--llm"]) == 3
    out = capsys.readouterr().out
    assert "incremental: reran 1 groups (mass)" in out and "PARTIAL RUN" in out
    assert cli.main(["verify", str(p), "--changed", "--only", "nosuch"]) == 1


# ---------------------------------------------------------------- --failing

def test_failing_brings_the_groups_the_failing_one_reads():
    assert cli.rerun_groups(["connections"]) == ["integrity", "mass", "interference", "connections"]
    assert cli.rerun_groups(["mfg", "mass"]) == ["integrity", "mass", "mfg"]


def test_every_reader_of_another_groups_result_is_listed():
    """A check that starts to read `ctx.captive`, `ctx.routes` or `ctx.assembly` has to be in cli.NEEDS."""
    by_file = {checks.MODULE.get(n, n): n for n, _ in checks.GROUPS}
    for field, maker in (("captive", "interference"), ("routes", "wiring"), ("assembly", "assembly")):
        for f in (ROBOT / "checks").rglob("*.py"):
            group = by_file.get(f.relative_to(ROBOT / "checks").parts[0].removesuffix(".py"))
            if group and group != maker and re.search(rf"\bctx\.{field}\b(?!\s*=[^=])", f.read_text()):
                assert maker in cli.NEEDS.get(group, ()), f"{group} reads ctx.{field}"


def test_failing_does_not_invent_a_loose_part(tmp_cache, tmp_path, capsys):
    p = tmp_path / "spec.json"
    p.write_text(T.read_text())
    cli._save_last(cli._last_path(p), type("R", (), {"groups": {"connections": {"blockers": 1}}})())
    assert cli.main(["verify", str(p), "--failing", "--fast", "--llm"]) == 3
    assert "connection.floating" not in capsys.readouterr().out
    cli.main(["verify", str(p), "--only", "connections", "--fast", "--llm"])
    assert "result of interference" in capsys.readouterr().err


# ---------------------------------------------------------------- MCP

def test_validate_says_a_spec_is_not_a_design():
    ask = lambda d: mcp_server.handle({"id": 1, "method": "tools/call", "params": {"name": "validate", "arguments": {"design": d}}})["result"]
    r = ask(template())
    assert r["isError"] and "`verify`" in r["content"][0]["text"]
    assert not ask({"name": "w", "weapon": {"type": "wedge"}}).get("isError")
