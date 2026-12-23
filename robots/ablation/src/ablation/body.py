"""Printed body: tub, two side lids and the centre plate with the arm pivot blocks."""

from . import params as P
from .fasteners import table
from .shapes import box, common, cut, fuse, rod, yz


def tub():
    outer = box(-P.BODY_HW, P.BODY_HW, P.BODY_Y0, P.BODY_Y1, P.BODY_Z0, P.DECK_Z)
    iw, w = P.BODY_HW - P.WALL, P.WALL
    room = box(-iw, iw, P.NOTCH_Y + w, P.BODY_Y1 - w, P.FLOOR_Z, P.LID_Z)
    wells = [box(min(a, c), max(a, c), P.BODY_Y0 + w, P.NOTCH_Y + w + 1, P.FLOOR_Z, P.LID_Z)
             for a, c in ((-iw, -P.NOTCH_HW - w), (iw, P.NOTCH_HW + w))]
    slot = box(-P.NOTCH_HW, P.NOTCH_HW, P.BODY_Y0 - 1, P.NOTCH_Y, 0, P.LID_Z)
    body = cut(outer, room, *wells, slot)
    keep = box(-P.BODY_HW, P.BODY_HW, P.BODY_Y0, P.BODY_Y1, P.BODY_Z0, P.DECK_Z)
    ribs = []
    # lid screw posts, tied to the nearest wall
    for s in table():
        if s.into == "tub" and s.axis[2] < 0:
            x, y = s.at[:2]
            ribs.append(rod(P.BOSS_R, (x, y, P.BODY_Z0), (0, 0, 1), P.DECK_Z - P.BODY_Z0))
            if y > 20:
                ribs.append(box(x - P.BOSS_R, x + P.BOSS_R, y, P.BODY_Y1, P.BODY_Z0, P.DECK_Z))
            elif y < P.BODY_Y0 + 4:
                ribs.append(box(x - P.BOSS_R, x + P.BOSS_R, P.BODY_Y0, y, P.BODY_Z0, P.DECK_Z))
            elif abs(x) > 28:
                ribs.append(box(*sorted((x, x / abs(x) * P.BODY_HW)), y - P.BOSS_R, y + P.BOSS_R, P.BODY_Z0, P.DECK_Z))
            elif x > 0:
                ribs.append(box(x - P.BOSS_R, x + P.BOSS_R, P.NOTCH_Y, y, P.BODY_Z0, P.DECK_Z))
    # wedge screw bosses behind the front wall (brass inserts pushed in from the front)
    for sx in (1, -1):
        for x, z in P.FACE_SCREWS:
            ribs.append(rod(2.8, (sx * x, P.BODY_Y1, z), (0, -1, 0), 4.2))
    # motor cradles: floor pad and front/back fences
    for sx in (1, -1):
        x0, x1 = sorted((sx * (P.MOTOR_X + P.MOTOR_TAIL + 2.0), sx * iw))
        yc = -P.AXLE_Y
        ribs.append(box(x0, x1, yc - 3, yc + 3, P.BODY_Z0, P.AXLE_Z - P.MOTOR_H / 2 - 0.15))
        ribs.append(box(*sorted((sx * 24.0, sx * 27.0)), yc + P.MOTOR_W / 2 + 0.2, yc + P.MOTOR_W / 2 + 1.4, P.BODY_Z0, P.AXLE_Z + 3))
    # servo seat: two ribs under the case, slotted cheeks that take the ears
    sx, sy, sz = P.SERVO_AT
    bottom = sz - 6.0 - 0.1
    for y0, y1 in ((sy - 11.5, sy - 9.0), (sy + 9.0, sy + 11.5)):
        ribs.append(box(sx - 11.0, sx + 11.0, y0, y1, P.BODY_Z0, bottom))
    ear = sx + 6.9
    for y0, y1 in ((sy - 14.6, sy - 11.7), (sy + 11.7, sy + 14.6)):
        ribs.append(box(ear - 1.25 - 0.15 - 1.4, ear - 1.25 - 0.15, y0, y1, P.BODY_Z0, sz + 5.0))
        ribs.append(box(ear + 1.25 + 0.15, ear + 1.25 + 0.15 + 1.4, y0, y1, P.BODY_Z0, sz + 5.0))
    # battery corner fences
    bx, by, bz = P.BATT_AT
    hw, hl, f = P.BATT_W / 2 + 0.2, P.BATT_L / 2 + 0.2, 1.4
    for x in (bx - hw - f, bx + hw):
        for y0, y1 in ((by - hl, by - hl + 2.8), (by + 5.0, by + 11.0)):
            ribs.append(box(x, x + f, y0, y1, P.BODY_Z0, P.FLOOR_Z + 7.0))
    ribs.append(box(4.0, 9.0, by - hl - f, by - hl, P.BODY_Z0, P.FLOOR_Z + 4.0))
    # idler axle bosses, tied to the floor
    for sx in (1, -1):
        x = sx * P.AXLE_BOSS_X
        ribs.append(rod(P.AXLE_BOSS_R, (x, P.AXLE_Y, P.AXLE_Z), (sx, 0, 0), iw + 1 - P.AXLE_BOSS_X))
        ribs.append(box(*sorted((x, sx * iw)), P.AXLE_Y - 0.8, P.AXLE_Y + 0.8, P.BODY_Z0, P.AXLE_Z))
    # tail stops of the drive motors, low enough to leave the terminals free
    for sx in (1, -1):
        t = sx * (P.MOTOR_X + P.MOTOR_TAIL - 0.15)
        ribs.append(box(*sorted((t, t - sx * f)), -P.AXLE_Y - 3, -P.AXLE_Y + 3, P.BODY_Z0, P.AXLE_Z - 2.5))
    # receiver/ESC board stands on edge between two pairs of guides; weapon ESC lies under the servo
    ex, ey, _ = P.RXESC_AT
    ribs.append(box(ex - 9.0, ex - 6.5, ey - 2.5 - 0.15 - 1.2, ey - 2.5 - 0.15, P.BODY_Z0, P.FLOOR_Z + 9.0))
    for x in (ex - 9.0, ex + 6.5):
        ribs.append(box(x, x + 2.5, ey + 2.5 + 0.15, P.BODY_Y1 - 1, P.BODY_Z0, P.FLOOR_Z + 9.0))
    body = fuse(body, *[common(r, keep) for r in ribs])
    holes = []
    for sx in (1, -1):
        mx = sx * P.MOTOR_X
        c = 0.12
        holes.append(box(*sorted((mx + sx * (P.MOTOR_TAIL - c), sx * iw)), -P.AXLE_Y - P.MOTOR_W / 2 - c, -P.AXLE_Y + P.MOTOR_W / 2 + c,
                         P.AXLE_Z - P.MOTOR_H / 2 - c, P.LID_Z))
        holes.append(rod(2.2, (sx * (iw - 1), -P.AXLE_Y, P.AXLE_Z), (sx, 0, 0), 4))            # gearbox boss + shaft
        for x, z in P.FACE_SCREWS:
            holes.append(rod(1.55, (sx * x, P.BODY_Y1 + 1, z), (0, -1, 0), 4.3))               # insert bore
            holes.append(rod(1.2, (sx * x, P.BODY_Y1 + 1, z), (0, -1, 0), 8))
    return cut(body, *holes)


