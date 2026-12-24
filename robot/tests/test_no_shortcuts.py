"""Ways to talk the verifier into a pass: each one is tried here with an honest case next to it."""

import json

import pytest

from conftest import photo_folder
from robot import cli, spec as spec_mod, world
from robot.checks import Ctx, Options, electrical, interference, mass, validity
from robot.finding import BLOCKER, WARNING, Report


def box(id, at=(0, 0, 0), size=(40, 30, 4), kind="structure", **kw):
    return {"id": id, "kind": kind, "shape": {"type": "box", "size": list(size)}, "at": list(at), "material": "petg", "process": "fdm", **kw}


def ctx(parts, folder=".", **extra):
    r = world.resolve(spec_mod.Spec({"name": "t", "parts": parts, **extra}, folder), fast=True)
    assert not r.load_errors
    return Ctx(r, world.World.start(r), Options(fast=True))


def found(findings, fid):
    return [f for f in findings if f.id == fid and not f.passed]


def declared(part, **extra):
    return found(mass.run(ctx([part], **extra)), "mass.declared_value")


# ---------------------------------------------------------------------------------------------- mass
@pytest.mark.parametrize("bad", [{"solid_fraction": 0.05}, {"slicer_mass_g": 0.5}, {"slicer_mass_g": 60}, {"scale_mass_g": 0.5}])
def test_a_declared_mass_must_fit_the_modelled_part(bad):
    assert [f.severity for f in declared(box("plate", **bad))] == [BLOCKER]


@pytest.mark.parametrize("good", [{}, {"solid_fraction": 0.45}, {"slicer_mass_g": 5.0}, {"scale_mass_g": 5.2}])
def test_an_honest_mass_passes(good):
    assert not declared(box("plate", **good))   # 4.8 cm3 of PETG weigh 6.1 g solid


def test_steel_is_solid_unless_the_motor_already_weighs_it():
    def shaft(length, **kw):
        return {**box("shaft", kind="shaft", solid_fraction=0.05), "material": "steel", "process": "cots",
                "shape": {"type": "cylinder", "radius": 2.5, "height": length}, "rot": [0, 90, 0], **kw}

    def faults(part):
        return found(mass.run(ctx([{"id": "mot", "kind": "weapon_motor", "catalog": "gr1507_can"}, part])), "mass.declared_value")

    assert not faults(shaft(28, shaft_of="mot"))
    for cheat in (shaft(28), shaft(28, shaft_of="nothing"), shaft(28, shaft_of="mot", at=[0, 60, 0]), shaft(90, shaft_of="mot")):
        assert [f.severity for f in faults(cheat)] == [BLOCKER]


def test_a_weighed_part_far_off_its_volume_needs_a_source():
    odd = box("plate", scale_mass_g=12.0)
    assert declared(odd)[0].severity == BLOCKER
    assert declared({**odd, "scale_source": "kitchen scale, 2026-12-01"})[0].severity == WARNING


def test_calibration_corrects_but_does_not_halve():
    assert declared(box("plate"), calibration={"structure": 0.5})[0].severity == BLOCKER
    assert not declared(box("plate"), calibration={"structure": 0.97})


def test_nan_is_no_number(tmp_path):
    p = tmp_path / "spec.json"
    p.write_text(json.dumps({"name": "t", "parts": [box("plate", scale_mass_g=float("nan"))]}))
    with pytest.raises(ValueError, match="NaN"):
        spec_mod.load(str(p))
    assert declared(box("plate", scale_mass_g=float("nan")))[0].severity == BLOCKER


# ---------------------------------------------------------------------------------------------- overlap
def test_a_deep_allowance_only_counts_while_a_joint_moves():
    parts = [box("a", size=(20, 20, 20)), box("b", (14, 0, 0), size=(20, 20, 20))]
    c = ctx(parts, allow_overlap=[{"a": "a", "b": "b", "max_depth_mm": 50, "reason": "they are meant to do this"}])
    a, b = c.world.bodies
    assert interference.allowed_depth(c.r, a, b) == interference.BLANKET_ALLOW_MM
    assert interference.allowed_depth(c.r, a, b, moving=True) == 50
    assert found(interference.run(c), "interference.overlap")


