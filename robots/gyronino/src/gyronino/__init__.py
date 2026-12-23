"""GYROniNO, rebuilt from its three AWS photos: a gyro walker with a ring and a bar weapon on one cross shaft.

params.py   named sizes, each measured on the photos or given by a bought part, and the relations between them
joints.py   every screw of the robot, once: where it sits, what it clamps, what it threads into
frame.py    body, right arm, end plate, rear plate, floor, horns, feet (printed)
weapons.py  ring, bar (cut steel), bevel gears and pinion (printed)
housing.py  the orange bridge over the motor, the shaft and its spacers
Solids are built in world coordinates; joints.cut() then drills each part for the screws that touch it.
"""


def build(part="body"):
    from . import frame, housing, joints, weapons

    parts = {**frame.PARTS, **weapons.PARTS, **housing.PARTS}
    return joints.cut(parts[part](), part)
