"""Tub, lid, wheels and arms in world coordinates."""
import math
from dataclasses import dataclass

import build123d as bd

from robot.cad import rounding
from robot.cad.bay import Box3
from robot.cad.chassis import Bracket, Chassis, Clamp, Lid, MotorSeat, Plan, Rails, Shell
from robot.cad.parts_lib import rect

from . import params as P
from .geo import both, cbox, cyl_x, for_side, opened, plan, polygon, side_plate, soften
from .screws import drill


# ---- plan outlines
def outside():
    """Outline of the tub. It runs on past the front edge, where the arms' tongues go in; clip with `behind`."""
    y = P.FRONT[1] + 2 * P.OUTER
    r = P.REAR_ROUND
    return Plan(((*P.REAR, r), (*P.SIDE_R, r), (*P.SIDE_F, 0.0), (P.corner_x(y), y, 0.0)))


def on_line(a, b, axis, value):
    """The point on the line through two corners whose x (axis 0) or y (axis 1) is `value`."""
    t = (value - a[axis]) / (b[axis] - a[axis])
    return a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])


def liner():
    """Outline one inner wall outside the room: the outer wall is thicker, the wells and the weapon pocket are notches."""
    rear, side_r, side_f, tip = outside().corners(P.OUTER - P.WALL)[:4]
    (y0, y1), x = P.WELL_Y, P.ARM_X0 - 2 * P.GAP - P.WALL        # the room runs a little into the pocket: no film between them
    well = [on_line(rear, side_r, 1, y0), (P.WELL_X, y0), (P.WELL_X, y1)]
    straight = outside().corners(P.OUTER)[2][1] > y1 + P.WALL + P.UPRIGHT_R          # some straight side is left ahead of the well
    well += [(side_f[0], y1), side_f[:2]] if straight else [on_line(side_f, tip, 1, y1)]
    front = [tip[:2], (x, tip[1]), (x, P.POCKET_Y)]
    if P.DEEP:
        front += [(P.DEEP[0], P.POCKET_Y), P.DEEP]
    return Plan((rear, *((*p, 0.0) for p in (*well, *front))))


def lid_seat():
    """Outline of the seat in the rim that the lid drops into. The lid itself also has notches for the wells."""
    rear, side_r, side_f, tip = outside().corners(P.RIM)[:4]
    x, y = P.DEEP or (P.POCKET_X, P.POCKET_Y)
    side, front, r = P.LID_X + P.FIT, P.FRONT[1] - P.LID_BACK + P.FIT, P.UPRIGHT_R
    ends = on_line(rear, side_r, 0, side), on_line(side_f, tip, 0, side), on_line(side_f, tip, 1, front)
    return Plan((rear, *((*p, r) for p in ends), (x - P.FIT, front, 0.0), (x - P.FIT, y + P.FIT, 0.0)))


def twice(x0, x1, y0, y1):
    return rect(x0, x1, y0, y1) + rect(-x1, -x0, y0, y1)


def behind(y):
    return rect(-P.FAR, P.FAR, -P.FAR, y)


def well(d=0.0):
    """Plan of both wheel wells, grown by d."""
    return twice(P.WELL_X - d, P.FAR, P.WELL_Y[0] - d, P.WELL_Y[1] + d)


def pocket():
    """Plan of the weapon pocket, open to the front."""
    p = rect(-P.ARM_X0 + P.GAP, P.ARM_X0 - P.GAP, P.POCKET_Y, P.FAR)
    return opened(p + rect(-P.DEEP[0], P.DEEP[0], P.DEEP[1], P.FAR) if P.DEEP else p)


# ---- what goes in
@dataclass(frozen=True)
class Berth(MotorSeat):
    """Motor between two long cheeks on a narrow post. They stand clear of each other and of the bulkhead, so that no
    rounded foot reaches the motor. `ribs` are the post and the cheeks; `front_x` is where the front cheek starts."""

    post: float = 0.0
    front_x: float = 0.0

    def blocks(self, floor):
        (a, b), (c, d) = self.ribs
        root, body = floor - P.GAP, self.body
        near, z = self.gap, body.hi[2] + P.GAP
        return [Box3((a, self.y - self.post / 2, root), (b, self.y + self.post / 2, body.lo[2] - self.slip)),
                Box3((c, body.lo[1] - near - self.cheek, root), (d, body.lo[1] - near, z)),
                Box3((self.front_x, body.hi[1] + near, root), (d, body.hi[1] + near + self.cheek, z))]


