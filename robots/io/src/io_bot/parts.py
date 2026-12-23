"""IO parts, one function per made part, in world coordinates at rest (wheels: axle frame)."""
import math

import build123d as bd

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits, in any order."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, abs(z1 - z0))


def side(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def plan(points, z0, z1):
    """Extrude an (x, y) outline along Z."""
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def both(part):
    """The part and its mirror image left / right."""
    return part + bd.mirror(part, bd.Plane.YZ)


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def key(v):
    return tuple(round(c, P.KEY_DIGITS) for c in (v.X, v.Y, v.Z))


def inside_corners(solid, axis=None):
    """Concave edges (along `axis`): the part fills both sides next to the two faces."""
    owners = {}
    for f in solid.faces():
        for e in (f.edges().filter_by(axis) if axis else f.edges()):
            owners.setdefault(key(e @ 0.5), []).append((e, f))
    out = []
    for pair in owners.values():
        if len(pair) == 2:
            e, m = pair[0][0], pair[0][0] @ 0.5
            n = [f.normal_at(m) for _, f in pair]
            if (n[0] - n[1]).length > P.NOTCH:
                d = (n[0] - n[1]).normalized() * P.EPS / 2
                if solid.is_inside(m + d) and solid.is_inside(m - d):
                    out.append(e)
    return out


def chains(edges):
    """Edges that touch end to end, as lists of mid points (edges change identity after every fillet), longest first."""
    groups = []
    for e in edges:
        ends = {key(e @ 0), key(e @ 1)}
        near = [g for g in groups if g[0] & ends]
        groups = [g for g in groups if not g[0] & ends]
        groups.append((ends.union(*(g[0] for g in near)), [e @ 0.5] + [m for g in near for m in g[1]]))
    return sorted((g[1] for g in groups), key=len, reverse=True)


def soften(solid, axis, r, where):
    """Round the inside corners along `axis` chain by chain; a chain the kernel refuses is halved until the odd edge is alone."""
    def attempt(solid, mids):
        edges = [e for e in (solid.edges().filter_by(axis) if axis else solid.edges()) if any((e @ 0.5 - m).length < P.EPS for m in mids)]
        if not edges:
            return solid
        try:
            new = solid.fillet(r, edges)
            if new.is_valid and len(new.solids()) == 1 and new.volume > solid.volume:     # a bad fillet can swallow a boss
                return new.solids()[0]
        except Exception:  # noqa: BLE001 - the kernel refuses crowded corners
            pass
        k = len(mids) // 2
        return attempt(attempt(solid, mids[:k]), mids[k:]) if k else solid
    for mids in chains([e for e in inside_corners(solid, axis) if where(e @ 0.5)]):
        solid = attempt(solid, mids)
    return solid


def round_inside(shape, where=lambda p: True):
    """All inside corners: upright ones first and a little rounder, so the others can run round them."""
    return soften(soften(one(shape), bd.Axis.Z, P.ROOT_UP, where), None, P.ROOT_R, where)


def soft_pad(x0, x1, y0, y1, z0, z1):
    """Low pad from its root z0 to its face z1 (limits at the face) with sloped sides."""
    face = bd.Plane(((x0 + x1) / 2, (y0 + y1) / 2, z1), z_dir=(0, 0, math.copysign(1, z0 - z1))) * bd.Rectangle(x1 - x0, y1 - y0)
    return bd.extrude(face, abs(z1 - z0), taper=-(90 - P.SOFT))


def upright(part, r, pick=lambda e: True):
    """Round the vertical edges that `pick` accepts."""
    return part.fillet(r, [e for e in part.edges().filter_by(bd.Axis.Z) if pick(e)])


def plate_frame(back=0.0, up=0.0, x=0.0):
    """Plane on the flipper plate: x = robot right, y = back from the lip, z = out of the plate."""
    y, z = P.on_plate(back, up)
    a = math.radians(P.TILT)
    return bd.Plane(origin=(x, y, z), x_dir=(-1, 0, 0), z_dir=(0, math.sin(a), math.cos(a)))


def plate_screws():
    outer, centre = P.SCREW_BACK
    return [(P.SCREW_OUT, outer), (-P.SCREW_OUT, outer), (0.0, centre)]


def boss_bore(x, y, z0, up=1):
    """Blind heat-set bore from z0 with a rounded bottom."""
    z1 = z0 + up * (P.INSERT_L + P.CHIP)
    rod = rod_z(P.INSERT_R, z0 - up * P.EPS, z1, x, y).solids()[0]
    end = [e for e in rod.edges().filter_by(bd.GeomType.CIRCLE) if abs(e.center().Z - z1) < P.FIT]
    return rod.fillet(P.BLEND, end)


# ------------------------------------------------------------------------------------------------ tub with the yellow bumper
def bumper():
    """U-shaped bumper: two side bars and a front bar whose top follows the flipper plate."""
    x_in = P.HALF_W - P.SIDE_T
    ring = span(-P.HALF_W, P.HALF_W, P.REAR_Y, P.FRONT_Y, P.BELLY_Z, P.BUMP_Z)
    ring -= span(-x_in, x_in, P.REAR_Y - P.EPS, P.BAR_Y, 0, P.BUMP_Z + P.EPS)
    ring = ring.solids()[0]
    corners = [e for e in ring.edges().filter_by(bd.Axis.Z) if abs(e.center().X) > x_in + P.FIT and e.center().Y > P.BAR_Y]
    ring = ring.fillet(P.SIDE_T, corners)
    ring = ring.fillet(P.BLEND_UP, [e for e in ring.edges().filter_by(bd.Axis.Z) if abs(e.center().Y - P.BAR_Y) < P.FIT])
    outer = [e for e in ring.edges() if e.center().Z > P.BUMP_Z - P.FIT and
             (abs(e.center().X) > P.HALF_W - P.SIDE_T / 2 or e.center().Y > P.BAR_Y + P.FIT)]
    ring = ring.fillet(P.BUMP_R, outer).solids()[0]
    ends = [e for e in ring.edges().filter_by(bd.Axis.Z) if e.center().Y < P.REAR_Y + P.FIT and abs(e.center().X) > x_in + P.SIDE_T / 2]
    ring = ring.fillet(P.BUMP_R, ends)
    return ring - flipper_room()


def flipper_room():
    """Everything above the plate and its folded ends at rest, with a gap below them."""
    a = math.radians(P.TILT)
    big = 2 * P.HALF_W
    flat = plate_frame(-big / 2, -P.GAP) * bd.Pos(0, big / 2, big / 2) * bd.Box(big * 2, big, big)
    # each fold keeps its own slope clear: a half space hinged on the fold line
    fold = bd.Pos(P.PLATE_HW - P.BEND_R, 0, -P.GAP) * bd.Rot(0, P.WING_FOLD, 0) * bd.Pos(big / 2, 0, big / 2) * bd.Box(big, 2 * big, big)
    frame = bd.Plane(origin=(0, P.LIP_Y, P.LIP_Z), x_dir=(1, 0, 0), z_dir=(0, math.sin(a), math.cos(a)))
    room = (flat + both(frame * fold)) & span(-big, big, P.BAR_Y - P.EPS, big, 0, big)
    # no knife edge where it runs down to the belly
    z = P.BELLY_Z + P.LIP_MIN
    thin = (room & span(-big, big, 0, big, z, z + P.EPS)).faces().sort_by(bd.Axis.Z)[0]
    return room + bd.extrude(thin, z, dir=(0, 0, -1))


def floor():
    x_in = P.HALF_W - P.SIDE_T + P.EPS
    gear = P.GEAR_X + P.PLATE_WALL
    rear = P.AXLE_R - P.MOTOR_L / 2
    out = span(-x_in, x_in, P.BAY_Y0 - P.BAY_T, P.BAY_Y1 + P.BAY_T, P.BELLY_Z, P.DECK_Z)
    return out + span(-gear, gear, rear, P.BAR_Y + P.EPS, P.BELLY_Z, P.DECK_Z)


def motor_bed(y, front):
    """Right-hand cradle: gearbox plate, end stop and the ribs beside the motor."""
    half, z0, low = P.MOTOR_L / 2, P.DECK_Z - P.EPS, P.AXLE_Z + P.RUN
    y1 = y + half if front else y + half - P.BED_RIB[0]               # behind, the lid post stands close to the plate
    out = span(P.GEAR_X + P.FIT / 2, P.GEAR_X + P.PLATE_WALL, y - half, y1, z0, P.MOTOR_TOP - P.FIT)
    near, far = P.BED_RIB
    if front:                                                         # a rib ahead, a block grown from the bay wall behind
        a, b, side_y = P.GEAR_X - far, P.GEAR_X - near, half + P.FIT
        out += span(a, b, y + side_y, y + side_y + P.RIB, z0, low) + span(a, b, P.BAY_Y1, y - side_y, z0, low)
    x1 = P.MOTOR_BACK - P.FIT
    return out + span(x1 - P.RIB, x1, y, y + P.STOP_D, z0, low)


def motor_pads(y):
    """Low pads the motor lies on."""
    out = bd.Part()
    for x in P.BED_PAD_X:
        out += soft_pad(x - P.BED_PAD, x + P.BED_PAD, y - P.MOTOR_L / 4, y + P.MOTOR_L / 4, P.DECK_Z - P.FIT, P.AXLE_Z - P.MOTOR_H / 2 - P.FIT / 2)
    return out


def ridge():
    """Raised part of the right bumper bar under the lid's outer edge, with a sloped foot."""
    x0, z0, z1 = P.HALF_W - P.SIDE_T, P.BUMP_Z - P.FIT * 2, P.LID_Z0
    y0, y1, foot = P.BAY_Y0 - P.BAY_T, P.BAY_Y1 + P.BAY_T, P.RIDGE_FOOT

    def rect(z, x1, grow):
        return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, z) * bd.Rectangle(x1 - x0, y1 - y0 + 2 * grow)
    return bd.loft([rect(z0, P.LID_OUT + P.RIDGE_OUT, foot), rect(z1, P.LID_OUT, 0)])


