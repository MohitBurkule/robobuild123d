"""Lid, flipper plate and the four-bar that lifts it."""
import build123d as bd

from . import params as P
from .screws import drill
from .shapes import bar, both, front, on_plate, one, plate_point, rod_x, side, slope, soften, span

BIG = 80.0


def lid():
    y0, y1 = P.LID_Y
    half = P.LID_X
    outer = side([(y0, P.DECK_Z + P.FIT), (y1, P.DECK_Z + P.FIT), (y1, P.LID_TOP), (P.LID_FLAT_Y, P.LID_TOP), (y0, P.LID_REAR_Z)], -half, half)
    step = P.LID_TOP - P.LID_TIER
    outer -= both(front([(P.LID_TOP_X, BIG), (P.LID_TOP_X, P.LID_TOP), (P.LID_TOP_X + 0.6, P.LID_TIER), (half + 1, P.LID_TIER), (half + 1, BIG)], y0 - 1, y1 + 1))
    t, x = P.LID_T, P.BAY_X - 0.3
    drop = (P.LID_TOP - P.LID_REAR_Z) / (P.LID_FLAT_Y - y0)
    inner = side([(P.REAR + P.WALL + 0.3, 0), (y1 - 1.5, 0), (y1 - 1.5, P.LID_TOP - t), (P.LID_FLAT_Y, P.LID_TOP - t),
                  (P.REAR + P.WALL + 0.3, P.LID_TOP - t - drop * (P.LID_FLAT_Y - P.REAR - P.WALL - 0.3))], -x, x)
    body = outer - inner
    ky, kz = P.A
    for x0, x1 in P.KNUCKLES:                                      # clevis ears blended down into the deck
        body += rod_x(P.KNUCKLE_R, x0, x1, ky, kz) + side([(ky - P.KNUCKLE_R, kz), (ky + P.KNUCKLE_R, kz), (y1, P.LID_TOP - 1), (y1, P.DECK_Z + 1),
                                                         (ky - P.KNUCKLE_R - 1.5, P.DECK_Z + 1), (ky - P.KNUCKLE_R - 1.5, P.LID_TOP - 1)], x0, x1)
    body -= span(P.KNUCKLES[1][1], P.KNUCKLES[0][0], P.NOTCH_Y, y1 + 1, 0, BIG)
    back = P.REAR + P.WALL + 0.3
    roof = P.LID_TOP - t - drop * (P.LID_FLAT_Y - back) + 0.6
    body += span(P.BAY_X - 6.6, P.BAY_X - P.SLIDE, back, P.SIDE_SCREW[0] + 1.6, P.SIDE_SCREW[1] - 2.4, roof)
    y, z = P.SIDE_SCREW_L
    body += span(-P.BAY_X + P.SLIDE, -P.BAY_X + P.SLIDE + P.INSERT_L + 0.2, y - 3.0, y + 3.0, z - 2.8, roof)
    top = P.LID_TOP - t + 0.5
    servo_top, pack_top = P.C[1] + P.SERVO_WID / 2 + P.FIT, P.BATTERY_AT[2] + P.BATTERY_SIZE[2] / 2 + P.FIT
    for x0, x1, z in ((14.0, 15.6, servo_top), (20.0, 21.6, servo_top), (-12.0, -10.4, pack_top), (-20.0, -18.4, pack_top)):
        body += span(x0, x1, -18.0, -10.5, z, top)                 # ribs that hold the servo and the battery down
    return one(drill(soften(body), "lid"))


def flipper():
    w, l, cu, cv = P.PLATE_W / 2, P.PLATE_L, P.CORNER_U, P.CORNER_V
    a, b, d, x = P.SLOT_W / 2, P.SLOT_W_IN / 2, l - P.SLOT_L, -P.SLOT_X
    pts = [(-w, 0), (w, 0), (w, l - cv), (w - cu, l), (x + a, l), (x + b, d), (x - b, d), (x - a, l), (-w + cu, l), (-w, l - cv)]
    sheet = bd.Pos(0, 0, -P.PLATE_T) * bd.extrude(bd.make_face(bd.Polyline(*pts, close=True)), P.PLATE_T)
    plate = slope() * sheet
    plate = one(plate & span(-BIG, BIG, -BIG, BIG, P.LIP, BIG))
    corners = [e for e in plate.edges().filter_by(bd.GeomType.LINE)
               if abs(abs(e.tangent_at(0.5).dot(bd.Vector(0, P.SIN, P.COS))) - 1) < 1e-3 and abs((e @ 0.5).X - P.SLOT_X) < b + 0.5 and e.center().Y > 15]
    if corners:
        plate = plate.fillet(P.BLEND, corners)
    return one(drill(plate, "flipper"))


