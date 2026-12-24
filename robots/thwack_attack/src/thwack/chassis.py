"""Printed tub with its gear tower, the two lids, side plates, wedge plate and forks. Tub and lids come from robot.cad.chassis;
the tower, the arm channel and the mount blocks are this robot's own."""

from __future__ import annotations

import math

import build123d as bd

from robot.cad.chassis import Chassis, Lid, MotorSeat, Plan, Shell, Strap
from robot.cad.rounding import at_mid, blend, rounded
from robot.shapes import pair

from . import params as P
from .shapes import rod_x, rod_z, slab_x, solid, span


def _tower_outline():
    """Side view of a tower cheek: upright back, round top, sloping front."""
    top = [(P.TOWER_ARC_Y + P.TOWER_ARC_R * math.cos(a), P.TOWER_ARC_Z + P.TOWER_ARC_R * math.sin(a))
           for a in (math.pi * (1 - i / P.TOWER_ARC_N) for i in range(P.TOWER_ARC_N + 1))]
    return [(P.CHEEK_Y0, P.Z_FLOOR - 1)] + top + [(P.TOWER_FOOT_Y, P.TOWER_FOOT_Z), (P.TOWER_FOOT_Y, P.Z_FLOOR - 1)]


class TowerSeat(MotorSeat):
    """The arm motor's seat: its shaft goes through the right tower cheek, not through the side wall."""

    def cuts(self, outside, top):
        return super().cuts(-P.CHANNEL_X[1], top)


# given as right-hand motors, so the arm motor, whose shaft points left, is the left one of a pair
DRIVE_SEAT = MotorSeat("drive motor", P.DRIVE, P.MOTOR_X, P.REAR_Y, P.WHEEL_R, (), 0, P.FIT, P.FIT,
                       slot_gap=P.SHAFT_SLOT - P.DRIVE.collar_r, under=P.SEAT_GAP)
ARM_SEAT = TowerSeat("arm motor", P.ARM_MOTOR, -P.AM_X, P.AM_Y, P.AM_Z, (), 0, P.FIT, P.FIT,
                     slot_gap=P.SHAFT_SLOT - P.ARM_MOTOR.collar_r, under=P.SEAT_GAP, sides=(-1,))
BATTERY_BOX = P.BATTERY.at(*P.BATTERY_AT[:2], P.BATTERY_AT[2] - P.BATTERY.size[2] / 2)
ARM_RIB_Y = (ARM_SEAT.body.lo[1] - P.FIT + 1, ARM_SEAT.body.hi[1] + P.FIT - 1)


def _board(name, pack, at):
    """A board flat on the floor under a cable tie that goes round it along y."""
    return Strap(name, pack.at(*at[:2], P.Z_FLOOR + P.SEAT_GAP), P.TIE_HALF, P.TIE_T, P.TIE_OUT, axis=1)


def _switch_blocks():
    x, y, _ = P.SWITCH_AT
    a, b, h = P.SWITCH_POST
    return [((x + s * (P.SWITCH_PITCH - a), x + s * (P.SWITCH_PITCH + b)), (y - h, y + h)) for s in P.SIDES]


def _battery_stop():
    """y limits of the wall behind the pack."""
    back = BATTERY_BOX.lo[1] - P.BATTERY_FIT
    return back - P.WALL, back


def _solid_plan():
    """What of the plan stays solid from the floor up (x0, x1, y0, y1): the strip of the tower and the arm channel, the blocks
    round the three motors, the screw blocks, the switch posts, and fence and stop of the battery."""
    m, w = DRIVE_SEAT.body, P.FIT + P.WALL
    drive = (m.lo[0] - w, P.IN_X, P.IN_REAR, m.hi[1] + w)
    a = ARM_SEAT.body
    # the rear side screw blocks run into the drive blocks: no slit between them
    screws = [(x, (min(y[0], drive[3]) if y[0] - drive[3] < 2 * P.ROOT_R else y[0], y[1])) for x, y in (*P.SCREW_BLOCKS_L, *P.SCREW_BLOCKS_R)]
    fence, stop = BATTERY_BOX.hi[0] + P.BATTERY_FIT, _battery_stop()
    return ((P.CHEEK_L_X[0], P.CHEEK_R_X[1], P.IN_REAR, P.IN_FRONT), drive, (-drive[1], -drive[0], *drive[2:]),
            (P.CHEEK_R_X[1], w - a.lo[0], a.lo[1] - w, P.IN_FRONT),
            (fence, fence + P.WALL, stop[0], P.IN_FRONT), (-P.IN_X, fence + P.WALL, *stop),
            *((*x, *y) for x, y in (*screws, *_switch_blocks())))