def servo_seat():
    """Four posts that hold the servo ears; the case stands on the thin floor."""
    x_ear, z0, w = P.SERVO_X - P.SERVO_EAR, P.BELLY_Z, P.CASE_POST
    e0, e1 = x_ear - P.SERVO_EAR_T / 2 - P.FIT, x_ear + P.SERVO_EAR_T / 2 + P.FIT
    top = P.SERVO_Z + P.SERVO_W / 4
    out = bd.Part()
    for s in (1, -1):
        case = P.SERVO_Y + s * (P.SERVO_CASE / 2 + P.FIT)
        y0, y1 = case + s * P.FIT, P.SERVO_Y + s * (P.SERVO_L / 2 - P.POST_BACK)
        out += span(e0 - w, e0, y0, y1, z0, top) + span(e1, e1 + w, y0, y1, z0, top)
        out += span(e1 + w, P.SERVO_X + P.SERVO_H / 4, case, case + s * P.RIB, z0, P.SERVO_Z)
    side_x, half = P.SERVO_X + P.SERVO_H / 2 + P.FIT, P.SERVO_W / 2
    return out + span(side_x, P.BAT_X - P.BAT_L / 2 - P.FIT, P.SERVO_Y - half, P.SERVO_Y + half, z0, P.SERVO_Z)


