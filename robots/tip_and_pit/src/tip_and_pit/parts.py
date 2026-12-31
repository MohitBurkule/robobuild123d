"""Tip and Pit parts, one function per made part, in world coordinates at rest.

The tub and the lid come from robot.cad.chassis, with this robot's round back, motor plate and hinge lugs added."""
import math
from dataclasses import dataclass
from functools import partial

import build123d as bd

from robot.cad.bay import Box3
from robot.cad.chassis import Bracket, Chassis, Clamp, Cradle, Lid, MotorSeat, Plan, Press, Rails, Shell, Stop
from robot.cad.parts_lib import both, mirror_of as mirrored, rod_x, rod_z, single as one, span
from robot.cad.rounding import at_mid, closed_mesh, inside_edges, no_new_slivers, soften
from robot.shapes import pair

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def rounded(solid, first=None):
    """All inside corners of a print round, except in the room of a bought part and in the slot between the motor plate and
    the screw column, which is too narrow. Corners that `first(point)` picks go first: some refuse once their neighbours are round."""
    keep = [*bought_boxes(), span(P.PLATE_X + P.PLATE_T - P.EPS, P.COLUMN_X + P.EPS, P.SPLIT_Y - 1, COLUMN_Y + 1, -P.HALF_H, P.HALF_H)]
    how = {"nudges": (1.0, 1 + P.NOTCH_STEP / P.NOTCH_R), "min_turn": P.NOTCH_TURN, "checks": (closed_mesh(), no_new_slivers)}

    def free(p):
        return not any(b.is_inside(p) for b in keep)
    if first:
        solid = soften(solid, P.NOTCH_R, at_mid(lambda p: free(p) and first(p)), upright=None, order="longest", **how)
    return one(soften(solid, P.NOTCH_R, at_mid(free), **how))


def goes_first(p):
    """Where the back of the rear screw column meets the walls, and round the roots of the hinge lugs."""
    return p.X > P.COLUMN_X and abs(p.Y - P.SPLIT_Y) < P.EPS or abs(p.Y - P.FRONT_Y) < P.EPS


# ------------------------------------------------------------------------------------------------ body
def body_section(inset, top, bottom):
    """Side view (y, z): square front between `bottom` and `top`, round back on the axle that stands above the lid."""
    r, front, step = P.BARREL_R - inset, P.FRONT_Y - inset, P.STEP_Y - inset
    far = 2 * P.BARREL_R

    def rect(y0, y1, z0, z1):
        return bd.Pos((y0 + y1) / 2, (z0 + z1) / 2) * bd.Rectangle(y1 - y0, z1 - z0)

    outline = bd.Circle(r) + rect(0, front, bottom, top)
    return bd.Plane.YZ * (outline - rect(step, front + far, top, top + far) - rect(-far, front + far, bottom - far, bottom))


def slab(section, half):
    return bd.Pos(-half, 0, 0) * bd.extrude(section, 2 * half, dir=(1, 0, 0))


def body():
    return slab(body_section(0, P.HALF_H, -P.HALF_H), P.HALF_W)


def cavity():
    """Inside of the walls, with one flat ceiling at the lid's underside."""
    flat = bd.Plane.YZ * bd.Pos(0, P.LID_Z - P.WHEEL_R) * bd.Rectangle(4 * P.WHEEL_R, 2 * P.WHEEL_R)
    space = one(slab(body_section(P.WALL, P.LID_Z, P.IN_BOT) & flat, P.IN_X))
    # the round back meets the end walls in a rounded corner
    return space.fillet(P.NOTCH_R + P.NOTCH_STEP, space.edges().filter_by(bd.GeomType.CIRCLE))


def corner_relief(up):
    """Rounds an outside corner of tub (up) or lid under the rounded inside corner of the other, at the split."""
    r = P.NOTCH_R + P.FIT
    s = 1 if up else -1
    y, z, out = P.SPLIT_Y, P.LID_Z if up else 0, P.HALF_W + 1
    return span(-out, out, *sorted((y, y + s * r)), *sorted((z, z - s * r))) - rod_x(r, -out, out, y + s * r, z - s * r)


def seam(solid):
    """The outside edge where tub and lid meet at the rear, rounded on both."""
    edge = [e for e in solid.edges() if (e @ 0.5 - bd.Vector((e @ 0.5).X, P.REAR_Y, 0)).length < P.EPS]
    return solid.fillet(P.NOTCH_R, edge)