CHASSIS = Chassis(
    Shell(Plan.rect(P.HALF_W, P.Y_REAR, P.Y_FRONT), P.WALL, P.Z_BELLY, P.Z_FLOOR, P.Z_DECK, keep=_solid_plan(),
          corner_r=P.ROOT_R, notch_r=0.0, floor_r=P.ROOT_R),
    Lid(Plan.rect(P.HALF_W, P.LID_REAR, P.LID_FRONT), P.Z_DECK, P.Z_TOP),
    motors=(DRIVE_SEAT, ARM_SEAT),
    bays=(_board("rx", P.RX, P.RX_AT), _board("weapon esc", P.ESC, P.ESC_AT)),
    loose=(("battery", BATTERY_BOX),),       # between its fence, its stop and the front wall, on two rails
)


def _motor_reliefs():
    """Open floor under the drive motors, and room for the leads behind all three."""
    out, m, a, over = [], DRIVE_SEAT.body, ARM_SEAT.body, P.Z_DECK + 1
    tail, half = m.lo[0], P.TERMINAL_HALF_W
    for x0, x1 in P.RIB_SLOTS:
        out += pair(span((tail + x0, tail + x1), (m.lo[1] + P.SLACK, m.hi[1] - P.SLACK), (P.Z_FLOOR, over)))
    out += pair(span((tail - P.TERMINAL_L, tail), (P.REAR_Y - half, P.REAR_Y + half), (P.Z_FLOOR + 1, over)))
    return out + [span((-a.lo[0], P.TERMINAL_L - a.lo[0]), (P.AM_Y - half, P.AM_Y + half), (a.lo[2] - P.SEAT_GAP, over))]


def _battery_rails():
    b, f = BATTERY_BOX, P.BATTERY_FIT
    return [span((b.lo[0] - f, b.hi[0] + f + 1), (b.lo[1] + a, b.lo[1] + a + P.WALL), (P.Z_FLOOR - 1, b.lo[2])) for a in P.BATTERY_RAILS]


def _mount_block():
    """Right wedge mount: its front is square to the plate's back; the fork screws to its outer side."""
    top, low = P.on_plate((P.WP_TOP[1] - P.BLOCK_TOP) / -P.WP_DZ, P.WP_T), P.on_plate(P.WP_LEN, P.WP_T)
    pts = [(P.IN_FRONT, P.Z_BELLY), (low[0] + (low[1] - P.Z_BELLY) * P.WP_DY / -P.WP_DZ, P.Z_BELLY), top, (P.IN_FRONT, P.BLOCK_TOP)]
    return slab_x(pts, *P.BLOCK_X)


def _arm_channel():
    """Room of the arm: a channel open at the back, and the gear pit between the cheeks."""
    over = (P.Z_FLOOR, P.FAR)
    pit = span((P.CHEEK_L_X[1], P.CHEEK_R_X[0]), (P.CHEEK_Y0 - 1, P.PIT_Y1), over) + span((P.CHEEK_L_X[1], P.CHANNEL_X[1]), (P.CHEEK_R_Y1, P.PIT_Y1), over)
    tunnel = span((P.CHEEK_L_X[0], P.CHEEK_R_X[1]), (P.WINDOW_Y[0] - P.WALL, P.WINDOW_Y[1] + P.WALL), (0, P.WINDOW_Z[1] + P.WALL))      # covers the wires
    return rounded(solid(span(P.CHANNEL_X, (-P.FAR, P.CHEEK_Y0), over) + pit - tunnel), P.ROOT_R, skip_top=True)


def _adds():
    """Tower cheeks and the crest between them, the side plates' posts, battery rails and the wedge's mount blocks."""
    outline = _tower_outline()
    block = solid(_mount_block() - rounded(span(*P.BLOCK_POCKET), P.ROOT_R))
    posts = [half for y in P.POST_Y for half in pair(rod_x(P.POST_R, P.HALF_W - 1, P.POST_X1, y, P.POST_Z))]
    return [slab_x(outline, *P.CHEEK_L_X), slab_x(outline, *P.CHEEK_R_X), span(P.CREST_X, (P.IN_FRONT, P.CREST_Y1), (P.Z_BELLY, P.CREST_Z)),
            *posts, *_battery_rails(), *pair(block)]


