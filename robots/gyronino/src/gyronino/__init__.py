"""GYROniNO, rebuilt from its three AWS photos: a gyro walker with a ring and a bar weapon on one cross shaft.

params.py   named sizes, each measured on the photos or given by a bought part, and the relations between them
joints.py   every screw of the robot, once: where it sits, what it clamps, what it threads into
tub.py      body and end plate (printed): a tub and its lid from robot.cad.chassis
frame.py    right arm, rear plate, floor, horns, feet (printed)
weapons.py  ring, bar (cut steel), bevel gears and pinion (printed)
housing.py  the orange bridge over the motor, the shaft and its spacers
Solids are built in world coordinates; joints.cut() then drills each part for the screws that touch it. Parts that turn are
moved so their origin lies on their own axis (params.origin); make_spec.py puts them back at that point.
"""
import build123d as bd

from robot.cad.rounding import soften_closed


PRINT_UP = {"body": "X", "arm_r": "X", "housing": "X", "floor": "Z", "horns": "Z", "foot_r": "Z", "foot_l": "Z"}   # parts with inside corners


def shaft_bore(part):
    """Room for the cross shaft, cut after the rounding so that its blind ends stay square: the shaft seats on them."""
    from . import params as P
    from .housing import shaft_body

    if part not in ("body", "arm_r", "housing"):
        return bd.Part()
    return shaft_body(P.SLIDE if part == "housing" else 0.0, *P.SHAFT_X)


def build(part="body", **options):
    from . import frame, housing, joints, tub, weapons

    from . import params as P

    parts = {**tub.PARTS, **frame.PARTS, **weapons.PARTS, **housing.PARTS}
    solid = parts[part](**options)
    if part in PRINT_UP:
        solid = soften_closed(solid.solids()[0], P.CORNER_R, PRINT_UP[part])
        solid -= shaft_bore(part)
    return bd.Pos(*[-c for c in P.origin(part)]) * joints.cut(solid, part)