def berth():
    x, end = P.CRADLE_X, P.IN_X - P.APART
    front = max(x, P.DEEP[0] + P.WALL + P.APART) if P.DEEP else x
    return Berth("motor", P.MOT, P.MOTOR_X, P.WHEEL_Y, P.WHEEL_R, ((x, x + P.SILL_T), (x, end)), P.WALL, P.FIT, slip=P.GAP,
                 slot_gap=P.BUSH_R - P.MOT.collar_r, way=P.GAP, post=P.SILL_W, front_x=front)


def chassis():
    """Tub and lid of the current build with everything that goes in."""
    battery, receiver, esc = P.BAT.at(*P.BAT_AT, P.BAT_Z), P.RX.at(*P.RX_AT, P.RX_Z), P.WESC.at(*P.WESC_AT, P.WESC_Z)
    screws = [(x, y) for x, y, host in P.LID_SCREWS if host == "body"]
    solid = [s for s in screws if s[0] > P.IN_X]                       # solid rear corners carry these
    corners = tuple((*sorted((s * P.IN_X, s * P.FAR)), -P.FAR, P.WELL_Y[0]) for s in (1, -1)) if solid else ()
    hanging = tuple(Bracket((x - P.BOSS_R, P.IN_X + P.WALL / 2, y - P.BOSS_R, y + P.BOSS_R), P.BODY_TOP - P.BOSS_L, "+x")
                    for x, y in screws if (x, y) not in solid)
    return Chassis(
        Shell(liner(), P.WALL, P.FLOOR_Z, P.IN_Z, P.TOP, keep=corners, corner_r=P.UPRIGHT_R, notch_r=P.WALL_END_R, floor_r=P.CORNER_R),
        Lid(lid_seat(), P.LID_Z, P.TOP, P.FIT),
        motors=(berth(),),
        bays=(Rails("battery", battery, P.WALL, P.RIB, P.FIT, P.RIB_L / P.BAT.size[1], skip=("+y", "-y")),
              Rails("receiver", receiver, P.WALL, P.RIB, P.FIT, 2 * P.RIB_L / P.RX.size[0], skip=("+x", "-x", "+y"))),
        clamp=Clamp(P.WALL, P.STOP_W / 2, min_rib=P.TOP, over=P.SHUTTER_GAP),     # the finger alone: no rib over the motor
        loose=(("weapon ESC", esc),),
        brackets=hanging)


# ---- tub
def on_rim(e):
    """Edge of the lid or its seat that runs beside the tub's outer wall."""
    c = e.center()
    return abs(c.X) > P.LID_X - P.WALL or c.Y < P.REAR[1] + P.OUTER or P.corner_x(c.Y, P.OUTER) < abs(c.X) and c.Y > P.WELL_Y[1] + 1 \
        or P.rear_x(c.Y, P.OUTER) < abs(c.X) and c.Y < P.WELL_Y[0] - 1


def bottom_rounded(solid, z, r, pick=lambda e: True):
    """The solid with the picked edges at height z rounded."""
    s = solid.solids()[0]
    flat = [e for e in s.edges() if abs(e.center().Z - z) < P.EPS and abs(e.bounding_box().size.Z) < P.EPS]
    return s.fillet(r, [e for e in flat if pick(e)])


def block():
    """The tub's outside with the weapon pocket and the wheel wells."""
    plate = outside().sketch() & behind(P.FRONT[1])
    b = plan(plate - pocket() - opened(well() & outside().sketch(P.OUTER)), P.FLOOR_Z, P.TOP)
    x, y = P.DEEP or (P.ARM_X0, P.POCKET_Y)      # around the pocket the lid lies on flat tops, clear of the round corners
    b -= plan(rect(-x - P.WALL, x + P.WALL, y - P.WALL, max(P.POCKET_Y, y + 2 * P.WALL)), P.LID_Z, P.FAR)
    seat = outside().sketch(P.RIM) & twice(P.ARM_X0 - P.GAP, P.FAR, P.FRONT[1] - P.OUTER, P.FAR)
    return b - plan(seat, P.LID_Z, P.FAR)        # the lid's seat runs out to the front over the arms' tongues


