"""Printed body: tub, lids, fork modules and the wheel guards."""
import math

import build123d as bd

from . import params as P
from .screws import cut
from .shapes import MIN, box, hull_yz, side, xcyl, xy, yz, zcyl

TOP = P.TUB_TOP


def _outline(inset=0.0):
    """Tub plan: full width in front, relieved beside the wheels, tapered to the rear edge."""
    f, r, i = P.TUB_HALF_W, P.TUB_REAR_HALF_W, inset
    c = P.CORNER
    half = [(f - i - c, P.TUB_FRONT - i), (f - i, P.TUB_FRONT - i - c), (f - i, P.RELIEF_Y[1]), (r - i, P.RELIEF_Y[0]), (r - i, P.TUB_REAR + i)]
    return half + [(-x, y) for x, y in reversed(half)]


def _cavity():
    return xy(_outline(P.WALL), P.FLOOR, TOP + 1)


def _post(x, y, z0=P.FLOOR - P.BITE):
    return zcyl(P.BOSS_R, z0, TOP, x, y)


def _corbel(x, y, wall_x, drop=P.RO_DROP):
    """Lid post that grows out of the side wall at 45 degrees instead of standing on the floor."""
    s = 1 if x > 0 else -1
    xi, z = x - s * P.BOSS_R, TOP - drop
    return bd.extrude(bd.Plane.XZ.offset(-(y + P.BOSS_R)) * bd.make_face(bd.Polyline(
        (s * wall_x, TOP), (xi, TOP), (xi, z), (s * wall_x, z - abs(s * wall_x - xi)), close=True)), 2 * P.BOSS_R)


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
    add.append(box(-w - P.WALL, w + P.WALL, wr, wr + P.WELL_BACK_T, P.FLOOR - P.BITE, TOP))
    for s in (1, -1):
        add.append(box(s * w, s * (w + P.WALL), wr, P.TUB_FRONT, P.FLOOR - P.BITE, TOP))
        # motor cradle: floor pads and the two cheeks that hold the gearbox fore and aft
        y0, y1 = P.WHEEL_Y - P.MOTOR_HW - P.FIT, P.WHEEL_Y + P.MOTOR_HW + P.FIT
        zb = P.WHEEL_Z - P.MOTOR_HH - P.BITE
        xi = P.MOTOR_WALL_X - P.CRADLE_L
        add.append(box(s * xi, s * P.MOTOR_WALL_X, y0, y1, P.FLOOR - P.BITE, zb))
        add.append(box(s * (P.LID_RO[0] - P.BOSS_R), s * P.MOTOR_WALL_X, y1, y1 + P.WALL, P.FLOOR - P.BITE,
                       TOP))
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
        y, z = P.SS_SCREW      # full height: it is the inner wall of the corner pocket too
        xi = P.LID_FO[0] - P.BOSS_R - P.FIT - P.CORNER - P.POCKET_WALL
        add.append(box(s * (P.TUB_HALF_W - P.WALL + P.BITE), s * xi, y - P.BOSS_R, P.TUB_FRONT, P.FLOOR - P.BITE, TOP))
        x, z = P.FS_SCREW
        add.append(box(s * x - P.BOSS_R, s * x + P.BOSS_R, P.LID_FI[1] - P.BOSS_R, P.TUB_FRONT - P.WALL + P.BITE, z - P.BOSS_R, P.FAR))
        ys, zs = zip(*P.GUARD_SCREWS)
        add.append(box(s * (P.TUB_HALF_W - P.SKIN), s * (P.TUB_HALF_W - P.PAD_DEEP), P.PAD_REAR, P.PAD_FRONT,
                       P.FLOOR - P.BITE, TOP))
    for x, y in P.CORE_SCREWS[:2]:
        add.append(_hanger(x, y))
    add += _battery_stops()
    y1, yw = P.LID_FI[1] - P.BOSS_R + P.BITE, w + P.WALL
    add.append(box(yw - P.BITE, yw + P.SWITCH_PAD, wr, y1, P.FLOOR - P.BITE, TOP))
    body = inner
    solid = shell
    for a in add:
        solid = solid + (a & body)
    room = xy(_outline(), P.TUB_Z0, TOP) - _tub_corner()
    # wall the gearboxes bear on (the shell is thinner than that beside the wheels)
    for s in (1, -1):
        solid = solid + box(s * P.MOTOR_WALL_X, s * P.TUB_REAR_HALF_W, P.TUB_REAR + P.SKIN, P.RELIEF_Y[0], P.TUB_Z0, TOP)
        solid = solid - xcyl(P.RELIEF_HOLE_R, s * (P.MOTOR_WALL_X - 1), s * P.FAR, P.WHEEL_Y, P.WHEEL_Z)
        # open to the top: the gearmotor drops in with its shaft on
        solid = solid - box(s * (P.MOTOR_WALL_X - 1), s * P.FAR, P.WHEEL_Y - P.RELIEF_HOLE_R, P.WHEEL_Y + P.RELIEF_HOLE_R,
                            P.WHEEL_Z, P.FAR)
        # the corner under the lid's front screw belongs to the fork module
        solid = solid - side(room, s)
    # weapon well: open front, the disc's own trench, the core's front screw post
    solid = solid - box(-w, w, wr + P.WELL_BACK_T, P.TUB_FRONT + 1, P.WELL_LIP_Z, P.FAR)
    x, y = P.CORE_SCREWS[2]
    solid = solid + box(x - P.BOSS_R, x + P.BOSS_R, wr, y + P.BOSS_R, P.FLOOR - P.BITE, TOP)
    solid = solid - xcyl(P.DISC_R + P.TRENCH_RUN, P.DISC_X0 - P.DISC_RUN, P.DISC_X1 + P.DISC_RUN, P.AXLE_Y, P.AXLE_Z)
    solid = solid - _wire_ports()
    # lip that runs forward under the disc
    solid = solid + xy([(-P.LIP_ROOT, P.TUB_FRONT - 1), (P.LIP_ROOT, P.TUB_FRONT - 1), (P.LIP_X, P.LIP_Y), (-P.LIP_X, P.LIP_Y)],
                       P.TUB_Z0, P.TUB_Z0 + P.LIP_T)
    keep = None
    for s in (1, -1):
        # round relief in the corner by the lid post, where the square gearbox leaves no room for a fillet
        d = P.SOFT_R / 2
        solid = solid - zcyl(P.SOFT_R + P.BITE, P.WHEEL_Z - P.MOTOR_HH - P.BITE, P.FAR, s * (P.MOTOR_WALL_X - d), P.WHEEL_Y + P.MOTOR_HW + P.FIT - d)
        motor = box(s * P.MOTOR_REAR_X, s * P.MOTOR_WALL_X, P.WHEEL_Y - P.MOTOR_HW, P.WHEEL_Y + P.MOTOR_HW,
                    P.WHEEL_Z - P.MOTOR_HH, P.WHEEL_Z + P.MOTOR_HH)
        keep = motor if keep is None else keep + motor
    slot = [(ex, wr + P.SLOT_BACK, z) for ex in (P.DISC_X0 - P.DISC_RUN, P.DISC_X1 + P.DISC_RUN) for z in (TOP, P.SHELF_Z)]
    return cut(solid, "tub", keep, slot)


