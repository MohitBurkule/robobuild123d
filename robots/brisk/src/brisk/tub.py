"""One-piece printed tub: centre bay, two wheel trays, servo posts, motor cradles, switch collar."""
import build123d as bd

from robot.shapes import pair
from robot.cad.chassis import Chassis, Lid, MotorSeat, Plan, Rails, ServoSeat, Shell

from . import params as P
from .screws import drill
from .shapes import both, front, on_plate, one, plan, rod_x, side, soften, span

BIG, TOP = P.BIG, P.DECK_Z
Y0 = P.REAR + P.WALL                     # inner face of the rear wall
LEAN = 0.7                               # rear bottom edge: run back per mm of height
RISE = 1.5                               # the tray's side wall climbs to the step over this length
MITRE = 0.414                            # tan(22.5): inner bend of a 45 degree wall
SINK = 0.3                               # how far a block runs into the wall it stands on
LIE_GAP, LIE_END = 0.6, 0.8              # running gap round plate and bracket
POST_DROP = 3.4                          # servo posts below the rim
LINK_GAP = 1.6
SHAFT_GAP = 0.35


def _chassis():
    """The centre bay between the trays: motors, servo and receiver; the battery lies above the left motor in its own tray."""
    grip = P.MOT.height / 2
    motor = MotorSeat("motor", P.MOT, P.motor_x(), P.REAR_Y, P.AXLE_Z, ((P.CRADLE_X, P.BAY_X + SINK),), P.WALL, P.MOTOR_SIDE, P.MOTOR_FRONT,
                      slot_gap=SHAFT_GAP, grip=grip + P.CRADLE_UP, under=P.AXLE_Z - grip - P.FLOOR, way=0.0, out=P.motor_out(), rise=TOP - P.AXLE_Z)
    half = P.SERVO_WID / 2
    servo = ServoSeat("servo", P.LIFT_SERVO, (P.SERVO_X, P.SERVO_Y, P.C[1]), (P.WALL, P.WALL), TOP - POST_DROP - P.C[1] + half, P.FIT, P.FIT, P.WALL)
    board = P.BOARD.at(*P.ESC_AT[:2], P.FLOOR + P.ESC_PAD)
    x, y, z = P.BATTERY_AT
    pack = P.PACK.at(x, y, z - P.BATTERY_SIZE[2] / 2)
    return Chassis(Shell(Plan.rect(P.BODY_X, P.REAR, P.FRONT), P.WALL, P.GROUND, P.FLOOR, TOP, corner_r=0, notch_r=0),
                   Lid(Plan.rect(P.LID_X, *P.LID_Y), TOP + P.FIT, P.LID_TOP), (motor,),
                   bays=(servo, Rails("receiver", board, P.ESC_RAIL_T, P.ESC_RAIL_H, P.ROOM, lap=P.ESC_LAP)),
                   loose=(("battery", pack), *P.PACK.leads("battery", pack)))


CHASSIS = _chassis()


def outside():
    corner = P.OUT_X - (P.FRONT - P.NOSE_Y)
    half = [(0, P.REAR), (P.OUT_X, P.REAR), (P.OUT_X, P.NOSE_Y), (corner, P.FRONT), (0, P.FRONT)]
    c = P.REAR_CHAMFER
    lean = [(P.REAR, P.GROUND + c), (P.REAR + c * LEAN, P.GROUND), (P.FRONT, P.GROUND), (P.FRONT, TOP), (P.REAR, TOP)]
    return plan(half, P.GROUND, TOP) & side(lean, -1, P.OUT_X + 1)


def tray_top():
    """What is missing above one wheel tray: rear wall slopes to the rim, the side wall is low and steps up at the front."""
    x0, x1, end = P.BODY_X, P.REAR_TOP_X, P.FRONT + 1
    rear = front([(x1 - 2, TOP), (x1, TOP - 1), (P.OUT_X, P.RIM_Z), (BIG, P.RIM_Z), (BIG, BIG), (x1 - 2, BIG)], P.REAR - 1, Y0)
    fall = (P.STEP_Z - P.STEP_END_Z) / (P.NOSE_Y - P.STEP_Y)
    rest = side([(Y0, P.RIM_Z), (P.STEP_Y - RISE, P.RIM_Z), (P.STEP_Y, P.STEP_Z), (end, P.STEP_Z - fall * (end - P.STEP_Y)),
                 (end, BIG), (Y0, BIG)], x0, BIG)
    return rear + rest


def pocket():
    """Inside of one wheel tray, with the tyre openings in its floor."""
    x0, x1, t = P.BODY_X, P.TRAY_IN, P.WALL_OUT
    y1, bend, z1 = P.FRONT - t, P.NOSE_Y - t * MITRE, P.FLOOR + 1
    room = plan([(x0, Y0), (x1, Y0), (x1, bend), (x1 - (y1 - bend), y1), (x0, y1)], P.FLOOR, BIG)
    half_w, reach = P.WHEEL_W / 2 + P.WHEEL_SIDE, P.WHEEL_R + P.WHEEL_REACH
    for y in (P.REAR_Y, P.FRONT_Y):
        room += span(x0, P.WHEEL_X, y - P.PULLEY_REACH, y + P.PULLEY_REACH, 0, z1)
        room += span(P.WHEEL_X - half_w, P.WHEEL_X + half_w, y - reach, y + reach, 0, z1)
    room += span(P.BELT_X - P.BELT_SLOT, P.BELT_X + P.BELT_SLOT, P.REAR_Y, P.FRONT_Y, P.GROUND + P.BELT_SLOT, z1)      # lower belt run
    return room - span(P.RIB_X, x1 + 1, P.RIB_Y - P.WALL / 2, P.RIB_Y + P.WALL / 2, P.GROUND, P.RIB_Z)