def servo_well():
    """The floor is thinner under the servo."""
    hx, hy = P.SERVO_H / 2 + P.FIT, P.SERVO_L / 2 + P.FIT
    return span(P.SERVO_X - hx, P.SERVO_X + hx, P.SERVO_Y - hy, P.SERVO_Y + hy, P.BELLY_Z + P.SERVO_FLOOR, P.DECK_Z + P.EPS)


def fence(x, y, lx, ly, h, skip=()):
    """Corner posts round a box-shaped part standing on the floor, but for the corners in `skip`."""
    out = bd.Part()
    hx, hy, leg = lx / 2 + P.FIT, ly / 2 + P.FIT, P.FENCE_LEG
    for sx in (1, -1):
        for sy in (1, -1):
            if (sx, sy) in skip:
                continue
            cx, cy = x + sx * hx, y + sy * hy
            out += span(cx, cx + sx * P.RIB, cy + sy * P.RIB, cy - sy * leg, P.DECK_Z - P.EPS, P.DECK_Z + h)
            out += span(cx + sx * P.RIB, cx - sx * leg, cy, cy + sy * P.RIB, P.DECK_Z - P.EPS, P.DECK_Z + h)
    return out


def switch_block():
    hx, hy = P.SW_L / 2 + P.SW_POCKET + P.SW_WALL, P.SW_W / 2 + P.SW_POCKET + P.SW_WALL
    return span(P.SW_X - hx, P.SW_X + hx, P.BAY_Y0 - P.BAY_T, P.SW_Y + hy, P.BELLY_Z, P.SW_DECK)


