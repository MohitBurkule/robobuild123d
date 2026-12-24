"""Limpet XXT's tub and lid: robot.cad.chassis with this robot's side-plate columns, hinge knuckles and lever slot.

Drawn in the generator's frame (x right, y forward, z up) and turned into the robot's (X forward, Y left) at the end.
"""
import build123d as bd

from robot.cad.bay import Box3
from robot.cad.chassis import Bracket, Chassis, Cradle, Lid, Plan, Rails, Shell, Window
from robot.cad.parts_lib import BlindBore, extrude_z, rect
from robot.cad.rounding import near, round_notches, soften
from robot.shapes import box, pair, prism_x, rod_x, rod_z

from . import params as P

FAR = 200.0
DOWN, OUT, IN = (0, 0, -1), (1, 0, 0), (-1, 0, 0)


def ahead(solid):
    """From the generator's frame into the robot's."""
    return bd.Rot(0, 0, -90) * solid


def motor(name, side, y):
    """Gearmotor in a hole through the side wall, shaft outwards; it slides in from outside, before the wheel goes on."""
    m = P.MOTOR
    x0, x1 = sorted((side * P.MOTOR_INNER_Y, side * P.MOTOR_ROOT_Y))
    body = Box3((x0, y - m.width / 2, P.AXLE_Z - m.height / 2), (x1, y + m.width / 2, P.AXLE_Z + m.height / 2))
    return Window(Cradle(name, body, ()), "+x" if side > 0 else "-x", P.MOTOR_FIT, P.MOTOR_FIT)


def servo_tray():
    z0, half = P.SERVO_OUT_Z - P.SERVO_W / 2, P.SERVO_L / 2
    body = Box3((-P.SERVO_FACE_Y, P.SERVO_X - half, z0), (P.SERVO_FACE_Y, P.SERVO_X + half, z0 + P.SERVO_W))
    return Rails("servo", body, P.TRAY_WALL, P.TRAY_TOP_Z - P.FLOOR_Z, P.SERVO_CAV_FIT, lap="ring")


def switch_pillar():
    """The switch stands on two walls and is held down by the lid that its knob goes through: its room ends at the lid."""
    body = P.SWITCH.at(P.SIDE_ZONE_Y, P.SW_X, P.SW_Z0)
    (x0, y0, z0), (x1, y1, _) = body.lo, body.hi
    return Cradle("switch", Box3((x0, y0, z0), (x1, y1, P.TUB_Z1)), ((x0 - P.CLEAR, x0 - P.CLEAR + P.SW_WALL), (x1 + P.CLEAR - P.SW_WALL, x1 + P.CLEAR)))


BATTERY, ESC = P.BATTERY.at(0, P.BAT_X, P.FLOOR_Z), P.ESC.at(-P.SIDE_ZONE_Y, P.ESC_X, P.FLOOR_Z)     # both only taped down
PLAN = Plan.rect(P.TUB_W / 2, P.BODY_X0, P.BODY_X1)
CHASSIS = Chassis(
    Shell(PLAN, P.WALL, P.TUB_Z0, P.FLOOR_Z, P.TUB_Z1, corner_r=P.ROOM_R),
    Lid(Plan.rect(P.TUB_W / 2, P.BODY_X0, P.LID_X1), P.TUB_Z1, P.LID_Z1),
    bays=(servo_tray(), switch_pillar(),
          *(motor(f"motor {end}{tag}", side, y) for end, y in zip("fr", P.AXLES_X) for tag, side in (("r", 1), ("l", -1)))),
    loose=(("battery", BATTERY), ("esc", ESC)),
    brackets=tuple(Bracket.at_wall(PLAN, P.WALL, P.LID_PAD_Y, y, P.LID_PAD_R, P.TUB_Z1 - P.LID_PAD_H) for y in P.LID_SCREWS_X),
)


def columns():
    """(y, z) of the columns that carry the side plates."""
    return [(y, z) for y in P.STANDOFF_XS for z in P.PLATE_SCREWS_Z]


