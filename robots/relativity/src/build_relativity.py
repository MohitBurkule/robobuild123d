"""Geometry entry point for spec.json: `build(part="tub")` returns one Relativity part."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def build(part):
    from relativity import arm, drive, lid, shapes, tub, weapon
    makers = {
        "tub": tub.tub, "lid": lid.lid, "blade": weapon.blade, "hub": weapon.hub, "weapon_shaft": weapon.shaft,
        "nose_bearing": weapon.bearing, "camshaft_r": lambda: drive.camshaft(1), "camshaft_l": lambda: drive.camshaft(-1), "foot": drive.foot, "arm": arm.arm,
        "horn": arm.horn, "eye_r": lid.eye, "pupil_r": lid.pupil,
        "eye_l": lambda: shapes.mirrored(lid.eye()), "pupil_l": lambda: shapes.mirrored(lid.pupil()),
    }
    return makers[part]()
