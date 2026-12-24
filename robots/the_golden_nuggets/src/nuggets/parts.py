"""The Golden Nuggets parts, one function per made part, in world coordinates at rest (wheels: axle frame)."""
import math

import build123d as bd

from robot.cad import gears
from robot.cad.bay import Face
from robot.cad.chassis import Chassis, Lid, Plan, Rails, Shell
from robot.cad.parts_lib import BlindBore
from robot.cad.rounding import along

from . import params as P
from .seat import FrontEarSeat, LateRails
from .solids import both, front_profile, hull, mirrored, one, rod_x, rod_z, round_inside, side_profile, soften, span


# ------------------------------------------------------------------------------------------------ tub
def pod():
    """Right front corner outside of the flat side: slope, corner facet, rear face leaning round the tyre."""
    top, low, x = P.RIM_Z, P.BELLY_Z, P.SIDE_X - P.ROOT
    return hull((x, P.POD_BACK_TOP, top), (P.POD_TOP_X, P.POD_BACK_TOP, top), (P.POD_TOP_X, P.EDGE_Y, top), (x, P.EDGE_Y, top),
                *(q for z in (low, P.LIP_Z) for q in (
                    (x, P.POD_BACK_FOOT, z), (P.OUTER_FOOT_X, P.POD_BACK_FOOT, z), (P.OUTER_FOOT_X, P.OUTER_FOOT_Y, z),
                    (P.FOOT_X, P.FOOT_Y, z), (x, P.FOOT_Y, z))))


def room():
    """Where the tub may be hollow: open at the top behind the pods, under a roof inside them."""
    z0, top, depth, x = P.DECK_Z, P.RIM_Z + 1, P.SLOPE_WALL, P.SIDE_X
    under = side_profile([(P.NOTCH_Y - P.ROOT, z0), (P.slope_y(z0, depth), z0), (P.slope_y(P.ROOF_Z, depth), P.ROOF_Z),
                          (P.NOTCH_Y - P.ROOT, P.ROOF_Z)], -x, x)
    return span(-x, x, P.REAR_Y, P.NOTCH_Y, z0, top) + under


def channel():
    """Opening for the lid between the pods; the low wall behind the hinge stays."""
    y0, y1 = P.FRONT_WALL_Y0, P.FRONT_WALL_Y0 + P.RIB
    x = P.CHANNEL_X
    return (span(-x, x, y1, P.FOOT_Y + 1, P.DECK_Z, P.RIM_Z + 1) + span(-x, x, P.NOTCH_Y - 1, y0, P.DECK_Z, P.RIM_Z + 1)
            + span(-x, x, y0 - P.ROOT, y1 + P.ROOT, P.FRONT_WALL_Z, P.RIM_Z + 1))


def beams():
    """Blocks along both sides: they carry the axle screws, the plate inserts and box the gearbox in."""
    a, b = P.AXLE_M - P.MOTOR_BAY, P.AXLE_M + P.MOTOR_BAY
    x1, z0 = P.IN_X + P.ROOT, P.DECK_Z - P.ROOT
    pad = P.DRIVE.body.lo[2] - P.LIFT
    return [*(both(span(P.BEAM_X0, x1, *ys, z0, P.PLATE_Z0)) for ys in ((P.IN_REAR - P.ROOT, a), (b, P.BEAM_Y1))),
            both(span(P.BEAM_X0, x1, a - P.ROOT, b + P.ROOT, z0, pad))]


def cheek_root():
    """Rounded root between the channel floor and the right pod's cheek: runs out through the slope, where a fillet fails."""
    return root_y(P.CHANNEL_X, P.DECK_Z, P.FRONT_WALL_Y0 + P.RIB - P.EPS, P.FOOT_Y)


def root_y(x, z, y0, y1):
    """Concave root along Y between a wall at +x and the floor at z."""
    r = P.BLEND
    block = span(x - r, x + P.ROOT, y0, y1, z - P.ROOT, z + r)
    return block - bd.Pos(x - r, (y0 + y1) / 2, z + r) * bd.Rot(90, 0, 0) * bd.Cylinder(r, y1 - y0 + 1)


def knuckles():
    """Two hinge barrels standing on the floor."""
    x0, x1, r = P.KNUCKLE_X0, P.KNUCKLE_X1, P.KNUCKLE_R
    web = span(x0, x1, P.PIVOT_Y - r, P.PIVOT_Y + r, P.DECK_Z - P.ROOT, P.PIVOT_Z)
    return both(rod_x(r, x0, x1, P.PIVOT_Y, P.PIVOT_Z) + web)


