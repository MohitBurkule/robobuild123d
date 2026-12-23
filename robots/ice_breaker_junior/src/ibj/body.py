"""Printed body: tub, lids, fork modules and the wheel guards."""
import build123d as bd

from . import params as P
from .screws import cut
from .shapes import box, footed, hull_yz, side, xcyl, xy, yz, zcyl

TOP = P.TUB_TOP


def _outline(inset=0.0):
    """Tub plan: full width in front, relieved beside the wheels, tapered to the rear edge."""
    f, r, i = P.TUB_HALF_W, P.TUB_REAR_HALF_W, inset
    c = P.CORNER
    half = [(f - i - c, P.TUB_FRONT - i), (f - i, P.TUB_FRONT - i - c), (f - i, P.RELIEF_Y[1]), (r - i, P.RELIEF_Y[0]), (r - i, P.TUB_REAR + i)]
    return half + [(-x, y) for x, y in reversed(half)]


def _cavity():
    """Inside of the tub, with a 45 degree gusset all round the floor."""
    z = P.FLOOR + P.SOFT_R
    rings = [bd.Pos(0, 0, h) * bd.make_face(bd.Polyline(*_outline(i), close=True)) for h, i in ((P.FLOOR, P.WALL + P.SOFT_R), (z, P.WALL))]
    return xy(_outline(P.WALL), z, TOP + 1) + bd.loft(rings)


def _post(x, y, z0=P.FLOOR - P.BITE):
    return zcyl(P.BOSS_R, z0, TOP, x, y)


def _corbel(x, y, wall_x, drop=P.RO_DROP):
    """Lid post that grows out of the side wall at 45 degrees instead of standing on the floor."""
    s = 1 if x > 0 else -1
    post = _post(x, y, TOP - drop) + box(x, s * wall_x, y - P.BOSS_R, y + P.BOSS_R, TOP - drop, TOP)
    reach = abs(wall_x) - abs(x) + P.BOSS_R
    wedge = bd.extrude(bd.Plane.XZ.offset(-(y + P.BOSS_R)) * bd.make_face(bd.Polyline(
        (s * wall_x, TOP - drop), (s * (wall_x - reach), TOP - drop), (s * wall_x, TOP - drop - reach), close=True)),
        2 * P.BOSS_R)
    keep = zcyl(P.BOSS_R, TOP - drop - reach, TOP, x, y) + box(x, s * wall_x, y - P.BOSS_R, y + P.BOSS_R, 0, TOP)
    return post + (wedge & keep)


def _hanger(x, y):
    """Rear core post: it hangs over the battery lead on a 45 degree beam from the lid post behind it."""
    s, yr, zb = (1 if x > 0 else -1), P.LID_RI[1], TOP - P.HANG_DROP
    foot = zb - (y + P.BOSS_R - yr)
    beam = yz([(yr, foot), (y + P.BOSS_R, zb), (y + P.BOSS_R, TOP), (yr, TOP)], s * P.BOSS_R, s * (P.BOSS_R + P.HANG_W))
    keep = box(x - P.BOSS_R, x + P.BOSS_R, y - P.BOSS_R, y + P.BOSS_R, 0, TOP) + box(0, s * P.FAR, yr, y, 0, P.FAR)
    return (beam & keep) + box(0, x + s * P.BOSS_R, y - P.BOSS_R, y + P.BOSS_R, zb, TOP)