def lid_zone(gap=0.0):
    """Space the lid owns: the top plate and the back above the axle."""
    out = P.HALF_W + 1
    return span(-out, out, P.REAR_Y - 1, P.FRONT_Y + 1, P.LID_Z - gap, P.WHEEL_R) + \
        span(-out, out, P.REAR_Y - 1, P.SPLIT_Y + gap, -gap, P.WHEEL_R)


def screw_spots():
    return [(sx * P.SCREW_X, y) for sx in (1, -1) for y in (P.SCREW_YF, P.SCREW_YR)]


@dataclass(frozen=True)
class PlateSeat(MotorSeat):
    """Saddles with a rib along each side of the motor, whose gearbox bears on a plate `plate` thick inside the body's end
    wall. The shaft passes that wall in a round hole of radius `hole`: the motor slides in before it lifts out."""

    plate: float = 0.0
    hole: float = 0.0

    def blocks(self, floor):
        ribs = super().blocks(floor)
        x0, x1 = min(a for a, _ in self.ribs), max(b for _, b in self.ribs)
        long = Cradle(self.name, self.body, ((x0, x1),), self.cheek, self.motor.height / 2, self.gap).blocks(floor)[1:]
        return [*ribs, *long]

    def cuts(self, outside, top):
        face = self.body.hi[0] + self.plate
        slot = super().cuts(face - P.EPS, top)
        return [*slot, rod_x(self.hole, face, outside + 1, self.y, self.z)]


class Hold(Clamp):
    """The lid's finger behind the can; the shaft hole has no slot that a tab would have to close."""

    def blocks(self, seat, lid, outside):
        return super().blocks(seat, lid, outside)[:-1]


def lug(x):
    """Hinge lug on the front wall: round nose on a wedge-shaped root."""
    nose = rod_x(P.LUG_R, x - P.LUG_W / 2, x + P.LUG_W / 2, P.HINGE_Y, P.HINGE_Z)
    root = span(x - P.LUG_W / 2, x + P.LUG_W / 2, P.FRONT_Y - P.ROOT, P.HINGE_Y, P.HINGE_Z - P.LUG_R, P.HINGE_Z + P.LUG_R)
    return nose + root


# ---- bought parts where they lie
def left(b):
    """The left motor's box from the right one's."""
    return Box3((-b.hi[0], *b.lo[1:]), (-b.lo[0], *b.hi[1:]))


PACK = P.BAT_PACK.at(0, P.BAT_Y, P.IN_BOT + P.SIT)
BOARD = P.BOARD.at(0, P.ESC_Y, P.ESC_Z - P.ESC_T / 2)
SWITCH = P.SLIDER.at(P.SW_X, P.SW_Y, P.IN_BOT + P.SIT)
END_X = P.BAT_L / 2 + P.FIT              # inner face of the ribs at the pack's ends; the board lies on their tops
SHELF = BOARD.lo[2] - P.NOTCH_R - P.FIT  # what stands beside those ribs is lower: its rounded root stays off the board
COLUMN_Y = P.MOT.width / 2 + P.FIT + P.RIB
SEAT = PlateSeat(
    "motor", P.MOT, P.MOTOR_X, 0.0, 0.0, cheek=P.RIB, gap=P.FIT, under=P.SLIDE, way=0.0, slot_gap=P.COLLAR_ROOM, plate=P.PLATE_T, hole=P.SPIGOT_HOLE,
    ribs=((P.MOTOR_X + P.MOT.back + 2 * P.RIB, P.MOTOR_X + P.MOT.back + 3 * P.RIB), (P.PLATE_X - 2 * P.RIB, P.PLATE_X + P.PLATE_T / 2)))


def board_seat():
    """The board on the pack's end ribs: a post at each end, clear of its solder pads, and two behind it."""
    ends = tuple(Stop(s, P.RIB, P.RIB, P.ESC_T, P.FIT) for s in (1, -1))
    heels = tuple(Stop(-1, 3 * P.RIB / 2, P.RIB, P.ESC_T, P.FIT, s * (END_X - P.RIB / 2), axis=1) for s in (1, -1))
    return Cradle("receiver", BOARD, ((END_X, END_X + P.RIB), (-END_X - P.RIB, -END_X)), stops=ends + heels)


