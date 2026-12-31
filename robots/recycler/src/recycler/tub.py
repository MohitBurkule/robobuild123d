"""Recycler's tub and lid, from robot.cad.chassis. What is not a standard fitting (posts for the servo's ears, holes in the front
wall, the trough under the self-righting arm, the switch's tray) is drawn here and added to them or cut from them."""

from robot.cad.bay import Box3
from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Plan, Post, Rails, Shell, Stop
from robot.cad.rounding import AXIS_R, along, at_mid, soften, soften_closed, watertight
from robot.shapes import box, pair, prism_x, rod_x, rod_y, rod_z

from . import params as P
from .blend import rounded_box

EPS = 0.1               # mm, overlap of what is one print
OPEN = 1.0              # mm, a cutter passes the face that it opens
PASSES = 3


def bx(u0, u1, *yz):
    """Box from limits in u, y and z."""
    return box(-u1, -u0, *yz)


def channel(u0, u1, y0, y1, z0, z1):
    """`bx` with every edge round, for cavities."""
    middle = bx(u0, u1, y0, y1, z0, z1).bounding_box().min
    return rounded_box((abs(u1 - u0), y1 - y0, z1 - z0), P.CORNER).translate(middle)


def well(u0, u1, y0, y1, z0, z1):
    """`bx` with round upright edges."""
    b = bx(u0, u1, y0, y1, z0, z1)
    return b.fillet(AXIS_R * P.CORNER, [e for e in b.edges() if along("Z")(e)])


def servo_posts():
    """(u0, u1, y0, y1) of the front post, with the slot for one ear in it, and of the rear one, on one side of the other ear."""
    e0, e1 = P.EAR_SLOT
    return ((e0 - P.EAR_T, e1 + P.EAR_T, P.SERVO_BOX.hi[1] + P.EAR_GAP, P.Y1),
            (e1, e1 + P.EAR_T, P.EAR_LOW.lo[1], P.SERVO_BOX.lo[1] - (P.EAR_GAP - P.SLIP)))


def shell():
    u0, y0 = P.COLUMN[0], P.COLUMN_LOW[0]
    keep = [(-u1, -u0, y0, y1) for u0, u1, y0, y1 in servo_posts()]
    keep += [(u0, P.HX, y0, P.Y1), (-P.HX, -u0, y0, P.Y1)]
    round_up = AXIS_R * P.CORNER
    return Shell(Plan.rect(P.HX, P.Y0, P.Y1), P.WALL, P.ZB, P.ZF, P.ZL, tuple(Post(x, y, P.LID_POST_R, square=True) for x, y in P.LID_SCREWS),
                 tuple(keep), corner_r=round_up, notch_r=round_up, floor_r=P.CORNER)


def chassis():
    motor = P.DRIVE
    tail, face = P.MX + motor.tail - P.FIT, P.XI + EPS
    seat = MotorSeat("drive", motor, P.MX, 0.0, 0.0, ribs=((tail, tail + P.SADDLE), (P.XI - P.SADDLE, face)), cheek=P.CHEEK,
                     gap=P.FIT, under=P.FIT, way=P.FIT, slot_gap=P.SHAFT_GAP,
                     stop=Stop(-1, motor.width / 2 + P.FIT + P.CHEEK, P.STOP_T, P.STOP_UP, P.FIT))
    play, half, off = P.RX_STOP
    ribs = tuple((-u - t, -u) for u, t in P.RIBS)               # the outer one ends in the corner column, so it has no cheeks
    board = Cradle("receiver", P.RX_BOX, ribs, P.RAIL_T, P.RX[4], P.SNUG, walls=ribs[0],
                   stops=(Stop(-1, half, P.XI + EPS + P.RX_BOX.lo[0] - play, P.RX[4], play, off),))
    return Chassis(shell(), Lid(Plan.rect(P.HX, P.Y0, P.Y1 + P.BROW), P.ZL, P.ZL + P.LID_T), motors=(seat,),
                   bays=(Rails("battery", P.BAT_BOX, P.RAIL_T, P.RAIL_UP, P.FIT, lap=P.RAIL_LAP), board,
                         Rails("weapon ESC", P.ESC_BOX, P.RAIL_T, P.ESC_RAIL_UP, P.SNUG, share=P.ESC_SHARE)),
                   loose=tuple((f"servo{n}", b) for n, b in zip(("", " rear ear", " front ear"), P.SERVO_BOXES.values())))