def tip_cuts():
    """Blunts the front tips of the slanted corner walls, with round corners where the rest of the wall begins."""
    x0, x1, y = P.ARM_X0 + 2 * P.CORNER_R, P.corner_x(P.FRONT[1], P.OUTER) + P.TIP_BLUNT, P.FRONT[1] - P.OUTER
    c = plan(opened(rect(x0, x1, y, P.FAR)), P.IN_Z, P.FAR)
    return both(bottom_rounded(c, P.IN_Z, P.CORNER_R, lambda e: e.center().X > x0 + P.EPS and e.center().Y < P.FAR - P.UPRIGHT_R))


def round_feet(tub):
    """Round inside corners where the fittings and the lid's seat meet the walls."""
    return rounding.soften(tub, P.CORNER_R, min_turn=P.CORNER_TURN, order="longest", checks=(rounding.watertight,))


def body():
    top, cuts = P.LID_Z, [tip_cuts()]
    w = P.BUSH_R + P.CORNER_R + P.FIT          # flare of the motor slots for the rounded roots of the lid's tabs
    flare = polygon((P.WHEEL_Y - w, top), (P.WHEEL_Y + w, top), (P.WHEEL_Y, top - w))
    cuts.append(both(side_plate(flare, P.IN_X - P.WALL, P.WELL_X + P.WALL)))
    for x, y, host in P.LID_SCREWS:
        if host == "body":             # the insert's bore runs right through the corner or the boss
            z = 0 if x > P.IN_X else P.IN_Z + P.CORNER_R
            cuts.append(both(bd.Pos(x, y, z) * bd.Cylinder(P.INSERT_R, top - z, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))))
    return drill(chassis().tub(cuts=cuts, block=block(), finish=round_feet), "body")


# ---- lid
def lid():
    x, y = P.SWITCH_AT
    a, b = (v + 2 * p for v, p in zip(P.SWITCH.size, P.SWITCH_PLAY))
    holes = [plan(bd.Pos(x, y) * bd.RectangleRounded(a, b, P.CORNER_R), 0, P.FAR)]
    if P.WINDOW:
        x, y, a, b = P.WINDOW
        holes.append(plan(bd.Pos(x, y) * bd.RectangleRounded(a, b, P.CORNER_R), 0, P.FAR))

    def finish(plate):
        """Notches for the wells, the rim's round seat, and round roots of the tabs under the lid."""
        plate = plate - plan(well(P.LID_SLOT), 0, P.FAR)              # flush with the tabs
        return soften(bottom_rounded(plate, P.LID_Z, P.CORNER_R, on_rim))
    return drill(chassis().lid(cuts=holes, finish=finish), "lid")


# ---- arms
def tongue():
    """Plan of the right tongue: a band along the inside of the slanted corner wall, its end cut square to the wall."""
    nx, ny = P.corner_normal()
    d0, d1, y0 = P.OUTER + P.GAP, P.OUTER + P.TONGUE_T, P.FRONT[1] + P.WALL

    def at(run, depth):        # run along the wall from its front end, depth below its outer face
        return P.FRONT[0] - ny * run + nx * depth, P.FRONT[1] + nx * run + ny * depth

    slope = (P.SIDE_F[1] - P.FRONT[1]) / (P.SIDE_F[0] - P.FRONT[0])
    (xa, ya) = at(P.TONGUE_L, d1)
    return polygon((P.ARM_X0, y0), (P.corner_x(y0, d0), y0), at(P.TONGUE_L, d0), (xa, ya), (P.ARM_X0, ya + (P.ARM_X0 - xa) * slope))


