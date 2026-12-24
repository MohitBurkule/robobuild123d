"""Geometric facts the checks once read wrongly: thin walls, sharp corners, floor, sealed voids, a spinner on an arm."""

import pytest

from robot import spec as spec_mod, world
from robot.checks import Ctx, Options, ground, interference, mfg, process
from robot.finding import BLOCKER


def part(id, shape, at=(0, 0, 0), kind="structure", **kw):
    return {"id": id, "kind": kind, "shape": shape, "at": list(at), "material": "petg", "process": "fdm", **kw}


def box(id, at, size, **kw):
    return part(id, {"type": "box", "size": list(size)}, at, **kw)


def ctx(parts, **extra):
    r = world.resolve(spec_mod.Spec({"name": "t", "parts": parts, **extra}), fast=True)
    assert not r.load_errors
    return Ctx(r, world.World.start(r), Options(fast=True))


def failed(findings, *ids):
    return [f for f in findings if f.id in ids and not f.passed]


def prism(points, height):
    return {"type": "prism", "points": points, "height": height}


# ---------------------------------------------------------------------------------------------- walls
def test_a_solid_gusset_has_no_thin_wall():
    assert not failed(mfg.run(ctx([part("gusset", prism([[0, 0], [10, 0], [0, 10]], 4))])), "mfg.thin_wall")


def test_a_knife_edge_and_a_thin_fin_have():
    knife = part("knife", prism([[0, 0], [20, 0], [20, 3]], 10))   # 8.5 degrees
    fin = box("fin", (0, 0, 0), (10, 0.4, 10))
    for p in (knife, fin):
        assert failed(mfg.run(ctx([p])), "mfg.thin_wall")[0].severity == BLOCKER, p["id"]


@pytest.mark.parametrize("side", [20, 60, 140])
def test_a_thin_fin_counts_on_a_plate_of_any_size(side):
    plate = {"type": "union", "items": [{"type": "box", "size": [side, side, 4]},
                                        {"type": "place", "at": [0, 0, 3.9], "shape": {"type": "box", "size": [4, 0.4, 4]}}]}
    assert failed(mfg.run(ctx([part("plate", plate)])), "mfg.thin_wall")


# ---------------------------------------------------------------------------------------------- floor
def wheels(front_z=0.0, **kw):
    cyl = {"type": "cylinder", "radius": 15, "height": 8}
    return [part(f"w{i}", cyl, (x, y, front_z if y > 0 else 0), kind="wheel", rot=[0, 90, 0], **kw) for i, (x, y) in enumerate(((-40, -30), (40, -30), (-40, 30), (40, 30)))]


BODY = box("body", (0, 0, 5), (60, 60, 10))


def test_a_declared_floor_cannot_hide_a_sunk_wheel():
    assert not failed(ground.run(ctx([BODY, *wheels()], ground_z=-15.0)), "ground.wheel_below", "ground.wheel_floating")
    for z in (-10.0, -20.0):
        assert failed(ground.run(ctx([BODY, *wheels()], ground_z=z)), "ground.wheel_below", "ground.wheel_floating"), z
    assert failed(ground.run(ctx([BODY, *wheels(-3)], ground_z=-15.0)), "ground.wheel_below")


def test_stance_does_not_depend_on_where_the_origin_is():
    here = ctx([BODY, *wheels()])
    ground.run(here)
    moved = []
    for w in wheels():
        shape = {"type": "place", "shape": w["shape"], "at": w["at"], "rot": w["rot"]}
        moved.append(part(w["id"], shape, kind="wheel"))
    there = ctx([BODY, *moved])
    ground.run(there)
    assert there.metrics["stance_margin_mm"] == pytest.approx(here.metrics["stance_margin_mm"], abs=0.5) and here.metrics["stance_margin_mm"] > 10


def test_rim_and_tyre_give_one_floor_in_either_spelling():
    def floor(rim_kind, tyre_kind):
        parts = [BODY]
        for i, w in enumerate(wheels()):
            parts += [{**w, "id": f"rim{i}", "kind": rim_kind},
                      {**w, "id": f"tyre{i}", "kind": tyre_kind, "tyre_of": f"rim{i}", "material": "tpu", "shape": {"type": "cylinder", "radius": 18, "height": 8}}]
        c = ctx(parts)
        ground.run(c)
        return c.metrics["ground_z"]

    assert floor("wheel", "tyre") == pytest.approx(floor("wheel_hub", "wheel")) == pytest.approx(-18, abs=0.1)


