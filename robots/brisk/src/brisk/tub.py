"""One-piece printed tub: centre bay, two wheel trays, servo posts, motor cradles, switch collar."""
import build123d as bd

from . import params as P
from .screws import drill
from .shapes import both, front, on_plate, one, plan, rod_x, side, soften, span

BIG = 80.0
TOP = P.DECK_Z


def outside():
    corner = P.OUT_X - (P.FRONT - P.NOSE_Y)
    half = [(0, P.REAR), (P.OUT_X, P.REAR), (P.OUT_X, P.NOSE_Y), (corner, P.FRONT), (0, P.FRONT)]
    block = plan(half, P.GROUND, TOP)
    c = P.REAR_CHAMFER
    return block & side([(P.REAR, P.GROUND + c), (P.REAR + c * 0.7, P.GROUND), (P.FRONT, P.GROUND), (P.FRONT, TOP), (P.REAR, TOP)], -1, P.OUT_X + 1)


def tray_top():
    """What is missing above one wheel tray: rear wall slopes to the rim, the side wall is low and steps up at the front."""
    x0, y0 = P.BODY_X, P.REAR + P.WALL
    rear = front([(P.REAR_TOP_X - 2, TOP), (P.REAR_TOP_X, TOP - 1), (P.OUT_X, P.RIM_Z), (BIG, P.RIM_Z), (BIG, BIG), (P.REAR_TOP_X - 2, BIG)],
                 P.REAR - 1, y0)
    fall = (P.STEP_Z - P.STEP_END_Z) / (P.NOSE_Y - P.STEP_Y)
    rest = side([(y0 - 0.01, P.RIM_Z), (P.STEP_Y - 1.5, P.RIM_Z), (P.STEP_Y, P.STEP_Z), (P.FRONT + 1, P.STEP_Z - fall * (P.FRONT + 1 - P.STEP_Y)),
                 (P.FRONT + 1, BIG), (y0 - 0.01, BIG)], x0, BIG)
    return rear + rest


def pocket():
    """Inside of one wheel tray, with the tyre openings in its floor."""
    x0, x1, t = P.BODY_X, P.TRAY_IN, P.WALL_OUT
    y0, y1 = P.REAR + P.WALL, P.FRONT - t
    bend = P.NOSE_Y - t * 0.414
    room = plan([(x0, y0), (x1, y0), (x1, bend), (x1 - (y1 - bend), y1), (x0, y1)], P.FLOOR, BIG)
    rib = span(P.RIB_X, x1 + 1, P.RIB_Y - P.WALL / 2, P.RIB_Y + P.WALL / 2, P.GROUND, P.RIB_Z)
    half_w, reach = P.WHEEL_W / 2 + 0.9, P.WHEEL_R + 0.8
    for y in (P.REAR_Y, P.FRONT_Y):
        room += span(x0, P.WHEEL_X, y - 6.4, y + 6.4, 0, P.FLOOR + 1)            # belt pulley
        room += span(P.WHEEL_X - half_w, P.WHEEL_X + half_w, y - reach, y + reach, 0, P.FLOOR + 1)
    room -= rib
    return room + span(P.BELT_X - 0.9, P.BELT_X + 0.9, P.REAR_Y, P.FRONT_Y, P.FLOOR - 0.5, P.FLOOR + 1)       # lower belt run


def servo_posts():
    """Two slotted posts: the servo's ears drop in from above."""
    ear0, ear1 = P.EAR_X - P.EAR_T / 2 - P.FIT, P.EAR_X + P.EAR_T / 2 + P.FIT
    case0, case1 = P.SERVO_Y - P.SERVO_L / 2 - P.SLIDE, P.SERVO_Y + P.SERVO_L / 2 + P.SLIDE
    end0, end1 = P.SERVO_Y - P.SERVO_EARS / 2 - P.SLIDE, P.SERVO_Y + P.SERVO_EARS / 2 + P.SLIDE
    seat = P.C[1] - P.SERVO_WID / 2 - P.FIT
    x0, x1 = ear0 - P.WALL, ear1 + P.WALL
    low = P.A[1] - (end1 + P.WALL - P.A[0]) * (P.A[1] - P.B[1]) / (P.B[0] - P.A[0]) - P.LINK_R - 1.6   # under the link bar
    rear = span(x0, x1, P.REAR + P.WALL - 0.3, case0, P.FLOOR - 0.3, TOP - 0.8)
    fore = span(x0, x1, case1, end1 + P.WALL, P.FLOOR - 0.3, TOP - 2.2)
    slot = span(ear0, ear1, end0, end1, seat, BIG)
    link_room = span(0, P.LINK_X[1] + 0.8, case1 - 1, BIG, low, BIG)
    return rear + fore, slot + link_room


