"""Ways to talk the verifier into a pass: each one is tried here with an honest case next to it."""

import json

import pytest

from conftest import photo_folder
from robot import checks, cli, profile, spec as spec_mod, world
from robot.checks import (Ctx, Options, _review, contain, electrical, fastener_seat, integrity, interference, mass, mfg, validity, waiver,
                          waiver_audit)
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


def test_a_source_can_be_looked_up(tmp_path):
    odd = box("plate", scale_mass_g=12.0)
    (tmp_path / "scale.jpg").write_bytes(b"")
    for word, sev in (("trust me, weighed", BLOCKER), ("http", BLOCKER), ("missing.jpg", BLOCKER),
                      ("scale.jpg", WARNING), ("https://shop.example.com/plate", WARNING)):
        c = ctx([{**odd, "scale_source": word}], tmp_path)
        assert [f.severity for f in found(mass.run(c), "mass.declared_value")] == [sev], word


def test_a_mass_without_a_known_material_needs_a_source():
    lost = {k: v for k, v in box("plate", mass_g=0.1).items() if k != "material"}
    assert declared(lost)[0].severity == BLOCKER
    assert declared({**lost, "material": "unobtainium"})[0].severity == BLOCKER
    assert declared({**lost, "mass_source": "https://shop.example.com/plate"})[0].severity == WARNING
    assert not declared(box("plate", mass_g=0.1))   # PETG is known: the model gives the mass


def _walker(kind, wheel, **joint):
    leg = {"id": "leg", "kind": kind, "shape": wheel, "at": [30, 0, 0], "rot": [0, 90, 0], "material": "pla", "process": "fdm",
           "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": [30, 0, 0], "min": 0, "max": 360, **joint}}
    c = ctx([box("body", at=(0, 0, 4)), leg], locomotion="walker")
    return c, mass.run(c)


def test_a_wheel_is_a_wheel_whatever_its_kind():
    disc, foot = {"type": "cylinder", "radius": 12, "height": 5}, {"type": "box", "size": [24, 8, 5]}
    c, out = _walker("other", disc)
    assert found(out, "mass.rolls")[0].severity == BLOCKER and c.metrics["mass_limit_g"] == 150
    for shape, joint in ((foot, {}), (disc, {"min": -10, "max": 10})):   # a foot on a crank, and a rocker
        c, out = _walker("other", shape, **joint)
        assert not found(out, "mass.rolls") and found(out, "mass.non_roller")[0].severity == WARNING
        assert c.metrics["mass_limit_g"] == 225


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


def test_only_a_drive_may_sit_in_the_weapon_it_drives():
    def overlaps(kind):
        weapon = box("blade", kind="weapon", weapon={"kind": "bar", "motor": "drive"})
        return found(interference.run(ctx([weapon, box("drive", (5, 0, 0), kind=kind)])), "interference.overlap")

    assert overlaps("battery") and overlaps("structure") and not overlaps("weapon_motor")


# ---------------------------------------------------------------------------------------------- fasteners
def _screwed(kind, bore, process="cots", **kw):
    post = {"type": "subtract", "base": {"type": "cylinder", "radius": 2.5, "height": 8}, "cut": [{"type": "cylinder", "radius": bore, "height": 10}]}
    lid = {"type": "subtract", "base": {"type": "box", "size": [20, 20, 2]}, "cut": [{"type": "cylinder", "radius": 1.1, "height": 4}]}
    parts = [{**box("lid"), "shape": lid, "at": [0, 0, 5]}, {**box("post", kind=kind), "material": "brass", "process": process, "shape": post, **kw}]
    c = ctx(parts, fasteners=[{"id": "s", "designation": "M2x8", "at": [0, 0, 6], "dir": [0, 0, -1], "through": ["lid"],
                               "threads_into": "post", "tool": "hex1.5", "hole": {"into": "through"}}])
    return [f for f in found(fastener_seat.run(c), "fastener_seat.thread_bite") if f.severity == BLOCKER]


@pytest.mark.parametrize("kind", ["standoff", "insert", "nut", "structure"])
def test_a_bought_part_out_of_no_catalogue_has_only_the_thread_that_is_modelled(kind):
    assert _screwed(kind, 1.6)          # a 3.2 mm bore round an M2 screw
    assert not _screwed(kind, 1.0)


# ---------------------------------------------------------------------------------------------- reasons and references
def test_a_reason_is_a_sentence():
    assert waiver.reasoned("the original part is this thin as well")
    for tick in ("x", None, "ok", "x" * 40, "fine fine fine fine fine fine"):
        assert not waiver.reasoned(tick)


def test_a_tick_does_not_excuse_a_thin_wall():
    def walls(**kw):
        return [f.severity for f in found(mfg.run(ctx([box("sheet", size=(30, 30, 0.4), **kw)])), "mfg.thin_wall")]

    assert walls() == walls(thin_wall_deviation="x") == [BLOCKER]
    assert walls(thin_wall_deviation="the original sheet is measured this thin on the photo") == [WARNING]


def test_a_reference_is_a_file_not_a_word(tmp_path):
    raw = {"reference_bom": [{"role": "FS1"}], "reference_doc": {"path": "REFERENCE.md"}}
    why = "the original robot has the same screw, FS1"
    word = spec_mod.Spec({"parts": [], **raw}, tmp_path)
    assert not waiver.valid(why, word) and not contain.proven(word)
    (tmp_path / "REFERENCE.md").write_text("FS1")
    assert not waiver.valid(why, word)       # still nothing to compare the robot with
    photo_folder(tmp_path)
    assert waiver.valid(why, word) and contain.proven(word)
    assert not waiver.valid("the original robot has the same screw, FS2", word)


