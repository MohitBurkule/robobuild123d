"""Printed tub (body, wheel guards, fork bosses) and the deck with its raised servo box."""

import build123d as bd

from . import params as P
from .geo import box, cyl, cyl_x, mirrored, one, stadium_x

IN = P.X_WELL - P.WALL                  # inner half width of the electronics bay
WELL_Y0 = P.AXLE_Y - P.WHEEL_R - P.TREAD_GAP
WELL_Y1 = P.AXLE_Y + P.WHEEL_R + P.TREAD_GAP


def _boss(x):
    return stadium_x(P.Y_FRONT - 4.0, P.BOSS_Y, P.BOSS_Z, P.BOSS_R, x - P.BOSS_W / 2, x + P.BOSS_W / 2)


def _boss_core(x):
    """What stays solid inside a hollow boss: the fork slot cheeks and the clamp bolt's column."""
    cheek = P.FORK_T / 2 + P.FORK_SIDE + P.WALL
    return box(x - cheek, x + cheek, 0, P.BOSS_Y + P.BOSS_R, 0, P.Z_DECK + 9).fuse(
        cyl_x(3.4, x - P.BOSS_W / 2, x + P.BOSS_W / 2, P.BOSS_Y, P.BOSS_Z))


def _half_shell():
    """Right half of the outside: body, end cap, two bosses."""
    s = box(0, P.X_CAP_IN, P.Y_REAR, P.Y_FRONT, P.Z_BOT, P.Z_RIM)
    cap = stadium_x(P.CAP_Y0 + P.BOSS_R, P.BOSS_Y, P.BOSS_Z, P.BOSS_R, P.X_CAP_IN, P.X_CAP)
    s = s.fuse(cap, *[_boss(x) for x in P.FORK_X])
    # the deck lies on the body: no boss or cap stands above the rim inside the deck's outline
    s = s.cut(box(-1, P.X_WELL + 0.2, P.Y_REAR - 9, P.Y_FRONT + 0.2, P.Z_RIM, 99))
    outer_edge = [e for e in s.clean().edges() if abs(e.center().X - P.X_CAP) < 1e-3]
    return s.clean().fillet(1.2, outer_edge)


def tub():
    s = _half_shell()
    s = s.fuse(mirrored(s)).clean()
    cuts = [box(-IN, IN, P.Y_REAR + P.WALL, P.Y_FRONT - P.WALL, P.Z_IN, P.Z_RIM + 1)]
    keep = []
    for sx in (1, -1):
        cuts.append(box(sx * P.X_WELL, sx * P.X_CAP_IN, WELL_Y0, WELL_Y1, 0, P.Z_DECK + 9))
        # the gearmotor and its wheel drop in together through this slot
        cuts.append(cyl_x(2.0, sx * (IN - 1), sx * (P.X_WELL + 1), P.AXLE_Y, P.AXLE_Z))
        cuts.append(box(sx * (IN - 1), sx * (P.X_WELL + 1), P.AXLE_Y - 2.0, P.AXLE_Y + 2.0, P.AXLE_Z, P.Z_RIM + 1))
        for fx in P.FORK_X:
            x = sx * fx
            hollow = stadium_x(P.Y_FRONT - P.WALL - 0.5, P.BOSS_Y, P.BOSS_Z, P.BOSS_R - P.WALL,
                               x - P.BOSS_W / 2 + P.WALL, x + P.BOSS_W / 2 - P.WALL)
            hollow = hollow.cut(_boss_core(x), box(-99, 99, 0, 99, P.Z_RIM - P.WALL, 99))
            cuts += list(hollow.solids()) if hasattr(hollow, "solids") else [q for h in hollow for q in h.solids()]
            w = P.FORK_T / 2 + P.FORK_SIDE
            cuts.append(box(x - w, x + w, P.Y_FRONT + 0.4, 99, 0, P.FORK_SLOT_ROOF))
            # nut on the outer side face, bolt head on the inner one, both seated on a flat of the boss
        # deck screw posts, gearmotor saddle and stops
        keep += [cyl(2.7, P.Z_RIM - P.Z_IN, (sx * x, y, P.Z_IN), (0, 0, 1)) for x, y in P.DECK_SCREWS]
        gy, gz = P.GM_Y / 2 + P.FIT, P.AXLE_Z - P.GM_Z / 2
        back = P.MOTOR_X + P.GM_BACK
        for x in (back + 5.0, IN - 2.4):
            keep.append(box(sx * x, sx * (x + 2.0), P.AXLE_Y - gy - P.WALL, P.AXLE_Y + gy + P.WALL, P.Z_IN, gz - 0.1))
            keep += [box(sx * x, sx * (x + 2.0), P.AXLE_Y + s_ * gy, P.AXLE_Y + s_ * (gy + 1.2), P.Z_IN, P.AXLE_Z + 4.0)
                     for s_ in (1, -1)]
        keep.append(box(sx * (back - 0.2), sx * (back - 1.6), P.AXLE_Y + 2.5, P.AXLE_Y + gy, P.Z_IN, P.AXLE_Z + 3.0))
        # battery side ribs, switch ear posts
        keep.append(box(sx * (P.BAT[0] / 2 + P.FIT), sx * (P.BAT[0] / 2 + P.FIT + 1.2), P.Y_FRONT - P.WALL - 6.0,
                        P.Y_FRONT - 1.0, P.Z_IN, P.BAT_AT[2] + 2.0))
        keep.append(box(sx * 11.0, sx * 16.0, P.BAT_AT[1] - P.BAT[1] / 2 - P.FIT, P.BAT_AT[1] - P.BAT[1] / 2 - P.FIT - 1.2,
                        P.Z_IN, P.BAT_AT[2]))
        keep.append(box(sx * 5.8, sx * 10.0, P.Y_REAR + 0.1, P.Y_REAR + 6.2, P.Z_IN, P.SWITCH_Z + 3.4))
    s = s.cut(*cuts)
    s = s.fuse(*keep)
    # weapon ESC tray: low ribs round the board
    (ex, ey, _), (el, ew, _) = P.ESC_AT, P.ESC
    hx, hy, top = ew / 2 + P.FIT, el / 2 + P.FIT, P.Z_IN + 3.5
    s = s.fuse(*[box(ex + a * hx, ex + a * (hx + 1.2), ey - 2, ey + 8, P.Z_IN, top) for a in (1, -1)],
               box(ex - 5.6, ex - 4.4, ey - hy, ey - hy - 1.2, P.Z_IN, top))
    # switch: body hole and a shallow seat for its flange, from the rear
    s = s.cut(box(-5.55, 5.55, P.Y_REAR - 1, P.Y_REAR + 7, P.SWITCH_Z - 3.15, P.SWITCH_Z + 3.15),
              box(-10.2, 10.2, P.Y_REAR - 1, P.Y_REAR + 0.55, P.SWITCH_Z - 3.15, P.SWITCH_Z + 3.15))
    return one(s)


