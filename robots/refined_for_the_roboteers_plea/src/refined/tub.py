"""The black tub and its slotted top plate: robot.cad.chassis lays out the box, its pockets, motor seats and hold-down ribs;
this robot's own solids are the gear cheeks, the screw bosses outside the wall and the nose that follows the plough."""

import build123d as bd

from robot.cad.chassis import Chassis, Clamp, Lid, MotorSeat, Plan, Post, Press, Rails, ServoSeat, Shell, Stop
from robot.shapes import box, pair, prism_x, rod_x, rod_z, slab_z

from . import params as P

TALL = 2 * P.CHEEK_TOP
DECK_SCREWS = (P.S1, P.S3)


def nose(inset, z0, z1, land=0.0):
    """Everything behind the plough's front face and behind the tub's flat nose, `inset` further in."""
    k, y1 = P.BEHIND + inset, P.TUB_NOSE - inset
    lean = prism_x([(P.BACK - 1, z0), (P.slope_y(z0, k), z0), (P.slope_y(z1, k), z1), (P.BACK - 1, z1)], -P.FAR, P.FAR)
    solid = lean & box(-P.FAR, P.FAR, P.BACK - 1, y1, z0, z1)
    return solid + box(-P.FAR, P.FAR, P.BACK - 1, P.slope_y(P.DECK, P.BEHIND) - land, P.DECK - land, TALL) if land else solid


def bay(part, at):
    return part.at(*at[:2], at[2] - part.size[2] / 2)


SERVO_SEAT = ServoSeat("servo", P.SWING_SERVO, P.SERVO_AT, (P.WALL, P.THIN), P.SWING_SERVO.body.size[2] / 2 + P.GRIP, P.CLR, P.SLIP)
BOARD_BOX = bay(P.BOARD, P.BOARD_AT)
WESC_BOX = bay(P.WESC, P.WESC_AT)
CHASSIS = Chassis(
    Shell(Plan.tee(P.HW_REAR, P.HW, P.BACK, P.STEP_Y, P.TUB_NOSE, 0, 0, 0), P.WALL, P.FLOOR, P.BED, P.DECK,
          posts=(Post(*P.S3, P.BOSS_R), Post(-P.S3[0], P.S3[1], P.BOSS_R)), floor_r=P.FLOOR_R),
    Lid(Plan(((P.HW_REAR, P.BACK, 0), (P.HW_REAR, P.EAR_Y[0] - 1, 0), (P.S2[0] + 4.5, P.EAR_Y[0], 0), (P.S2[0] + 4.5, P.EAR_Y[1] - 3, 0),
              (P.flank_x(P.TOP, P.SKIN + P.CLR), P.EAR_Y[1], P.SOFT), (P.flank_x(P.TOP, P.SKIN + P.CLR), P.PLATE_FRONT, 0))), P.DECK, P.TOP),
    motors=(MotorSeat("drive", P.DRIVE, P.DRIVE_X, P.WHEEL_Y, P.WHEEL_R, ((P.DRIVE_X - 7, P.DRIVE_X + 6),), P.WALL, P.CLR, P.SLIP,
                      Stop.behind(P.DRIVE, P.WALL, 0, P.CLR), slot_gap=P.RUN, grip=P.GRIP),),
    bays=(SERVO_SEAT,
          Rails("battery", bay(P.PACK, P.BAT_AT), P.RIB, 0.45 * P.PACK.size[2], P.CLR, (0.55, 0.35), skip=("-y",)),
          Rails("saw esc", WESC_BOX, P.RIB, 0.75 * P.WESC.size[2], P.CLR, (0.25, 0.8)),
          Rails("switch", bay(P.SW, P.SW_AT), P.WALL, P.SW.size[2] + P.SW_DEEP, P.CLR, lap="ring")),
    presses=(Press("board", BOARD_BOX, 2.0, 26.0, P.SLIP, 0), Press("servo", SERVO_SEAT.body, 2.0, 16.0, P.SLIP, 0),
             Press("saw esc", WESC_BOX, 2.0, 8.0, P.FUSE, 0)),
    clamp=Clamp(0, P.THIN),
    loose=(("board", BOARD_BOX),),
)


def cheeks():
    """Two plates that carry the arm's axle, and the walls that keep wires out of the gear's slot."""
    foot, back, top = P.PIN_Y - 9.5, P.AX_Y - 11, P.CHEEK_TOP
    plate = prism_x([(foot, P.ROOT), (foot, P.TOP), (P.AX_Y + 5, top - 1), (P.AX_Y + 2.5, top), (P.AX_Y - 2.5, top), (P.AX_Y - 5, top - 1),
                     (back, P.TOP), (back, P.ROOT)], P.CHEEK_IN, P.CHEEK_OUT)
    out, z = P.SLOT + P.RIB, (P.ROOT, P.DECK - 0.3)
    wall = box(P.SLOT, out, P.GEAR_BACK, P.TUB_NOSE, *z) & nose(0, P.FLOOR, P.DECK)
    return [*pair(plate), *pair(wall), box(-out, out, P.GEAR_BACK - P.RIB, P.GEAR_BACK, *z)]


def outer_boss(at, z):
    """Screw boss that stands outside the narrow part of the tub, its neck blended into the wall."""
    (x, y), r, inside = at, P.BOSS_R, P.HW - P.WALL
    root, wide = P.HW - P.FUSE, r + 2 * P.SOFT
    plan = bd.Sketch() + bd.Pos(x, y) * bd.Circle(r) + bd.make_face(bd.Polyline(
        (inside, y - wide), (root, y - wide), (root + P.SOFT, y - r), (x, y - r), (x, y + r), (root + P.SOFT, y + r), (root, y + wide),
        (inside, y + wide), close=True))
    return bd.Pos(0, 0, z[0]) * bd.extrude(plan, z[1] - z[0], dir=(0, 0, 1))


