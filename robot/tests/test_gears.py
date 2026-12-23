"""Declared gear pairs (spec key `gears`): a good spur and bevel pair pass, each way of getting it wrong is a blocker."""

import copy

import pytest

from robot import spec
from robot.cad import gears as cad
from robot.checks import Options, gears, verify

M, ZA, ZB = 1.0, 12, 24
PLA = {"material": "pla", "process": "fdm"}

MODEL = """from robot.cad import gears


def build(kind="spur", **kw):
    return getattr(gears, kind)(**kw)
"""


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    d = tmp_path_factory.mktemp("gears")
    (d / "gear.py").write_text(MODEL)
    return d


def wheel(pid, at, rot, shape, axis=(0, 0, 1)):
    return {"id": pid, "kind": "gear", **PLA, "at": list(at), "rot": list(rot), "shape": shape,
            "joint": {"kind": "revolute", "axis": list(axis), "pivot": list(at), "min": 0, "max": 360}}


def model(**kw):
    return {"type": "model", "file": "gear.py", "params": kw}


def spur_pair(dist=M * (ZA + ZB) / 2, gap=True, **entry):
    return {"name": "g", "parts": [
        wheel("ga", (0, 0, 20), (0, 0, 0), model(kind="spur", m=M, z=ZA, width=4, bore=3)),
        wheel("gb", (dist, 0, 20), (0, 0, 180), model(kind="spur", m=M, z=ZB, width=4, bore=3, gap=gap))],
        "gears": [{"a": "ga", "b": "gb", "teeth_a": ZA, "teeth_b": ZB, "module": M, **entry}]}


def bevel_pair(gap=True, **entry):
    """a on +z, b on +x (its local z turned onto world x), cones meeting at the apex; the mesh line lies in the xz plane."""
    a = wheel("ga", (0, 0, 40), (0, 0, 0), model(kind="bevel", m=M, z=ZA, mate=ZB, face=4))
    b = wheel("gb", (0, 0, 40), (0, 90, 0), model(kind="bevel", m=M, z=ZB, mate=ZA, face=4, gap=gap), axis=(1, 0, 0))
    b["shape"] = {"type": "place", "rot": [0, 0, 180], "shape": b["shape"]}
    return {"name": "g", "parts": [a, b], "gears": [{"a": "ga", "b": "gb", "teeth_a": ZA, "teeth_b": ZB, **entry}]}


def ids(d, base, only=("gears",), fast=True, deep=False):
    rep = verify(spec.Spec(copy.deepcopy(d), str(base)), Options(only=list(only), deep=deep, fast=fast))
    return {f.id for f in rep.findings if f.severity == "blocker"}, {f.id for f in rep.findings}


def test_good_spur_pair(base):
    bad, seen = ids(spur_pair(), base)
    assert not bad and "gear.mesh" in seen


def test_good_bevel_pair(base):
    bad, seen = ids(bevel_pair(), base)
    assert not bad and "gear.mesh" in seen


def test_wrong_centre_distance(base):
    assert "gear.axes" in ids(spur_pair(dist=18.4), base)[0]


def test_wrong_ratio_clashes(base):
    assert "gear.clash" in ids(spur_pair(teeth_b=ZB - 1, module=None), base)[0]


@pytest.mark.parametrize("pair", [spur_pair, bevel_pair])
def test_tooth_on_tooth_clashes(base, pair):
    assert "gear.clash" in ids(pair(gap=False), base)[0]


def test_teeth_that_do_not_reach(base):
    assert "gear.engage" in ids(spur_pair(dist=21.0, module=None), base)[0]


def test_skew_axes(base):
    d = bevel_pair()
    d["parts"][1]["at"][1] = d["parts"][1]["joint"]["pivot"][1] = 5
    assert "gear.axes" in ids(d, base)[0]


@pytest.mark.parametrize("entry", [{"b": "nope"}, {"teeth_a": 2}, {"teeth_b": 12.5}, {"module": -1}, {"b": "ga"}])
def test_bad_entry(base, entry):
    d = spur_pair(**entry)
    assert "gear.spec" in ids(d, base)[0]
    assert gears.meshed(spec.Spec(d, str(base))) == set()  # a bad entry exempts nothing


SWEEPS = {"kinematics": "kin.sweep_rotating", "interference": "interference.sweep"}


@pytest.mark.parametrize("group", SWEEPS)
def test_only_the_declared_pair_leaves_the_sweeps(base, group):
    d = spur_pair()
    d["parts"].append(wheel("other", (30.5, 0, 20), (0, 0, 0), {"type": "box", "size": [5, 5, 4]}))
    del d["gears"]
    assert SWEEPS[group] in ids(d, base, (group,), fast=False, deep=True)[0]
    d = spur_pair()
    assert SWEEPS[group] not in ids(d, base, (group,), fast=False, deep=True)[0]
    d["parts"].append(wheel("other", (30.5, 0, 20), (0, 0, 0), {"type": "box", "size": [5, 5, 4]}))
    assert SWEEPS[group] in ids(d, base, (group,), fast=False, deep=True)[0]