def servo_foot():
    """Foot of the rear servo post, runs into the motor cradle."""
    x0 = P.EAR_X - P.EAR_T / 2 - P.FIT - P.WALL
    y0 = P.SERVO_Y - P.SERVO_L / 2 - P.SLIDE - P.WALL
    return span(x0, P.CRADLE_X + 1, y0, P.REAR_Y - P.MOTOR_HALF_Y - P.MOTOR_SIDE, P.FLOOR - SINK, P.AXLE_Z + P.CRADLE_UP)


def link_gap():
    """The front servo post is low where the link bar passes over it."""
    y1 = P.SERVO_Y + P.SERVO_L / 2 + P.FIT
    fall = (P.A[1] - P.B[1]) / (P.B[0] - P.A[0])
    end = P.LIFT_SERVO.ears[1].hi[1] + P.SERVO_Y + P.FIT + P.WALL
    low = P.A[1] - (end - P.A[0]) * fall - P.LINK_R - LINK_GAP
    return span(0, P.EAR_X - P.EAR_T / 2 - P.FIT, y1 - 1, BIG, low, BIG)


def lid_boss():
    """Wall thickening that takes a lid screw, run out at 45 degrees so it prints without support."""
    x, y = P.LID_SCREW
    x0, x1, z0, z1 = x - P.BOSS_IN, P.BAY_X + SINK, P.BOSS_Z, TOP
    return front([(x1, z0), (P.BAY_X, z0), (x0, z0 + P.BAY_X - x0), (x0, z1), (x1, z1)], y - P.BOSS_HALF, y + P.BOSS_HALF)


def lift_room():
    """Space of the plate, its bracket ribs and web on the open front, with a running gap."""
    w, t = P.PLATE_W / 2, P.PLATE_T
    x, half = P.PLATE_SCREWS[0][0], P.RIB_HALF + LIE_GAP
    v0, v1 = P.RIB_V
    ribs = on_plate(x - half, x + half, v0 - LIE_GAP * 2, v1 + LIE_END, -t - P.RIB_DEPTH - LIE_GAP, 0)
    flat, lead = P.under(P.FRONT, LIE_GAP), P.FRONT - P.WALL_OUT                             # flat top on the front wall, led in from the slope
    rim = side([(lead - RISE, P.under(lead - RISE, LIE_GAP)), (lead - P.EPS, flat), (BIG, flat), (BIG, BIG), (lead - RISE, BIG)], -BIG, BIG)
    return rim + on_plate(-w - LIE_GAP, w + LIE_GAP, -BIG, P.PLATE_L + LIE_END, -t - LIE_GAP, BIG) + both(ribs)


def holes():
    """Axle pins and the open hole between the wheels, both sides."""
    y, z, r = P.BIG_HOLE
    half = rod_x(P.PIN_R - P.PRESS / 2, P.BAY_X - 1, P.OUT_X + 1, P.FRONT_Y, P.AXLE_Z)
    return both(half + rod_x(r, P.TRAY_IN - P.WALL_OUT, P.OUT_X + 1, y, z))


def scoop():
    """Round-ended groove in the bay's rim where the lid's side boss blends into the lid."""
    r, wall = P.SCOOP_R, P.SIDE_WALL
    x, y, z = P.BAY_X - P.SCOOP_IN, Y0 + P.SCOOP_IN, TOP + P.SCOOP_UP
    x0, y1 = P.BAY_X - P.SIDE_DEPTH - r, P.SIDE_SCREW[0] + wall + r
    out = rod_x(r, x0, x, y, z) + bd.Pos(x, (y + y1) / 2, z) * bd.Rot(90, 0, 0) * bd.Cylinder(r, y1 - y)
    for at in ((x0, y), (x, y), (x, y1)):
        out += bd.Pos(*at, z) * bd.Sphere(r)
    return out


def snug(p):
    """Corners that hug a bought part stay tight: the belt, the servo's ears, the motor cradles and the ESC rails."""
    if P.PULLEY_X0 < abs(p.X) < P.WHEEL_X - P.WHEEL_W / 2 and p.Z < P.FLOOR - P.EPS:          # shallow groove for the belt
        return True
    if abs(p.X - P.EAR_X) < P.EAR_T and p.Z > P.C[1] - P.SERVO_WID:
        return True
    if p.Z < P.FLOOR + P.ESC_RAIL_H + 1 and abs(p.Y - P.ESC_AT[1]) < P.ESC_SIZE[1] and abs(p.X) < P.ESC_SIZE[0]:
        return True
    return abs(p.Y - P.REAR_Y) < P.MOTOR_HALF_Y + P.WALL and P.CRADLE_X - 1 < abs(p.X) < P.BODY_X and P.FLOOR + P.EPS < p.Z < P.AXLE_Z + 1


def tub():
    block = both(outside() - tray_top() - pocket())
    body = CHASSIS.tub([servo_foot()], [lift_room(), link_gap(), holes()], block)
    body = body + pair(lid_boss())           # over the motors, which slide inwards from under them
    body = soften(body, snug) - scoop()
    x, _, z = P.SWITCH_AT
    w, h = (v / 2 for v in P.SWITCH_SIZE)
    return one(drill(body - span(x - w, x + w, P.REAR - 1, Y0 + 1, z - h, z + h), "tub"))