def adds():
    s, shelf = P.SERVO_AT, P.DECK - 2.6
    out = cheeks() + pair(outer_boss(P.S1, (P.DECK - P.S1_DEEP, P.DECK))) + pair(outer_boss(P.S2, (P.FLOOR, P.DECK - P.TAB_T)))
    out += pair(box(6.5, 9.5, P.IN_Y - P.FUSE, P.IN_Y + 6.5, shelf - 2, shelf))           # the rear fork's flange is clamped on these
    return out + [box(s[0] - 9, s[0] + 9, s[1] - 9, s[1] + 9, P.ROOT, P.SERVO_BED)]


def cuts():
    x, y, z = P.SERVO_AT
    ear = P.SWING_SERVO.ears[1].moved(P.SERVO_AT)
    (ax, az), (py, pz), out = (P.AX_Y, P.AX_Z), (P.PIN_Y, P.PIN_Z), P.CHEEK_OUT + 1
    trap = bd.extrude(bd.Plane((P.CHEEK_OUT - P.NUT_IN, ax, az), x_dir=(0, 0, 1), z_dir=(1, 0, 0))
                      * bd.RegularPolygon(P.NUT_AF / 2, 6, major_radius=False, rotation=30), 4)
    slot = P.SLOT
    holes = [trap, rod_x(P.AXLE_D / 2 + 0.1, -out, out, ax, az),
             box(-slot, slot, P.GEAR_BACK, P.FAR, P.BED, TALL),
             box(-slot, slot, py - 7.5, py + 7.5, 0, P.BED + 1),                                     # the pinion dips into the floor
             rod_x(4.2, -out, 1 - slot, py, pz), box(-out, 1 - slot, py - 4.2, py + 4.2, pz, P.DECK + 1),  # its hub drops in with the servo
             *(rod_x(P.TOOL_R, a, b, py, pz) for a, b in ((slot - 1, out), (P.HW - P.WALL - 0.5, P.HW + 1))),
             box(P.CHEEK_OUT, P.HW - P.WALL - P.FLOOR_R, py - P.TOOL_R, py + P.TOOL_R, pz - P.TOOL_R, P.DECK + 1),   # driver for its screw
             box(ear.lo[0] - P.CLR, ear.hi[0] + P.CLR, y, P.FAR, P.SERVO_BED, P.DECK + 1),           # the ear reaches into the nose
             box(-3.5, 3.5, P.SW_AT[1] - 1.1, P.SW_AT[1] + 0.9, 0, P.BED + P.FUSE)]                  # slider of the switch
    deep, seat = P.INS_L + P.INS_ROOM, P.DECK - P.TAB_T
    (tx, ty), half = P.S2, P.BOSS_R + 0.3
    holes += pair(box(P.HW - P.WALL - 1, tx, ty - half, ty + half, seat, P.DECK + 1)) + pair(rod_z(P.INS_R, seat - deep, P.DECK, tx, ty))
    return holes + [h for p in DECK_SCREWS for h in pair(rod_z(P.INS_R, P.DECK - deep, P.DECK + 1, *p))]


def tub():
    outside = CHASSIS.shell.block() & nose(0, P.FLOOR, P.DECK)
    return CHASSIS.tub(adds(), cuts(), outside, nose(P.WALL, P.FLOOR, P.DECK, P.LAND))


def gear_opening():
    """Notch in the plate from its front edge to the back of the gear, wider beside the cheeks."""
    x, wide, y = P.CHEEK_OUT + P.RUN, P.CHEEK_OUT + 3, 6.0
    half = [(x, P.FAR), (x, P.AX_Y + y), (wide, P.AX_Y + y), (wide, P.AX_Y - y), (x, P.AX_Y - y), (x, P.GEAR_BACK)]
    return slab_z(half + [(-a, b) for a, b in reversed(half)], P.DECK - 1, P.TOP + 1, P.SOFT, only=(2, 3, 5, 6, 8, 9))


def board_stops():
    """Ribs under the plate that keep the receiver board from sliding: ahead of it and on both sides."""
    b, z, t, w = BOARD_BOX, (P.BAT_TOP + 0.3, P.DECK + P.FUSE), P.RIB, 3.0
    (x, y, _), (x0, _, _), (x1, y1, _) = b.center, b.lo, b.hi
    gap = 0.15
    return [box(x - w, x + w, y1 + gap, y1 + gap + t, *z), box(x1 + gap, x1 + gap + t, y - 4 - w, y - 4 + w, *z),
            *(box(x0 - gap - t, x0 - gap, y + d - w, y + d + w, *z) for d in (-9, 9))]


def lid():
    slots = [h for k in range(4) for h in pair(bd.Pos(23, 8 - 7.0 * k, P.DECK + 1) * bd.Rot(0, 0, 20) * bd.Box(12.5, 2.6, 6))]
    holes = [h for p in (P.S1, P.S2, P.S3) for h in pair(rod_z(P.M2_CLR, P.DECK - 1, P.TOP + 1, *p))]
    prongs = box(-8.2, 8.2, P.FORK_Y - 2.2, P.FORK_Y + 2.2, P.DECK - 1, P.TOP + 1)
    return CHASSIS.lid(board_stops(), [gear_opening(), *holes, prongs], finish=lambda plate: slotted(plate, slots))


def slotted(plate, slots):
    """The chevron slots go through the plate only: the ribs below run on across them."""
    return plate - [s & box(-P.FAR, P.FAR, -P.FAR, P.FAR, P.DECK, P.TOP + 1) for s in slots]
