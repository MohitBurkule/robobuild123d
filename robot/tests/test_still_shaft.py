"""A weapon that turns on bearings round a shaft that stands still: the shaft is held by the arms, tapped at both ends."""

import copy

import numpy as np
import pytest

import test_architecture as ta
import test_kinematics as tk
import test_revron_fixes as hub
from test_kin_split_motor import _Tube

TURN = [0, 90, 0]


def tube(r, bore, h):
    return {"type": "subtract", "base": tk.cyl(r, h), "cut": [tk.cyl(bore, h + 2)]}


def hold(shafts, arm):
    """hold_mm on the +x side of a weapon at |x| < 1.5 for a shaft made of the given tubes."""
    from robot.checks.spinner import hold_mm

    class Shaft(_Tube):
        def inside(self, P):
            return np.any([t.inside(P) for t in shafts], axis=0)

    w = type("W", (), {"bodies": [_Tube("weapon", -1.5, 1.5, 4, 26), Shaft("shaft", -20, 8, 0, 2.5), arm]})()
    return hold_mm(w, 1, 0, np.zeros(3), np.array([1.0, 0, 0]), 1.5, 1.0, (), 2.5)


def test_tapped_shaft_end_is_still_held():
    solid, tapped = _Tube("shaft", -20, 0, 0, 2.5), _Tube("shaft", 0, 8, 1.25, 2.5)
    assert hold([solid, tapped], _Tube("structure", 3, 9, 2.5, 7)) >= 4.5
    assert hold([solid, tapped], _Tube("structure", 3, 9, 4.0, 7)) == 0.0   # the arm does not touch the shaft
    assert hold([solid], _Tube("structure", 3, 9, 2.5, 7)) == 0.0           # the shaft ends before the arm


def arch(mut=None):
    """test_architecture's spinner with its disc on two bearings round the still shaft."""
    d = copy.deepcopy(ta.spinner())
    disc = ta._part(d, "disc")
    disc["shape"] = ta.sub(disc["shape"], ta.cyl(4, 8))
    for s in (1, -1):
        d["parts"].append(ta.P(f"brg{s}", "bearing", ta.sub(ta.cyl(4, 2.5, (1.7 * s, 20, ta.AX_Z), TURN), ta.cyl(2.5, 8, (1.7 * s, 20, ta.AX_Z), TURN)),
                               mat="steel", proc="cots"))
        d["connections"] += [{"a": f"brg{s}", "b": "disc", "method": "press_fit", "reason": "outer race pressed in the disc", "interference_mm": 0.05},
                             {"a": f"brg{s}", "b": "shaft", "method": "shaft", "reason": "inner race on the still shaft"}]
    if mut:
        mut(d)
    return ta.run(d)[0]


def test_bearing_in_the_rotor_is_not_the_upright():
    res = arch()
    for cid in ("arch.weapon_supports", "arch.bearing_seat", "arch.load_path"):
        assert not ta.failed(res, cid), [f.message for f in res[cid]]
    assert ta.passed(res, "arch.weapon_supports") and ta.passed(res, "arch.load_path")


def drop_fork(d):
    d["parts"] = [p for p in d["parts"] if p["id"] != "fork_r"]
    d["fasteners"] = [f for f in d["fasteners"] if f["threads_into"] != "fork_r"]


def loose_shaft(d):
    ta._part(d, "shaft")["shape"] = ta.cyl(2.5, 12, (0, 20, ta.AX_Z), TURN)


@pytest.mark.parametrize("mut", [drop_fork, loose_shaft], ids=["one side only", "loose shaft"])
def test_shaft_must_be_held_on_both_sides(mut):
    assert ta.failed(arch(mut), "arch.weapon_supports")