def battery_blocks():
    """Block each side of the pack with the strap's inserts and a rest for the shut lid."""
    z0, gap, back = P.DECK_Z - P.ROOT, P.BAT_L / 2 + P.SNUG, P.IN_REAR - P.ROOT
    return [both(span(gap, P.STRAP_X + P.BOSS_R, back, y1, z0, top)) for y1, top in (
        (P.BAT_Y + P.BAT_W / 2 + P.SNUG, P.STRAP_FOOT_Z), (P.LID_REAR + P.RIB, P.RIM_Z - P.LID_SIDE_T - P.EPS))]


def clamp_feet():
    """Blocks under the two feet of the servo clamp: beside the case, and from the front ear's post to the low front wall."""
    z0, r, servo, ear = P.DECK_Z - P.ROOT, P.BOSS_R, CHASSIS.boxes()["servo"], CHASSIS.boxes()["servo ear high"]
    (sx, sy), (fx, _) = P.CLAMP_SIDE, P.CLAMP_FRONT
    front, tip, wall = servo.hi[1] + P.SNUG, ear.hi[1] + P.SNUG, P.FRONT_WALL_Y0 + P.ROOT
    return [span(sx - r, servo.lo[0] - P.SNUG, sy - r, sy + r, z0, P.CLAMP_FOOT_Z),
            span(fx - r, ear.lo[0] - P.SNUG, front, wall, z0, P.CLAMP_FOOT_Z),
            span(ear.lo[0] - P.SNUG - P.ROOT, ear.hi[0] + P.SNUG + P.EAR_POST[1], tip, wall, z0, P.CLAMP_FOOT_Z)]


def insert_bore(x, y, top):
    """Blind bore for a heat-set insert with a rounded end."""
    return BlindBore(P.INSERT_R, P.INSERT_BORE, P.INSERT_R * 0.8).at((x, y, top), (0, 0, -1))


def tub_inserts():
    """(name, x, y, z of the open end) of every heat-set insert in the tub."""
    out = [(f"plate_{s}{i}", sx * P.PLATE_SCREW_X, y, P.PLATE_Z0) for s, sx in (("r", 1), ("l", -1)) for i, y in enumerate(P.PLATE_SCREW_Y)]
    out += [(f"strap_{s}", sx * P.STRAP_X, P.STRAP_Y, P.STRAP_FOOT_Z) for s, sx in (("r", 1), ("l", -1))]
    return out + [("clamp_side", *P.CLAMP_SIDE, P.CLAMP_FOOT_Z), ("clamp_front", *P.CLAMP_FRONT, P.CLAMP_FOOT_Z)]