def switch_box():
    """Closed walls round the switch, for `finished_tub`."""
    half, up = P.SW_W / 2 + P.SW_FIT + P.RIB, P.SW_H - P.SW_LIP
    sides = tuple(Stop(s, P.SW_L / 2 + P.SW_FIT + P.RIB, P.RIB, up, P.SW_FIT) for s in (1, -1))
    return Cradle("switch", SWITCH, ((P.SW_X - half, P.SW_X + half),), P.RIB, up, P.SW_FIT, P.SIT, sides)


BODY = Plan.rect(P.HALF_W, P.REAR_Y, P.FRONT_Y)
CHASSIS = Chassis(
    # `rounded` does the inside corners; the column of the rear lid screw runs from the motor plate into the end wall
    Shell(BODY, P.WALL, -P.HALF_H, P.IN_BOT, P.LID_Z, corner_r=0.0, notch_r=0.0,
          keep=tuple((*sorted((s * P.COLUMN_X, s * P.HALF_W)), P.SPLIT_Y, COLUMN_Y) for s in (1, -1))),
    Lid(Plan.rect(P.HALF_W, P.SPLIT_Y, P.FRONT_Y), P.LID_Z, P.HALF_H),
    motors=(SEAT,),
    bays=(Rails("battery", PACK, P.RIB, SHELF - P.IN_BOT, P.FIT, lap=P.CORNER_LAP), board_seat()),
    presses=(*(Press("motor", b, P.RIB, P.RIB_L, P.SLIDE, P.PRESS_OUT) for b in (SEAT.body, left(SEAT.body))),
             Press("receiver", BOARD, P.RIB, P.ESC_W / 2, P.SLIDE, spread=(P.BAT_L - P.RIB) / 2 / P.ESC_L),
             Press("switch", SWITCH, 2 * P.RIB, 2 * P.RIB, P.SLIDE, spread=0.0)),
    clamp=Hold(P.RIB, P.FINGER, min_rib=P.HALF_H),
    loose=(("switch", SWITCH),),
    brackets=(Bracket.at_wall(BODY, P.WALL, P.SCREW_X, P.SCREW_YF, P.BOSS_OD / 2, P.LID_Z - P.BOSS_H),),
)


def bought_boxes():
    """Bought parts with their play: no rounding reaches into these."""
    motor = SEAT.room.grown(2 * P.FIT)
    return [b.solid() for b in (motor, left(motor), PACK.grown(P.FIT + P.EPS), BOARD.grown(P.FIT + P.EPS), SWITCH.grown(2 * P.FIT))]


# ---- tub
def bearing_plate():
    """Plate that the right gearbox bears on."""
    return span(P.PLATE_X, P.PLATE_X + P.PLATE_T, P.SPLIT_Y, COLUMN_Y, P.IN_BOT - P.ROOT, P.PLATE_TOP)


def stop_foot():
    """Joins the post at the board's right end to the rib beside it."""
    return span(END_X, P.ESC_L / 2 + P.FIT + P.RIB, P.ESC_Y - P.RIB, P.ESC_Y + P.RIB, P.IN_BOT - P.ROOT, BOARD.lo[2])


def switch_slot():
    """Slot in the belly for the slider."""
    y, slot = P.SW_L / 2 + P.SW_FIT, P.SW_SLOT_W / 2
    low, high = -P.HALF_H - 1, P.IN_BOT
    x = P.SW_W / 2 + P.SW_FIT
    return bd.Pos(P.SW_X, P.SW_Y, 0) * (span(-slot, slot, -P.SW_SLOT_L / 2, y, low, high) + span(-x, x, P.SW_L / 2 - P.SW_SLOT_END, y, low, high))


def finished_tub(solid):
    """Without the lid's space, the ribs' front ends clear of the wall, with its lugs, all inside corners round."""
    ends = span(END_X - P.EPS, END_X + P.RIB + P.EPS, P.IN_F - 3 * P.NOTCH_R, P.IN_F, SHELF, BOARD.hi[2])
    solid = solid - lid_zone() - corner_relief(True) - pair(ends)
    solid = solid + [lug(x) for x in P.LUG_XS]
    # the right half is rounded once and mirrored; the switch is on the right only
    far = 2 * P.HALF_W
    half = rounded(seam(one(solid & span(0, far, -far, far, -far, far))), goes_first)
    return both(half) + [b.solid() for b in switch_box().blocks(P.IN_BOT)]