def _battery_stops():
    """Low ribs that box the pack in sideways; the well wall and the core posts hold it fore and aft and the core closes the top."""
    x, y, _ = P.BATTERY
    hl, h, w = P.BATTERY_L / 2 + P.BITE, P.FLOOR + P.BAT_RIB_H, P.BAT_RIB_HW
    pads = [box(x + s * (hl - P.WALL), x + s * hl, y - w, y + w, P.FLOOR - P.BITE, P.FLOOR + P.BAT_PAD) for s in (1, -1)]
    return pads + [box(x + s * hl, x + s * (hl + P.BAT_RIB_T), y - w, y + w, P.FLOOR - P.BITE, h) for s in (1, -1)]


def _wire_ports():
    """Openings for the phase leads (right bay) and the battery / motor leads through the well's rear wall."""
    w, r, z = P.WELL_X, P.WELL_REAR, P.SHELF_Z
    return box(w - 1, w + P.WALL + P.SWITCH_PAD + 1, *P.PHASE_PORT_Y, *P.PHASE_PORT_Z) + box(*P.LEAD_PORT_X, r - 1, r + P.WALL + 1, z, TOP + 1)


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
    s = s - box(*P.LID_POCKET_X, *P.LID_POCKET_Y, 0, P.TUB_TOP + P.GROOVE_D)      # lighter over the ESC bay
    s = s + box(*P.PAD_X, P.WHEEL_Y - P.PAD_HW, P.WHEEL_Y + P.PAD_HW, P.WHEEL_Z + P.MOTOR_HH + P.FIT, P.TUB_TOP + P.BITE)
    if sgn > 0:
        x, y, _ = P.SWITCH
        hl, hw = P.SWITCH_W / 2 + P.SLOT_FIT, P.SWITCH_L / 2 + P.SLOT_FIT
        s = s - box(x - hl, x + hl, y - hw, y + hw, 0, P.FAR)
    keep = box(-P.FAR, P.ARM_X1 + P.FIT, -P.FAR, P.FAR, 0, P.FAR) + box(-P.FAR, P.FAR, P.LID_RI[1] - P.BOSS_R, P.FAR, 0, P.TUB_TOP)
    return cut(side(s, sgn), "lid_r" if sgn > 0 else "lid_l", side(keep, sgn))


