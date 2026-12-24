"""Part id -> finished solid (shape, then its screw holes)."""

from __future__ import annotations

from . import body, front, weapon
from . import params as P
from .cad import flip, one
from .fasteners import drill
from .soften import soften


SHAPES = {
    "tub": body.build_tub,
    "lid": body.build_lid,
    "side_plate_r": lambda: body.build_side_plate(1),
    "side_plate_l": lambda: body.build_side_plate(-1),
    "tower": weapon.build_tower,
    "post": weapon.build_post,
    "disc": weapon.build_disc,
    "hub": weapon.build_hub,
    "weapon_shaft": weapon.build_shaft,
    "bearing": weapon.build_bearing,
    "horn_r": lambda: front.build_horn(1),
    "horn_l": lambda: front.build_horn(-1),
    "wedge": front.build_wide_wedge,
    "blade": front.build_blade,
    "wedge_r": lambda: front.build_wedge(1),
    "wedge_l": lambda: front.build_wedge(-1),
    "fork": front.build_fork,
    "eye_r": lambda: front.eye_sticker(1),
    "eye_l": lambda: front.eye_sticker(-1),
}


PRINTED_LOADED = ("tub", "lid", "tower", "post", "hub")


def build(part: str, front_of: str = "aws72"):
    P.use(front_of)
    if part not in SHAPES:
        raise ValueError(f"unknown part `{part}`; one of {', '.join(SHAPES)}")
    if part in ("wedge_l", "horn_l"):   # mirror image, screws included
        return one(flip(build(part[:-1] + "r", front_of)))
    solid = one(SHAPES[part]())
    if part in PRINTED_LOADED:
        solid = soften(part, solid)
    return one(drill(part, solid))