def tub():
    shell = xy(_outline(), P.TUB_Z0, TOP) - _cavity()
    inner = xy(_outline(P.SKIN), P.TUB_Z0, TOP)
    add = []
    w, wr = P.WELL_X, P.WELL_REAR
    add.append(box(-w - P.WALL, w + P.WALL, wr, wr + P.WALL, P.FLOOR - P.BITE, TOP))
    for s in (1, -1):
        add.append(box(s * w, s * (w + P.WALL), wr, P.TUB_FRONT, P.FLOOR - P.BITE, TOP))
        # motor cradle: floor pads and the two cheeks that hold the gearbox fore and aft
        y0, y1 = P.WHEEL_Y - P.MOTOR_HW - P.FIT, P.WHEEL_Y + P.MOTOR_HW + P.FIT
        zb = P.WHEEL_Z - P.MOTOR_HH - P.BITE
        xi = P.MOTOR_WALL_X - P.CRADLE_L
        add.append(box(s * xi, s * P.MOTOR_WALL_X, y0, y1, P.FLOOR - P.BITE, zb))
        add.append(box(s * (P.MOTOR_WALL_X - P.CHEEK_L), s * P.MOTOR_WALL_X, y1, y1 + P.WALL, P.FLOOR - P.BITE,
                       P.WHEEL_Z + P.CHEEK_UP))
        # floor stop behind the can, low enough to clear the solder tabs
        add.append(box(s * (P.MOTOR_REAR_X - P.STOP_T), s * P.MOTOR_REAR_X, P.WHEEL_Y - P.STOP_HW, P.WHEEL_Y + P.STOP_HW,
                       P.FLOOR - P.BITE, P.STOP_Z))
        x, y = P.LID_RO
        add.append(_corbel(s * x, y, P.TUB_REAR_HALF_W - P.SKIN))
        x, y = P.LID_RI
        add.append(box(s * P.BOSS_R, s * (x + P.BOSS_R), P.TUB_REAR, y + P.BOSS_R, P.FLOOR - P.BITE, TOP))
        x, y = P.LID_FI
        add.append(box(s * (x - P.BOSS_R), s * (x + P.BOSS_R), y - P.BOSS_R, P.TUB_FRONT, P.FLOOR - P.BITE, TOP))
        # insert bosses in the walls
        y, z = P.SS_SCREW
        add.append(footed(s * (P.TUB_HALF_W - P.WALL + P.BITE), s * (P.TUB_HALF_W - P.INSERT_L - P.INSERT_BACK), y - P.BOSS_R, y + P.BOSS_R, P.FLOOR - P.BITE,
                          z + P.BOSS_R, P.FOOT, "+x" if s > 0 else "-x", "-z"))
        x, z = P.FS_SCREW
        add.append(footed(s * x - P.BOSS_R, s * x + P.BOSS_R, P.TUB_FRONT - P.INSERT_L - P.INSERT_BACK, P.TUB_FRONT - P.WALL + P.BITE, z - P.BOSS_R, P.FAR,
                          P.FOOT, "+y"))
        ys, zs = zip(*P.GUARD_SCREWS)
        add.append(box(s * (P.TUB_HALF_W - P.SKIN), s * (P.TUB_HALF_W - P.PAD_DEEP), min(ys) - P.BOSS_R, max(ys) + P.BOSS_R,
                       P.FLOOR - P.BITE, max(zs) + P.BOSS_R))
    for x, y in P.CORE_SCREWS[:2]:
        add.append(_hanger(x, y))
    add += _battery_stops()
    x, y, _ = P.SWITCH
    y += P.SWITCH_W / 2 + P.BITE
    add.append(box(w, P.TUB_HALF_W, y, y + P.WALL, P.SHELF_Z, TOP))      # rib the switch is glued to
    body = inner
    solid = shell
    for a in add:
        solid = solid + (a & body)
    # wall the gearboxes bear on (the shell is thinner than that beside the wheels)
    for s in (1, -1):
        solid = solid + box(s * P.MOTOR_WALL_X, s * P.TUB_REAR_HALF_W, P.TUB_REAR + P.SKIN, P.RELIEF_Y[0], P.TUB_Z0, TOP)
        solid = solid - xcyl(P.RELIEF_HOLE_R, s * (P.MOTOR_WALL_X - 1), s * P.FAR, P.WHEEL_Y, P.WHEEL_Z)
        # open to the top: the gearmotor drops in with its shaft on
        solid = solid - box(s * (P.MOTOR_WALL_X - 1), s * P.FAR, P.WHEEL_Y - P.RELIEF_HOLE_R, P.WHEEL_Y + P.RELIEF_HOLE_R,
                            P.WHEEL_Z, P.FAR)
        # the corner under the lid's front screw belongs to the fork module
        solid = solid - side(_corner_pocket(), s)
    # weapon well: open front, the disc's own trench, the core's front screw post
    solid = solid - box(-w, w, wr + P.WALL, P.TUB_FRONT + 1, P.WELL_LIP_Z, P.FAR)
    x, y = P.CORE_SCREWS[2]
    solid = solid + box(x - P.BOSS_R, x + P.BOSS_R, wr, y + P.BOSS_R, P.FLOOR - P.BITE, TOP)
    solid = solid - xcyl(P.DISC_R + P.TRENCH_RUN, P.DISC_X0 - P.DISC_RUN, P.DISC_X1 + P.DISC_RUN, P.AXLE_Y, P.AXLE_Z)
    solid = solid - _wire_ports()
    # lip that runs forward under the disc
    solid = solid + xy([(-P.LIP_ROOT, P.TUB_FRONT - 1), (P.LIP_ROOT, P.TUB_FRONT - 1), (P.LIP_X, P.LIP_Y), (-P.LIP_X, P.LIP_Y)],
                       P.TUB_Z0, P.TUB_Z0 + P.LIP_T)
    keep = None
    for s in (1, -1):
        motor = box(s * P.MOTOR_REAR_X, s * P.MOTOR_WALL_X, P.WHEEL_Y - P.MOTOR_HW, P.WHEEL_Y + P.MOTOR_HW,
                    P.WHEEL_Z - P.MOTOR_HH, P.WHEEL_Z + P.MOTOR_HH)
        keep = motor if keep is None else keep + motor
    return cut(solid, "tub", keep)