def _cuts():
    out = [_arm_channel(), *_motor_reliefs()]
    # lead window under the pack, switch posts lowered to their working height
    y0, y1 = _battery_stop()
    out.append(rounded(span(P.BATTERY_WINDOW[0], (y0 - P.WALL, y1 + P.WALL), P.BATTERY_WINDOW[1]), P.ROOT_R))
    out += [span(x, y, (P.SWITCH_AT[2] + P.SWITCH_EAR_Z - P.SWITCH_EAR_T, P.Z_DECK)) for x, y in _switch_blocks()]
    # the arm motor drops in with its pinion on: its shaft needs a slot right up through the right cheek
    slot = P.AM_Y - P.SHAFT_SLOT, P.AM_Y + P.SHAFT_SLOT
    cheek = (P.CHANNEL_X[1] - 1, P.CHEEK_R_X[1] + 1)
    out += [span(cheek, slot, (P.Z_DECK, P.FAR)), span(cheek, (slot[0], P.FAR), (P.CHEEK_R_FRONT_TOP, P.FAR))]
    # bores of the pivot pin and the front axles
    out.append(rod_x(P.PIN_D / 2, P.CHEEK_L_X[0] - 1, P.CHEEK_R_X[1] + 1, P.PIVOT_Y, P.PIVOT_Z))
    out += pair(rod_x(P.AXLE_D / 2, P.AXLE_BORE_IN, P.HALF_W + 1, P.FRONT_Y, P.WHEEL_R))
    # wire windows through both channel walls
    return out + [rounded(span((P.CHEEK_L_X[0] - 2, P.CHEEK_R_X[1] + 2), P.WINDOW_Y, P.WINDOW_Z), P.ROOT_R)]


def _round_mounts(body):
    """The mount blocks' corners at the front wall."""
    return blend(solid(body), P.ROOT_R, at_mid(lambda c: abs(c.Y - P.Y_FRONT) < P.RUN and min(abs(abs(c.X) - x) for x in P.BLOCK_X) < P.RUN))


def build_tub():
    return solid(CHASSIS.tub(_adds(), _cuts(), finish=_round_mounts))


def _lid(side):
    """One side of the chassis' lid, cut to the photo's outline with its step beside the tower."""
    inner, (nx, ny) = (P.LID_IN_L, P.LID_NOTCH_L) if side < 0 else (P.LID_IN_R, P.LID_NOTCH_R)
    o = side * P.HALF_W
    pts = [(o, P.LID_REAR), (inner, P.LID_REAR), (inner, ny), (nx, ny), (nx, P.LID_FRONT), (o, P.LID_FRONT)]
    f = bd.Face(bd.Wire.make_polygon([bd.Vector(x, y, 0) for x, y in pts], close=True))
    outline = bd.Solid.extrude(f.fillet_2d(P.LID_CORNER_R, f.vertices()), bd.Vector(0, 0, P.FAR))
    return CHASSIS.lid(cuts=[span((-P.FAR, P.FAR), (-P.FAR, P.FAR), (0, P.FAR)) - outline])


def build_lid_l():
    x, y, _ = P.SWITCH_AT
    a, b, h = P.SWITCH_HOLE
    slot = span((x + a, x + b), (y - h, y + h), (0, P.FAR))
    return solid(_lid(-1) - slot.fillet(P.ROOT_R, slot.edges().filter_by(bd.Axis.Z)))


def build_lid_r():
    """Carries the upright fin that guards the weapon leads, and two ribs that hold the arm motor down."""
    lid = _lid(1)
    x0 = P.LID_NOTCH_R[0]
    y0, y1 = P.FIN_Y
    fin = slab_x([(y0, P.Z_DECK), (y1, P.Z_DECK), (y1, P.Z_TOP + P.FIN_H), (y0 + P.FIN_ROUND, P.Z_TOP + P.FIN_H), (y0, P.Z_TOP + P.FIN_H - P.FIN_ROUND)], x0, x0 + P.FIN_T)
    lid = blend(solid(lid + fin), P.ROOT_R, at_mid(lambda c: abs(c.X - x0 - P.FIN_T) < P.RUN and abs(c.Z - P.Z_TOP) < P.RUN))
    sx, sy, sz = P.SHELF_X, P.SHELF_Y, P.SHELF_Z
    well = rounded(span((sx[0] - P.WALL * 2, x0), (P.LID_NOTCH_R[1], sy[1] + P.WALL * 2), (sz[1], P.Z_TOP + 1)), P.ROOT_R, skip_top=True)
    lid = solid(lid + (span(sx, sy, (sz[0], P.Z_DECK + P.SEAT_GAP)) - well))
    lid = blend(lid, P.ROOT_R, at_mid(lambda c: abs(c.Z - P.Z_DECK) < P.RUN and (abs(c.X - sx[1]) < P.RUN or abs(c.Y - sy[0]) < P.RUN)))
    lid = lid - rod_z(P.LEAD_HOLE[2], *P.LEAD_HOLE[:2], 0, P.Z_DECK)
    for x in P.RIB_X:
        lid = lid + span((x - P.RIB_T / 2, x + P.RIB_T / 2), ARM_RIB_Y, (ARM_SEAT.body.hi[2] + P.RIB_DROP_GAP, P.Z_DECK + P.RUN))
    return solid(lid)