def switch_cut():
    """Pocket from below with a rounded ceiling; two soft pads in it carry the switch flange. Lever case and screws go through."""
    hx, hy, roof = P.SW_L / 2 + P.SW_POCKET, P.SW_W / 2 + P.SW_POCKET, P.SW_SEAT + P.SW_STEP
    pocket = upright(span(P.SW_X - hx, P.SW_X + hx, P.SW_Y - hy, P.SW_Y + hy, 0, roof).solids()[0], P.ROOT_UP)
    pocket = pocket.fillet(P.ROOT_R, [e for e in pocket.edges() if abs(e.center().Z - roof) < P.FIT / 3])
    hy, case = P.SW_W / 2 + P.POCKET, P.SW_BODY_L / 2 + P.SW_POCKET
    for s in (1, -1):
        x = P.SW_X + s * P.SW_HOLE
        pocket -= soft_pad(x - P.SW_PAD, x + P.SW_PAD, P.SW_Y - P.SW_PAD, P.SW_Y + P.SW_PAD, roof + P.FIT, P.SW_SEAT)
        pocket += rod_z(P.M2_TAP / 2, P.SW_SEAT - P.EPS, P.SW_DECK + P.EPS, x, P.SW_Y)
    return pocket + upright(span(P.SW_X - case, P.SW_X + case, P.BAY_Y0, P.SW_Y + hy, 0, P.SW_DECK + P.EPS).solids()[0], P.ROOT_UP)


def bears_load(p):
    """Inside corners worth rounding: behind the front bar, above the belly, not in front of the switch block where the ESC lies."""
    if abs(p.X - P.ESC_X) < P.ESC_L / 2 + P.RUN and abs(p.Y - P.SW_Y) < P.SW_W and p.Y > P.SW_Y and p.Z < P.DECK_Z + P.RUN:
        return False
    return p.Y < P.BAR_Y - P.RUN * 2 and p.Z > P.BELLY_Z + P.FIT


def tub():
    x_in = P.HALF_W - P.SIDE_T
    hollow = P.WHEEL_IN - P.GAP
    body = bumper() + floor()
    body -= span(-hollow, hollow, P.BAR_Y - P.EPS, P.FRONT_Y - P.WALL, P.DECK_Z, P.BUMP_Z + P.EPS)
    lip_y, lip_z = P.on_plate((P.LIP_Y - P.FRONT_Y) / math.cos(math.radians(P.TILT)), -P.GAP)
    body -= span(-hollow, hollow, P.BAR_Y, P.FRONT_Y + P.RUN, lip_z, P.BUMP_Z + P.EPS)     # flat top on the front wall
    post_x = P.LID_SCREWS[1][0]
    top = P.LID_Z0
    walls = span(post_x, x_in + P.EPS, P.BAY_Y0 - P.BAY_T, P.BAY_Y0, P.BELLY_Z, top)
    walls += span(post_x, post_x + P.POST_R, P.AXLE_R + P.WHEEL_D / 2 + P.RUN + P.FIT, P.BAY_Y0, P.BELLY_Z, top)     # no crevice beside the lid post
    walls += span(P.GEAR_X - P.BED_RIB[1], x_in + P.EPS, P.BAY_Y1, P.BAY_Y1 + P.BAY_T, P.BELLY_Z, top)
    walls += ridge() + motor_bed(P.AXLE_F, True) + motor_bed(P.AXLE_R, False)
    for x, y in P.LID_SCREWS:
        walls += rod_z(P.POST_R, P.BELLY_Z, P.LID_Z0, x, y) & span(0, P.LID_OUT, -P.FAR, P.FAR, 0, P.FAR)
    body += both(walls)
    for x, y in P.CAP_SCREWS + P.FCAP_SCREWS:
        body += rod_z(P.BOSS_R, P.BELLY_Z, P.CAP_BOSS_Z, x, y)
    body = round_inside(body + switch_block(), bears_load)
    body -= servo_well()
    body += both(motor_pads(P.AXLE_F) + motor_pads(P.AXLE_R))
    body += fence(P.BAT_X, P.BAT_Y, P.BAT_L, P.BAT_W, P.BAT_FENCE_H, skip=[(-1, 1), (-1, -1)])
    body += fence(P.ESC_X, P.ESC_Y, P.ESC_L, P.ESC_W, P.ESC_FENCE_H, skip=[(1, 1), (-1, -1)])
    body += servo_seat()
    for y in P.GUARD_Y:
        body += span(*P.GUARD_X, y, y + P.GUARD_T, P.BELLY_Z, P.GUARD_Z)
    # cuts
    body -= switch_cut()
    for x, y in P.CAP_SCREWS + P.FCAP_SCREWS:
        body -= rod_z(P.M2_CLEAR / 2, 0, P.CAP_BOSS_Z + P.EPS, x, y) + rod_z(P.HEAD2_R, 0, P.BELLY_Z + P.HEAD2_H + P.FIT, x, y)
    slots = bd.Part()
    for y in (P.AXLE_F, P.AXLE_R):
        r = P.SHAFT_R + P.POCKET
        slots += rod_x(r, P.GEAR_X - P.EPS, P.WHEEL_IN, y, P.AXLE_Z) + span(P.GEAR_X - P.EPS, P.WHEEL_IN, y - r, y + r, P.AXLE_Z, P.MOTOR_TOP + P.EPS)
    for x, y in P.LID_SCREWS:
        slots += rod_z(P.M3_TAP / 2, P.LID_TOP - P.M3_LEN - P.CHIP, P.LID_Z0 + P.EPS, x, y)
    # the tyres keep their room
    for y in (P.AXLE_F, P.AXLE_R):
        slots += rod_x(P.WHEEL_D / 2 + P.RUN, P.WHEEL_IN - P.GAP, P.WHEEL_OUT + P.FIT, y, P.AXLE_Z)
    return one(body - both(slots))


