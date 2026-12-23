"""GYROniNO, rebuilt from its three AWS photos: a gyro walker with a ring and a bar weapon on one cross shaft.

params.py   named sizes, each measured on the photos or given by a bought part, and the relations between them
joints.py   every screw of the robot, once: where it sits, what it clamps, what it threads into
frame.py    body, right arm, end plate, rear plate, floor, horns, feet (printed)
weapons.py  ring, bar (cut steel), bevel gears and pinion (printed)
housing.py  the orange bridge over the motor, the shaft and its spacers
Solids are built in world coordinates; joints.cut() then drills each part for the screws that touch it. Parts that turn are
moved so their origin lies on their own axis (params.origin); make_spec.py puts them back at that point.
"""
import build123d as bd


PRINT_UP = {"body": "X", "arm_r": "X", "housing": "X", "floor": "Z", "horns": "Z", "foot_r": "Z", "foot_l": "Z"}   # parts with inside corners


def shaft_bore(part):
    """Room for the cross shaft, cut after the rounding so that its blind ends stay square: the shaft seats on them."""
    from . import params as P
    from .solids import rod

    span = {"body": (P.SHAFT_X[0], 0.0), "arm_r": (0.0, P.SHAFT_X[1])}.get(part, (P.X_L, P.X_R) if part == "housing" else None)
    if span is None:
        return bd.Part()
    return rod(P.SHAFT_D / 2 + (P.SLIDE if part == "housing" else 0.0), *span, P.SHAFT_Y, P.SHAFT_Z)


def build(part="body", **options):
    from . import blend, frame, housing, joints, weapons

    from . import params as P

    parts = {**frame.PARTS, **weapons.PARTS, **housing.PARTS}
    solid = parts[part](**options)
    if part in PRINT_UP:
        solid = blend.soften(solid.solids()[0], P.CORNER_R, PRINT_UP[part])
        solid -= shaft_bore(part)
    return bd.Pos(*[-c for c in P.origin(part)]) * joints.cut(solid, part)
