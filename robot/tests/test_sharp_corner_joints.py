"""mfg.sharp_internal_corner: a lifter running past the chassis is no joint; one bolted or fixed to it is."""
from robot.checks.sharp_corner import passes_by
from robot.spec import Spec


def _spec(**kw):
    lift = {"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, 0, 0], "min": 0, "max": 45, "default": 0}
    box = {"type": "box", "size": [10, 10, 3]}
    return Spec({"name": "s", "parts": [
        {"id": "chassis", "kind": "structure", "shape": box}, {"id": "lid", "kind": "structure", "shape": box},
        {"id": "arm", "kind": "structure", "shape": box, "joint": lift},
        {"id": "frame", "kind": "structure", "shape": box, "parent": "arm"},
        {"id": "guard", "kind": "structure", "shape": box, "rotates_with": "arm"}], **kw})


def test_groups():
    s = _spec()
    assert passes_by(s, "arm", "chassis") and passes_by(s, "chassis", "frame") and passes_by(s, "guard", "lid")
    assert not passes_by(s, "chassis", "lid")                       # both fixed
    assert not passes_by(s, "arm", "frame") and not passes_by(s, "frame", "guard")   # move together


def test_a_screw_or_connection_makes_it_a_joint():
    screw = {"id": "f", "designation": "M2x6", "at": [0, 0, 0], "dir": [0, 0, -1], "through": ["arm"], "threads_into": "chassis"}
    assert not passes_by(_spec(fasteners=[screw]), "arm", "chassis")
    assert not passes_by(_spec(connections=[{"a": "chassis", "b": "arm", "kind": "press"}]), "arm", "chassis")
