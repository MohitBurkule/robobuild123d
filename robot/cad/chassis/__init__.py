"""Parametric chassis: a printed tub and its lid from a plan, a wall, bought parts and wheel positions.

WHY: every robot drew its own tub, so a new battery, a longer motor or a wider body meant redrawing it. Here a tub is
data: say what goes in and how big the outside is, and the pockets, saddles, shaft slots, screw posts, lid clamps and
rounded corners follow. A set of numbers that cannot work raises `ChassisUnfit` with every clash and its size.

  bought.py    what a tub needs to know of a catalogue part, measured from its solid (`Gearmotor`, `Pack`, `Servo`)
  plan.py      the outline seen from above (`Plan`), inset for the inside of the walls
  shell.py     `Shell` (floor, walls, rounded rooms), `Side` (a sloped nose), `Post` (screw post that grows into a near
               wall), `Bracket` (screw block under the rim, the floor below it free), `Lid` (flat, sunk or sloped)
  fittings.py  what stands on the floor or hangs from the lid: `Cradle`, `Rails` (`RailSide`: one wall unlike the others), `Strap` (cable
               tie), `SwitchPosts`, `Window` (out through the side), `Stop`, `MotorSeat` (motor drops or slides in), `MotorFace` (motor
               bolted to the wall), `ServoSeat` (held by the ears beside it), `ServoFrame` (servo on end), `Clamp`, `Press`
  chassis.py   `Chassis` puts them together and checks them: `.tub()`, `.lid()`, `.problems()`
  stance.py    `Stance`: a robot whose spec looks along X, or whose lid is its belly
  records.py   the spec's records of the motors, wheels, packs, screws and wires, read off a `Chassis` (import it by name)
  intent.py    `Intent` -> `Chassis` for a new robot: sizes, motor, battery, wheels in; bays placed by search

Built in, so a robot does not have to think of it:
  - every bought part lifts straight out of the tub: its own swept box is cut last, through whatever stood above it
  - no thin gap between a screw post and a wall: the post is filled up to the wall
  - all upright inside corners, and if asked the floor corners, are rounded
  - nothing on the inside can poke through the outside
  - a fillet that takes the rim with it, which the kernel calls a success, raises `FilletLost`; an outline that crosses itself or
    has no room inside its wall is a misfit like any other

Frame: X right, Y forward, Z up, z = 0 floor of the arena, the robot's middle on x = 0. `motors` are given for the right
side only and are mirrored. A robot's odd shapes (plough bosses, plug wells) are its own solids, handed to `.tub(adds, cuts)`.
"""

from .bought import Gearmotor, Pack, Servo
from .chassis import Chassis, ChassisUnfit
from .fittings import Clamp, Cradle, MotorFace, MotorSeat, Press, Rails, RailSide, ServoFrame, ServoSeat, Stop, Strap, SwitchPosts, Window
from .intent import Intent
from .plan import Plan
from .shell import Bracket, FilletLost, Lid, Post, Shell, Side
from .stance import Stance

__all__ = ["Bracket", "Chassis", "ChassisUnfit", "Clamp", "Cradle", "FilletLost", "Gearmotor", "Intent", "Lid", "MotorFace", "MotorSeat", "Pack",
           "Plan", "Post", "Press", "RailSide", "Rails", "Servo", "ServoFrame", "ServoSeat", "Shell", "Side", "Stance", "Stop", "Strap",
           "SwitchPosts", "Window"]