def kin(sleeve_r=3.2, bore=3.6, kind="spacer", joined=True):
    """Hub on two bearings round a still 5 mm shaft with a spacer tube between them."""
    d = {"name": "still", "robot_type": "vertical_spinner", "parts": [
        {"id": "base", "kind": "structure", **tk.PLA, "at": [0, 0, 2], "shape": {"type": "box", "size": [60, 60, 4]}},
        {"id": "shaft", "kind": "shaft", "material": "steel", "at": [0, 0, 30], "rot": TURN, "shape": tk.cyl(2.5, 40)},
        {"id": "disc", "kind": "weapon", "material": "steel", "at": [0, 0, 30], "rot": TURN,
         "shape": {"type": "subtract", "base": tk.cyl(20, 12), "cut": [tk.cyl(bore, 14)] + [
             {"type": "place", "at": [0, 0, s * 4.8], "shape": tk.cyl(4, 2.6)} for s in (1, -1)]},
         "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, 0, 30], "min": 0, "max": 360},
         "weapon": {"kind": "disc", "spin_axis": [0, 0, 1], "supported_both_ends": True}},
        {"id": "tube", "kind": kind, "material": "aluminium", "at": [0, 0, 30], "rot": TURN, "shape": tube(sleeve_r, 2.5, 6.8)}], "connections": []}
    for n, s in (("a", 1), ("b", -1)):
        d["parts"].append({"id": f"brg_{n}", "kind": "bearing", "material": "steel", "at": [s * 4.75, 0, 30], "rot": TURN, "shape": tube(4, 2.5, 2.5)})
        d["connections"] += [{"a": f"brg_{n}", "b": "disc", "method": "press_fit", "reason": "outer race pressed in the disc"},
                             {"a": f"brg_{n}", "b": "shaft", "method": "shaft", "reason": "inner race on the still shaft"}]
    if joined:
        d["connections"].append({"a": "tube", "b": "shaft", "method": "shaft", "reason": "tube on the shaft between the inner races"})
    rep, _ = tk.run(d)
    return {f.id for f in rep.findings if not f.passed and "`tube`" in f.message}


def test_spacer_tube_on_the_still_shaft_may_run_close():
    assert "kin.rub_gap" not in kin()


@pytest.mark.parametrize("kw,cid", [(dict(joined=False), "kin.rub_gap"), (dict(kind="structure"), "kin.rub_gap"),
                                    (dict(sleeve_r=3.5), "kin.rub_gap"), (dict(sleeve_r=4.4, bore=3.6), "kin.sweep_static")],
                         ids=["not on the shaft", "not a spacer", "rubs", "runs into the hub"])
def test_other_tubes_still_fail(kw, cid):
    assert cid in kin(**kw)


# a motor shaft in one piece with a thicker prop thread ----------------------------------------------------------------
MOTOR_FRONT_X, HALF = 3.0, 18.0  # drisk(): the motor ends at x = 3 and its 5 mm shaft runs x = -18..18


def nosed(step_x, r_in=2.5, r_out=3.2):
    """drisk() with a declared motor shaft turned r_in up to `step_x` and r_out beyond it."""
    d = hub.drisk()
    hub.part(d, "shaft")["shape"] = {"type": "revolve", "angle": 360.0, "profile": [
        [0.0, -HALF], [r_in, -HALF], [r_in, step_x], [r_out, step_x], [r_out, HALF], [0.0, HALF]]}
    return hub.run(d, ("mass", "power", "kinematics"))


def test_thicker_prop_thread_outside_the_motor_is_its_own_shaft():
    rep = nosed(MOTOR_FRONT_X + 0.1)
    assert hub.passed(rep, "kin.shaft_through_stator") and hub.passed(rep, "kin.double_bearing"), hub.dump(rep)


@pytest.mark.parametrize("step_x", [-5.0, -HALF + 0.5])
def test_shaft_too_thick_inside_the_motor_still_fails(step_x):
    rep = nosed(step_x)
    assert hub.failed(rep, "kin.shaft_through_stator"), hub.dump(rep)