# ------------------------------------------------------------------ tub
def screw_pilots():
    ends = {1: P.HX, -1: -P.ARM_R[1]}
    out = [rod_x(P.PILOT_R, -s * (P.COLUMN[0] - EPS), -s * (end + EPS), y, z) for s, end in ends.items() for y, z in P.SIDE_SCREWS]
    return out + [rod_z(P.PILOT_R, P.ZL - P.LID_PILOT, P.ZL + EPS, x, y) for x, y in P.LID_SCREWS]


def wall_cuts():
    """Front wall: the holes, closed by a thin skin, and the notch for the self-righting arm. Side walls: the wide top of the
    shaft slots, and the way in of the phase leads from the left arm."""
    out = [rod_y(P.HOLE_R, P.YI1 + P.HOLE_SKIN, P.Y1 + OPEN, (i - (n - 1) / 2) * P.HOLE_PITCH, z) for z, n in P.HOLES for i in range(n)]
    right, left, deep = P.SR_NOTCH
    out.append(channel(P.SR_X[0] - right, P.SR_X[1] + left, P.YI1 - P.PASS, P.Y1 + P.PASS, P.ZL - deep, P.ZL + P.PASS))
    half, low = P.DRIVE.collar_r + P.SHAFT_GAP, P.ZL - P.FLARE_Z
    flare = [(-half, low), (half, low), (P.FLARE, P.ZL + OPEN), (-P.FLARE, P.ZL + OPEN)]
    out += [prism_x(flare, s * (P.XI - OPEN / 2), s * (P.HX + OPEN / 2)) for s in (1, -1)]
    return [*out, channel(P.XI - P.PASS, P.HX + P.PASS, *P.LEAD_Y, *P.LEAD_IN_Z)]


def bay_cuts():
    """The slot of the servo's front ear, and the middle of the ribs under the receiver."""
    slot = well(*P.EAR_SLOT, P.SERVO_BOX.hi[1], P.YI1 + EPS / 2, P.SERVO_BOX.lo[2] - EPS, P.ZL + OPEN)
    return [slot, *(bx(u, u + t, *P.RIB_GAP, P.ZF, P.RX_Z) for u, t in P.RIBS)]


def corner_cuts():
    """The step in the corner columns, and the corner of the battery's rails that would run into the right one."""
    u0, y1 = P.COLUMN
    y0, top = P.COLUMN_LOW
    out = [channel(*sorted((s * (u0 - P.PASS), s * P.XI)), y0 - P.PASS, y1, top, P.ZL + P.PASS) for s in (1, -1)]
    bat, deep = P.BAT_BOX, P.RAIL_OPEN
    corner = bx(-P.HX, -bat.hi[0] + deep, bat.hi[1] - deep, y0 + OPEN, P.ZF - OPEN, P.ZF + P.RAIL_UP + OPEN)
    return out + [room & corner for room in shell().hollows(P.ZL)]


def pillar():
    """Front half of the receiver's outer rib, which the weapon ESC parts; it leaves room for the round feet of itself and the column."""
    (u, t), y1 = P.RIBS[1], P.COLUMN_LOW[0] - 2 * P.CORNER - EPS
    return Box3((-u - t, P.RIB_GAP[1], P.ZF - EPS), (-u, y1, P.RX_Z))


def rounded_tub(body):
    """The rooms are round already; the pad for the right arm stands outside them, and the pillar on their floor."""
    foot = pillar().grown(EPS)

    def wanted(p):
        on_pillar = all(a < c < b for a, c, b in zip(foot.lo, p, foot.hi)) and p.Z < P.ZF + EPS
        return p.X > P.HX - EPS or on_pillar
    return soften(body, P.CORNER, at_mid(wanted), upright=AXIS_R, checks=(watertight,))


def tub():
    pad = bx(P.ARM_R[1], -P.HX + EPS, P.PAD_Y0, P.Y1, P.ZB, P.PAD_TOP)
    return chassis().tub(adds=[pillar().solid(), pad], cuts=[*corner_cuts(), *screw_pilots(), *wall_cuts(), *bay_cuts()], finish=rounded_tub)


