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
PLATE_X = P.flank_x(P.TOP, P.SKIN + P.CLR)     # the plate's front lies between the plough's flanks
CHASSIS = Chassis(
    Shell(Plan.tee(P.HW_REAR, P.HW, P.BACK, P.STEP_Y, P.TUB_NOSE, 0, 0, 0), P.WALL, P.FLOOR, P.BED, P.DECK,
          posts=(Post(*P.S3, P.BOSS_R), Post(-P.S3[0], P.S3[1], P.BOSS_R)), floor_r=P.FLOOR_R),
    Lid(Plan(((P.HW_REAR, P.BACK, 0), (P.HW_REAR, P.EAR_Y[0] - P.EAR_CUT[0], 0), (P.EAR_X, P.EAR_Y[0], 0), (P.EAR_X, P.EAR_Y[1] - P.EAR_CUT[1], 0),
              (PLATE_X, P.EAR_Y[1], P.SOFT), (PLATE_X, P.PLATE_FRONT, 0))), P.DECK, P.TOP),
    motors=(MotorSeat("drive", P.DRIVE, P.DRIVE_X, P.WHEEL_Y, P.WHEEL_R, (tuple(P.DRIVE_X + v for v in P.DRIVE_RIBS),), P.WALL, P.CLR, P.SLIP,
                      Stop.behind(P.DRIVE, P.WALL, 0, P.CLR), slot_gap=P.RUN, grip=P.GRIP),),
    bays=(SERVO_SEAT,
          Rails("battery", bay(P.PACK, P.BAT_AT), P.RIB, P.UP_BAT * P.PACK.size[2], P.CLR, P.SHARE_BAT, skip=("-y",)),
          Rails("saw esc", WESC_BOX, P.RIB, P.UP_ESC * P.WESC.size[2], P.CLR, P.SHARE_ESC),
          Rails("switch", bay(P.SW, P.SW_AT), P.WALL, P.SW.size[2] + P.SW_DEEP, P.CLR, lap="ring")),
    presses=tuple(Press(name, body, P.PRESS_T, P.PRESS_L[name], slip, 0)
                  for name, body, slip in (("board", BOARD_BOX, P.SLIP), ("servo", SERVO_SEAT.body, P.SLIP), ("saw esc", WESC_BOX, P.FUSE))),
    clamp=Clamp(0, P.THIN),
    loose=(("board", BOARD_BOX),),
)


def cheeks():
    """Two plates that carry the arm's axle, and the walls that keep wires out of the gear's slot."""
    (front, back), (flat, round_), top = P.CHEEK_FOOT, P.CHEEK_ROUND, P.CHEEK_TOP
    plate = prism_x([(front, P.ROOT), (front, P.TOP), (P.AX_Y + round_, top - 1), (P.AX_Y + flat, top), (P.AX_Y - flat, top),
                     (P.AX_Y - round_, top - 1), (back, P.TOP), (back, P.ROOT)], P.CHEEK_IN, P.CHEEK_OUT)
    out, z = P.SLOT + P.RIB, (P.ROOT, P.DECK - P.SLOT_LOW)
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
    (x, y, _), pad, shelf = P.SERVO_AT, P.SERVO_PAD, P.DECK - P.FLANGE_T - P.FUSE
    bosses = pair(outer_boss(P.S1, (P.DECK - P.S1_DEEP, P.DECK))) + pair(outer_boss(P.S2, (P.FLOOR, P.DECK - P.TAB_T)))
    shelves = pair(box(*P.SHELF_X, P.IN_Y - P.FUSE, P.IN_Y + P.FLANGE_L, shelf - P.SHELF_T, shelf))       # for the rear fork's flange
    return [*cheeks(), *bosses, *shelves, box(x - pad, x + pad, y - pad, y + pad, P.ROOT, P.SERVO_BED)]


