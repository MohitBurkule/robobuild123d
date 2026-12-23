"""Geometry entry point for spec.json: `build(part="tub")` returns one Relativity part."""
import os
import sys
from functools import partial

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def build(part):
    from relativity import arm, drive, lid, params, shapes, tub, weapon
    makers = {
        "tub": tub.tub, "lid": lid.lid, "blade": weapon.blade, "hub": weapon.hub, "weapon_shaft": weapon.shaft,
        "nose_bearing": weapon.bearing, "foot": drive.foot, "arm": arm.arm, "horn": arm.horn,
        "eye_r": lid.eye, "pupil_r": lid.pupil,
        "eye_l": lambda: shapes.mirrored(lid.eye()), "pupil_l": lambda: shapes.mirrored(lid.pupil()),
    }
    makers.update({f"cam_{s}{i}": partial(drive.eccentric, i, sd) for s, sd in (("r", 1), ("l", -1)) for i in range(params.FOOT_N)})
    return makers[part]()