def _corner_pocket():
    """Room in the tub's front corner for the screw block of the fork module."""
    x, y = P.LID_FO
    x0, y0, z0 = x - P.BOSS_R - P.FIT, y - P.BOSS_R - P.FIT, TOP - P.INSERT_L - P.INSERT_BACK - P.FIT
    room = box(x0, P.FAR, y0, P.FAR, z0, P.FAR)
    inner = [e for e in room.edges() if sum(abs(a - b) < P.BITE for a, b in zip(e @ 0.5, (x0, y0, z0))) == 2]
    return bd.fillet(inner, P.SOFT_R)      # the module's block is chamfered to match


def _tub_corner():
    """The tub's outside with the pocket cut in; the pocket's mouth is chamfered, the fork module's inside corners are filled there."""
    solid = (xy(_outline(), P.TUB_Z0, TOP) - _corner_pocket()).solids()[0]
    x, y = P.LID_FO
    x0, y0, z0 = x - P.BOSS_R - P.FIT, y - P.BOSS_R - P.FIT, TOP - P.INSERT_L - P.INSERT_BACK - P.FIT
    near = lambda a, b: abs(a - b) < P.BITE / 2  # noqa: E731
    inside = lambda c: x0 - P.BITE < c.X and y0 - P.BITE < c.Y and z0 - P.BITE < c.Z < TOP - P.BITE  # noqa: E731
    front = lambda c: near(c.Y, P.TUB_FRONT) and (c.X < x0 + 2 * P.CORNER or c.Z < z0 + P.BITE)  # noqa: E731
    flank = lambda c: near(c.X, P.TUB_HALF_W) and (c.Y < y0 + 2 * P.CORNER or c.Z < z0 + P.BITE)  # noqa: E731
    for on in (front, flank):
        solid = solid.chamfer(P.CORNER, None, [e for e in solid.edges() if inside(e @ 0.5) and on(e @ 0.5)])
    return solid


