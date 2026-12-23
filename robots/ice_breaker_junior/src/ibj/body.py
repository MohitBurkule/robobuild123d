"""Printed body: tub, lids, fork modules and the wheel guards."""
import build123d as bd

from . import params as P
from .screws import cut
from .shapes import box, hull_yz, side, xcyl, xy, ycyl, yz, zcyl

TOP = P.TUB_TOP


def _outline(inset=0.0):
    """Tub plan: full width in front, relieved beside the wheels, tapered to the rear edge."""
    f, r, i = P.TUB_HALF_W, P.TUB_REAR_HALF_W, inset
    half = [(f - i, P.TUB_FRONT - i), (f - i, P.RELIEF_Y[1]), (r - i, P.RELIEF_Y[0]), (r - i, P.TUB_REAR + i)]
    return half + [(-x, y) for x, y in reversed(half)]


def _post(x, y, z0=P.FLOOR - 0.1, r=P.BOSS_R):
    return zcyl(r, z0, TOP, x, y)


def _corbel(x, y, wall_x, drop=4.5):
    """Lid post that grows out of the side wall at 45 degrees instead of standing on the floor."""
    s = 1 if x > 0 else -1
    post = _post(x, y, TOP - drop) + box(x, s * wall_x, y - P.BOSS_R, y + P.BOSS_R, TOP - drop, TOP)
    reach = abs(wall_x) - abs(x) + P.BOSS_R
    wedge = bd.extrude(bd.Plane.XZ.offset(-(y + P.BOSS_R)) * bd.make_face(bd.Polyline(
        (s * wall_x, TOP - drop), (s * (wall_x - reach), TOP - drop), (s * wall_x, TOP - drop - reach), close=True)),
        2 * P.BOSS_R)
    keep = zcyl(P.BOSS_R, TOP - drop - reach, TOP, x, y) + box(x, s * wall_x, y - P.BOSS_R, y + P.BOSS_R, 0, TOP)
    return post + (wedge & keep)