# ---------------------------------------------------------------------------------------------- making
def test_a_sealed_void_cannot_be_turned():
    shaft = {"type": "cylinder", "radius": 6, "height": 30}
    void = {"type": "subtract", "base": shaft, "cut": [{"type": "cylinder", "radius": 4, "height": 20}]}
    bore = {"type": "subtract", "base": shaft, "cut": [{"type": "cylinder", "radius": 4, "height": 40}]}
    steel = dict(material="steel", process="turned", kind="shaft")
    assert failed(process.run(ctx([part("s", void, **steel)])), "process.geometry")
    assert not failed(process.run(ctx([part("s", bore, **steel)])), "process.geometry")


# ---------------------------------------------------------------------------------------------- spinner on an arm
@pytest.mark.parametrize("parked", [0, 90])
def test_a_spinner_on_an_arm_is_swept_at_every_arm_angle(parked):
    def saw(mast_y):
        arm = box("arm", (0, 30, 0), (6, 60, 6), joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, -30, 0], "min": 0, "max": 90})
        bar = box("bar", (8, 30, 0), (4, 60, 8), kind="weapon", parent="arm", rot=[parked, 0, 0], weapon={"kind": "bar", "spin_axis": [1, 0, 0]},
                  joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, 0, 0], "min": 0, "max": 360})
        return ctx([box("base", (0, 0, -20), (60, 60, 6)), arm, bar, box("mast", (8, mast_y, 60), (6, 6, 20))])

    assert failed(interference.joint_sweeps(saw(-22)), "interference.sweep_spin")
    assert not failed(interference.joint_sweeps(saw(-60)), "interference.sweep_spin")


def test_a_small_thin_spot_warns_and_a_wide_one_blocks():
    def tub(pocket):   # a pocket that leaves a 0.4 mm floor over pocket x pocket mm
        cut = {"type": "place", "at": [0, 0, 1.4], "shape": {"type": "box", "size": [pocket, pocket, 4]}}
        shape = {"type": "subtract", "base": {"type": "box", "size": [100, 100, 2]}, "cut": [cut]}
        return failed(mfg.run(ctx([part("tub", shape)])), "mfg.thin_wall")[0].severity
    assert tub(1.4) == "warning"
    assert tub(3.0) == BLOCKER


# a colour change in one print: an inlay `ink` in a 3 mm plate, declared `fused_with`
def _inlay(ink_t, plate_t, **kw):
    pocket = {"type": "place", "at": [0, 0, plate_t / 2 - ink_t / 2], "shape": {"type": "box", "size": [12, 8, ink_t]}}
    plate = part("plate", {"type": "subtract", "base": {"type": "box", "size": [30, 20, plate_t]}, "cut": [pocket]})
    return [plate, box("ink", (0, 0, plate_t / 2 - ink_t / 2 - 0.1), (12, 8, ink_t + 0.2), **kw)]


def test_thin_colour_area_of_a_thick_print_is_no_thin_wall():
    assert not failed(mfg.run(ctx(_inlay(0.5, 3.0, fused_with="plate"))), "mfg.thin_wall")


def test_thin_colour_area_blocks_alone_and_in_a_thin_print():
    assert failed(mfg.run(ctx(_inlay(0.5, 3.0))), "mfg.thin_wall")
    both = failed(mfg.run(ctx(_inlay(0.3, 0.5, fused_with="plate"))), "mfg.thin_wall")
    assert both and any(f.severity == BLOCKER for f in both)


def test_corner_filled_by_another_colour_is_no_notch():
    from robot.checks import sharp_corner

    c = ctx(_inlay(1.0, 3.0, fused_with="plate"))
    assert not failed(sharp_corner.run(c), "mfg.sharp_internal_corner")
    assert failed(sharp_corner.run(ctx(_inlay(1.0, 3.0)[:1])), "mfg.sharp_internal_corner")


def test_two_colours_meeting_in_a_corner_add_no_notch():
    """Each part alone has no inside corner; where a letter stands on a plate the two make one, which is no fault of either part."""
    from robot.checks import sharp_corner

    on = [box("plate", (0, 0, 0), (30, 20, 3)), box("letter", (0, 0, 2.4), (8, 8, 2), fused_with="plate")]
    assert not failed(sharp_corner.run(ctx(on)), "mfg.sharp_internal_corner")
