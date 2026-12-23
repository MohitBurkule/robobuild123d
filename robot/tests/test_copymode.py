"""Reference-copy mode relaxes our combat-effectiveness taste, never physical validity."""

from types import SimpleNamespace

from robot.checks import copymode
from robot.finding import BLOCKER, WARNING, Finding


def _f(fid, group, sev=BLOCKER, passed=False):
    return Finding(id=fid, group=group, severity=sev, passed=passed, title="t", message="m", parts=["drum"])


def test_copy_downgrades_combat_blockers_only():
    spec = SimpleNamespace(raw={"reference_copy": {"robot": "Baphomet", "source": "AWS wiki photos"}})
    reach = _f("spinner.reach", "spinner")
    lead = _f("shape.weapon_leads", "shape")
    inter = _f("interference.overlap", "interference")
    mass = _f("mass.total", "mass")
    used = copymode.apply(spec, [reach, lead, inter, mass])
    assert reach.severity == WARNING and "not enforced" in reach.message
    assert lead.severity == WARNING
    assert inter.severity == BLOCKER and mass.severity == BLOCKER
    assert {u["check"] for u in used} == {"spinner.reach", "shape.weapon_leads"}


def test_own_robot_keeps_every_rule():
    spec = SimpleNamespace(raw={})
    reach = _f("spinner.reach", "spinner")
    assert copymode.apply(spec, [reach]) == [] and reach.severity == BLOCKER


def test_passed_findings_untouched():
    spec = SimpleNamespace(raw={"reference_copy": True})
    ok = _f("spinner.reach", "spinner", sev=WARNING, passed=True)
    assert copymode.apply(spec, [ok]) == [] and ok.message == "m"


def _motor_rotor(source="AWS wiki photos", joined=True, catalog="gr1507"):
    from robot import spec as spec_mod
    d = {"name": "x", "robot_type": "vertical_spinner", "reference_copy": {"robot": "Smash", "source": source},
         "parts": [{"id": "mot", "kind": "motor", "catalog": catalog},
                   {"id": "blade", "kind": "weapon", "weapon": {"kind": "disc", "motor": "mot"},
                    "shape": {"type": "cylinder", "r": 20, "h": 4}}],
         "connections": [{"a": "blade", "b": "mot", "method": "bolted"}] if joined else []}
    if catalog is None:
        d["parts"][0] = {"id": "mot", "kind": "motor", "shape": {"type": "cylinder", "r": 9, "h": 12}}
    return spec_mod.Spec.from_dict(d) if hasattr(spec_mod.Spec, "from_dict") else spec_mod.Spec(d)


def test_rotor_on_its_motor_bell_is_a_warning_only_on_a_sourced_copy():
    good = [_f("spinner.bearing", "spinner"), _f("kin.bearing_count", "kinematics")]
    copymode.apply(_motor_rotor(), good)
    assert {f.severity for f in good} == {WARNING}
    for spec in (_motor_rotor(source=""), _motor_rotor(joined=False), _motor_rotor(catalog=None)):
        bad = [_f("spinner.bearing", "spinner"), _f("kin.bearing_count", "kinematics")]
        assert copymode.apply(spec, bad) == [] and {f.severity for f in bad} == {BLOCKER}


def test_tilted_weapon_axis_needs_a_sourced_copy():
    from types import SimpleNamespace as NS
    copy = NS(raw={"reference_copy": {"robot": "RBMK", "source": "AWS wiki photos"}})
    unsourced, own = NS(raw={"reference_copy": {"robot": "RBMK"}}), NS(raw={})
    assert copymode.tilt_severity(copy, 14.0) == WARNING
    assert copymode.tilt_severity(copy, 35.0) == BLOCKER
    assert copymode.tilt_severity(unsourced, 14.0) == copymode.tilt_severity(own, 14.0) == BLOCKER


def test_a_split_motors_bell_counts_as_the_motor():
    spec = _motor_rotor(joined=False)
    raw = {**spec.raw, "parts": [{**spec.raw["parts"][0], "id": "wm_stator"},
                                 {"id": "wm_bell", "kind": "other", "catalog": "gr1507_can", "role": "rotor", "rotates_with": "blade"},
                                 {**spec.raw["parts"][1], "weapon": {"kind": "disc", "motor": "wm_stator"}}]}
    raw["parts"][0]["id"] = "wm_stator"
    apart = type(spec)(raw)
    joined = type(spec)({**raw, "connections": [{"a": "blade", "b": "wm_bell", "method": "bolted"}]})
    assert not copymode._runs_on_motor(apart) and copymode._runs_on_motor(joined)