# ------------------------------------------------------------------------------------------------ lids
def lid_r():
    """White side lid: rectangle with a tab that runs back to the beam beside the tyre."""
    tab_x, tab_y = P.LID_TAB
    pts = [(P.LID_IN, tab_y), (tab_x, tab_y), (tab_x, P.LID_Y0), (P.LID_OUT, P.LID_Y0), (P.LID_OUT, P.LID_Y1), (P.LID_IN, P.LID_Y1)]
    notch = lambda e: abs(e.center().X - tab_x) < P.FIT and abs(e.center().Y - P.LID_Y0) < P.FIT  # noqa: E731
    lid = upright(plan(pts, P.LID_Z0, P.LID_TOP), P.ROOT_UP, notch)
    return upright(lid, P.BLEND_UP, lambda e: min(math.hypot(e.center().X - x, e.center().Y - y) for x, y in pts) < P.FIT)


def lid_holes(lid):
    for x, y in P.LID_SCREWS:
        lid -= rod_z(P.M3_CLEAR / 2, P.LID_Z0 - P.EPS, P.LID_TOP + P.EPS, x, y)
    return lid


def pads(x, y, top, dx):
    """Two hold-down ribs under a lid, just above a component, at offsets `dx` from its middle."""
    out = bd.Part()
    for d in dx:
        out += span(x + d - P.RIB / 2, x + d + P.RIB / 2, y - P.PAD_L, y + P.PAD_L, top + P.FIT / 2, P.LID_Z0 + P.EPS / 2)
    return out


def lid_right():
    flap = span(P.BAT_X - P.BAT_L / 2 - P.FIT, P.LID_IN + P.EPS, P.CAP_TIP + P.POCKET, P.CAP_EDGE - P.GAP, P.LID_Z0, P.LID_TOP)
    return one(lid_holes(soften(one(lid_r() + flap), bd.Axis.Z, P.ROOT_UP, lambda p: p.X < P.LID_IN + P.EPS) + pads(P.BAT_X, P.BAT_Y, P.BAT_Z + P.BAT_H / 2, (P.BAT_L / 4, -P.BAT_L / 4))))


def lid_left():
    body = lid_r() + pads(-P.ESC_X, P.ESC_Y, P.ESC_Z + P.ESC_H / 2, (P.ESC_L / 4, P.ESC_RIB_IN - P.ESC_L / 2))
    return one(bd.mirror(lid_holes(body), bd.Plane.YZ))


# ------------------------------------------------------------------------------------------------ caps over the motors
def cap_boss(x, y, z1):
    """Boss from its floor pad up to z1; beside the caps' waist a slope takes it down under the lid."""
    waist, z = P.LID_IN - P.POCKET, P.SHELF_Z
    out = waist + z * math.tan(math.radians(P.SOFT))
    keep = bd.extrude(bd.Plane.XZ * bd.make_face(bd.Polyline((-waist, z1), (-waist, z), (-out, 0), (out, 0), (waist, z), (waist, z1), close=True)), P.FAR, both=True)
    return rod_z(P.BOSS_R, P.CAP_BOSS_Z, z1, x, y) & keep


def cap_pads(axle, edge):
    """Low pads under a cap's roof that press a right-hand motor down."""
    out, end = bd.Part(), min(axle + P.MOTOR_L / 4, edge - 2 * P.RUN)
    for x in P.CAP_PAD_X:
        out += soft_pad(x - P.RIB / 2, x + P.RIB / 2, axle - P.MOTOR_L / 4, end, P.HOLD_Z + P.FIT, P.CAP_Z0)
    return out