def axle_seats():
    """Low cones on the side walls round the axle and pivot screws: hubs and idlers run against them."""
    out = []
    for ys, d in ((P.AXLES, P.AXLE_D), (P.IDLERS, P.PIVOT_D)):
        cone = bd.Cone(P.SEAT_R[d] + 2 * P.SEAT, P.SEAT_R[d], P.SEAT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        out += [both(bd.Pos(P.SIDE_X, ys[k], P.AXLE_Z) * bd.Rot(0, 90, 0) * cone) for k in ("f", "b")]
    return out


def axle_bores():
    """Pilot holes for the axle and pivot screws."""
    x0, x1 = P.BEAM_X0 - 1, P.SIDE_X + 1
    return [both(rod_x(P.PILOT[d] / 2, x0, x1, ys[k], P.AXLE_Z)) for ys, d in ((P.AXLES, P.AXLE_D), (P.IDLERS, P.PIVOT_D)) for k in ("f", "b")]


PLAN = Plan.rect(P.SIDE_X, P.REAR_Y, P.FOOT_Y)
CHEEK = P.CHANNEL_X + P.RIB                 # inner wall of each pod; solid between the two ahead of the low front wall
CHASSIS = Chassis(
    Shell(PLAN, P.WALL, P.BELLY_Z, P.DECK_Z, P.RIM_Z, keep=((-CHEEK, CHEEK, P.FRONT_WALL_Y0, P.FOOT_Y),), corner_r=0.0, notch_r=0.0),
    Lid(PLAN, P.RIM_Z, P.RIM_Z + P.LID_T),
    motors=(P.DRIVE,),
    bays=(FrontEarSeat("servo", P.SERVO, (P.SERVO_X, P.SERVO_Y, P.SERVO_Z), P.EAR_POST, P.CLAMP_FOOT_Z - P.DECK_Z - P.LIFT, P.SNUG, P.LIFT, rear=P.SERVO_STOP),
          Rails("battery", P.BATTERY, P.RIB, P.BAT_RIB_Z - P.DECK_Z, P.SNUG, share=P.BAT_RIB_SHARE, skip=("-x", "+x", "-y"), lifts=False),
          # these two go in under the roof of the right pod: the board from behind, the switch past the open rear of its fence
          LateRails("board", P.BOARD, P.SW_FENCE_T, P.UNDER_MOTOR, P.FIT, share=P.FENCE_SHARE, skip=("+x", "+y"), lifts=False),
          LateRails("switch", P.SWITCH, P.SW_FENCE_T, P.SW_FENCE_H, P.FIT, share=P.SW_FENCE_SHARE, skip=("-y",), lifts=False)),
)


def outside():
    """The tub before its rooms: sloped nose, both pods, the lid's opening between them."""
    y, rear, low = P.FOOT_Y, P.REAR_Y, P.BELLY_Z
    skin = side_profile([(rear, low), (y, low), (y, P.LIP_Z), (P.EDGE_Y, P.RIM_Z), (rear, P.RIM_Z)], -P.SIDE_X, P.SIDE_X)
    return one(skin - channel() + both(pod()) + both(cheek_root() & skin))


def finished(body):
    """Inside corners rounded, then the low fences, whose parts sit closer than that rounding, and the hubs' thrust faces."""
    body = round_inside(one(body), "Z", lambda p: p.Z < P.RIM_Z - P.EPS)
    fences = [s for bay in CHASSIS.bays if isinstance(bay, LateRails) for s in bay.walls(P.DECK_Z)]
    around = P.SWITCH.grown(P.FIT + P.SW_FENCE_T)
    pad = around.with_coord(Face(2, 1), P.SWITCH.lo[2]).with_coord(Face(2, -1), P.DECK_Z - P.ROOT)
    return one(body + fences + [pad.solid()] + axle_seats())


def switch_cuts():
    """Slot for the slider through the belly and a thumb nail relief at its end."""
    pad, (l, w), (rl, m), (sl, sw) = bd.Pos(P.SW_X, P.SW_Y, P.DECK_Z), (P.SW_L / 2, P.SW_W / 2), P.SW_RELIEF, P.SW_SLOT
    under, over = -P.FLOOR_T - 1, P.SW_LIFT + 1
    return [pad * span(-sl / 2, sl / 2, -sw / 2, sw / 2, under, over), pad * span(l + m - rl, l + m, -w - m, w + m, under, over)]


def tub():
    pins = both(rod_x(P.PIN_R - P.EPS / 2, P.KNUCKLE_X0 - 1, P.KNUCKLE_X1 + 1, P.PIVOT_Y, P.PIVOT_Z))
    bores = [insert_bore(x, y, z) for _, x, y, z in tub_inserts()]
    return CHASSIS.tub([*beams(), *battery_blocks(), *clamp_feet(), knuckles()], [*switch_cuts(), *axle_bores(), pins, *bores],
                       outside(), room(), finished)


# ------------------------------------------------------------------------------------------------ top plates and clamps
def plate():
    """Right top plate: screwed on the beam, holds the gearbox down and stops it from walking inwards."""
    body = span(P.PLATE_X0, P.PLATE_X1, P.PLATE_Y0, P.PLATE_Y1, P.PLATE_Z0, P.PLATE_Z1)
    body = bd.chamfer(body.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.X)[-1], P.PLATE_BEVEL)
    under = body.faces().sort_by(bd.Axis.Z)[0].edges()
    body = bd.chamfer([e for e in under if (e @ 0.5).X > P.PLATE_X0 + 1 and P.PLATE_Y0 + 1 > (e @ 0.5).Y or (e @ 0.5).X > P.PLATE_SCREW_X + 2], P.PLATE_BEVEL)
    y, half, top = P.AXLE_M, P.MOTOR_BAY - P.FIT, P.AXLE_Z + P.MOTOR_H / 2 + P.FIT / 2
    rib = P.MOTOR_BAY - P.PLATE_RIB_IN
    back = P.MOTOR_X + P.MOTOR_FACE - P.GEARBOX_L - P.FIT
    z1 = P.PLATE_Z0 + P.ROOT
    body += span(back - P.STOP_L, P.PLATE_X1 - P.PLATE_RIB_IN, y - rib, y + rib, top, z1)
    stop = span(back - P.STOP_L, back, y - half, y + half, P.AXLE_Z + P.STOP_Z, z1)
    body += stop - rod_x(P.MOTOR_W / 2 + P.FIT, 0, P.FAR, y, P.AXLE_Z)
    body = soften(one(body))
    for sy in P.PLATE_SCREW_Y:
        body -= rod_z(P.CLEAR[2.0] / 2, 0, P.FAR, P.PLATE_SCREW_X, sy)
    return one(body)