# ------------------------------------------------------------------ lid
def motor_ribs():
    """Over each motor a rib, and a tongue that fills its shaft slot out to the face of the wall."""
    motor, (u0, u1), half, root = P.DRIVE, P.LID_RIB, P.DRIVE.collar_r, P.ZL + EPS
    out = [box(P.MX - u0, P.MX + u1, -half, half, motor.height / 2 + P.FIT, root)]
    out.append(box(P.XI, P.HX, -half - P.TONGUE_IN, half + P.TONGUE_IN, half + P.TONGUE_OVER, root))
    return [s for b in out for s in pair(b)]


def trough():
    """Under the arm slot, so that it does not open onto the battery or the wires; the block below holds the battery down."""
    (u0, u1), t, z0 = P.TROUGH, P.WALL, P.SR_Z - P.TROUGH_DEEP
    room = bx(u0 - OPEN, u1, P.TROUGH_Y0, P.YI1 + OPEN, z0, P.ZL + OPEN)
    y0, y1, sunk = P.BAT_PAD
    return [bx(u0, u1 + t, P.TROUGH_Y0 - t, P.YI1 - t - P.TROUGH_FRONT, z0 - t, P.ZL + EPS) - room,
            bx(u0, u1 + t, y0, y1, P.BAT_BOX.hi[2] + P.SLIP, z0 - t + sunk)]


def receiver_posts():
    (t, y0, y1, shift), z0 = P.RX_POST, P.RX_BOX.hi[2] + P.SLIP
    out = [bx(u, u + t, y0, y1, z0, P.ZL + EPS) for u in (P.RIBS[0][0], P.RIBS[1][0] - shift)]
    y0, y1, up = P.RX_END
    return [*out, bx(P.TROUGH[1], -P.RX_BOX.hi[0] - P.SNUG, y0, y1, P.RX_Z + up, P.ZL + EPS)]


def switch_tray():
    """The switch drops in from above: its ears sit in a recess, screwed into two bosses."""
    (u, y), (half, wide, t) = P.SW_AT, P.SW_TRAY
    inner, past, w, deep = P.SW_BOSS
    out = [bx(u - half, u + half, y - wide, y + wide, P.SW_SEAT - t, P.ZL + EPS)]
    for s in (1, -1):
        a, b = sorted((u + s * inner, u + s * (P.SW_PITCH / 2 + past)))
        out.append(bx(a, b, y - w, y + w, P.SW_SEAT - deep, P.SW_SEAT))
    return out


def switch_cuts():
    (u, y), (a, b), (c, d, deep), top = P.SW_AT, P.SW_RECESS, P.SW_BODY, P.ZL + P.PASS
    pilots = [rod_z(P.PILOT_R, P.SW_SEAT - deep, P.ZL, -u - s * P.SW_PITCH / 2, y) for s in (1, -1)]
    return [channel(u - a, u + a, y - b, y + b, P.SW_SEAT, top + OPEN), well(u - c, u + c, y - d, y + d, P.SW_SEAT - deep, top), *pilots]


def rounded_lid(body):
    """The servo window and the arm slot are cut first, so that their edges are rounded with the rest."""
    right, left, rear, front = P.WINDOW
    window = well(P.SX - right, -P.SERVO_BOX.lo[0] - left, P.SY - rear, P.SY + front, P.ZL - OPEN, P.ZL + P.PASS)
    slot = well(*P.TROUGH, P.TROUGH_Y0, P.Y1 + P.PASS, P.ZL - OPEN, P.ZL + P.PASS)
    return soften_closed((body - window - slot).solids()[0], P.CORNER, "Z", passes=PASSES)


def lid():
    top = P.ZL + P.LID_T
    adds = [*motor_ribs(), *trough(), *receiver_posts(), *switch_tray(), bx(*P.PANEL, P.ZL + EPS, top + P.PANEL_UP)]
    screws = [rod_z(P.CLEAR_R, P.ZL - EPS, top + P.PASS, x, y) for x, y in P.LID_SCREWS]
    return chassis().lid(adds=adds, cuts=[*switch_cuts(), *screws], finish=rounded_lid)