def drive_line():
    """Room for gear, axle, pinion and servo, and the way of the pinion screw's driver from the right."""
    (ay, az), (py, pz), slot, out = (P.AX_Y, P.AX_Z), (P.PIN_Y, P.PIN_Z), P.SLOT, P.CHEEK_OUT + 1
    trap = bd.Plane((P.CHEEK_OUT - P.NUT_IN, ay, az), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * bd.RegularPolygon(P.NUT_AF / 2, 6, major_radius=False)
    ear, open_, hub, tool, wall = P.SWING_SERVO.ears[1].moved(P.SERVO_AT), P.DECK + 1, P.HUB_ROOM, P.TOOL_R, P.HW - P.WALL
    return [bd.extrude(trap, P.CHEEK_T), rod_x(P.AXLE_D / 2 + P.HOLE, -out, out, ay, az),
            box(-slot, slot, P.GEAR_BACK, P.FAR, P.BED, TALL),
            box(-slot, slot, py - P.PINION_ROOM, py + P.PINION_ROOM, 0, P.BED + 1),                    # the pinion dips into the floor
            rod_x(hub, -out, 1 - slot, py, pz), box(-out, 1 - slot, py - hub, py + hub, pz, open_),   # its hub drops in with the servo
            rod_x(tool, slot - 1, out, py, pz), rod_x(tool, wall - P.FUSE, P.HW + 1, py, pz),
            box(P.CHEEK_OUT, wall - P.FLOOR_R, py - tool, py + tool, pz - tool, open_),
            *SERVO_SEAT.ways(TALL),                                                                # the cheek beside the servo is taller than the tub
            box(ear.lo[0] - P.CLR, ear.hi[0] + P.CLR, py, P.FAR, P.SERVO_BED, open_)]              # and its front ear reaches into the nose


def cuts():
    (x, y), (half, along), deep, seat = P.S2, P.SLIDER, P.INS_L + P.INS_ROOM, P.DECK - P.TAB_T
    room = P.TAB_HALF + P.CLR                                                                       # the plough's tab lies in the wall's top
    holes = pair(box(P.HW - P.WALL - 1, x, y - room, y + room, seat, P.DECK + 1)) + pair(rod_z(P.INS_R, seat - deep, P.DECK, x, y))
    holes += [h for p in DECK_SCREWS for h in pair(rod_z(P.INS_R, P.DECK - deep, P.DECK + 1, *p))]
    return [*drive_line(), *holes, box(-half, half, P.SW_AT[1] - along, P.SW_AT[1] + along, 0, P.BED + P.FUSE)]


def tub():
    outside = CHASSIS.shell.block() & nose(0, P.FLOOR, P.DECK)
    return CHASSIS.tub(adds(), cuts(), outside, nose(P.WALL, P.FLOOR, P.DECK, P.LAND))


def gear_opening():
    """Notch in the plate from its front edge to the back of the gear, wider beside the cheeks."""
    x, wide, (y0, y1) = P.CHEEK_OUT + P.RUN, P.CHEEK_OUT + P.CHEEK_ROOM, (P.AX_Y - P.CHEEK_ROOM_Y, P.AX_Y + P.CHEEK_ROOM_Y)
    half = [(wide, y1), (wide, y0), (x, P.GEAR_BACK), (x, y0), (x, y1), (x, P.FAR)]
    order = half[-1], half[4], half[0], half[1], half[3], half[2]
    corners = [*order, *((-a, b) for a, b in reversed(order))]
    return slab_z(corners, P.DECK - 1, P.TOP + 1, P.SOFT, only=[i for i, p in enumerate(corners) if (abs(p[0]), p[1]) in half[:3]])


def board_stops():
    """Ribs under the plate that keep the receiver board from sliding: ahead of it and on both sides."""
    (gap, w), t, z = P.BOARD_RIB, P.RIB, (P.BAT_TOP + P.SLOT_LOW, P.DECK + P.FUSE)
    (x, y, _), (x0, _, _), (x1, y1, _) = BOARD_BOX.center, BOARD_BOX.lo, BOARD_BOX.hi
    right, left = P.BOARD_RIB_Y
    return [box(x - w, x + w, y1 + gap, y1 + gap + t, *z), *(box(x1 + gap, x1 + gap + t, y + d - w, y + d + w, *z) for d in right),
            *(box(x0 - gap - t, x0 - gap, y + d - w, y + d + w, *z) for d in left)]


def lid():
    """The chevron slots go through the plate only: the ribs below run on across them."""
    (long, wide), z, half = P.VENT, (P.DECK - 1, P.TOP + 1), P.FORK_T + P.FORK_GAP
    slot = bd.Rot(0, 0, P.VENT_DEG) * box(-long / 2, long / 2, -wide / 2, wide / 2, P.DECK, P.TOP + 1)
    slots = [h for k in range(P.VENTS) for h in pair(bd.Pos(P.VENT_X, P.VENT_Y - k * P.VENT_PITCH) * slot)]
    holes = [h for p in (P.S1, P.S2, P.S3) for h in pair(rod_z(P.M2_CLR, *z, *p))]
    prongs = box(-P.FORK_X - P.FORK_GAP, P.FORK_X + P.FORK_GAP, P.FORK_Y - half, P.FORK_Y + half, *z)
    return CHASSIS.lid(board_stops(), [gear_opening(), *holes, prongs], finish=lambda plate: plate - slots)
