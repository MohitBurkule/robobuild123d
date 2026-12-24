"""For Box Sake parts, one function per made part, in world coordinates (wheels: axle frame). The floor is the tub of
robot.cad.chassis and the shell its lid; the sloped nose, the walls and the screw posts are this robot's own solids."""
import math

import build123d as bd

from robot.cad.bay import Box3
from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Plan, Shell, Stop
from robot.cad.parts_lib import both, mirrored, one, rod_x, rod_z, side_profile, span, Tyre
from robot.cad.rounding import round_inside

from . import params as P

TOP = ((P.BODY_HW, P.REAR_Y, 0), (P.BODY_HW, P.TAB_Y0, P.BLEND), (P.TAB_HW, P.TAB_Y0, P.PLAN_R),
       (P.TAB_HW, P.TAB_Y1, P.PLAN_R), (P.BODY_HW, P.TAB_Y1, P.BLEND))                         # flat top and side blocks
PLAN = Plan((*TOP, (P.BODY_HW, P.NOSE_Y0, P.BLEND), (P.NOSE_HW, P.NOSE_Y0, 0), (P.NOSE_HW, P.TIP_Y, 0)))


def _chassis():
    s, r = P.SNUG, P.RIB
    motors = tuple(MotorSeat(f"{name} motor", P.MOT, P.MOTOR_X, y, P.AXLE_Z, ((P.SADDLE_X, P.BODY_HW),), r, s, s,
                             Stop.behind(P.MOT, r, 0, s), P.SHAFT_ROOM - P.MOT.collar_r, P.MOTOR_H - P.SKIN, P.LIFT)
                   for name, y in zip(("front", "rear"), P.AXLES))
    battery, board = (part.at(x, y, P.DECK_Z + P.LIFT) for part, x, y in ((P.PACK, P.BAT_X, P.BAT_Y), (P.BOARD, P.ESC_X, P.ESC_Y)))
    left, gap = P.APART - P.SADDLE_X, board.lo[0] - battery.hi[0] - 2 * s
    # the outer ends of both lie against the bosses of the dome screws, the front of the pack against the end of the switch block
    pack = Cradle("battery", battery, ((left, left + P.BAT_L / 8),), r, P.BAT_H / 2, s, P.LIFT,
                  (Stop(-1, P.BAT_L / 8, r, P.BAT_H / 2, s, 3 * P.BAT_L / 8, axis=1),))
    receiver = Cradle("receiver", board, ((P.ESC_X - P.ESC_L / 4, -left),), P.ROW_HW + r - P.ESC_W / 2 - s, P.ESC_H, s, P.LIFT,
                      (Stop(-1, r, gap, P.ESC_H, s),))
    seat = P.SW_SEAT, P.SW_SEAT + P.SW_FLANGE_T, P.SW_Z + P.SW_BACK
    flange, case = (Box3((P.SW_X - P.SW_FLANGE_W / 2, P.SW_Y - half, z0), (P.SW_X + P.SW_FLANGE_W / 2, P.SW_Y + half, z1))
                    for half, z0, z1 in ((P.SW_FLANGE_L / 2, *seat[:2]), (P.SW_PINS, *seat[1:])))
    return Chassis(Shell(PLAN, P.SKIN, P.BELLY_Z, P.DECK_Z, P.CEIL_Z, corner_r=0, notch_r=0),
                   Lid(Plan((*TOP, (P.BODY_HW, P.CREASE_Y, 0))), P.CEIL_Z, P.TOP_Z, play=(P.TAB_R + P.SKIN) / 2),       # clear of the rounded edge above and of the walls below
                   motors, (pack, receiver), loose=(("switch flange", flange), ("switch", case)))


CHASSIS = _chassis()


# ------------------------------------------------------------------------------------------------ outer skin
def slope_z(y, depth=0.0):
    """Height of the front slope at `y`, `depth` below its surface."""
    return P.TOP_Z - (y - P.CREASE_Y) * P.SLOPE - depth * P.SLOPE_LEN


def under_slope(inset, x):
    """Everything below the flat top and the front slope, both moved in by `inset`."""
    top = P.TOP_Z - inset - (P.TOP_EXTRA if inset >= P.SKIN else 0)
    crease = P.CREASE_Y + (P.TOP_Z - inset * P.SLOPE_LEN - top) / P.SLOPE
    far = P.TIP_Y
    return side_profile([(P.REAR_Y + inset, 0), (P.REAR_Y + inset, top), (crease, top), (far, slope_z(far, inset)), (far, -P.TOP_Z),
                         (P.REAR_Y + inset, -P.TOP_Z)], -x, x)