def strap():
    """Bridge over the battery, feet screwed on the blocks beside it."""
    t, z0, foot = P.STRAP_T, P.STRAP_Z0, P.STRAP_FOOT_Z
    leg, end = P.BAT_L / 2 + P.SNUG, P.STRAP_X + P.BOSS_R - P.FIT
    right = [(leg, z0), (leg, foot), (end, foot), (end, foot + t), (leg + t, foot + t), (leg + t, z0 + t)]
    body = one(front_profile(right + [(-x, z) for x, z in reversed(right)], P.STRAP_Y - P.STRAP_W / 2, P.STRAP_Y + P.STRAP_W / 2))
    body = soften(body, pick=along("Y"))
    for s in (1, -1):
        body -= rod_z(P.CLEAR[2.0] / 2, 0, P.FAR, s * P.STRAP_X, P.STRAP_Y)
    return one(body)


def servo_clamp():
    """Angle plate over the servo case: one foot beside it, one ahead of its front ear."""
    t, z0, foot, r = P.CLAMP_T, P.CLAMP_Z0, P.CLAMP_FOOT_Z, P.BOSS_R - P.FIT
    (sx, sy), (fx, fy) = P.CLAMP_SIDE, P.CLAMP_FRONT
    x0, front = P.SERVO_X - P.SERVO_H / 2 - P.SNUG, P.SERVO_Y + P.SERVO_CASE / 2 + P.SNUG
    w = P.CLAMP_W / 2
    ear = P.EAR_X - P.EAR_T / 2 - P.SNUG
    body = span(x0 - t, fx + r, sy - w, sy + w, z0, z0 + t) + span(fx - r, fx + r, sy - w, front + t, z0, z0 + t)
    body += span(x0 - t, x0, sy - w, sy + w, foot, z0 + t) + span(sx - r, x0, sy - w, sy + w, foot, foot + t)
    body += span(fx - r, min(fx + r, ear), front, front + t, foot, z0 + t) + span(fx - r, min(fx + r, ear), front, fy + r, foot, foot + t)
    body = soften(one(body))
    for x, y in (P.CLAMP_SIDE, P.CLAMP_FRONT):
        body -= rod_z(P.CLEAR[2.0] / 2, 0, P.FAR, x, y)
    return one(body)


# ------------------------------------------------------------------------------------------------ lid flipper
def lid():
    """One print: flat lid with stiff side edges, nose along the pods' slope, two hinge tabs."""
    cut, side, nose = P.NOSE_CUT, P.LID_SIDE_T, P.NOSE_T
    y, z = P.PIVOT_Y, P.PIVOT_Z
    lip = P.NOSE_LIP
    ny, nz = (c / math.hypot(1.0, P.SLOPE_RUN) for c in (1.0, P.SLOPE_RUN))      # out of the slope

    def outline(t):
        """(y, z) outline: top of thickness t, nose down to NOSE_FOOT_Z."""
        z0 = P.NOSE_FOOT_Z
        return [(P.LID_REAR, P.RIM_Z), (P.slope_y(P.RIM_Z, cut), P.RIM_Z), (P.slope_y(z0 + lip, cut), z0 + lip), (P.slope_y(z0 + lip, cut), z0), (P.slope_y(z0, cut + nose), z0),
                (P.slope_y(P.RIM_Z - t, cut + nose), P.RIM_Z - t), (P.LID_REAR, P.RIM_Z - t)]
    x, w = P.LID_X, P.LID_SIDE_W
    body = side_profile(outline(P.LID_T), -x, x)
    body += both(side_profile(outline(side), x - w, x))
    tab = side_profile([(P.slope_y(P.NOSE_FOOT_Z + 2 * P.ROOT, cut), P.NOSE_FOOT_Z + 2 * P.ROOT), (y + P.TAB_R * ny, z + P.TAB_R * nz), (y, z),
                        (y - P.TAB_R, z), (P.slope_y(P.NOSE_FOOT_Z + 2 * P.ROOT, cut + nose), P.NOSE_FOOT_Z + 2 * P.ROOT)], P.TAB_X0, x)
    body += both(tab + rod_x(P.TAB_R, P.TAB_X0, x, y, z))
    body = soften(one(body))
    body -= both(rod_x(P.PIN_R + P.EPS, P.TAB_X0 - 1, P.PIN_X1 + P.FIT, y, z))
    return one(body)