def tub():
    shell = xy(_outline(), P.TUB_Z0, TOP) - xy(_outline(P.WALL), P.FLOOR, TOP + 1)
    inner = xy(_outline(0.5), P.TUB_Z0, TOP)
    add = []
    w, wr = P.WELL_X, P.WELL_REAR
    add.append(box(-w - P.WALL, w + P.WALL, wr, wr + P.WALL, P.FLOOR - 0.1, TOP))
    for s in (1, -1):
        add.append(box(s * w, s * (w + P.WALL), wr, P.TUB_FRONT, P.FLOOR - 0.1, TOP))
        # motor cradle: floor pads and the two cheeks that hold the gearbox fore and aft
        y0, y1 = P.WHEEL_Y - P.MOTOR_HW - P.FIT, P.WHEEL_Y + P.MOTOR_HW + P.FIT
        zb = P.WHEEL_Z - P.MOTOR_HH - 0.1
        xi = P.MOTOR_X - 2.0
        add.append(box(s * xi, s * P.MOTOR_WALL_X, y0, y1, P.FLOOR - 0.1, zb))
        add.append(box(s * (P.MOTOR_WALL_X - 8.0), s * P.MOTOR_WALL_X, y1, y1 + P.WALL, P.FLOOR - 0.1, P.WHEEL_Z + 3.4))
        # floor stop behind the can, low enough to clear the solder tabs
        add.append(box(s * (P.MOTOR_REAR_X - 1.4), s * P.MOTOR_REAR_X, P.WHEEL_Y - 4, P.WHEEL_Y + 4, P.FLOOR - 0.1, 12.6))
        x, y = P.LID_RO
        add.append(_corbel(s * x, y, P.TUB_REAR_HALF_W - 0.5))
        for x, y in (P.LID_RI, P.LID_FI):
            add.append(_post(s * x, y))
        # insert bosses in the walls
        y, z = P.SS_SCREW
        add.append(xcyl(P.BOSS_R, s * (P.TUB_HALF_W - 0.5), s * (P.TUB_HALF_W - P.INSERT_L - 1.2), y, z))
        x, z = P.FS_SCREW
        add.append(ycyl(P.BOSS_R, P.TUB_FRONT - P.INSERT_L - 1.2, P.TUB_FRONT - 0.5, s * x, z))
        for y, z in P.GUARD_SCREWS:
            add.append(xcyl(P.BOSS_R - 0.3, s * (P.TUB_HALF_W - 0.5), s * (P.TUB_HALF_W - P.INSERT_L - 0.8), y, z))
    for x, y in P.CORE_SCREWS:
        add.append(_post(x, y))
    add += _battery_stops()
    x, y, _ = P.SWITCH
    y += P.SWITCH_W / 2 + 0.1
    add.append(box(w, P.TUB_HALF_W, y, y + P.WALL, 15.0, TOP))      # rib the switch is glued to
    body = inner
    solid = shell
    for a in add:
        solid = solid + (a & body)
    # wall the gearboxes bear on (the shell is thinner than that beside the wheels)
    for s in (1, -1):
        solid = solid + box(s * P.MOTOR_WALL_X, s * P.TUB_REAR_HALF_W, P.TUB_REAR + 0.5, P.RELIEF_Y[0], P.TUB_Z0, TOP)
        solid = solid - xcyl(2.4, s * (P.MOTOR_WALL_X - 1), s * (P.TUB_HALF_W + 5), P.WHEEL_Y, P.WHEEL_Z)
        # the corner under the lid's front screw belongs to the fork module
        solid = solid - box(s * (P.LID_FO[0] - P.BOSS_R - P.FIT), s * 60, P.LID_FO[1] - P.BOSS_R - P.FIT, 60,
                            TOP - P.INSERT_L - 1.4, TOP + 5)
        # phase wires / signal pass from the well to the side bays
    # weapon well: open front, the disc's own trench, the core's front screw post
    solid = solid - box(-w, w, wr + P.WALL, P.TUB_FRONT + 1, P.WELL_LIP_Z, TOP + 5)
    solid = solid + _post(*P.CORE_SCREWS[2])
    solid = solid - xcyl(P.DISC_R + 1.6 * P.RUN, P.DISC_X0 - P.RUN, P.DISC_X1 + P.RUN, P.AXLE_Y, P.AXLE_Z)
    solid = solid - _wire_ports()
    # lip that runs forward under the disc
    solid = solid + xy([(-14.0, P.TUB_FRONT - 1), (14.0, P.TUB_FRONT - 1), (P.LIP_X, P.LIP_Y), (-P.LIP_X, P.LIP_Y)],
                       P.TUB_Z0, P.TUB_Z0 + 2.0)
    return cut(solid, "tub")


def _battery_stops():
    """Low ribs that box the pack in sideways; the well wall and the core posts hold it fore and aft and the core closes the top."""
    x, y, _ = P.BATTERY
    hl, h = P.BATTERY_L / 2 + 0.1, P.FLOOR + 5.0
    return [box(x - hl - 1, x - hl, y - 6, y + 6, P.FLOOR - 0.1, h), box(x + hl, x + hl + 1, y - 6, y + 6, P.FLOOR - 0.1, h)]


def _wire_ports():
    """Openings for the phase leads (right bay) and the battery / motor leads through the well's rear wall."""
    w = P.WELL_X
    return (box(w - 1, w + P.WALL + 1, 13.0, 17.4, 15.0, TOP + 1)
            + box(10.6, 15.2, P.WELL_REAR - 1, P.WELL_REAR + P.WALL + 1, 15.0, TOP + 1))


def _lid_plan():
    """Right lid: outer edge follows the tub, inner edge the arm, then round the pod."""
    g = P.FIT
    ix = P.ARM_X1 + g
    return [(0.1, P.TUB_REAR), (P.TUB_REAR_HALF_W, P.TUB_REAR), (P.TUB_REAR_HALF_W, P.RELIEF_Y[0]), (P.TUB_HALF_W, P.RELIEF_Y[1]),
            (P.TUB_HALF_W, P.LID_FRONT), (P.POD_WALL_X1 + 0.8, P.LID_FRONT), (P.POD_WALL_X1 + 0.8, 14.0),
            (ix, 14.0), (ix, P.ARM_REAR - P.COVER_T - g), (0.1, P.ARM_REAR - P.COVER_T - g)]