def driven_weapon(**weapon):
    """A drum on the 24-tooth gear, turned by a motor that carries the 12-tooth gear."""
    d = spur_pair()
    ga, gb = d["parts"]
    ga.update(kind="other", rotates_with="wm")
    del ga["joint"]
    gb.update(kind="weapon", weapon={"kind": "disc", "motor": "wm", "spin_axis": [0, 0, 1], "reduction": ZB / ZA, **weapon})
    d["robot_type"] = "horizontal_spinner"
    d["parts"].append({"id": "wm", "kind": "weapon_motor", "catalog": "bl_1806_2300kv", "at": [0, 0, 8]})
    d["connections"] = [{"a": "ga", "b": "wm", "method": "screw", "reason": "gear screwed to the bell"}]
    return d


def test_gear_pair_carries_torque_to_the_weapon(base):
    d = driven_weapon()
    assert "kin.torque_path" not in ids(d, base, ("kinematics",))[0]
    del d["gears"]
    assert "kin.torque_path" in ids(d, base, ("kinematics",))[0]


def test_two_weapons_on_one_motor_draw_its_current_once(base):
    d = driven_weapon()
    d["parts"].append({"id": "bat", "kind": "battery", "catalog": "lipo_2s_350", "at": [0, -40, 8]})
    peak = [verify(spec.Spec(d, str(base)), Options(only=["power"], deep=False, fast=True)).metrics["peak_current_a"]]
    twin = copy.deepcopy(next(p for p in d["parts"] if p["id"] == "gb"))
    twin.update(id="gc", at=[-18, 0, 20], joint={**twin["joint"], "pivot": [-18, 0, 20]})
    d["parts"].append(twin)
    peak.append(verify(spec.Spec(d, str(base)), Options(only=["power"], deep=False, fast=True)).metrics["peak_current_a"])
    assert peak[0] == peak[1] > 0


def test_reduction_must_match_the_teeth(base):
    assert "gear.ratio" not in ids(driven_weapon(), base)[0]
    assert "gear.ratio" in ids(driven_weapon(reduction=1.0), base)[0]


def test_pitch_angles_add_up_to_the_shaft_angle():
    assert cad.pitch_height(M, ZA, ZB) > M * ZB / 2  # the root circle lies beyond the pitch circle
    assert cad.pitch_angle(ZA, ZB) + cad.pitch_angle(ZB, ZA) == pytest.approx(1.5707963, abs=1e-6)


def _limited(lo, hi, **kw):
    """The pair with the big gear's joint limited to lo..hi."""
    d = spur_pair(**kw)
    d["parts"][1]["joint"].update(min=lo, max=hi, default=0)
    return d


def test_travel_limits_the_poses():
    ctx_span = gears.pair_travel(None, (-32.0, 53.0), -7 / 18)
    assert ctx_span == pytest.approx((-53 * 18 / 7, 32 * 18 / 7))
    turns = gears.poses(7, ctx_span)
    assert min(turns) == pytest.approx(ctx_span[0]) and max(turns) == pytest.approx(ctx_span[1])
    assert gears.pair_travel(None, None, 1.0) is None and gears.poses(7) == gears.poses(7, None)
    assert gears.pair_travel((0.0, 10.0), (20.0, 30.0), 1.0) == (20.0, 10.0)   # nothing in common


def test_a_limited_pair_is_still_judged(base):
    bad, seen = ids(_limited(-30, 50), base)
    assert not bad and "gear.mesh" in seen
    assert "gear.clash" in ids(_limited(-30, 50, gap=False), base)[0]                         # tooth on tooth
    assert "gear.clash" in ids(_limited(-60, 60, teeth_b=ZB - 1, module=None), base)[0]       # drifts within the travel


@pytest.mark.parametrize("deg, hits", [(180, False), (15, True)])
def test_rest_of_a_geared_arm_sweeps_only_its_range(base, deg, hits):
    """An arm fixed to the big gear, reaching over the small gear's axis, `deg` away from it; the joint turns +-30."""
    import math
    d = _limited(-30, 30)
    c, s = math.cos(math.radians(180 - deg)), math.sin(math.radians(180 - deg))
    d["parts"].append({"id": "arm", "kind": "other", **PLA, "parent": "gb", "rotates_with": "gb",
                       "at": [17 * c, 17 * s, 0], "rot": [0, 0, 0], "shape": {"type": "box", "size": [4, 4, 4]}})
    d["parts"][1]["rot"] = [0, 0, 0]
    d["parts"][1]["shape"] = {"type": "place", "rot": [0, 0, 180], "shape": d["parts"][1]["shape"]}
    d["parts"][0]["id"], d["gears"][0]["a"] = "zz_pinion", "zz_pinion"   # the arm's group is swept first, by name and order
    d["parts"].append(d["parts"].pop(0))
    assert ("kin.sweep_rotating" in ids(d, base, ("kinematics",))[0]) is hits
