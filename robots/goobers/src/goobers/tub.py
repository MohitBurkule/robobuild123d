"""The lower red print: robot.cad.chassis with Goobers' own outside: the toe, the slope of the front band and the room under it."""

from functools import partial

from build123d import Cylinder, Pos, Sphere, Torus

from robot.cad.chassis import Chassis, Lid, MotorSeat, Post, Rails, Shell, Stop
from robot.cad.rounding import soften
from robot.cad.parts_lib import rod_x, rod_z
from robot.shapes import pair

from . import params as P
from .base import FAR, UP, post, prism, side

CAN_X = -6.0  # where the inner rib holds the can
END_FIT = 0.12
BAY_WALL = 2.1
SLOT_GAP = 0.5  # round the shaft boss
RIB = 3.0
GEARS_X = P.SCREW_X - P.BOSS_R + RIB / 2 - P.MOTOR_X  # outer rib: its side runs flush into the screw post
STOP_UP = 1.6  # end stop over the motor's underside, below the terminals

FENCE_T, BAT_FENCE, ESC_FENCE = 1.2, 4.0, 2.2
TOE_POST_Z, TOE_GRIP = 4.2, 1.5  # hidden front screws: pad height on the floor, plastic under the head

TIP_H = 2.7  # the cavity under the front band ends where it gets this low
TIP_Y = P.LIP_Y - (P.FLOOR_Z + P.BAND_T + TIP_H - P.LIP_EDGE) / P.TUB_SLOPE
LEDGE_Y = P.FRONT_Y - P.WALL_T  # the lid's front edge stands on the band plate

SEAT = MotorSeat("motor", P.MOT, P.MOTOR_X, 0, P.AXLE_Z, tuple((P.MOTOR_X + x - RIB / 2, P.MOTOR_X + x + RIB / 2) for x in (CAN_X, GEARS_X)),
                 BAY_WALL, P.FIT, END_FIT, Stop(-1, P.MOT.width / 2 + P.FIT + BAY_WALL, BAY_WALL, STOP_UP, END_FIT), SLOT_GAP,
                 P.RIM_Z - P.AXLE_Z + P.MOT.height / 2, 0.0)


def _fence(name, body, up):
    """Closed ring round a part."""
    return Rails(name, body, FENCE_T, up, P.FIT, lap="ring")


CHASSIS = Chassis(
    Shell(P.TUB_PLAN, P.WALL_T, P.LIP_GAP, P.FLOOR_Z, P.RIM_Z,
          tuple(Post(s * P.SCREW_X, P.SCREW_Y, P.BOSS_R, square=True, min_gap=0.0) for s in (1, -1)),
          (*P.corner_posts(), (-FAR, FAR, TIP_Y, P.LIP_Y)), P.CORNER, P.CORNER, P.FILLET),
    Lid(P.LID_PLAN, P.DECK_Z - P.LID_T, P.DECK_Z),
    motors=(SEAT,),
    bays=(_fence("battery", P.BATTERY_BOX, BAT_FENCE), _fence("esc", P.ESC_BOX, ESC_FENCE)),
)


def _outside():
    """Flat bottom that drops to the lip, front band, level rim."""
    toe = (P.LIP_Y - P.TOE, P.CLEAR)
    front = [(P.LIP_Y, P.LIP_GAP), (P.LIP_Y, P.LIP_EDGE), (P.BEND_Y, P.RIM_Z)]
    return prism(P.TUB_PLAN.sketch()) & side([*front, (-FAR, P.RIM_Z), (-FAR, P.CLEAR), toe], toe, FAR / 10)


def _room():
    """Side view of the cavity: open to the top behind the lid's front edge, under the front band's plate ahead of it."""
    under = [(y, P.tub_z(y) - P.BAND_T) for y in (TIP_Y, LEDGE_Y)]
    return side([(-FAR, P.FLOOR_Z), (TIP_Y, P.FLOOR_Z), *under, (LEDGE_Y, FAR), (-FAR, FAR)])


def _relief():
    """Round grooves along the bottom corners of the right motor pocket and up its corner at the screw post. A ball a little
    wider than both joins those two, so that no flat end stays between them."""
    (x0, _, z), (x1, _, _), y, r = SEAT.body.lo, SEAT.body.hi, P.MOT.width / 2 + P.FIT, P.RELIEF_R
    joint = Pos(x1, -y, z) * Sphere(r + P.FIT)
    return [*(rod_x(r, x0, x1, s * y, z) for s in (1, -1)), rod_z(r, z, P.RIM_Z + 1, x1, -y) + joint]


def _toe_pad():
    """Pad on the floor for a hidden front screw, its foot rounded into the floor."""
    flare = Cylinder(P.BOSS_R + P.FILLET, P.FILLET, align=UP) - Pos(0, 0, P.FILLET) * Torus(P.BOSS_R + P.FILLET, P.FILLET)
    return post(P.TOE_SCREW_X, P.TOE_SCREW_Y, P.BOSS_R, P.CLEAR, TOE_POST_Z) + Pos(P.TOE_SCREW_X, P.TOE_SCREW_Y, P.FLOOR_Z) * flare


def _under_band(e):
    """Edge of the room under the front band."""
    p = e @ 0.5
    return p.Y > LEDGE_Y - P.FIT and p.Z > P.FLOOR_Z + P.FILLET + P.FIT


def tub():
    return CHASSIS.tub(pair(_toe_pad()), [half for r in _relief() for half in pair(r)], _outside(), _room(),
                       finish=partial(soften, r=P.FILLET, pick=_under_band))
