"""Notch rounding with this robot's settings; the drawing helpers come from robot.shapes."""
from functools import partial

from robot.cad import rounding
from robot.cad.rounding import round_notches  # noqa: F401 - used by the part modules
from robot.shapes import box, mirror_x, prism_x, rod_x, rod_z, touches  # noqa: F401

ease = partial(rounding.ease, together=True, min_turn=40)     # corners that meet each other only round together