def nose_block(inset):
    """Wide front between its rear wall and the leading edge, ends leaning in."""
    lean = inset * math.hypot(1, P.NOSE_LEAN)

    def half(z):
        return P.NOSE_HW - lean - (z - P.TIP_Z) * P.NOSE_LEAN
    z0, z1 = -1.0, P.TOP_Z
    ends = bd.make_face(bd.Polyline((-half(z0), z0), (half(z0), z0), (half(z1), z1), (-half(z1), z1), close=True))
    y0 = P.NOSE_Y0 + inset
    block = bd.Pos(0, y0, 0) * bd.extrude(bd.Plane.XZ * ends, -(P.TIP_Y - y0))
    block = one(block & under_slope(inset, P.NOSE_HW + 1))
    ridge = [e for e in block.edges() if abs((e @ 0.5).X) > P.BODY_HW and abs((e @ 1 - e @ 0).Y) > P.NOSE_R
             and abs((e @ 0.5).Z - slope_z((e @ 0.5).Y, inset)) < P.EPS]
    block = one(block.fillet(P.NOSE_R - inset, ridge))
    return block


def body_form(inset=0.0):
    """The whole outline moved in by `inset`; its underside is open-ended."""
    box = under_slope(inset, P.BODY_HW - inset)
    tab = span(-P.TAB_HW + inset, P.TAB_HW - inset, P.TAB_Y0 + inset, P.TAB_Y1 - inset, -1, P.TOP_Z - inset - (P.TOP_EXTRA if inset >= P.SKIN else 0))
    r = max(P.PLAN_R - inset, P.TAB_R / 2)
    plan = tab.fillet(r, tab.edges().filter_by(bd.Axis.Z))
    if not inset:                                               # outer top edges only: filleted apart, or one rounding runs on into the other
        plan = plan & tab.fillet(P.TAB_R, [e for e in tab.edges().filter_by(bd.Axis.Y) if (e @ 0.5).Z > 0])
    tab = plan
    form = one(box + tab + nose_block(inset))
    if 0 < inset < P.SKIN:
        return form
    # rounded corners where the plan steps in
    x, r = P.BODY_HW - inset, P.BLEND + max(inset - P.SKIN, 0)
    limit = under_slope(inset, P.TAB_HW)
    for y, away in ((P.TAB_Y0 + inset, -1), (P.TAB_Y1 - inset, 1), (P.NOSE_Y0 + inset, -1)):
        cove = span(x - r / 2, x + r, y - away * r / 2, y + away * r, -1, P.TOP_Z) - rod_z(r, -2, P.TOP_Z + 1, x + r, y + away * r)
        form += both(max(cove.solids(), key=lambda c: c.volume) & limit)
    form = one(form)
    if inset:
        return form
    # round the top rear edge of the nose, from the corner arc outwards
    y0 = P.NOSE_Y0
    back = [e for e in form.edges() if abs((e @ 0.5).X) > x and y0 - r < (e @ 0.5).Y < y0 + P.EPS and abs((e @ 0.5).Z - slope_z((e @ 0.5).Y)) < P.EPS]
    return one(form.fillet(P.BACK_R, back))


def above(z):
    return span(-P.NOSE_HW - 1, P.NOSE_HW + 1, P.REAR_Y - 1, P.TIP_Y + 1, z, P.TOP_Z + 1)


