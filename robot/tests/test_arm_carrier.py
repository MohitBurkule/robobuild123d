"""A motor and its spinner mounted on a swinging arm (hammer saw): the arm is a moving chassis, not a spinner
(robot/checks/kinematics.py `carrier`, robot/checks/combat_ground.py). The three bad robots must stay blockers."""

import pytest

from robot import catalog, spec
from robot.checks import Options, verify

NYLON = {"material": "nylon", "process": "fdm", "print_orientation": "+z"}
MOTOR = "bl_1806_2300kv"            # can along x, stator face at the back end, shaft forward
CAN_BACK = 7.0                      # stator face behind the motor's origin
PIVOT_Z, TIP_Y = 40.0, 30.0
MOUNT_X = 12.0                      # arm x 6..10, motor plate x 10..14, stator face on the plate, disc on the shaft


def box(x, y, z):
    return {"type": "box", "size": [x, y, z]}


def cyl(r, h):
    return {"type": "cylinder", "radius": r, "height": h}


def saw(lo=-10, hi=90, disc_x=0.0, post_y=-60.0, mount_on_disc=False):
    """Tub, an arm plate hinged at the back, a motor plate on the arm's tip, a motor screwed to it and a disc on the
    motor's shaft. disc_x slides the disc along the shaft (into the arm), post_y stands a post in or out of the arm's way,
    mount_on_disc screws the stator to the disc instead of the arm."""
    sh = catalog.find(MOTOR).shaft
    motor_x = MOUNT_X + 2 + CAN_BACK
    disc = [motor_x + sh["at"][0] + sh["len"] - 3 + disc_x, TIP_Y, PIVOT_Z]
    holder = "disc" if mount_on_disc else "mount"
    hinge = {"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, -TIP_Y, PIVOT_Z], "min": lo, "max": hi, "default": 0}
    return {
        "name": "saw", "robot_type": "other",
        "parts": [
            {"id": "tub", "kind": "structure", **NYLON, "at": [0, 0, 5], "shape": box(80, 80, 10)},
            {"id": "post", "kind": "structure", **NYLON, "at": [8, post_y, 25], "shape": box(6, 4, 30)},
            {"id": "arm", "kind": "weapon", **NYLON, "joint": hinge,   # at the origin, so the parts on it use world coordinates
             "shape": {"type": "place", "at": [8, 0, PIVOT_Z], "shape": box(4, 80, 12)},
             "weapon": {"kind": "axe"}},
            {"id": "mount", "kind": "plate", **NYLON, "at": [MOUNT_X, TIP_Y, PIVOT_Z], "shape": box(4, 20, 20), "parent": "arm"},
            {"id": "motor", "kind": "weapon_motor", "catalog": MOTOR, "at": [motor_x, TIP_Y, PIVOT_Z], "parent": "arm"},
            {"id": "disc", "kind": "weapon", "material": "steel", "process": "laser", "parent": "arm", "at": disc,
             "rot": [0, 90, 0], "shape": cyl(25, 2), "weapon": {"kind": "disc", "motor": "motor", "spin_axis": [0, 0, 1], "spin_dir": "ccw"},
             "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": disc, "min": -180, "max": 180}},
        ],
        "fasteners": [{"id": "f_motor", "designation": "M2x6", "at": [MOUNT_X - 2, TIP_Y + 5, PIVOT_Z], "dir": [1, 0, 0],
                       "through": [holder], "threads_into": "motor"}],
        "connections": [{"a": "mount", "b": "arm", "method": "screw", "reason": "bolted to the arm's tip"},
                        {"a": "disc", "b": "motor", "method": "press_fit", "reason": "keyed on the motor shaft", "mechanical_key": True}],
    }


def kin(d):
    rep = verify(spec.Spec(d), Options(fast=True, only=["kinematics"]))
    return {f.id: f for f in rep.findings if not f.passed and f.severity == "blocker" and
            f.id.startswith("kin.") and f.id != "kin.bearing_count"}   # one-sided disc: not what is tested here


def test_saw_on_an_arm_is_clean():
    assert not kin(saw())


def test_stator_screwed_to_the_spinning_disc():
    assert "kin.motor_face" in kin(saw(mount_on_disc=True))


def test_disc_that_cuts_its_own_arm():
    hit = kin(saw(disc_x=-22.0))
    assert "kin.sweep_rotating" in hit and "disc" in hit["kin.sweep_rotating"].parts


def test_arm_that_hits_the_chassis():
    hit = kin(saw(lo=-60, post_y=0.0))
    assert "kin.sweep_static" in hit


def test_full_turn_joint_still_carries_nothing():
    assert "kin.joint_child_static" in kin(saw(lo=-180, hi=180))


def servo_saw():
    """The same saw as a servo-driven arm says it: the arm names its servo, and the motor's turning can is a part of its
    own, listed under the arm but turning with the disc."""
    d = saw()
    parts = {p["id"]: p for p in d["parts"]}
    parts["arm"]["weapon"] = {"kind": "axe", "motor": "servo"}
    parts["motor"]["rotates_with"] = "fixed"
    parts["motor"]["id"] = "motor_stator"
    parts["disc"]["rotates_with"] = "disc"
    d["parts"].append({"id": "motor_can", "kind": "other", "role": "rotor", "material": "steel", "process": "turned",
                       "parent": "arm", "rotates_with": "disc", "at": parts["disc"]["at"], "rot": [0, 90, 0], "shape": cyl(5, 2)})
    parts["disc"]["weapon"]["motor"] = "motor_stator"
    d["fasteners"][0]["threads_into"] = "motor_stator"
    d["connections"] = [d["connections"][0],
                        {"a": "motor_stator", "b": "arm", "method": "screw", "reason": "stator bolted to the arm"},
                        {"a": "motor_can", "b": "motor_stator", "method": "shaft", "reason": "can turns on the stator bearings"},
                        {"a": "disc", "b": "motor_can", "method": "screw", "reason": "disc bolted to the can"}]
    return d


def test_split_motor_on_a_servo_arm():
    """The can turns with the disc, not with the arm above it, and the declared mount holds the stator."""
    assert not set(kin(servo_saw())) & {"kin.rigid_mix", "kin.group_axes_conflict", "kin.joint_axis_motor", "kin.balance_static",
                                        "kin.sweep_static"}


@pytest.mark.parametrize("lo,clear", [(-10, True), (-60, False)])
def test_floor_clearance_follows_the_travel(lo, clear):
    rep = verify(spec.Spec(saw(lo=lo)), Options(fast=True, only=["combat"]))
    bad = [f for f in rep.findings if f.id == "combat.R051" and not f.passed and "arm" in f.parts + [f.message.split("`")[1]]]
    assert bool(bad) != clear