def pin():
    """Right hinge pin, 2 mm rod: pressed through the knuckle, the lid's tab turns on its outer end."""
    return rod_x(P.PIN_R, P.KNUCKLE_X0, P.PIN_X1, P.PIVOT_Y, P.PIVOT_Z)


def horn():
    """Servo horn: hub on the spline, arm with a round end that pushes the lid's underside."""
    a = math.radians(P.HORN_REST)
    ty, tz = P.SHAFT_Y - P.HORN_R * math.cos(a), P.SERVO_Z + P.HORN_R * math.sin(a)
    n = (math.sin(a), math.cos(a))
    w0, w1 = P.HORN_HUB_R - P.FIT, P.HORN_ROLL
    web = side_profile([(P.SHAFT_Y + n[0] * w0, P.SERVO_Z + n[1] * w0), (ty + n[0] * w1, tz + n[1] * w1),
                        (ty - n[0] * w1, tz - n[1] * w1), (P.SHAFT_Y - n[0] * w0, P.SERVO_Z - n[1] * w0)], P.HORN_X0, P.HORN_X1)
    return one(rod_x(P.HORN_HUB_R, P.HORN_X0, P.HORN_X1, P.SHAFT_Y, P.SERVO_Z) + rod_x(P.HORN_ROLL, P.HORN_X0, P.HORN_X1, ty, tz) + web)


# ------------------------------------------------------------------------------------------------ wheels (axle frame, x from the centre plane)
def gear(width, gap):
    """Gear ring from GEAR_X0 outwards, a tooth (or a gap) facing its neighbours in front and behind."""
    g = gears.spur(P.MODULE, P.TEETH, width, backlash=P.BACKLASH, gap=gap)
    g &= bd.Cylinder(P.MODULE * (P.TEETH / 2 + P.TIP_CUT), width)
    return bd.Pos(P.GEAR_X0 + width / 2, 0, 0) * bd.Rot(0, 90, 0) * g


def hub(driven):
    """Yellow hub: gear on the inside, deep dish outside. The middle one is pressed on the motor shaft."""
    dish = rod_x(P.DISH_R, P.WEB_X1, P.TYRE_X1 + 1)
    dish = bd.fillet(dish.edges().filter_by(bd.GeomType.CIRCLE).sort_by(bd.Axis.X)[0], P.ROOT_R)
    drum = rod_x(P.HUB_R, P.GEAR_X1, P.TYRE_X1) - dish
    if driven:
        drum = soften(one(drum + rod_x(P.HUB_BOSS_R, P.GEAR_X1, P.BOSS_X1)))
    body, r = drum + gear(P.GEAR_W, False), P.SHAFT_D / 2
    if driven:
        return one(body - (rod_x(r, 0, P.FAR) & span(0, P.FAR, -r, r, -r, P.SHAFT_FLAT)))
    return one(body - rod_x((P.AXLE_D + P.AXLE_BORE) / 2, 0, P.FAR))


def tyre():
    body = one(rod_x(P.WHEEL_R, P.TYRE_X0, P.TYRE_X1))
    body = body.fillet(P.TYRE_EDGE, body.edges().filter_by(bd.GeomType.CIRCLE))
    return one(body - rod_x(P.HUB_R, 0, P.FAR))


def idler():
    return one(gear(P.IDLER_W, True) - rod_x((P.PIVOT_D + P.AXLE_BORE) / 2, 0, P.FAR))


RIGHT = {"plate": plate, "pin": pin, "hub": lambda: hub(False), "hub_drive": lambda: hub(True), "tyre": tyre, "idler": idler}
PARTS = {"tub": tub, "strap": strap, "servo_clamp": servo_clamp, "lid": lid, "horn": horn}
PARTS |= {f"{n}_r": f for n, f in RIGHT.items()}
PARTS |= {f"{n}_l": (lambda f=f: one(mirrored(f()))) for n, f in RIGHT.items()}