# ------------------------------------------------------------------------------------------------ shell
def shell():
    """Top, front slope, side blocks and nose in one skin, printed upside down."""
    lip = side_profile([(P.LIP_Y, P.BELLY_Z), (P.TIP_Y, P.TIP_Z), (P.TIP_Y, P.TIP_Z + P.TIP_T), (P.LIP_Y, slope_z(P.LIP_Y, P.SKIN / 2))], -P.NOSE_HW, P.NOSE_HW)
    outer = body_form()
    room = body_form(P.SKIN)
    skin = outer & above(P.BELLY_Z)
    skin = skin + (outer & lip)
    wall, high = P.BODY_HW + P.BLEND, P.TOP_Z - P.ROOT
    adds = []
    for x, y in P.DOMES:                                        # posts grown out of the side wall, flush with the side block's end wall
        out = 1 if y > P.ROW_Y else -1
        near = (P.TAB_Y1 - P.SKIN) if out > 0 else (P.TAB_Y0 + P.SKIN)
        post_ = span(x - P.BOSS_R, wall, near, y + out * P.BOSS_R, P.DOME_BOSS_Z, high)
        adds.append(both(post_.fillet(P.PLAN_R, [e for e in post_.edges().filter_by(bd.Axis.Z) if (e @ 0.5).X < x]) & outer))
    adds.append(both(rod_z(P.HOLE_R + P.HOLE_WALL, P.FRONT_BOSS_Z, P.TOP_Z, P.HOLE_X, P.HOLE_Y) & outer))
    cuts = [both(rod_z(P.M2_CLEAR / 2, 0, P.TOP_Z + 1, x, y)) for x, y in P.DOMES]
    sink = bd.Pos(P.HOLE_X, P.HOLE_Y, P.FRONT_HEAD_Z - P.HOLE_R / 2) * bd.Cone(0, P.HOLE_R, P.HOLE_R)       # 90 deg seat of the countersunk head
    cuts.append(both(rod_z(P.HOLE_R, P.FRONT_HEAD_Z, P.TOP_Z + 1, P.HOLE_X, P.HOLE_Y) + sink + rod_z(P.M2_CLEAR / 2, 0, P.TOP_Z, P.HOLE_X, P.HOLE_Y)))
    g = P.SHAFT_ROOM
    for y in P.AXLES:
        slot = rod_x(g, P.BODY_HW - 2 * P.SKIN, P.BODY_HW + 1, y, P.AXLE_Z) + span(P.BODY_HW - 2 * P.SKIN, P.BODY_HW + 1, y - g, y + g, 0, P.AXLE_Z)
        cuts.append(both(slot))
    body = CHASSIS.lid([skin - room, *adds], cuts)
    core = body_form(P.SKIN / 2)
    body = one(round_inside(one(body), P.ROOT_R, r_along=P.BLEND, axis="Z", where=core.is_inside))          # the outside keeps its crisp steps
    # break the rims of the two holes in the slope, sharp on their uphill side
    rims = [e for e in body.edges().filter_by(bd.GeomType.ELLIPSE)
            if math.hypot(abs(e.center(bd.CenterOf.BOUNDING_BOX).X) - P.HOLE_X, e.center(bd.CenterOf.BOUNDING_BOX).Y - P.HOLE_Y) < P.EPS and (e @ 0.5).Z > P.FRONT_HEAD_Z + 1]
    assert len(rims) == 2, f"expected the rims of two holes, got {len(rims)}"
    return one(body.fillet(P.RIM_R, rims))


# ------------------------------------------------------------------------------------------------ base
def post(x0, x1, y0, y1, top):
    """Rib or post standing on the floor."""
    return span(x0, x1, y0, y1, P.DECK_Z - P.ROOT, top)


def switch_block():
    """The switch drops onto this from inside, its lever hangs in the belly slot."""
    half = P.SW_FLANGE_L / 2 + P.SW_MARGIN
    (l, w), z0 = P.SW_SLOT, P.BELLY_Z - 1
    cuts = [span(P.SW_X - l / 2, P.SW_X + l / 2, P.SW_Y - w / 2, P.SW_Y + w / 2, z0, P.SW_SEAT + 1)]
    cuts += [rod_z(P.INSERT_R, z0, P.SW_SEAT + 1, P.SW_X, P.SW_Y + s * P.SW_HOLE) for s in (1, -1)]
    return [post(P.SW_X - P.SW_BLOCK_W / 2, P.SW_X + P.SW_BLOCK_W / 2, P.SW_Y - half, P.SW_Y + half, P.SW_SEAT)], cuts


def screw_bosses():
    adds, cuts = [], []
    for x, y in P.DOMES:                                        # same footprint as the shell's post, back in the cradle rib
        front = y > P.ROW_Y
        rib = P.ROW_Y + math.copysign(P.ROW_HW + P.RIB / 2, y - P.ROW_Y)
        near = P.TAB_Y1 - P.SKIN - P.FIT - P.PLAN_R if front else P.TAB_Y0 + P.SKIN + P.FIT + P.PLAN_R      # past the rounded step of the wall
        boss = post(x - P.BOSS_R, P.BODY_HW - P.SKIN - P.FIT + 1, near, rib, P.DOME_BOSS_Z)
        adds.append(both(boss.fillet(P.TAB_R, [e for e in boss.edges().filter_by(bd.Axis.Z) if abs((e @ 0.5).Y - near) < P.EPS])))
        cuts.append(both(rod_z(P.INSERT_R, P.BELLY_Z + P.HOLE_WALL, P.TOP_Z, x, y)))
        # the post above has a rounded root on the side wall
        c, z, wall = P.ROOT_R + P.FIT, P.DOME_BOSS_Z, P.BODY_HW - P.SKIN - P.FIT
        cuts.append(both(bd.Pos(0, y, 0) * bd.extrude(bd.Plane.XZ * bd.make_face(bd.Polyline(
            (wall - c, z + P.EPS), (wall + 2, z + P.EPS), (wall + 2, z - c - 2), close=True)), 2 * P.BOSS_R + P.RIB, both=True)))
    x, y = P.HOLE_X, P.HOLE_Y
    adds.append(both(rod_z(P.BOSS_R, P.BELLY_Z, P.FRONT_BOSS_Z, x, y)))
    cuts.append(both(rod_z(P.INSERT_R, P.BELLY_Z + P.HOLE_WALL, P.TOP_Z, x, y)))
    adds.append(both(post(x - P.BOSS_R, P.SADDLE_X + P.BOSS_R, P.AXLE_FY + P.MOTOR_W / 2 + P.SNUG + P.RIB / 2, y, P.FRONT_BOSS_Z)))
    return adds, cuts