def tub():
    # the insert bores are open below, the rear ones into the shaft hole
    bores = [rod_z(P.INSERT_BORE_R, 0, P.LID_Z + 1, x, y) for x, y in screw_spots()]
    pin = rod_x(P.PIN_R, -P.HALF_W, P.HALF_W, P.HINGE_Y, P.HINGE_Z)
    cuts = [switch_slot(), pin, *bores, *ink_on("tub")]
    return CHASSIS.tub([*pair(bearing_plate()), *pair(stop_foot())], cuts, body(), cavity(), finished_tub, trims=True)


# ---- lid
def round_back():
    """The lid's rear end: it wraps down over the motors to the axle."""
    return ((body() - cavity()) & lid_zone()) & span(-2 * P.HALF_W, 2 * P.HALF_W, 2 * P.REAR_Y, 0, -P.WHEEL_R, P.WHEEL_R)


def locating_ribs():
    """Ribs that locate the lid in the tub: behind the front wall, over the board's front edge, and along the end walls."""
    top = P.LID_Z + P.ROOT
    g = P.FIT + P.NOTCH_R + 2 * P.NOTCH_STEP     # room for the rounded root next to the tub's walls
    front = span(-P.SCREW_X + P.BOSS_OD, P.SCREW_X - P.BOSS_OD, P.IN_F - g - P.RIB, P.IN_F - g, BOARD.hi[2] + P.SLIDE, top)
    side = span(P.IN_X - g - P.RIB, P.IN_X - g, P.MOT.width / 2 + 3 * P.RIB, P.SCREW_YF - P.BOSS_OD, P.LID_Z - P.LIP, top)
    return [front, *pair(side)]


def screw_seat(x, y):
    """Clearance hole and 90 degree countersink, flush at the lid face."""
    r = P.CSK_DK / 2 + P.CSK_FIT
    return rod_z(P.M2_CLEAR / 2, P.LID_Z - 1, P.HALF_H + 1, x, y) + bd.Pos(x, y, P.HALF_H - r / 2) * bd.Cone(0, r, r)


def lid():
    cuts = [*(screw_seat(x, y) for x, y in screw_spots()), ink_field(0), *letters(0).values(), *ink_on("lid")]
    return CHASSIS.lid([round_back(), *locating_ribs()], cuts, lambda solid: rounded(seam(one(solid - corner_relief(False)))))


# ------------------------------------------------------------------------------------------------ marker pattern
def saw_edge(v0, v1, teeth, flat):
    """Saw-tooth edge of the black field: (x, v) corners from v0 to v1, x counted for a black end on the robot's left."""
    step = (v1 - v0) / teeth
    pts = []
    for k in range(teeth):
        root, tip = v0 + k * step, v0 + (k + 1) * step
        pts += [(-P.INK_ROOT, root), (-P.INK_TIP, tip - flat), (-P.INK_TIP, tip)]
    return pts


def ink_shape(v0, v1, teeth, end, flat):
    """Outline of a black field from the saw-tooth edge to `end`, on the side and with the lean of this robot."""
    pts = [(-end, v0), *saw_edge(v0, v1, teeth, flat), (-end, v1)]
    if P.INK_FLIP:
        pts = [(x, v0 + v1 - v) for x, v in pts]
    return bd.make_face(bd.Polyline(*[(-P.INK_SIDE * x, v) for x, v in pts], close=True))


def touches_round(solid, edge):
    """Edge is the seam of a rounded corner."""
    return any(f.geom_type == bd.GeomType.CYLINDER and edge in f.edges() for f in solid.faces())


def inlay(sketch, key, r_in=P.PEN_R_IN, r_out=P.PEN_R):
    """Pen area as a solid in the lid's top, all its corners round (inside corners tighter)."""
    ink = one(bd.Pos(0, 0, P.HALF_H - P.INK_T - key) * bd.extrude(sketch, P.INK_T + key)).clean()
    inner = inside_edges(ink, min_turn=P.NOTCH_TURN)
    if inner:
        ink = ink.fillet(r_in, inner)
    return ink.fillet(r_out, [e for e in ink.edges().filter_by(bd.Axis.Z) if not touches_round(ink, e)])


def ink_corner_points():
    """Points along the floor of the black field's pocket, for the note in the spec that the ink fills that corner."""
    floor = ink_field(0).faces().sort_by(bd.Axis.Z)[0]
    wire = floor.outer_wire()
    n = int(wire.length / P.INK_NOTE)
    return [wire.position_at(k / n) for k in range(n)]


