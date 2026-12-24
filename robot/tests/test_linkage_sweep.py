"""A servo horn that pushes a lever: the pair moves together, so its declared `allow_overlap` holds while either joint is swept."""
import pytest

from robot import spec
from robot.checks import Options, verify

NYLON = {"material": "nylon", "process": "fdm"}


def linkage(allow=None, horn_max=20, reach=11.0):
    """A lever turning about x at the origin, and a horn whose tip stands `reach` mm from the lever's pivot, beside the lever's tail."""
    def hinge(y, z, lo, hi):
        return {"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, y, z], "min": lo, "max": hi, "default": 0}
    d = {"name": "t", "robot_type": "lifter", "parts": [
        {"id": "tub", "kind": "structure", **NYLON, "at": [0, 0, -40], "shape": {"type": "box", "size": [80, 80, 5]}},
        {"id": "lever", "kind": "weapon", **NYLON, "at": [0, 0, 0], "joint": hinge(0, 0, -20, 0), "weapon": {"kind": "lifter"},
         "shape": {"type": "place", "at": [0, 10, 0], "shape": {"type": "box", "size": [6, 40, 4]}}},
        {"id": "horn", "kind": "structure", **NYLON, "at": [0, reach, -9], "joint": hinge(0, 0, 0, horn_max),
         "shape": {"type": "box", "size": [6, 6, 13.6]}}]}
    if allow is not None:
        d["allow_overlap"] = [{"a": "horn", "b": "lever", "max_depth_mm": allow, "reason": "the horn pushes the lever, both turn together"}]
    return d


@pytest.mark.parametrize("allow, bad", [(None, True), (0.5, True), (8.0, False)])
def test_a_linkage_is_held_to_its_declared_overlap(allow, bad):
    rep = verify(spec.Spec(linkage(allow)), Options(fast=True, only=["kinematics"]))
    hit = [f for f in rep.findings if f.id == "kin.sweep_rotating" and not f.passed and f.severity == "blocker"]
    assert bool(hit) is bad, [f.message for f in hit]


def pushed(rows, drop=0.0, **entry):
    """Horn and lever both lift 20 deg about x; the horn's tip stands 0.2 mm (+ `drop`) under the lever."""
    d = linkage()
    lever, horn = d["parts"][1:]
    lever["joint"].update(min=0, max=20)
    horn["at"][2] -= drop
    d["linkages"] = [{"a": "horn", "b": "lever", "angles": rows, **entry}]
    return d


def blockers(d):
    rep = verify(spec.Spec(d), Options(fast=True, only=["gears", "kinematics", "interference"]))
    return {f.id for f in rep.findings if not f.passed and f.severity == "blocker" and f.id.startswith(("link.", "kin.sweep_rotating", "interference."))}


@pytest.mark.parametrize("rows, drop, want", [
    ([[0, 0], [20, 20]], 0.0, set()),                        # in step: no contact lost, no clash
    ([[0, 0], [20, 10], [20, 20]], 0.0, {"link.clash"}),     # the horn runs ahead into the lever
    ([[0, 0], [20, 20]], 4.0, {"link.contact"}),             # never near it: pushes nothing
])
def test_a_declared_linkage_is_turned_together(rows, drop, want):
    assert blockers(pushed(rows, drop)) == want


@pytest.mark.parametrize("rows", [[[0, 0], [15, 15]], [[0, 0]], [[0, 0], [20, 20], [10, 20]], "all", [[0, 0], [20, None]]])
def test_a_bad_linkage_entry_blocks_and_exempts_nothing(rows):
    assert blockers(pushed(rows)) == {"link.spec", "interference.sweep"}


def test_a_linkage_needs_limited_joints():
    d = pushed([[0, 0], [20, 20]])
    del d["parts"][2]["joint"]
    assert "link.spec" in blockers(d)


def test_a_horn_between_the_pivot_and_a_far_plate_is_no_clash():
    """The rest of the lever's group is confirmed on the real solids: a hub near the pivot and a plate far out leave air between."""
    d = linkage(8.0)
    for pid, y, z, w in (("hub", 4, -3, 3), ("plate", 45, -9, 6)):
        d["parts"].append({"id": pid, "kind": "structure", **NYLON, "parent": "lever", "at": [0, y, z], "rotates_with": "lever",
                           "shape": {"type": "box", "size": [6, w, 2]}})
    rep = verify(spec.Spec(d), Options(fast=True, only=["kinematics"]))
    assert [f.message for f in rep.findings if f.id == "kin.sweep_rotating" and not f.passed and f.severity == "blocker"] == []