def knuckle():
    """Right outer hinge knuckle on its gusset."""
    half, wall = P.TUB_KNUCKLE_W / 2 - P.CLEAR, P.BODY_X1 - P.WALL / 2
    x0, x1 = P.TUB_KNUCKLE_Y - half, P.TUB_KNUCKLE_Y + half
    gusset = [(P.HINGE_X, P.GUSSET_Z), (P.HINGE_X, P.HINGE_Z), (P.BODY_X1, P.HINGE_Z), (P.BODY_X1, P.TUB_Z1), (wall, P.TUB_Z1),
              (wall, P.GUSSET_Z - P.HINGE_X + wall)]
    return rod_x(P.HINGE_BOSS_D / 2, x0, x1, P.HINGE_X, P.HINGE_Z) + prism_x(gusset, x0, x1)


def loaded(edge):
    """Inside corners at the screws, the hinge and the notch over it."""
    half = P.TUB_W / 2
    spots = [(s * half, *yz) for s in (1, -1) for yz in columns()]
    spots += [(s * P.LID_PAD_Y, y, P.TUB_Z1 - P.LID_PAD_H) for s in (1, -1) for y in P.LID_SCREWS_X]
    return near(spots, P.LID_PAD_H)(edge)


def tub():
    half, z1 = P.TUB_W / 2, P.TUB_Z1 + 1
    adds = [s for y, z in columns() for s in pair(rod_x(P.STANDOFF_D / 2, half - P.WALL / 2, half + P.SPACER_L, y, z))]
    adds += pair(knuckle())
    insert_r = P.INSERT_OD / 2 - P.CLEAR / 2
    cuts = [s for y, z in columns() for s in pair(rod_x(insert_r, half, half + P.SPACER_L + 1, y, z))]
    cuts += [s for y in P.LID_SCREWS_X for s in pair(BlindBore(insert_r, P.LID_BORE, P.FIL).at((P.LID_PAD_Y, y, P.TUB_Z1), DOWN))]
    cuts += [b.grown(P.CLEAR).solid() for b in (BATTERY, ESC)]          # shallow recess for the taped packs
    tray = CHASSIS.bays[0].blocks(P.FLOOR_Z)
    cuts += [
        rod_x(P.PIN_TUB_BORE_R, -FAR, FAR, P.HINGE_X, P.HINGE_Z),
        box(-P.RELIEF_HALF_Y, P.RELIEF_HALF_Y, P.RELIEF_X0, FAR, P.RELIEF_Z0, z1),
        box(-P.CHANNEL_HALF_W, -P.SERVO_FACE_Y, P.HORN_SLOT_X0, P.HORN_SLOT_X1, P.HORN_SLOT_Z0, P.TRAY_TOP_Z + 1),
        box(-P.LEAD_SLOT_HALF_Y, P.LEAD_SLOT_HALF_Y, min(b.lo[1] for b in tray) - 1, P.SERVO_X, P.LEAD_SLOT_Z0, P.LEAD_SLOT_Z1),
    ]
    return ahead(CHASSIS.tub(adds, cuts, finish=lambda body: soften(body, P.FIL, loaded)))


def lid_at():
    """Middle of the lid in the robot's frame, the origin of its own."""
    return (P.BODY_X0 + P.LID_X1) / 2, 0.0, (P.TUB_Z1 + P.LID_Z1) / 2


def lid():
    """One-piece PC cover over the whole tub, in its own frame. Its deck closes the channel up to the slot that the tail lever
    and, further back on the left, the horn swing through."""
    half = P.CHANNEL_HALF_W
    slot = rect(-half, half, P.LID_DECK_X1, FAR) + rect(-half, -P.LID_DECK_SLOT_Y0, P.LID_DECK_NOTCH_X0, FAR)
    switch = P.SWITCH.at(P.SIDE_ZONE_Y, P.SW_X, P.SW_Z0).grown(P.CLEAR)
    knob = rect(switch.lo[0], switch.hi[0], switch.lo[1], switch.hi[1])
    cuts = [extrude_z(round_notches(s, P.LID_SLOT_R, notch=False), P.TUB_Z0, P.LID_Z1 + 1) for s in (slot, knob)]
    cuts += [s for y in P.LID_SCREWS_X for s in pair(rod_z(P.SCREW_CLEAR_D / 2, P.TUB_Z0, P.LID_Z1 + 1, P.LID_PAD_Y, y))]
    x, y, z = lid_at()
    return bd.Pos(-x, -y, -z) * ahead(CHASSIS.lid(cuts=cuts))