def bracket():
    """Printed frame under the plate: two screw ribs, a web in front of the slot, three pin lugs."""
    t = P.PLATE_T
    x = P.PLATE_SCREWS[0][0]
    body = both(on_plate(x - P.RIB_HALF, x + P.RIB_HALF, *P.RIB_V, -t - P.RIB_DEPTH, -t))
    v0, v1 = P.WEB_V
    body += on_plate(-x - P.RIB_HALF, x + P.RIB_HALF, v0, v1, -t - P.WEB_T, -t)
    root = plate_point(0, (v0 + v1) / 2, -t - P.WEB_T / 2)[1:]
    lugs = bar(P.B, P.LUG_B_R, root, P.WEB_T / 2, *P.LUG_A) + bar(P.B, P.LUG_B_R, root, P.WEB_T / 2, *P.LUG_R)
    lugs += bar(P.B, P.LUG_B_R, P.D, P.PIN_BOSS, *P.LUG_A_THIN)
    lugs += bar(P.D, P.PIN_BOSS, P.ELBOW, P.ELBOW_R, *P.LUG_E) + bar(P.ELBOW, P.ELBOW_R, root, P.WEB_T / 2, *P.LUG_E)
    body += lugs - on_plate(-BIG, BIG, -BIG, BIG, -t, BIG)
    return one(drill(one(body), "bracket"))


def link():
    return one(drill(bar(P.A, P.LINK_R, P.B, P.LINK_R, *P.LINK_X), "link"))


def arm():
    """Servo arm with its splined hub."""
    body = bar(P.C, P.ARM_R, P.D, P.PIN_BOSS, *P.ARM_X) + rod_x(P.ARM_R, P.ARM_X[0], P.SERVO_FRONT_X - 0.3, *P.C)
    return one(drill(body, "arm"))


def tray():
    """Battery shelf over the left motor; its fin stands between the two motors and stops them sliding inwards."""
    bx, by, bz = P.BATTERY_AT
    hx, hy = P.BATTERY_SIZE[0] / 2 + P.SLIDE, P.BATTERY_SIZE[1] / 2 + P.SLIDE
    z1 = bz - P.BATTERY_SIZE[2] / 2 - P.FIT
    z0 = z1 - P.TRAY_T
    lip = 1.0
    shelf = span(-P.BAY_X + P.SLIDE, bx + hx + lip, P.BAY_Y[0] + P.SLIDE, by + hy + lip, z0, z1)
    walls = span(bx - hx - lip, bx + hx + lip, P.BAY_Y[0] + P.SLIDE, by + hy + lip, z0, z1 + P.TRAY_LIP) - span(bx - hx, bx + hx, by - hy - 1, by + hy, z1, BIG)
    walls -= span(0, bx, by - 5, by + 5, z1 + 0.8, BIG)            # lead exit
    y0, y1 = P.FIN_Y                                                # H plan: the bars meet the motor tails, clear of their leads
    low, high, w = P.FLOOR + P.FIT, P.C[1] - P.SERVO_WID / 2 - P.FIT - 0.2, P.WALL
    fin = span(-w / 2, w / 2, y0, y1, low, high) + span(-P.FIN_X, P.FIN_X, y0, y0 + w, low, high) + span(-P.FIN_X, P.FIN_X, y1 - w, y1, low, high)
    fin += span(bx, w / 2, y0, y1, z0, z1) + span(-w / 2, w / 2, y0, y1, high - 1, z1)
    return one(soften(shelf + walls + fin))