def ink_field(key=P.INK_KEY):
    """Black end of the lid with its saw-tooth edge."""
    y0, y1 = P.STEP_Y + P.NOTCH_R + P.INK_EDGE, P.FRONT_Y - P.INK_EDGE
    field = ink_shape(y0, y1, P.INK_TEETH, P.HALF_W - P.INK_EDGE, P.INK_FLAT)
    clear = P.CSK_DK / 2 + P.INK_EDGE
    for x, y in screw_spots():       # white corner round each screw
        if x * P.INK_SIDE > 0:
            out = 2 * P.CSK_DK
            field -= bd.Pos(P.INK_SIDE * (P.SCREW_X + out - clear), y + (out - clear) * (1 if y == P.SCREW_YF else -1)) * bd.Rectangle(2 * out, 2 * out)
    return inlay(field, key, P.NOTCH_R, P.TOOTH_R)


def ink_back(name, key=P.BACK_KEY):
    """The pattern on the round back: a skin of the barrel cut out along the middle direction of its arc."""
    _, a0, a1, teeth = P.INK_BACK[name]
    mid, half = (a0 + a1) / 2, math.radians(a1 - a0) / 2
    reach = P.BARREL_R * math.sin(half)
    # drawn flat with +v towards the lid, then stood up to face along `mid`
    plane = bd.Plane(origin=(0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, math.cos(math.radians(mid)), math.sin(math.radians(mid))))
    lean = 1 if plane.y_dir.dot(bd.Vector(0, 0, 1)) > 0 else -1
    shape = bd.Rot(0 if lean > 0 else 180, 0, 0) * ink_shape(-reach, reach, teeth, P.HALF_W - P.INK_EDGE, P.BACK_FLAT)
    prism = bd.extrude(shape, 2 * P.BARREL_R, dir=(0, 0, 1))
    prism = plane * prism.fillet(P.BACK_R, prism.edges().filter_by(bd.Axis.Z))
    # the pocket's floor runs into its sides in a round corner, so the wall under it has no notch
    floor_r = P.BARREL_R - P.BACK_T - key
    block = one(prism - rod_x(floor_r, -P.HALF_W, P.HALF_W))
    floor = [f for f in block.faces().filter_by(bd.GeomType.CYLINDER) if abs(f.radius - floor_r) < P.EPS]
    block = block.fillet(P.NOTCH_R, [e for f in floor for e in f.edges()])
    return one(block & rod_x(P.BARREL_R, -P.HALF_W, P.HALF_W))


def ink_end(key=P.BACK_KEY):
    """Black end wall of the tub."""
    y0, y1, z0, z1 = P.INK_END
    out, deep = P.INK_SIDE * P.HALF_W, P.INK_SIDE * (P.HALF_W - P.BACK_T - key)
    beyond = out + P.INK_SIDE * 2 * P.NOTCH_R
    panel = span(*sorted((beyond, deep)), y0, y1, z0, z1)
    panel = panel.fillet(P.NOTCH_R + P.EPS, panel.edges().filter_by(bd.Axis.X))
    floor = min(panel.faces().filter_by(bd.Axis.X), key=lambda f: abs(f.center().X))
    panel = panel.fillet(P.NOTCH_R, floor.edges())     # round pocket floor, as on the back
    return one(panel & span(*sorted((out, deep)), y0, y1, z0, z1))


def ink_on(host):
    """Pockets the pattern on back and end wall needs in the lid or the tub."""
    pockets = [ink_back(name, 0) for name, spot in P.INK_BACK.items() if spot[0] == host]
    return pockets + ([ink_end(0)] if host == "tub" and P.INK_END else [])


def letters(key=P.INK_KEY):
    """P, I, T as drawn on the lid, read from the front."""
    half = (P.LETTER - P.PEN) / 2      # to the middle of the outer strokes
    out = {}
    for name, strokes in P.LETTER_PEN.items():
        sk = bd.Sketch()
        for x0, y0, x1, y1 in strokes:
            sk += bd.Pos((x0 + x1) / 2 * half, (y0 + y1) / 2 * half) * bd.Rectangle(abs(x1 - x0) * half + P.PEN, abs(y1 - y0) * half + P.PEN)
        spot, turn = P.LETTER_AT[name]
        out[name] = inlay(bd.Pos(*spot) * bd.Rot(0, 0, turn) * sk, key)
    return out


def letter(k):
    return lambda: one(letters()[k])