def test_an_allowance_is_a_fit_not_a_wall_through_a_wall():
    allow = lambda a, b: [{"a": a, "b": b, "max_depth_mm": 2.0, "reason": "crossing walls"}]
    cross = ctx([box("a", size=(40, 4, 20)), box("b", size=(4, 40, 20))], allow_overlap=allow("a", "b"))
    assert found(interference.run(cross), "interference.allowed_bulk")
    ring = {"type": "subtract", "base": {"type": "cylinder", "radius": 12, "height": 10}, "cut": [{"type": "cylinder", "radius": 7.9, "height": 12}]}
    tyre = {**box("tyre"), "shape": ring}
    hub = {**box("hub"), "shape": {"type": "cylinder", "radius": 8.1, "height": 10}}
    pressed = ctx([tyre, hub], allow_overlap=allow("tyre", "hub"))
    assert not [f for f in interference.run(pressed) if f.id.startswith("interference.") and f.severity == BLOCKER and not f.passed]


# ---------------------------------------------------------------------------------------------- ratings
def _ratings(**kw):
    return ctx([{"id": "mot", "kind": "motor", "catalog": "n20_1000rpm_6v", **kw}])


def test_a_rating_better_than_the_catalogue_needs_a_datasheet():
    plain = _ratings()
    rp = plain.r.parts[0]
    key, old = next((k, v) for k, v in rp.cat.props.items() if "stall" in k and isinstance(v, (int, float)))
    better, worse = {key: old / 3}, {key: old * 2}
    c = _ratings(ratings=better)
    assert electrical.ratings(c.r.parts[0])[key] == old and found(electrical.rating_findings(c), "electrical.ratings_override")
    c = _ratings(ratings=better, ratings_source="https://example.com/motor.pdf")
    assert electrical.ratings(c.r.parts[0])[key] == better[key]
    c = _ratings(ratings=worse)
    assert electrical.ratings(c.r.parts[0])[key] == worse[key] and not electrical.rating_findings(c)


# ---------------------------------------------------------------------------------------------- words and joints
def _valid(parts, folder=".", **extra):
    out = []
    validity.run(world.resolve(spec_mod.Spec({"name": "t", "parts": parts, **extra}, folder), fast=True), out)
    return out


def test_an_unknown_robot_type_is_an_error_and_an_old_name_is_not():
    f = found(_valid([box("p")], robot_type="vertical_spiner"), "validity.robot_type")
    assert f and f[0].severity == BLOCKER and "vertical_spinner" in f[0].message
    assert not found(_valid([box("p")], robot_type="hspin_bar"), "validity.robot_type")


@pytest.mark.parametrize("change", [{"kind": "hinge"}, {"axis": [0, 0, 0]}, {"min": 0, "max": 0}, {"max": None}])
def test_a_joint_that_would_never_move_is_an_error(change):
    joint = {"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, 0, 0], "min": 0, "max": 90}
    assert not found(_valid([box("arm", joint=joint)]), "validity.joint")
    joint = {k: v for k, v in {**joint, **change}.items() if v is not None}
    assert found(_valid([box("arm", joint=joint)]), "validity.joint")


def test_a_copy_needs_photos_and_a_source(tmp_path):
    claim = {"robot": "Disector", "source": "builder's page"}
    (tmp_path / "bare").mkdir()
    photos = photo_folder(tmp_path / "photos")
    assert not found(_valid([box("p")], photos, reference_copy=claim), "validity.copy_unsourced")
    assert found(_valid([box("p")], tmp_path / "bare", reference_copy=claim), "validity.copy_unsourced")
    assert found(_valid([box("p")], photos, reference_copy=True), "validity.copy_unsourced")


# ---------------------------------------------------------------------------------------------- partial runs
def test_only_a_complete_run_can_pass():
    rep = Report(name="t", profile="aws2025")
    rep.finish()
    assert (rep.verdict, rep.exit_code) == ("True", 0)
    rep.unjudged = ["wiring"]
    assert (rep.verdict, rep.exit_code, rep.to_dict()["ok"]) == ("PARTIAL", 3, None)


def test_failing_after_a_clean_run_checks_the_changed_spec(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ROBOT_CACHE", str(tmp_path / "cache"))
    p = tmp_path / "spec.json"
    args = ["verify", str(p), "--fast", "--only", "mass"]
    p.write_text(json.dumps({"name": "t", "parts": [box("plate")]}))
    assert cli.main(args) == 3
    p.write_text(json.dumps({"name": "t", "parts": [box("plate", size=(140, 140, 40))]}))   # a kilogram
    assert cli.main([*args[:3], "--failing", "--only", "mass"]) == 2
    assert "[BLOCKER] mass." in capsys.readouterr().out