def arm(s, pid):
    """Upright plate, printed flat so the layers lie square to the axle; its tongue fills the tub's front corner."""
    r, y0 = P.ARM_R, P.FRONT[1] + P.GAP
    c = (P.ARM_Z0 + P.ARM_Z1) / 2
    f = bd.Pos(y0 + r, c) * bd.SlotOverall(P.ARM_Z1 - P.ARM_Z0, 2 * r, rotation=90)
    z0 = P.IN_Z + P.TONGUE_LIFT
    lead = 0.7 * r                 # the root runs into the round end without a notch
    f += polygon((y0, z0), (y0 + lead, P.ARM_Z0 + r - r * math.sqrt(1 - 0.3 ** 2)), (y0 + lead, P.BODY_TOP), (y0, P.BODY_TOP))
    a = side_plate(f, P.ARM_X0, P.ARM_X1)
    a += plan(tongue(), z0, P.BODY_TOP)
    a = soften(a)
    y, z = P.AXIS_Y, P.AXIS_Z
    if s > 0:
        c = cyl_x(P.SINK_R, 0, P.ARM_X0 + P.MOTOR_SINK, y, z)
        c += cbox(0, P.ARM_X0 + P.MOTOR_SINK, y, P.FAR, z - P.SINK_R, z + P.SINK_R)      # open to the front, no thin horns
        c = c.solids()[0]
        a -= c.fillet(P.CORNER_R, [e for e in c.edges() if e.center().X > P.ARM_X0 and e.center().Y < P.AXIS_Y + 2 * P.SINK_R and e.bounding_box().size.X < P.EPS])
        ch = plan(bd.Pos(0, (P.LEAD_Y0 - P.FAR + P.LEAD_Y1) / 2) * bd.Rectangle(2 * P.LEAD_X, P.LEAD_Y1 - P.LEAD_Y0 + P.FAR), z - P.LEAD_H / 2, z + P.LEAD_H / 2)
        ch = ch.solids()[0]
        a -= ch.fillet(P.CORNER_R, [e for e in ch.edges() if abs(e.center().X) > P.LEAD_X - P.EPS or e.center().Y > P.LEAD_Y1 - P.EPS])
    else:
        a -= cyl_x(P.BEARING_LIP_R, 0, P.FAR, y, z)
        a -= cyl_x(P.BEARING["od"] / 2, P.ARM_X1 - P.BEARING["w"], P.FAR, y, z)
    nx, ny = P.corner_normal()
    for z in P.ARM_SCREW_Z:        # insert bores run through the tongue
        at = bd.Plane(origin=(P.corner_x(P.ARM_SCREW_Y), P.ARM_SCREW_Y, z), z_dir=(nx, ny, 0))
        a -= at * bd.Cylinder(P.INSERT_R, 2 * P.TONGUE_T, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return drill(for_side(s, a), pid)


# ---- wheels
def hub():
    """Right hub: closed black disc with a rim, boss on the motor's D-shaft."""
    x0, x1, y, z = P.WHEEL_X0, P.WHEEL_X1, P.WHEEL_Y, P.WHEEL_R
    r, mid = P.WHEEL_R - P.TYRE_T, (x0 + x1) / 2
    h = cyl_x(r, x0, x1, y, z) - cyl_x(r - P.HUB_RIM_T, x0 - 1, mid - P.HUB_WEB_T / 2, y, z) \
        - cyl_x(r - P.HUB_RIM_T, mid + P.HUB_WEB_T / 2, x1 + 1, y, z)
    h += cyl_x(P.HUB_BOSS_R, x0, x1, y, z)
    bore = cyl_x(P.SHAFT_R, x0 - 1, x1 + 1, y, z) - cbox(x0 - 1, x1 + 1, y - P.SHAFT_R, y + P.SHAFT_R, z + P.SHAFT_FLAT, z + P.WHEEL_R)
    return h - bore


def tyre():
    x0, x1, y, z = P.WHEEL_X0, P.WHEEL_X1, P.WHEEL_Y, P.WHEEL_R
    t = cyl_x(P.WHEEL_R, x0, x1, y, z)
    if P.TYRE_ROUND:
        t = bd.fillet(t.edges().filter_by(bd.GeomType.CIRCLE), P.TYRE_ROUND)
    return t - cyl_x(P.WHEEL_R - P.TYRE_T, x0 - 1, x1 + 1, y, z)
