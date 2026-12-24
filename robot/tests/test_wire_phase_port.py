"""wire.rotor_clearance at a split outrunner's phase port: its own bell turns 1 mm from the leads, whatever the route."""
from robot import spec
from robot.checks import Options, verify

BELL = "bbb_be1806_2300kv__bell"


def _robot(via, disc_z=30.0, own=True):
    """Motor standing on a plate, ESC 40 mm away, a disc on the bell at height disc_z."""
    spin = {"kind": "revolute", "axis": [0, 0, 1], "pivot": [0, 0, 0], "min": -180, "max": 180, "default": 0}
    bell = {"catalog": BELL, "at": [0, 0, -disc_z], "rot": [0, -90, 0]} if own else {
        "shape": {"type": "cylinder", "radius": 11.5, "height": 15}, "at": [0, 0, 1.7 - disc_z]}
    return {"name": "m", "robot_type": "horizontal_spinner", "parts": [
        {"id": "plate", "kind": "structure", "shape": {"type": "box", "size": [120, 60, 3]}, "at": [0, 0, -12]},
        {"id": "mot", "kind": "weapon_motor", "catalog": "bbb_be1806_2300kv__fixed", "at": [0, 0, 0], "rot": [0, -90, 0],
         "rotates_with": "fixed"},
        {"id": "bell", "kind": "other", **bell, "parent": "blade", "rotates_with": "blade"},
        {"id": "blade", "kind": "weapon", "shape": {"type": "cylinder", "radius": 30, "height": 2}, "at": [0, 0, disc_z],
         "joint": {**spin, "pivot": [0, 0, -disc_z]}, "weapon": {"kind": "bar", "motor": "mot"}},
        {"id": "esc", "kind": "esc", "shape": {"type": "box", "size": [10, 10, 4]}, "at": [50, 0, -8], "ports": {"p": [0, 0, 2]}}],
        "wires": [{"id": "ph", "from": "esc.p", "to": "mot.phases", "kind": "phase", "awg": 26, "via": via}]}


def _hits(d):
    rep = verify(spec.Spec(d), Options(fast=True, only=["wire_review"]))
    assert not [f for f in rep.findings if f.id.endswith(".crashed")]
    return [f for f in rep.findings if f.id == "wire.rotor_clearance" and not f.passed]


def test_own_bell_at_the_port_is_allowed():
    assert not _hits(_robot([[30, -12.5, -7.5]]))


def test_the_rest_of_the_rotor_is_not():
    assert _hits(_robot([[30, -12.5, -7.5]], disc_z=-4.5))   # the disc itself, 1.4 mm over the same leads


def test_a_wire_led_past_the_bell_is_not():
    assert _hits(_robot([[30, -12.5, 3.0], [12.5, 0, 3.0], [0, -20, -7.5]]))   # past the bell far from the port


def test_another_motors_bell_is_not():
    assert _hits(_robot([[30, -12.5, -7.5]], own=False))
