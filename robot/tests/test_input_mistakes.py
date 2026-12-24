"""An ordinary slip in a spec gets a finding that names it: never silence, never a traceback."""

import json
import sys
from pathlib import Path

import pytest

from robot import build_cmd, cli, mcp_server, spec, world
from robot.checks import Options, validity, verify
from robot.finding import BLOCKER
from robot.fix_hints import hints_for

WEDGE = json.loads((Path(cli.__file__).parent / "templates" / "wedge_2wd.json").read_text())


def template():
    return json.loads(json.dumps(WEDGE))


def judged(d):
    out = []
    validity.run(world.resolve(spec.Spec(d), fast=True), out)
    return [f for f in out if not f.passed]


def test_the_templates_use_only_known_keys():
    for p in (Path(cli.__file__).parent / "templates").glob("*.json"):
        if p.stem != "revron":
            assert not [f.message for f in judged(json.loads(p.read_text())) if f.id == "validity.unknown_key"], p.stem


@pytest.mark.parametrize("where, wrong, right", [
    ("top", "robot_typ", "robot_type"), ("top", "locomotoin", "locomotion"), ("top", "clams", "claims"), ("top", "can_run_invertd", "can_run_inverted"),
    ("top", "requirments", "requirements"), ("part", "solid_fractoin", "solid_fraction"), ("part", "mass_grams", "mass_g"), ("part", "rotation", "rot"),
    ("part", "jont", "joint"), ("joint", "defalt", "default")])
def test_a_misspelt_key_blocks_and_names_the_right_one(where, wrong, right):
    d = template()
    part = d["parts"][0]
    if where == "joint":
        part["joint"] = {"kind": "revolute", "min": 0, "max": 10}
    {"top": d, "part": part, "joint": part.get("joint")}[where][wrong] = 1
    hit = [f for f in judged(d) if f.id == "validity.unknown_key"]
    assert len(hit) == 1 and hit[0].severity == BLOCKER and f"`{right}`" in hit[0].fix_hint


def test_every_dropped_letter_is_noticed():
    from robot.spec import PART_DEFAULTS
    silent = []
    for key in PART_DEFAULTS:
        if len(key) >= 6:
            d = template()
            d["parts"][0][key[:3] + key[4:]] = 1
            if not any(f.id == "validity.unknown_key" for f in judged(d)):
                silent.append(key)
    assert not silent


def test_words_for_people_are_left_alone():
    d = template()
    d["parts"][0].update(shape_note="x", _todo="y", mass_source="z")
    assert not [f for f in judged(d) if f.id == "validity.unknown_key"]
    d["parts"][0]["zzyzx_q"] = 1
    assert [f.severity for f in judged(d) if f.id == "validity.unknown_key"] == ["warning"]


@pytest.mark.parametrize("change", [{"axis": "x"}, {"axis": [1, 0]}, {"kind": "hinge"}, {"min": "low"}, {"pivot": [0, 0]}, {"default": "a"}])
def test_a_bad_joint_is_a_finding(change):
    d = template()
    d["parts"][0]["joint"] = {"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, 0, 0], "min": 0, "max": 10, **change}
    rep = verify(spec.Spec(d), Options(only=["mass"], deep=False, fast=True))
    f = [f for f in rep.findings if f.id == "validity.joint" and not f.passed]
    assert f and f"`{d['parts'][0]['id']}`" in f[0].message


def test_sections_of_the_wrong_type_say_so(tmp_path, capsys):
    for key, value in (("parts", {"a": 1}), ("fasteners", ["M2x8"]), ("electronics", [1])):
        with pytest.raises(ValueError, match=f"`{key}` must be"):
            spec.Spec({**template(), key: value})
    p = tmp_path / "spec.json"
    p.write_text(json.dumps({**template(), "parts": {"a": 1}}))
    assert cli.main(["verify", str(p), "--tier", "inner"]) not in (0, 3)
    assert "`parts` must be a list" in "".join(capsys.readouterr())


def test_a_pose_names_its_part():
    d = template()
    d["parts"][1]["at"] = [0, 0]
    assert any(f.id == "validity.pose" and f"`{d['parts'][1]['id']}`" in f.message for f in judged(d))


def test_the_catalogue_suggests():
    assert cli.main(["catalog", "malenki_nan"]) == 1
    assert cli.main(["catalog", "--kind", "motr"]) == 1
    assert cli.main(["catalog", "malenki_nano"]) == 0


def test_the_checks_own_advice_wins_over_the_table():
    from robot.finding import fail
    f = fail("contain.wheel_ground", "contain", BLOCKER, "t", "m").expect("150 g", "134.2 g").fix("Raise `tub` by 2 mm.")
    assert [(h["why"], h["amount"]) for h in hints_for(f)] == [("Raise `tub` by 2 mm.", None)]


def test_a_missing_package_is_not_the_designs_fault(monkeypatch):
    from robot import cache
    from robot.checks import mass

    monkeypatch.setattr(cache, "_enabled", False)   # an earlier test's stored result would hide the crash

    def broken(ctx):
        raise ModuleNotFoundError("No module named 'rtree'", name="rtree")
    monkeypatch.setattr(mass, "run", broken)
    rep = verify(spec.Spec(template()), Options(only=["mass"], deep=False, fast=True))
    f = next(f for f in rep.findings if f.id == "checks.crashed")
    assert "robot doctor" in f.fix_hint and "`rtree`" in f.fix_hint


def test_build_says_what_it_did_not_judge(tmp_path):
    p = tmp_path / "design.json"
    p.write_text(json.dumps({"name": "w", "weapon": {"type": "wedge"}}))
    res = build_cmd.run(p, tmp_path, export=False)
    if res["ok"]:
        assert not res["complete"] and res["not_judged"] and "NOT A PASS" in res["next_steps"][0] and build_cmd.exit_code(res) == 4
    p.write_text(json.dumps({"weapon": {"type": "wedge"}, "drive": {"motr": "n20"}}))
    assert "rename the key drive.motr to 'motor'" in build_cmd.run(p, tmp_path, export=False)["next_steps"]


def call(name, **args):
    r = mcp_server.handle({"id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})["result"]
    return json.loads(r["content"][0]["text"]), r.get("isError", False)


def test_an_mcp_client_can_reach_a_verdict(tmp_path):
    first, _ = call("catalog")
    assert first["count"] > first["shown"] > 0 and first["next_offset"] == first["shown"]
    second, _ = call("catalog", offset=first["next_offset"])
    assert second["entries"][0]["id"] not in {e["id"] for e in first["entries"]}
    wrong, failed = call("catalog", kind="motr")
    assert failed and "motor" in wrong["kinds"]
    built, _ = call("build", design={"name": "w", "weapon": {"type": "wedge"}}, out=str(tmp_path))
    assert Path(built["spec"]).exists() and not built.get("complete", False)
    d = template()
    d["parts"][0]["solid_fractoin"] = 0.4
    rep, _ = call("verify", spec=d, tier="inner")
    assert rep["verdict"] == "False" and any(b["id"] == "validity.unknown_key" and b["fix"] for b in rep["blockers"])


def test_progress_lines_stay_out_of_the_protocol(monkeypatch, capsys):
    import io
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"id": 1, "method": "tools/list"}) + "\n"))
    monkeypatch.setattr(mcp_server, "handle", lambda m: print("building 3 parts") or {"id": 1})
    mcp_server.main()
    assert capsys.readouterr().out == '{"id": 1}\n'