def test_the_volume_check_stays_on():
    assert integrity.params({"integrity": {"tol": 9, "collapse": 9}}) == {"tol": 0.2, "collapse": 0.5}
    off = spec_mod.Spec({"parts": [], "integrity": {"enabled": False, "reason": "this robot is quite special, believe me"}})
    assert [f.severity for f in waiver_audit.audit(off)[0] if f.id == "waiver.blanket"] == [BLOCKER]


def test_a_spec_tunes_a_threshold_and_does_not_switch_it_off():
    d = {"plastic_x_d": 2.0}
    assert _review.resolve({"plastic_x_d": 0.0, "reason": "because"}, d)[0]["plastic_x_d"] == 1.0
    assert _review.resolve({"plastic_x_d": 1.5, "reason": "because"}, d)[0]["plastic_x_d"] == 1.5


def test_the_audit_names_what_is_taken_on_the_authors_word():
    raw = {"parts": [box("a", solid_fraction=0.4, exposed=True), box("b", solid_fraction=0.5)], "locomotion": "walker", "profile": "aws2025"}
    out, metrics, _ = waiver_audit.audit(spec_mod.Spec(raw))
    assert metrics["waiver.declared"] == {"exposed": 1, "locomotion": 1, "solid_fraction": 2}
    assert "solid_fraction=2" in next(f for f in out if f.id == "waiver.inventory").message


def test_the_waiver_budget_has_a_ceiling():
    cfg, _ = waiver_audit.config(spec_mod.Spec({"review": {"waiver_audit": {"max": 9999, "max_per_part": 9999}}}))
    assert (cfg["max"], cfg["max_per_part"]) == (waiver_audit.LOOSEST_MAX, waiver_audit.LOOSEST_PER_PART)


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


@pytest.mark.parametrize("bad", [{"ratings": {"stall_current_a": "0.1"}}, {"ratings": {"rpm": -5}}, {"ratings": 3}, {"ratings": {"rpm": float("inf")}},
                                 {"ratings": {"rpm": 100}, "ratings_source": "httpx"}])
def test_a_rating_is_a_number_with_an_address(bad):
    motor = {"id": "mot", "kind": "motor", "catalog": "n20_1000rpm_6v"}
    assert found(_valid([{**motor, **bad}]), "validity.ratings")[0].severity == BLOCKER
    assert not found(_valid([{**motor, "ratings": {"rpm": 100}, "ratings_source": "https://example.com/m.pdf"}]), "validity.ratings")


def test_a_cell_count_above_the_makers_range_needs_a_datasheet():
    from robot import catalog

    e = next(e for e in catalog.catalog() if e.props.get("max_cells") is None and (electrical.max_cells(e.props) or 99) < 9)
    part = {"id": "x", "kind": e.kind, "catalog": e.id}
    assert found(_valid([{**part, "ratings": {"max_cells": 9}}]), "validity.ratings")
    assert not found(_valid([{**part, "ratings": {"max_cells": 1}}]), "validity.ratings")
    assert not found(_valid([{**part, "ratings": {"max_cells": 9}, "ratings_source": "https://example.com/m.pdf"}]), "validity.ratings")


# ---------------------------------------------------------------------------------------------- words and joints
def _valid(parts, folder=".", **extra):
    out = []
    validity.run(world.resolve(spec_mod.Spec({"name": "t", "parts": parts, **extra}, folder), fast=True), out)
    return out


def test_an_unknown_robot_type_is_an_error_and_an_old_name_is_not():
    f = found(_valid([box("p")], robot_type="vertical_spiner"), "validity.robot_type")
    assert f and f[0].severity == BLOCKER and "vertical_spinner" in f[0].message
    assert not found(_valid([box("p")], robot_type="hspin_bar"), "validity.robot_type")


@pytest.mark.parametrize("change", [{"kind": "hinge"}, {"axis": [0, 0, 0]}, {"min": 0, "max": 0}, {"min": 0, "max": 0.01}, {"max": None}])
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


def test_an_easier_profile_is_no_pass():
    def verdict(name):
        return checks.verify(spec_mod.Spec({"name": "t", "profile": name, "parts": [box("p")]}), Options(fast=True, only=["mass"])).unjudged

    assert any("`dev`" in x for x in verdict("dev")) and not any("profile" in x for x in verdict("aws2025"))
    with pytest.raises(ValueError, match="unknown rules profile"):
        profile.named("../profiles/dev")


def test_failing_after_a_clean_run_checks_the_changed_spec(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ROBOT_CACHE", str(tmp_path / "cache"))
    p = tmp_path / "spec.json"
    args = ["verify", str(p), "--fast", "--only", "mass"]
    p.write_text(json.dumps({"name": "t", "parts": [box("plate")]}))
    assert cli.main(args) == 3
    p.write_text(json.dumps({"name": "t", "parts": [box("plate", size=(140, 140, 40))]}))   # a kilogram
    assert cli.main([*args[:3], "--failing", "--only", "mass"]) == 2
    assert "[BLOCKER] mass." in capsys.readouterr().out
