"""Part id -> finished solid (shape, then its screw holes)."""

from __future__ import annotations

from . import body, front, weapon
from .cad import one
from .fasteners import drill


def _tub():
    t = body.build_tub()
    return t - front.eye_inlay(1) - front.eye_inlay(-1)


SHAPES = {
    "tub": _tub,
    "lid": body.build_lid,
    "side_plate_r": lambda: body.build_side_plate(1),
    "side_plate_l": lambda: body.build_side_plate(-1),
    "tower": weapon.build_tower,
    "post": weapon.build_post,
    "disc": weapon.build_disc,
    "hub": weapon.build_hub,
    "weapon_shaft": weapon.build_shaft,
    "bearing": weapon.build_bearing,
    "wedge_r": lambda: front.build_wedge(1),
    "wedge_l": lambda: front.build_wedge(-1),
    "fork_r0": lambda: front.build_fork(1, 0),
    "fork_r1": lambda: front.build_fork(1, 1),
    "fork_l0": lambda: front.build_fork(-1, 0),
    "fork_l1": lambda: front.build_fork(-1, 1),
    "eye_r": lambda: front.eye_inlay(1, front.EYE_BOND),
    "eye_l": lambda: front.eye_inlay(-1, front.EYE_BOND),
}


def build(part: str):
    if part not in SHAPES:
        raise ValueError(f"unknown part `{part}`; one of {', '.join(SHAPES)}")
    return one(drill(part, SHAPES[part]()))