def rear_cap():
    """White beam across the back: roof and rear wall over the rear motors, straps over the rear servo ear, hinge lug."""
    hw, waist, y0, y1, top = P.BEAM_HW, P.LID_IN - P.POCKET, P.BEAM_Y0, P.BEAM_Y1, P.BEAM_TOP
    wall, low, tip = P.AXLE_R - P.MOTOR_L / 2 - P.FIT, P.HOLD_Z, P.CAP_TIP
    drop = (top - P.CAP_TOP) / math.tan(math.radians(P.SOFT))
    outline = [(y0, P.BELLY_Z + P.FIT), (wall, P.BELLY_Z + P.FIT), (wall, low), (tip, low), (tip, P.CAP_TOP), (y1 + drop, P.CAP_TOP), (y1, top), (y0, top)]
    body = side(outline, -hw, hw) - both(span(waist, hw + 1, y1, 0, 0, P.FAR))
    # block round the middle boss and the strap post
    x0, x1 = P.BLOCK_X
    body += span(x0, x1, wall - P.EPS, P.HINGE_Y - P.LUG_R - P.GAP, P.CAP_BOSS_Z, low + P.EPS)
    body -= span(x0 - P.BLOCK_GAP, x1 + P.BLOCK_GAP, y0 - 1, wall + P.FIT, 0, P.CAP_BOSS_Z)
    # room for the arm's knuckles and the horn
    soft = math.tan(math.radians(P.SOFT))
    nose = P.HINGE_Y + P.LUG_R
    back, front = P.HINGE_Y - P.LUG_R - P.GAP, nose + (top - P.CAP_TOP) / soft
    for a, b in ((P.HORN_SLOT[0], P.LUG_X0), (P.LUG_X1, knuckles(P.GAP)[1][1])):
        body -= span(a, b, back, front, 0, P.FAR)
    reach = P.SERVO_OUT_Y - P.HORN_R - P.ROLL_R - P.HORN_ROOM
    body -= span(*P.HORN_SLOT, reach, 0, low - 1, P.FAR)
    body -= span(P.LUG_X0, P.LUG_X1, back, front, 0, low)
    # hinge lug, sloped into the strap ahead of it
    z1 = P.HINGE_Z - P.LUG_R
    body += side([(back - P.EPS, z1), (front - (low - z1) / soft, z1), (front, low), (front, P.CAP_TOP),
                  (nose, top), (back - P.EPS, top)], P.LUG_X0, P.LUG_X1)
    for (x, y), z in zip(P.CAP_SCREWS, (z1 + P.EPS, low + P.EPS, low + P.EPS)):
        body += cap_boss(x, y, z)
    body = round_inside(body)
    body += both(cap_pads(P.AXLE_R, back))
    # U slot for the pin, closed by the strap
    r = P.PIN_R + P.PIN_FIT / 2
    body -= rod_x(r, P.LUG_X0 - P.EPS, P.LUG_X1 + P.EPS, P.HINGE_Y, P.HINGE_Z)
    body -= span(P.LUG_X0 - P.EPS, P.LUG_X1 + P.EPS, P.HINGE_Y - r, P.HINGE_Y + r, P.HINGE_Z, top + P.EPS)
    for x, y in P.CAP_SCREWS:
        body -= boss_bore(x, y, P.CAP_BOSS_Z)
    return one(body - rod_z(P.M3_TAP / 2, top + P.STRAP_T - P.M3_LEN - P.CHIP, top + P.EPS, P.TAB_X, P.TAB_SCREW_Y))


def knuckles(grow=0.0):
    """X ranges of the arm's two knuckles, either side of the lug."""
    return [(P.TAB_X - P.ARM_NECK - grow, P.LUG_X0 - P.FIT * 2 + grow / 2), (P.LUG_X1 + P.FIT * 2 - grow / 2, P.TAB_X + P.ARM_NECK + grow)]


def strap():
    """White strap that closes the hinge slot: rounded tail under one screw, flat over the pin."""
    x, hw, y0 = P.TAB_X, P.TAB_HW, P.TAB_SCREW_Y
    z0, z1 = P.BEAM_TOP, P.BEAM_TOP + P.STRAP_T
    r = P.STRAP_TAIL_R
    y1 = P.HINGE_Y + P.LUG_R
    body = plan([(x - r, y0), (x + r, y0), (x + hw, P.BEAM_Y1), (x + hw, y1), (x - hw, y1), (x - hw, P.BEAM_Y1)], z0, z1)
    body += rod_z(r, z0, z1, x, y0)
    return one(body - rod_z(P.M3_CLEAR / 2, z0 - P.EPS, z1 + P.EPS, x, y0))


def hinge_pin():
    return one(rod_x(P.PIN_R, P.PIN_X0, P.PIN_X1, P.HINGE_Y, P.HINGE_Z))


