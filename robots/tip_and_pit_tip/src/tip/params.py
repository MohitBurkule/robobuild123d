"""Tip's dimensions: Pit's (same body, wheels and drive) except for the flap and the marker pattern.

Pattern: AWS62 through the four lid screws (homography); it is Pit's saw-tooth edge turned half round, black end on the robot's right."""
from tip_and_pit.params import *  # noqa: F401, F403
from tip_and_pit import params as pit

# ---- flap: clear polycarbonate, front corners rounded, as wide as the body
FLAP_MATERIAL = "polycarbonate"
FLAP_COLOR = "#d3dade"
SHEET = 0.75
EYE_RO = pit.EYE_RI + SHEET
HINGE_Y = pit.FRONT_Y + EYE_RO + pit.HINGE_GAP
FLAP_CORNER = 2.5

# ---- marker-pen pattern
INK_SIDE = 1
INK_FLIP = True
INK_ROOT, INK_TIP = 4.2, -4.7
INK_BACK = {"ink_back": ("lid", 107.0, 173.0, 2)}      # no photo shows the back below the axle
INK_END = (12.0, 27.8, -8.0, 5.8)                      # the black end wall in front of the right wheel
LETTER_AT = {"t": ((-14.8, 5.6), 182.0), "i": ((-24.8, 12.6), 153.0), "p": ((-15.1, 21.5), 180.0)}