def base_room():
    """Everything the floor part may fill: inside the shell's walls, outer corners rounder than the walls' roots."""
    room = body_form(P.SKIN + P.FIT)
    y0 = P.REAR_Y + P.SKIN + P.FIT
    r = P.BLEND + P.SNUG
    room = one(room.fillet(r, [e for e in room.edges().filter_by(bd.Axis.Z) if (e @ 0.5).Y < y0 + P.EPS]))
    return room


def base_block(room):
    """Outside of the floor part: the flat floor, and over it the room for what stands on it."""
    body = one(room & span(-P.NOSE_HW, P.NOSE_HW, P.REAR_Y, P.FLOOR_Y1, P.BELLY_Z, P.DECK_Z))
    nose = P.NOSE_Y0 + P.SKIN + P.FIT
    tips = [e for e in body.edges() if abs((e @ 0.5).X) > P.TAB_HW and abs((e @ 0.5).Y - nose) < P.EPS and abs((e @ 0).Z - (e @ 1).Z) > 1]
    body = one(body.fillet(P.BLEND + P.SNUG, tips))
    return one(body + (room & span(-P.TAB_HW, P.TAB_HW, P.REAR_Y, P.FLOOR_Y1, P.DECK_Z - P.ROOT, P.CEIL_Z)))


def base():
    """Flat floor that carries everything; it fits inside the shell's walls."""
    room, (blocks, wells), (bosses, bores) = base_room(), switch_block(), screw_bosses()
    r = P.BOSS_R + P.SNUG + P.ROOT_R                            # room for the shell's posts
    posts = [both(span(x - r, P.BODY_HW, y - r, y + r, P.DOME_BOSS_Z, P.TOP_Z)) for x, y in P.DOMES]
    body = CHASSIS.tub([a & room for a in blocks + bosses], wells + bores + posts, base_block(room), body_form(P.SKIN))
    return one(round_inside(body, P.ROOT_R, r_along=P.BLEND, axis="Z"))


def washer():
    """Under a dome screw, in its own frame: bottom face at the origin."""
    return rod_z(P.WASHER_R, 0, P.WASHER_T, 0, 0) - rod_z(P.WASHER_BORE, -1, 1, 0, 0)


# ------------------------------------------------------------------------------------------------ pads
def hold_down(x, y, size, below):
    """Soft block between a part's top face and the shell's ceiling."""
    z0, z1 = below + P.EPS, P.CEIL_Z
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Box(*size, z1 - z0)


def bat_pad():
    return hold_down(P.BAT_X, P.BAT_Y, P.BAT_PAD, P.BAT_Z + P.BAT_H / 2)


def esc_pad():
    return hold_down(P.ESC_X, P.ESC_Y, P.ESC_PAD, P.ESC_Z + P.ESC_H / 2)


# ------------------------------------------------------------------------------------------------ wheels (axle frame)
def hub_r():
    """Printed ring hub, web on the motor side, D bore pressed on the shaft."""
    half = P.WHEEL_W / 2
    body = rod_x(P.HUB_R, -half, half) - rod_x(P.HUB_R - P.RIM_T, -half + P.WEB_T, half + 1)
    body += rod_x(P.HUB_BOSS_R, -half, half - 1.0)
    r = P.SHAFT_R
    body -= rod_x(r, -half - 1, half + 1) & span(-half - 1, half + 1, -r, r, -r, P.FLAT_Z)
    return one(body)


def tyre():
    return Tyre(P.WHEEL_R, P.WHEEL_W, P.HUB_R, edge_r=P.TYRE_EDGE).build()


PARTS = {"base": base, "shell": shell, "bat_pad": bat_pad, "esc_pad": esc_pad, "hub_l": hub_r, "hub_r": lambda: one(mirrored(hub_r())),
         "tyre": tyre, "washer": lambda: one(washer())}