def lid(side):
    x0, x1 = (P.PLATE_X1 + P.SEAM, P.BODY_HW) if side > 0 else (-P.BODY_HW, P.PLATE_X0 - P.SEAM)
    s = box(x0, x1, P.BODY_Y0, P.BODY_Y1, P.DECK_Z, P.LID_Z)
    # ribs under the lid hold the gearmotor (and the battery) down
    s = fuse(s, box(*sorted((side * 20.0, side * 26.0)), -P.AXLE_Y - 1, -P.AXLE_Y + 1, P.AXLE_Z + P.MOTOR_H / 2 + 0.1, P.DECK_Z))
    if side < 0:
        return s
    top = P.BATT_AT[2] + P.BATT_H / 2 + 0.2
    s = fuse(s, box(12.0, 18.5, 14.0, 16.0, top, P.DECK_Z))
    x, y, z = P.SWITCH_AT
    pad = box(x - 4.4, x + 4.4, y - 11.6, y + 11.6, P.DECK_Z, z + 1.75)
    rim = box(x - 4.4, x + 4.4, y - 11.6, y + 11.6, z + 1.75, z + 3.0)
    s = fuse(s, pad, rim)
    s = fuse(s, *[rod(2.6, (x, y + d, P.DECK_Z), (0, 0, -1), 3.6) for d in (-7.5, 7.5)])
    return cut(s, box(x - 3.1, x + 3.1, y - 10.2, y + 10.2, z + 1.75, z + 9), box(x - 3.1, x + 3.1, y - 5.5, y + 5.5, 0, z + 9))


def hub_plate():
    s = box(P.PLATE_X0, P.PLATE_X1, P.NOTCH_Y, P.BODY_Y1, P.DECK_Z, P.LID_Z)
    r = P.BEAR_R
    foot = [(P.ARM_Y - r - 1.5, P.DECK_Z), (P.ARM_Y + r + 1.5, P.DECK_Z), (P.ARM_Y + r + 1.5, P.LID_Z + 1.2),
            (P.ARM_Y + r, P.LID_Z + 2.2), (P.ARM_Y + r, P.ARM_Z), (P.ARM_Y - r, P.ARM_Z), (P.ARM_Y - r, P.LID_Z + 2.2),
            (P.ARM_Y - r - 1.5, P.LID_Z + 1.2)]
    for a, c in ((P.BEAR_X0, P.BEAR_X1), (-P.BEAR_X1, -P.BEAR_X0)):
        s = fuse(s, yz(foot, a, c), rod(r, (a, P.ARM_Y, P.ARM_Z), (1, 0, 0), c - a))
    ty = P.GEAR_W / 2 + 0.9
    s = cut(s, box(-ty, ty, P.ARM_Y - 7.2, P.PIN_Y + 7.2, 0, P.LID_Z + 1),            # gear slot
            rod(2.4, (*P.LEAD_HOLE, 0), (0, 0, 1), 40))
    from .hardware import hexagon
    return cut(s, hexagon(5.6, (P.BEAR_X1 - 2.45, P.ARM_Y, P.ARM_Z), (1, 0, 0), 5))