def build_side(side):
    """Wheel guard: two round ends joined by a lower straight, two pegs that meet the tub's posts."""
    def arc(y, a0, a1):
        return [(y + P.HUMP_R * math.cos(math.radians(a0 + (a1 - a0) * i / P.HUMP_STEPS)),
                 P.HUMP_Z + P.HUMP_R * math.sin(math.radians(a0 + (a1 - a0) * i / P.HUMP_STEPS))) for i in range(P.HUMP_STEPS + 1)]
    kink = math.degrees(math.asin((P.PLATE_TOP - P.HUMP_Z) / P.HUMP_R))
    low = math.degrees(math.asin((P.PLATE_FOOT - P.HUMP_Z) / P.HUMP_R))
    front, rear = arc(P.FRONT_Y, low, 180 - kink), arc(P.REAR_Y, kink, 180 - low)
    foot = P.PLATE_FOOT - P.PLATE_BOTTOM
    pts = [(front[0][0] - foot, P.PLATE_BOTTOM)] + front + rear + [(rear[-1][0] + foot, P.PLATE_BOTTOM)]
    s = slab_x(pts, *P.PLATE_X)
    for y in P.POST_Y:
        s = s + rod_x(P.PEG_R, P.POST_X1, P.PLATE_X[1], y, P.POST_Z)
    s = blend(solid(s), P.ROOT_R, at_mid(lambda c: abs(c.X - P.PLATE_X[0]) < P.RUN and min(abs(c.Y - y) for y in P.POST_Y) < P.PEG_R))
    return s if side > 0 else s.mirror(bd.Plane.YZ)


def build_wedge():
    """1 mm aluminium sheet, both ends folded back."""
    a, r, t = math.radians(P.WP_BEND), P.WP_BEND_R, P.WP_T
    c, s = math.cos(a), math.sin(a)
    f = P.WP_FLAT
    ends = lambda q: (f + (r + q) * s, -(r + t) + (r + q) * c)  # noqa: E731  point on the bend, q from its inner face
    mid = lambda q: (f + (r + q) * math.sin(a / 2), -(r + t) + (r + q) * math.cos(a / 2))  # noqa: E731
    o1, i1 = ends(t), ends(0)
    o2, i2 = [(p[0] + P.WING_REACH * c, p[1] - P.WING_REACH * s) for p in (o1, i1)]
    sec = [bd.Line((0, 0), (f, 0)), bd.ThreePointArc((f, 0), mid(t), o1), bd.Line(o1, o2), bd.Line(o2, i2), bd.Line(i2, i1),
           bd.ThreePointArc(i1, mid(0), (f, -t)), bd.Line((f, -t), (0, -t)), bd.Line((0, -t), (0, 0))]
    half = bd.Solid.extrude(bd.Face(bd.Wire(sec)), bd.Vector(0, 0, P.WP_LEN))        # (x, out of the face, down)
    out = [(f + u, d) for u, d in P.WING]
    keep = bd.Face(bd.Wire.make_polygon([bd.Vector(-1, -P.WING_REACH, 0)] + [bd.Vector(-1, -P.WING_REACH, P.WP_LEN)]
                                        + [bd.Vector(x, -P.WING_REACH, d) for x, d in reversed(out)], close=True))
    half = solid(half & bd.Solid.extrude(keep, bd.Vector(0, 2 * P.WING_REACH, 0)))
    body = solid(half + half.mirror(bd.Plane.YZ))
    for x, w, h in P.WP_NOTCHES:
        cut = span((x - w, x + w), (-P.WING_REACH, 1), (P.WP_LEN - h, P.WP_LEN + h))
        body = body - cut.fillet(P.FORK_R, [e for e in cut.edges().filter_by(bd.Axis.Y) if e.center().Z < P.WP_LEN])
    # local (x, out, down) to the world
    return solid(body).moved(bd.Location(bd.Plane(origin=(0, *P.WP_TOP), x_dir=(-1, 0, 0), z_dir=(0, P.WP_DY, P.WP_DZ))))


def build_fork(side):
    pts = [*P.FORK_TAIL, (P.BARB_Y, P.FORK_Z1), (P.BARB_Y, P.BARB_Z), (P.FORK_TIP_Y, P.FORK_Z0 + P.FORK_NOSE), (P.FORK_TIP_Y, P.FORK_Z0)]
    f = slab_x(pts, *P.FORK_X)
    inside = [e for e in f.edges().filter_by(bd.Axis.X) if any(math.dist((e.center().Y, e.center().Z), q) < P.RUN for q in ((P.BARB_Y, P.FORK_Z1), P.FORK_TAIL[-1]))]
    f = f.fillet(P.FORK_R, inside)
    return f if side > 0 else f.mirror(bd.Plane.YZ)