# ------------------------------------------------------------------------------------------------ flap
def flap_section():
    """Sheet flat on +Y, folded down and back under itself round the pin; hinge axis at the origin."""
    o = bd.Vector(0, 0)
    outer = bd.CenterArc(o, P.EYE_RO, 90, P.CURL)
    inner = bd.CenterArc(o, P.EYE_RI, 90, P.CURL)
    tip = bd.Polyline(inner @ 0, (P.FLAP_LEN, P.EYE_RI), (P.FLAP_LEN, P.EYE_RO), outer @ 0)
    back = (outer % 1) * P.HEM
    hem = bd.Polyline(outer @ 1, outer @ 1 + back, inner @ 1 + back, inner @ 1)
    return bd.make_face([outer, hem, inner, tip])


def flap():
    sheet = bd.Pos(-P.FLAP_HW, 0, 0) * bd.extrude(bd.Plane.YZ * flap_section(), 2 * P.FLAP_HW)
    gap = P.LUG_W / 2 + P.LUG_GAP
    deep = P.LUG_R + P.HEM
    for x in P.LUG_XS:
        x1 = P.FLAP_HW + 1 if x == max(P.LUG_XS) else x + gap
        x0 = -P.FLAP_HW - 1 if x == min(P.LUG_XS) else x - gap
        sheet -= span(x0, x1, -deep, deep, -deep, deep)
    if P.FLAP_CORNER:
        sheet = one(sheet)
        ends = [e for e in sheet.edges().filter_by(bd.Axis.Z) if e.center().Y > P.FLAP_LEN - P.EPS]
        sheet = sheet.fillet(P.FLAP_CORNER, ends)
    return one(bd.Pos(0, P.HINGE_Y, P.HINGE_Z) * bd.Rot(-P.FLAP_TILT, 0, 0) * sheet)


def hinge_pin():
    end = max(P.LUG_XS) + P.LUG_W / 2
    return one(rod_x(P.PIN_R, -end, end, P.HINGE_Y, P.HINGE_Z))


# ------------------------------------------------------------------------------------------------ wheels
def hub_inlay(sketch, key):
    """Black area let into the hub's outer face."""
    out = P.WHEEL_IN + P.WHEEL_W - P.HUB_RECESS
    return bd.Pos(out - P.MARK_T - key, 0, 0) * one(bd.extrude(bd.Plane.YZ * sketch, P.MARK_T + key, dir=(1, 0, 0)))


def hub_ring(key=P.INK_KEY):
    return hub_inlay(bd.Circle(P.HUB_R) - bd.Circle(P.HUB_R - P.RING_T), key)


def hub_mark(key=P.INK_KEY):
    mark = bd.Sketch()
    for angle, width, reach in P.SLOT_ARMS:
        mark += bd.Rot(0, 0, angle) * bd.Pos(reach / 2, 0) * bd.SlotCenterToCenter(reach - width, width)
    return hub_inlay(mark, key)


def hub_r():
    """Printed hub: a cup open to the robot, closed by a disc at its outer end, and a long boss that reaches the gearbox."""
    x0, out = P.WHEEL_IN, P.WHEEL_IN + P.WHEEL_W - P.HUB_RECESS
    body_ = rod_x(P.HUB_R, x0, out) - rod_x(P.HUB_R - P.RIM_T, x0 - 1, out - P.WEB_T)
    body_ += rod_x(P.BOSS_R, x0, out) + rod_x(P.SPIGOT_R, P.SPIGOT_IN, x0 + P.EPS)
    bore = P.MOT.d_bore(P.SPIGOT_IN - 1, P.MOTOR_X + P.MOT.tip + P.FIT, 0, 0, P.BORE_FIT)
    return one(body_ - bore - hub_ring(0) - hub_mark(0))


def tyre_r():
    x0, x1 = P.WHEEL_IN, P.WHEEL_IN + P.WHEEL_W
    return one(rod_x(P.WHEEL_R, x0, x1) - rod_x(P.HUB_R - P.TYRE_FIT, x0 - 1, x1 + 1))


PARTS = {
    "tub": tub, "lid": lid, "ink_field": ink_field, "ink_p": letter("p"), "ink_i": letter("i"), "ink_t": letter("t"),
    **{name: partial(ink_back, name) for name in P.INK_BACK}, **({"ink_end": ink_end} if P.INK_END else {}),
    "flap": flap, "hinge_pin": hinge_pin,
    "hub_r": hub_r, "hub_l": mirrored(hub_r),
    "ring_r": hub_ring, "ring_l": mirrored(hub_ring), "mark_r": hub_mark, "mark_l": mirrored(hub_mark), "tyre_r": tyre_r, "tyre_l": mirrored(tyre_r),
}
