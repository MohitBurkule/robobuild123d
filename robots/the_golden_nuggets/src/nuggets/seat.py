"""The motors' place: no seat of the chassis generator slides inwards without screws in its face."""
from dataclasses import dataclass

from robot.cad.bay import Box3
from robot.cad.chassis.fittings import Placed
from robot.shapes import rod_x


@dataclass(frozen=True)
class SlideIn(Placed):
    """Gearmotor boxed in by the side beams, its face on the side wall, held by the screwed top plate. It goes in from the
    middle of the robot, so the wall has one round hole for the shaft and no slot. `gap`: round the shaft's collar."""

    gap: float

    def blocks(self, floor: float) -> list[Box3]:
        return []

    def cuts(self, outside: float, top: float) -> list:
        return [rod_x(self.motor.collar_r + self.gap, self.body.hi[0] - self.gap, outside + self.gap, self.y, self.z)]