def lid(sgn):
    s = xy(_lid_plan(), P.TUB_TOP, P.LID_TOP)
    # pad that presses the gearbox into its cradle
    s = s + box(28.0, 34.0, P.WHEEL_Y - 2, P.WHEEL_Y + 2, P.WHEEL_Z + P.MOTOR_HH + 0.2, P.TUB_TOP + 0.1)
    if sgn > 0:
        x, y, _ = P.SWITCH
        hl, hw = P.SWITCH_L / 2 + 0.4, P.SWITCH_W / 2 + 0.4
        s = s - box(x - hl, x + hl, y - hw, y + hw, 0, 50)
    return cut(side(s, sgn), "lid_r" if sgn > 0 else "lid_l")


def fork(sgn):
    """Corner module: front plate, side wrap, screw block, buttress and the fork itself, one print."""
    f = P.FORK_FACE
    solid = box(P.FORK_IN, P.FORK_SIDE, P.TUB_FRONT, f, P.FORK_Z0, P.FORK_Z1)
    solid += box(P.TUB_HALF_W, P.FORK_SIDE, P.FORK_SIDE_Y0, f, P.FORK_Z0, P.FORK_Z1)
    x, y = P.LID_FO
    solid += box(x - P.BOSS_R, P.TUB_HALF_W + 0.5, y - P.BOSS_R, P.TUB_FRONT + 0.5, TOP - P.INSERT_L - 1.2, TOP)
    # fork blade: side profile, tapered in plan, bowed underneath
    top = [(f - 0.5, 14.0), (32.0, 12.6), (39.0, 11.2), (48.0, 9.9), (58.0, 8.7), (P.FORK_TIP_Y, P.FORK_TIP_Z + P.FORK_TIP_T)]
    bot = [(P.FORK_TIP_Y, P.FORK_TIP_Z), (58.0, 6.5), (48.0, 7.2), (39.0, 7.6), (32.0, 7.6), (f - 0.5, P.FORK_Z0)]
    blade = yz(top + bot, P.FORK_X - P.FORK_W / 2, P.FORK_X + P.FORK_W / 2)
    # root flares inward, buttress runs up the front plate
    flare = xy([(24.0, f - 0.5), (P.FORK_X, f - 0.5), (P.FORK_X, 42.0), (P.FORK_X - P.FORK_W / 2, 42.0),
                (P.FORK_X - P.FORK_W / 2 - 0.8, 36.5), (28.4, 32.0)], 0, 30)
    root = yz(top + bot, 20, P.FORK_X) & flare
    rib = yz([(f - 0.5, 20.6), (31.0, 17.2), (35.0, 12.0), (39.0, 9.0), (f - 0.5, 9.0)], P.FORK_X - 1.4, P.FORK_X + 1.4)
    rib2 = yz([(f - 0.5, 18.6), (31.0, 14.6), (34.0, 9.0), (f - 0.5, 9.0)], 28.0, 30.4)
    solid = solid + blade + root + rib + rib2
    return cut(side(solid, sgn), "fork_r" if sgn > 0 else "fork_l")


def guard(sgn):
    """Outboard wheel guard: a hollow arm screwed to the tub wall that carries the round cover plate."""
    y1, yk, z0, z1 = P.GUARD_FRONT, P.GUARD_KNEE, P.GUARD_Z0, P.GUARD_Z1
    x0, x1 = P.GUARD_X0, P.GUARD_X1
    plan = [(P.TUB_HALF_W, y1), (P.TUB_HALF_W + 1.6, y1), (x1, yk + 1.0), (x1, -8.0), (x0, -8.0), (x0, P.RELIEF_Y[1]),
            (P.TUB_HALF_W, P.RELIEF_Y[1])]
    arm = xy(plan, z0, z1)
    arm -= yz([(-20, z1 + 0.1), (-20, z1 - 1.0), (-2, z1 - 1.0), (y1 - 1, z1 - 4.4), (y1 + 1, z1 - 4.8), (y1 + 1, z1 + .1)],
              0, 100) & xy([(p[0], p[1]) for p in plan], z1 - 6, z1 + 1)
    cover = hull_yz([(P.GUARD_Y, P.GUARD_Z, P.GUARD_R), (yk, z0 + 3.0, 3.0), (yk, z1 - 4.4, 3.0)], x0, x1)
    foot = yz([(-13.0, 3.2), (-6.0, 3.2), (-2.0, z0 + 0.5), (-14, z0 + 4)], x0, x1)
    return cut(side(arm + cover + foot, sgn), "guard_r" if sgn > 0 else "guard_l")