def front_cap():
    """White cap that holds down the front motors and the front servo ear; hidden under the flipper."""
    waist, top = P.LID_IN - P.POCKET, P.CAP_TOP
    y0 = P.CAP_EDGE
    body = span(-P.GEAR_X, P.GEAR_X, y0, P.FCAP_Y1, P.HOLD_Z, top) - both(span(waist, P.HALF_W, y0 - 1, P.LID_Y1 + P.POCKET, 0, P.FAR))
    for x, y in P.FCAP_SCREWS:
        body += cap_boss(x, y, top)
    body -= span(*P.HORN_SLOT, y0 - 1, P.SERVO_OUT_Y + P.HORN_R + P.ROLL_R + P.HORN_ROOM, 0, P.FAR)
    body = round_inside(body) + both(cap_pads(P.AXLE_F, P.FCAP_Y1))
    for x, y in P.FCAP_SCREWS:
        body -= boss_bore(x, y, P.CAP_BOSS_Z)
    return one(body)


# ------------------------------------------------------------------------------------------------ flipper
def under_plate(gap=0.0):
    """Half space below the plate's underside."""
    big = 2 * P.HALF_W
    return plate_frame(0, -gap) * bd.Pos(0, 0, -big / 2) * bd.Box(2 * big, 2 * big, big)


def arm():
    """White arm: knuckles on the pin, a sheet that widens towards the plate, and a flange bolted under the plate."""
    z0, wide, c = P.ARM_Z0, P.ARM_WIDE, P.TAB_X
    left, right, y_root = c - P.ARM_NECK, c + P.ARM_NECK, P.ARM_NOTCH_Y
    outer, centre = P.SCREW_BACK
    y1, _ = P.on_plate(outer)
    body = plan([(left, P.HINGE_Y), (right, P.HINGE_Y), (right, y_root), (wide, P.ARM_WIDE_Y), (wide, y1), (-wide, y1),
                 (-wide, P.ARM_WIDE_Y), (left - P.ARM_BULGE, P.ARM_FLARE_Y), (left, y_root)], z0, z0 + P.ARM_T)
    # flange under the plate, thick enough to take the nuts, with a tongue for the centre one
    deep = P.PLATE_D + P.FLANGE_T
    body += plate_frame() * (span(-wide, wide, outer - P.NUT_EDGE, deep, -P.FLANGE_T, 0) + span(-P.SPINE_HW, P.SPINE_HW, centre - P.NUT_EDGE, deep, -P.FLANGE_T, 0))
    body &= under_plate() + span(-P.FAR, P.FAR, -P.FAR, P.on_plate(P.PLATE_D)[0] - P.POCKET, 0, P.FAR)
    body &= span(-P.FAR, P.FAR, -P.FAR, P.FAR, 0, z0 + P.ARM_T)
    # room for the front motors, for the front wall and for the floor
    y, z = P.MOTOR_CLEAR
    room = span(-P.FAR, P.FAR, P.AXLE_F - P.MOTOR_L, y, 0, z).solids()[0]
    body -= room.fillet(P.ROOT_R, [e for e in room.edges().filter_by(bd.Axis.X) if e.center().Y > y - P.FIT and e.center().Z > z - P.FIT])
    body -= span(-P.FAR, P.FAR, -P.FAR, P.FAR, -P.FAR, P.DECK_Z + P.GAP) + span(-P.FAR, P.FAR, P.ARM_Y1, P.FAR, -P.FAR, P.FAR)
    body = round_inside(body)
    for x0, x1 in knuckles():
        body += rod_x(P.KNUCKLE_R, x0, x1, P.HINGE_Y, P.HINGE_Z)
    notch = span(P.LUG_X0 - 2 * P.FIT, P.LUG_X1 + 2 * P.FIT, P.HINGE_Y - 2 * P.LUG_R, P.HINGE_Y + P.LUG_R + P.NOTCH_ROOM, 0, P.FAR).solids()[0]
    body -= upright(notch, P.ROOT_UP)
    body -= rod_x(P.PIN_R - P.PIN_BITE, P.PIN_X0 - P.RUN, P.PIN_X1 + P.RUN, P.HINGE_Y, P.HINGE_Z)
    for x, back in plate_screws():
        body -= plate_frame(back, 0, x) * rod_z(P.M3_CLEAR / 2, -2 * P.FLANGE_T, P.EPS, 0, 0)
    return one(body)


