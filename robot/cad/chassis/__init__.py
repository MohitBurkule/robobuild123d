"""Parametric chassis: a printed tub and its lid from a plan, a wall, bought parts and wheel positions.

WHY: every robot drew its own tub, so a new battery, a longer motor or a wider body meant redrawing it. Here a tub is
data: say what goes in and how big the outside is, and the pockets, saddles, shaft slots, screw posts, lid clamps and
rounded corners follow. A set of numbers that cannot work raises `ChassisUnfit` with every clash and its size.

  bought.py    what a tub needs to know of a catalogue part, measured from its solid (`Gearmotor`, `Pack`, `Servo`)
  plan.py      the outline seen from above (`Plan`), inset for the inside of the walls
  shell.py     `Shell` (floor, walls, rounded rooms), `Side` (a sloped nose), `Post` (screw post that grows into a near
               wall), `Bracket` (screw block under the rim, the floor below it free), `Lid`
  fittings.py  what stands on the floor or hangs from the lid: `Cradle`, `Rails`, `Strap` (cable tie), `Window` (out through the side), `Stop`,
               `MotorSeat` (motor drops in), `MotorFace` (motor bolted to the wall), `ServoSeat`, `Clamp`, `Press`
  chassis.py   `Chassis` puts them together and checks them: `.tub()`, `.lid()`, `.problems()`
  intent.py    `Intent` -> `Chassis` for a new robot: sizes, motor, battery, wheels in; bays placed by search

Built in, so a robot does not have to think of it:
  - every bought part lifts straight out of the tub: its own swept box is cut last, through whatever stood above it
  - no thin gap between a screw post and a wall: the post is filled up to the wall
  - all upright inside corners, and if asked the floor corners, are rounded
  - nothing on the inside can poke through the outside

Frame: X right, Y forward, Z up, z = 0 floor of the arena, the robot's middle on x = 0. `motors` are given for the right
side only and are mirrored. A robot's odd shapes (plough bosses, plug wells) are its own solids, handed to `.tub(adds, cuts)`.
"""

from .bought import Gearmotor, Pack, Servo
from .chassis import Chassis, ChassisUnfit
from .fittings import Clamp, Cradle, MotorFace, MotorSeat, Press, Rails, ServoSeat, Stop, Strap, Window
from .intent import Intent
from .plan import Plan
from .shell import Bracket, Lid, Post, Shell, Side

__all__ = ["Bracket", "Chassis", "ChassisUnfit", "Clamp", "Cradle", "Gearmotor", "Intent", "Lid", "MotorFace", "MotorSeat", "Pack",
           "Plan", "Post", "Press", "Rails", "Servo", "ServoSeat", "Shell", "Side", "Stop", "Strap", "Window"]