def _fork_body():
    """Corner module: front plate, side wrap, screw block and the flare at the fork's root, one print. The fork bolts on."""
    f = P.FORK_FACE - P.FLANGE_T
    solid = box(P.FORK_IN, P.FORK_SIDE, P.TUB_FRONT, f, P.FORK_Z0, P.FORK_Z1)
    solid += box(P.TUB_HALF_W, P.FORK_SIDE, P.FORK_SIDE_Y0, f, P.FORK_Z0, P.FORK_Z1)
    x, y = P.LID_FO
    block = box(x - P.BOSS_R, P.TUB_HALF_W + P.CORNER, y - P.BOSS_R, P.TUB_FRONT + P.CORNER, TOP - P.INSERT_L - P.INSERT_BACK,
                TOP + P.CORNER)
    solid += bd.chamfer(block.edges(), P.CORNER) & box(0, P.FORK_SIDE, 0, f, 0, TOP)
    # inner flare at the fork's root, as in the photos; the metal blade stands beside it, its flange passes above
    # param: organic traced from the photos
    flare = [(22.4, f - 0.5), (29.5, f - 0.5), (29.5, 35.6), (27.8, 35.6), (26.4, 31.0)]
    # param: end
    return solid + xy(flare, P.FORK_Z0, P.FLARE_TOP)


def fork(sgn):
    return cut(side(_fork_body(), sgn), "fork_r" if sgn > 0 else "fork_l", side(_tub_corner(), sgn))


def _tine_outline():
    """Side profile of the metal fork: the photo's top line, as thick as a 300 N hit on the tip asks for."""
    f, back = P.FORK_FACE, P.FORK_FACE - P.FLANGE_T
    # param: organic traced from the photos
    top = [(P.FORK_TIP_Y, P.FORK_TIP_Z + P.FORK_TIP_T), (58.0, 8.7), (48.0, 9.9), (39.0, 11.2), (34.0, 12.2)]
    # param: end
    need = lambda y: math.sqrt(6 * P.HIT_N * (P.FORK_TIP_Y - y) / (P.FORK_W * P.TINE_MPA))  # noqa: E731
    y1 = f + P.TINE_TAB
    foot = P.TINE_SCREWS[0][1] - P.TINE_EDGE
    low = [(y, min(foot, z - max(P.FORK_TIP_T, need(y)))) for y, z in reversed(top[1:])]      # never notched upwards
    crown = bd.Spline(*top, (y1, top[-1][1] + P.TINE_TAB / 2))
    edge = [crown @ 1, (y1, P.TINE_TOP - P.TINE_TAB / 2), (f, P.TINE_TOP), (back, P.TINE_TOP), (back, foot)] + low + [
        (P.FORK_TIP_Y, P.FORK_TIP_Z), crown @ 0]
    return bd.make_face(bd.Wire([crown, *bd.Polyline(*edge).edges()]))


def _tine_body():
    """Titanium fork, milled: a blade on edge with a flange over the corner module's front plate. The module's front screw
    clamps the flange to the tub, two screws from behind the plate hold the root."""
    f, w = P.FORK_FACE, P.FORK_W / 2
    s = bd.extrude(bd.Plane.YZ.offset(P.FORK_X - w) * _tine_outline(), 2 * w)
    x, z = P.FS_SCREW
    pts = [(x - P.FLANGE_R, z - P.FLANGE_R / 2), (P.FORK_X - w + P.BITE, P.FLANGE_Z0), (P.FORK_X - w + P.BITE, P.TINE_TOP),
           (x + P.FLANGE_R / 2, z + P.FLANGE_R), (x - P.FLANGE_R / 2, z + P.FLANGE_R), (x - P.FLANGE_R, z + P.FLANGE_R / 2)]
    s += bd.extrude(bd.Plane.XZ.offset(-f) * bd.make_face(bd.Polyline(*pts, close=True)), P.FLANGE_T)
    return s


def tine(sgn):
    f, w, z = P.FORK_FACE, P.FORK_W / 2, P.FS_SCREW[1]
    root = [(sgn * (P.FORK_X - w), f, z), (sgn * P.FORK_X, f + P.TINE_TAB, P.TINE_TOP - P.TINE_TAB)]
    return cut(side(_tine_body(), sgn), "tine_r" if sgn > 0 else "tine_l", side(_fork_body(), sgn), root)