def plate():
    """Grey titanium plate, 1 mm, both ends folded down, corners cut."""
    t, hw = P.PLATE_T, P.PLATE_HW
    c = math.radians(P.WING_FOLD)
    ex, ez = hw + P.WING * math.cos(c), -P.WING * math.sin(c)
    line = bd.FilletPolyline((-ex, ez), (-hw, 0), (hw, 0), (ex, ez), radius=P.BEND_R)
    face = bd.make_face(bd.offset(line, t, side=bd.Side.RIGHT))
    if face.center().Y < line.center().Y:
        face = bd.make_face(bd.offset(line, t, side=bd.Side.LEFT))
    a = math.radians(P.TILT)
    # section plane square to the plate at the lip, extruded back along it
    pl = bd.Plane(origin=(0, P.LIP_Y, P.LIP_Z), x_dir=(1, 0, 0), z_dir=(0, -math.cos(a), math.sin(a)))
    body = pl * bd.extrude(face, P.PLATE_D)
    # corners cut square to the folded ends, as on the flat blank: x out from the fold, y back from the lip
    lip, rear = P.WING_CUT
    out, foot, far = P.WING, P.WING_FOOT, 2 * P.WING
    grow = far / (out - foot)
    cut = bd.Part()
    for y0, y1 in ((0, lip), (P.PLATE_D, P.PLATE_D - rear)):
        past = 2 * y0 - y1
        cut += plan([(foot, y0), (foot + far, y0 + (y1 - y0) * grow), (foot + far, past), (foot, past)], -P.PLATE_T, 2 * P.PLATE_T)
    fold = bd.Pos(hw, 0, 0) * bd.Rot(0, P.WING_FOLD, 0) * cut
    frame = bd.Plane(origin=(0, P.LIP_Y, P.LIP_Z), x_dir=(1, 0, 0), z_dir=(0, -math.sin(a), -math.cos(a)))
    body -= both(frame * bd.mirror(fold, bd.Plane.XY))
    for x, b in plate_screws():
        body -= plate_frame(b, 0, x) * rod_z(P.M3_CLEAR / 2, -P.EPS, t + P.EPS, 0, 0)
    return one(body)


def horn():
    """Servo horn with a rounded end that slides on the underside of the arm."""
    a = math.radians(P.HORN_REST)
    c0, c1 = (P.SERVO_OUT_Y, P.SERVO_Z), (P.ROLL_Y, P.ROLL_Z)
    n0, n1 = [(-math.sin(a) * r, math.cos(a) * r) for r in (P.HORN_HUB_R - P.GAP, P.ROLL_R)]
    pts = [(c0[0] + n0[0], c0[1] + n0[1]), (c1[0] + n1[0], c1[1] + n1[1]), (c1[0] - n1[0], c1[1] - n1[1]), (c0[0] - n0[0], c0[1] - n0[1])]
    x0, x1 = P.HORN_X0, P.HORN_X1
    return one(rod_x(P.HORN_HUB_R, x0, x1, *c0) + rod_x(P.ROLL_R, x0, x1, *c1) + side(pts, x0, x1))


# ------------------------------------------------------------------------------------------------ wheels (axle frame, outer end at +X)
def hub_r():
    """Red printed hub: thin tube core with a D bore and a flange at each end that keeps the foam on."""
    half = P.WHEEL_W / 2
    body = rod_x(P.HUB_R, -half, half)
    body += rod_x(P.FLANGE_D / 2, -half, -half + P.FLANGE_T) + rod_x(P.FLANGE_D / 2, half - P.FLANGE_T, half)
    r = P.SHAFT_R + P.BORE_FIT
    deep = P.GEAR_X + P.SHAFT["len"] - P.WHEEL_X + P.GAP
    body -= rod_x(r, -half - P.EPS, deep) & span(-half - P.EPS, deep, -r, r, -r, P.SHAFT_FLAT + P.BORE_FIT)
    return one(body - rod_x(P.HUB_R - P.WALL, deep + P.WALL, half + P.EPS))


def tyre():
    half = P.WHEEL_W / 2 - P.FLANGE_T
    return one(rod_x(P.WHEEL_D / 2, -half, half) - rod_x(P.HUB_R, -half - P.EPS, half + P.EPS))


def mirrored(fn):
    return lambda: one(bd.mirror(fn(), bd.Plane.YZ))


PARTS = {
    "tub": tub, "lid_right": lid_right, "lid_left": lid_left, "rear_cap": rear_cap, "front_cap": front_cap, "strap": strap,
    "hinge_pin": hinge_pin, "arm": arm, "plate": plate, "horn": horn, "hub_r": hub_r, "hub_l": mirrored(hub_r), "tyre": tyre,
}