def _battery_stops():
    """Low ribs that box the pack in sideways; the well wall and the core posts hold it fore and aft and the core closes the top."""
    x, y, _ = P.BATTERY
    hl, h, w = P.BATTERY_L / 2 + P.BITE, P.FLOOR + P.BAT_RIB_H, P.BAT_RIB_HW
    return [box(x + s * hl, x + s * (hl + P.BAT_RIB_T), y - w, y + w, P.FLOOR - P.BITE, h) for s in (1, -1)]


def _wire_ports():
    """Openings for the phase leads (right bay) and the battery / motor leads through the well's rear wall."""
    w, r, z = P.WELL_X, P.WELL_REAR, P.SHELF_Z
    return box(w - 1, w + P.WALL + 1, *P.PHASE_PORT_Y, *P.PHASE_PORT_Z) + box(*P.LEAD_PORT_X, r - 1, r + P.WALL + 1, z, TOP + 1)


def _lid_plan():
    """Right lid: outer edge follows the tub, inner edge the arm, then round the pod."""
    g, c, px, py = P.FIT, P.BITE, P.POD_WALL_X1 + P.LID_NOTCH, P.LID_POD_Y
    ix = P.ARM_X1 + g
    return [(c, P.TUB_REAR), (P.TUB_REAR_HALF_W, P.TUB_REAR), (P.TUB_REAR_HALF_W, P.RELIEF_Y[0]), (P.TUB_HALF_W, P.RELIEF_Y[1]),
            (P.TUB_HALF_W, P.LID_FRONT), (px, P.LID_FRONT), (px, py),
            (ix, py), (ix, P.ARM_REAR - P.COVER_T - g), (c, P.ARM_REAR - P.COVER_T - g)]


def lid(sgn):
    s = xy(_lid_plan(), P.TUB_TOP, P.LID_TOP)
    # pad that presses the gearbox into its cradle
    s = s - box(*P.GROOVE_X, *P.GROOVE_Y, 0, P.TUB_TOP + P.GROOVE_D)
    s = s + box(*P.PAD_X, P.WHEEL_Y - P.PAD_HW, P.WHEEL_Y + P.PAD_HW, P.WHEEL_Z + P.MOTOR_HH + P.FIT, P.TUB_TOP + P.BITE)
    if sgn > 0:
        x, y, _ = P.SWITCH
        hl, hw = P.SWITCH_L / 2 + P.SLOT_FIT, P.SWITCH_W / 2 + P.SLOT_FIT
        s = s - box(x - hl, x + hl, y - hw, y + hw, 0, P.FAR)
    keep = box(-P.FAR, P.ARM_X1 + P.FIT, -P.FAR, P.FAR, 0, P.FAR) + box(-P.FAR, P.FAR, P.LID_RI[1] - P.BOSS_R, P.FAR, 0, P.TUB_TOP)
    return cut(side(s, sgn), "lid_r" if sgn > 0 else "lid_l", side(keep, sgn))


