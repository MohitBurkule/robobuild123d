"""Holders that the chassis generator lacks: a motor that slides inwards without screws in its face, a servo held by one ear,
and a fence that is drawn after the tub's corners are rounded."""
from dataclasses import dataclass

from robot.cad.bay import Box3
from robot.cad.chassis import Rails, ServoSeat, Stop
from robot.cad.chassis.fittings import Placed
from robot.shapes import rod_x


@dataclass(frozen=True)
class SlideIn(Placed):
    """Gearmotor boxed in by the side beams, its face on the side wall, held by the screwed top plate. It goes in from the
    middle of the robot, so the wall has one round hole for the shaft and no slot. `gap`: round the shaft's collar."""

    gap: float
    out = 0.0  # no slide-in-before-lift: the generator's fit check reads this

    def blocks(self, floor: float) -> list[Box3]:
        return []

    def cuts(self, outside: float, top: float) -> list:
        return [rod_x(self.motor.collar_r + self.gap, self.body.hi[0] - self.gap, outside + self.gap, self.y, self.z)]


@dataclass(frozen=True)
class FrontEarSeat(ServoSeat):
    """Servo in a slotted post at its front ear and against a low rib behind its case: the motors slide out over that rib,
    where a post for the rear ear would stand in their way."""

    rear: Stop = None

    def blocks(self, floor: float) -> list[Box3]:
        front = [b for b in super().blocks(floor) if b.lo[1] > self.body.center[1]]
        return [*front, self.rear.block(self.body, floor)]

    def ways(self, top: float) -> list:
        """None: the slot is open at the top, and a way cut through it would take the rounding out of its corners again."""
        return []


@dataclass(frozen=True)
class LateRails(Rails):
    """Walls that the tub's `finish` adds after rounding: their part sits closer to them than a rounded root allows."""

    def blocks(self, floor: float) -> list[Box3]:
        return []

    def walls(self, floor: float) -> list:
        return [b.solid() for b in super(LateRails, self).blocks(floor)]