def _collar(y, zs):
    """Flat rim round guard screw bores at height(s) `zs`, with a 45 degree skirt on the arm's sloping face."""
    x = P.guard_face(y)
    down = bd.Vector(P.guard_face(y + 1) - x, 1, 0).normalized()
    n = down.cross(bd.Vector(0, 0, 1)).normalized()

    def ring(h, grow):      # the rim's own section `h` above the sloping face
        plane = bd.Plane(bd.Vector(x + h / n.X, y, 0), x_dir=down, z_dir=n)
        sk = bd.Sketch() + [bd.Pos(0, z) * bd.Ellipse(P.COLLAR_R / n.X + grow, P.COLLAR_R + grow) for z in zs]
        return plane * (bd.make_hull(sk.edges()) if len(zs) > 1 else sk)

    skirt = bd.loft([ring(-P.BITE, P.SOFT_R + P.BITE), ring(P.SOFT_R, 0)])
    stem = bd.Rot(0, 90, 0) * bd.extrude(bd.make_hull((bd.Sketch() + [bd.Pos(-z, y) * bd.Circle(P.COLLAR_R) for z in zs]).edges()), x)
    return (skirt + stem) & box(P.TUB_HALF_W, x, P.RELIEF_Y[1], P.GUARD_FRONT, P.GUARD_Z0, P.GUARD_Z1)


def guard(sgn):
    """Outboard wheel guard: a hollow arm screwed to the tub wall that carries the round cover plate."""
    # param: organic traced from the photos
    y1, yk, z0, z1 = P.GUARD_FRONT, P.GUARD_KNEE, P.GUARD_Z0, P.GUARD_Z1
    x0, x1 = P.GUARD_X0, P.GUARD_X1
    plan = [(P.TUB_HALF_W, y1), (P.TUB_HALF_W + P.GUARD_FOOT, y1), (x1, yk + 1.0), (x1, -8.0), (x0, -8.0), (x0, P.RELIEF_Y[1]),
            (P.TUB_HALF_W, P.RELIEF_Y[1])]
    arm = xy(plan, z0, z1)
    slope = yz([(-20, z1 + 0.1), (-20, z1 - 1.0), (-2, z1 - 1.0), (4.6, z1 - 1.5), (y1 - 1, z1 - 4.4), (y1 + 1, z1 - 5.1), (y1 + 1, z1 + .1)], 0, 100)
    arm -= slope & xy([(p[0], p[1]) for p in plan], z1 - 6, z1 + 1)
    cover = hull_yz([(P.GUARD_Y, P.GUARD_Z, P.GUARD_R), (yk - 2.0, z0 + 3.0, 3.0), (yk - 2.0, z1 - 4.4, 3.0)], x0, x1)
    foot = yz([(-13.0, 3.2), (-6.0, 3.2), (-2.0, z0 + 0.5), (-14, z0 + 4)], x0, x1)
    # param: end
    collars = [_collar(yc, [z for y, z in P.GUARD_SCREWS if y == yc]) - slope for yc in sorted({y for y, _ in P.GUARD_SCREWS})]
    ye = y1 - (x0 + P.GUARD_T / 2 - P.TUB_HALF_W - P.GUARD_FOOT) * (y1 - yk - 1.0) / (x1 - P.TUB_HALF_W - P.GUARD_FOOT)
    cover = cover & xy([(P.TUB_HALF_W, y1), (P.TUB_HALF_W + P.GUARD_FOOT, y1), (x1, yk + 1.0), (x1, -P.FAR), (P.TUB_HALF_W, -P.FAR)], 0, P.FAR) & box(0, P.FAR, -P.FAR, ye, 0, P.FAR)      # blunt front edge
    return cut(side(arm + cover + foot + collars, sgn), "guard_r" if sgn > 0 else "guard_l",
               side(box(0, P.TUB_HALF_W, -P.FAR, P.FAR, 0, P.FAR) + xcyl(P.WHEEL_R + P.RUN, 0, x0, P.WHEEL_Y, P.WHEEL_Z), sgn))