def deck():
    """Deck plate, servo box open to the left for the servo, idler boss for the right arm plate."""
    x = P.X_WELL
    s = box(-x, x, P.Y_REAR, P.Y_FRONT, P.Z_RIM, P.Z_DECK)
    shell = box(P.BOX_X0, P.BOX_X1, P.BOX_Y0, P.BOX_Y1, P.Z_DECK - 0.5, P.BOX_Z1)
    shell = shell.fillet(2.0, [e for e in shell.edges().filter_by(bd.Axis.Z)])
    shell = shell.fillet(1.2, shell.faces().sort_by(bd.Axis.Z)[-1].edges())
    s = s.fuse(shell)
    w = P.BOX_WALL
    sy, sz = P.SERVO_Y, P.PIVOT_Z
    ly, lz = P.SERVO_L / 2 + P.FIT, P.SERVO_W / 2 + P.FIT
    ear_back = P.EAR_X + P.EAR_T / 2
    # inside of the box behind the servo ears, down through the deck for the leads
    cavity = box(ear_back + 7.5, P.BOX_X1 - w, P.BOX_Y0 + w, P.BOX_Y1 - w, P.Z_DECK, P.BOX_Z1 - w)
    under = box(P.BOX_X0 + w, P.BOX_X1 - w, sy - ly + 1.5, sy + ly - 1.5, P.Z_DECK, sz)
    leads = box(P.BOX_X0 + w, P.BOX_X1 - w, sy - ly + 1.5, P.BAT_AT[1] - P.BAT[1] / 2, P.Z_RIM - 1, P.Z_DECK + 1)
    y0, y1, z0, z1 = P.LEAD_HOLE
    s = s.cut(cavity, under, leads, box(P.BOX_X0 - 1, P.BOX_X0 + w + 1, y0, y1, z0, z1))
    # servo body from the left, its ears against the box's front bosses
    s = s.cut(box(P.BOX_X0 - 1, P.BOX_X1 - w - 3.0, sy - ly, sy + ly, sz - lz, sz + lz),
              box(P.BOX_X0 - 1, ear_back, sy - P.EAR_L / 2 - P.FIT, sy + P.EAR_L / 2 + P.FIT, sz - lz, sz + lz))
    idler = cyl_x(3.6, P.SERVO_X + P.SERVO_H / 2 * -1 + P.SERVO_H + 0.4, P.ARM_IN - 0.4, P.PIVOT_Y, sz)
    s = s.fuse(idler).cut(cyl_x(P.PIN_R - 0.03, P.BOX_X1 - w - 3, P.ARM_IN + 1, P.PIVOT_Y, sz))
    # ribs that hold the gearmotors and the battery down
    ribs = []
    for sx in (1, -1):
        for mx in (P.MOTOR_X + P.GM_BACK + 5.0, IN - 2.4):
            ribs.append(box(sx * mx, sx * (mx + 2.0), P.AXLE_Y - 4.0, P.AXLE_Y + 4.0, P.AXLE_Z + P.GM_Z / 2 + 0.1,
                            P.Z_RIM + 0.1))
        ribs.append(box(sx * 14.6, sx * 16.0, P.BAT_AT[1] + 1.0, P.BAT_AT[1] + 7.0, P.BAT_AT[2] + P.BAT[2] / 2 + 0.2,
                        P.Z_RIM + 0.1))
        ribs.append(box(sx * (IN + 0.1), sx * P.X_WELL, P.AXLE_Y - 1.8, P.AXLE_Y + 1.8, P.AXLE_Z + 2.2, P.Z_RIM + 0.1))
    ex, ey, ez = P.ESC_AT
    ribs.append(box(ex - 0.8, ex + 0.8, ey + 1.0, ey + 6.0, ez + P.ESC[2] / 2 + 0.2, P.Z_RIM + 0.1))
    rx_top = P.RX_AT[2] + P.RX[2] / 2
    ribs += [box(a * 9.6, a * 11.0, P.RX_AT[1] - 6.0, P.RX_AT[1] - 2.0, rx_top + 0.2, P.Z_RIM + 0.1) for a in (1, -1)]
    ribs += [box(a * 11.9, a * 13.1, P.RX_AT[1] - 1.2, P.RX_AT[1] + 1.2, P.RX_AT[2] - 1.0, P.Z_RIM + 0.1) for a in (1, -1)]
    return one(s.fuse(*ribs))