def cradles():
    """Low ribs fore and aft of each motor, clear along X so the shaft can be slid out through the wall."""
    out = None
    for s in (-1, 1):
        y = P.REAR_Y + s * (P.MOTOR_HALF_Y + P.SLIDE + P.WALL / 2)
        r = span(9, P.BAY_X + 0.5, y - P.WALL / 2, y + P.WALL / 2, P.GROUND, P.AXLE_Z + 0.6)
        out = r if out is None else out + r
    return out


def lid_boss():
    """Wall thickening that takes a lid screw, run out at 45 degrees so it prints without support."""
    x, y = P.LID_SCREW
    x0 = x - 1.8
    run = P.BAY_X - x0
    z1 = P.LID_TOP - P.LID_T - P.FIT
    z0 = 18.0
    return front([(P.BAY_X + 0.5, z0), (P.BAY_X, z0), (x0, z0 + run), (x0, z1), (P.LID_X - 2.4, z1), (P.LID_X - 2.4, TOP), (P.BAY_X + 0.5, TOP)], y - 2.6, y + 2.6)


def esc_rails():
    x, y, _ = P.ESC_AT
    hx, hy = P.ESC_SIZE[0] / 2 + P.SLIDE, P.ESC_SIZE[1] / 2 + P.SLIDE
    ring = span(x - hx - 1.2, x + hx + 1.2, y - hy - 1.2, y + hy + 1.2, P.GROUND, P.FLOOR + 2.0) - span(x - hx, x + hx, y - hy, y + hy, 0, BIG)
    for s in (-1, 1):                     # solder ends stay open for the leads
        ring -= span(x + s * (hx + 0.6) - 1.5, x + s * (hx + 0.6) + 1.5, y - hy + 1, y + hy - 1, P.FLOOR, BIG)
    return ring


def tub():
    x_in, (y0, y1) = P.BAY_X, P.BAY_Y
    half = outside() - tray_top() - pocket()
    half -= span(-1, x_in, y0, y1, P.FLOOR, BIG)
    half += cradles() + lid_boss()
    body = both(half)
    posts, slots = servo_posts()
    body = body + posts + esc_rails()
    # the plate, its bracket ribs and web lie on the open front with a running gap
    lie = on_plate(-(P.PLATE_W / 2 + 0.5), P.PLATE_W / 2 + 0.5, -20, P.PLATE_L + 0.8, -P.PLATE_T - 0.6, BIG)
    lie += both(on_plate(P.PLATE_SCREWS[0][0] - P.RIB_HALF - 0.6, P.PLATE_SCREWS[0][0] + P.RIB_HALF + 0.4,
                         P.RIB_V[0] - 1.5, P.RIB_V[1] + 0.8, -P.PLATE_T - P.RIB_DEPTH - 0.7, 0))
    body = body - lie - slots
    # open window in the floor under the arm pin
    body -= span(P.LUG_E[0] - 0.6, P.LUG_A[1] + 0.6 + 1.4, P.D[0] - P.PIN_BOSS - 0.8, P.D[0] + P.PIN_BOSS + 2.0, P.FLOOR - 0.5, P.FLOOR + 1)
    body = soften(body)
    for s in (-1, 1):
        x_shaft = sorted((s * (P.BAY_X - 1), s * (P.BODY_X + 1)))
        body -= rod_x(P.SHAFT_R + 0.35, *x_shaft, P.REAR_Y, P.AXLE_Z)
        body -= rod_x(P.PIN_R - 0.02, *sorted((s * (P.BAY_X - 1), s * (P.OUT_X + 1))), P.FRONT_Y, P.AXLE_Z)
        body -= rod_x(P.BIG_HOLE[2], *sorted((s * (P.TRAY_IN - 1), s * (P.OUT_X + 1))), *P.BIG_HOLE[:2])
    x, _, z = P.SWITCH_AT
    body -= span(x - 5.95, x + 5.95, P.REAR - 1, P.REAR + P.WALL + 1, z - 1.95, z + 1.95)
    return one(drill(body, "tub"))