def _corner_pocket():
    """Room in the tub's front corner for the screw block of the fork module."""
    x, y = P.LID_FO
    x0, y0, z0, f, c = x - P.BOSS_R - P.FIT, y - P.BOSS_R - P.FIT, TOP - P.INSERT_L - P.INSERT_BACK - P.FIT, P.TUB_FRONT, P.CORNER
    room = box(x0, P.FAR, y0, P.FAR, z0, P.FAR)
    # its mouth is chamfered: the module's inside corners are filled there
    room += xy([(x0 - c, f), (x0, f - c), (x0 + 1, f - c), (x0 + 1, f + 1), (x0 - c, f + 1)], z0, P.FAR)
    room += yz([(f, z0 - c), (f - c, z0), (f - c, z0 + 1), (f + 1, z0 + 1), (f + 1, z0 - c)], x0 - c, P.FAR)
    w = P.TUB_HALF_W
    room += xy([(w, y0 - c), (w - c, y0), (w - c, y0 + 1), (w + 1, y0 + 1), (w + 1, y0 - c)], z0 - c, P.FAR)
    return room + bd.extrude(bd.Plane.XZ.offset(-P.FAR) * bd.make_face(bd.Polyline(
        (w, z0 - c), (w - c, z0), (w - c, z0 + 1), (w + 1, z0 + 1), (w + 1, z0 - c), close=True)), P.FAR - y0)


def _tub_corner():
    return xy(_outline(), P.TUB_Z0, TOP) - _corner_pocket()


def _fork_body():
    """Corner module: front plate, side wrap, screw block, buttress and the fork itself, one print."""
    f = P.FORK_FACE
    solid = box(P.FORK_IN, P.FORK_SIDE, P.TUB_FRONT, f, P.FORK_Z0, P.FORK_Z1)
    solid += box(P.TUB_HALF_W, P.FORK_SIDE, P.FORK_SIDE_Y0, f, P.FORK_Z0, P.FORK_Z1)
    x, y = P.LID_FO
    block = box(x - P.BOSS_R, P.TUB_HALF_W + P.CORNER, y - P.BOSS_R, P.TUB_FRONT + P.CORNER, TOP - P.INSERT_L - P.INSERT_BACK,
                TOP + P.CORNER)
    solid += bd.chamfer(block.edges(), P.CORNER) & box(0, P.FORK_SIDE, 0, f, 0, TOP)
    # param: organic traced from the photos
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
    # param: end
    solid = solid + blade + root + rib + rib2
    return solid


def fork(sgn):
    return cut(side(_fork_body(), sgn), "fork_r" if sgn > 0 else "fork_l", side(_tub_corner(), sgn))


def guard(sgn):
    """Outboard wheel guard: a hollow arm screwed to the tub wall that carries the round cover plate."""
    # param: organic traced from the photos
    y1, yk, z0, z1 = P.GUARD_FRONT, P.GUARD_KNEE, P.GUARD_Z0, P.GUARD_Z1
    x0, x1 = P.GUARD_X0, P.GUARD_X1
    plan = [(P.TUB_HALF_W, y1), (P.TUB_HALF_W + P.GUARD_FOOT, y1), (x1, yk + 1.0), (x1, -8.0), (x0, -8.0), (x0, P.RELIEF_Y[1]),
            (P.TUB_HALF_W, P.RELIEF_Y[1])]
    arm = xy(plan, z0, z1)
    arm -= yz([(-20, z1 + 0.1), (-20, z1 - 1.0), (-2, z1 - 1.0), (y1 - 1, z1 - 4.4), (y1 + 1, z1 - 4.8), (y1 + 1, z1 + .1)],
              0, 100) & xy([(p[0], p[1]) for p in plan], z1 - 6, z1 + 1)
    cover = hull_yz([(P.GUARD_Y, P.GUARD_Z, P.GUARD_R), (yk - 2.0, z0 + 3.0, 3.0), (yk - 2.0, z1 - 4.4, 3.0)], x0, x1)
    foot = yz([(-13.0, 3.2), (-6.0, 3.2), (-2.0, z0 + 0.5), (-14, z0 + 4)], x0, x1)
    # param: end
    collars = [xcyl(P.COLLAR_R, P.TUB_HALF_W, P.guard_face(y), y, z) for y, z in P.GUARD_SCREWS]
    return cut(side(arm + cover + foot + collars, sgn), "guard_r" if sgn > 0 else "guard_l",
               side(box(0, P.TUB_HALF_W, -P.FAR, P.FAR, 0, P.FAR) + xcyl(P.WHEEL_R + P.RUN, 0, x0, P.WHEEL_Y, P.WHEEL_Z), sgn))
