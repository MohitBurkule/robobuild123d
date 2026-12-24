"""Skids and casters touch the floor but never go below it; a caster off the floor carries no weapon load."""
from robot import spec
from robot.checks import Options, verify


def _robot(skid_z):
    box = {"type": "box", "size": [8, 8, 4]}
    wheel = {"kind": "wheel", "catalog": "bbb_wheel_34x6_5", "rot": [90, 0, 0]}
    return spec.Spec({"name": "skid", "parts": [
        {"id": "body", "kind": "structure", "material": "nylon", "process": "fdm", "at": [0, 0, 15],
         "shape": {"type": "box", "size": [60, 60, 20]}},
        {"id": "wl", **wheel, "at": [-38, -20, 17]}, {"id": "wr", **wheel, "at": [38, -20, 17]},
        {"id": "skid", "kind": "skid", "material": "nylon", "process": "fdm", "shape": box, "at": [0, 25, skid_z]}]})


def _clearance(skid_z):
    rep = verify(_robot(skid_z), Options(only=["mass", "ground"], deep=False, fast=True))
    return [f for f in rep.findings if f.id == "ground.clearance" and f.severity == "blocker" and "skid" in f.message]


def test_skid_below_the_floor_blocks():
    assert _clearance(1.0)


def test_skid_on_the_floor_passes():
    assert not _clearance(2.0)
