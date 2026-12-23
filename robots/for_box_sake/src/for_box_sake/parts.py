"""For Box Sake parts, one function per made part, in world coordinates (wheels: axle frame)."""
import math

import build123d as bd

from . import params as P

YZ = bd.Plane.YZ


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_y(r, y0, y1, x, z):
    return bd.Pos(x, (y0 + y1) / 2, z) * bd.Rot(90, 0, 0) * bd.Cylinder(r, abs(y1 - y0))


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def side_profile(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def slab(points, z0, z1):
    """Extrude an (x, y) outline."""
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def mirrored(part):
    return bd.mirror(part, YZ)


def both(part):
    """The part and its mirror image left / right."""
    return part + mirrored(part)


def halves(points):
    """Close a right-half outline (front to rear) with its mirror image."""
    return points + [(-x, y) for x, y in reversed(points)]


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def pick(shape, axis=None):
    """Edges along `axis`, or every edge."""
    return shape.edges().filter_by(axis) if axis else shape.edges()


def key(v):
    return tuple(round(c, P.KEY_DIGITS) for c in (v.X, v.Y, v.Z))


def inside_corners(solid, axis=None):
    """Concave edges (along `axis`): the part fills both sides next to the two faces."""
    owners = {}
    for f in solid.faces():
        for e in pick(f, axis):
            owners.setdefault(key(e @ 0.5), []).append((e, f))
    out = []
    for pair in owners.values():
        if len(pair) == 2:
            e, m = pair[0][0], pair[0][0] @ 0.5
            n = [f.normal_at(m) for _, f in pair]
            if (n[0] - n[1]).length > P.FIT:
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


def soften(solid, axis, r=P.BLEND, where=None):
    """Round the inside corners along `axis` (only those with a mid point `where` accepts) chain by chain; a chain the kernel refuses is halved until the odd edge is alone."""
    def attempt(solid, mids):
        edges = [e for e in pick(solid, axis) if any((e @ 0.5 - m).length < P.EPS for m in mids)]
        if not edges:
            return solid
        try:
            new = solid.fillet(r, edges)
            if new.is_valid and len(new.solids()) == 1:
                return new.solids()[0]
        except Exception:  # noqa: BLE001 - the kernel refuses crowded corners
            pass
        k = len(mids) // 2
        return attempt(attempt(solid, mids[:k]), mids[k:]) if k else solid
    for mids in chains([e for e in inside_corners(solid, axis) if where is None or where(e @ 0.5)]):
        solid = attempt(solid, mids)
    return solid


def round_inside(solid, axis, where=None):
    """All inside corners: those along `axis` first and a little rounder (three equal fillets would meet in a sphere patch)."""
    return one(soften(soften(solid, axis, P.BLEND, where), None, P.ROOT_R, where))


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
    tab = tab.fillet(r, [e for e in tab.edges().filter_by(bd.Axis.Z)])
    if not inset:
        tab = tab.fillet(P.TAB_R, [e for e in tab.edges().filter_by(bd.Axis.Y) if (e @ 0.5).Z > 0])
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
    lip = side_profile([(P.LIP_Y, P.BELLY_Z), (P.TIP_Y, P.TIP_Z), (P.TIP_Y, P.TIP_Z + P.TIP_T), (P.LIP_Y, P.BELLY_Z + P.ROOT)], -P.NOSE_HW, P.NOSE_HW)
    outer = body_form()
    room = body_form(P.SKIN)
    skin = outer & above(P.BELLY_Z)
    skin = skin + (outer & lip)
    body = skin - room
    wall, high = P.BODY_HW + P.BLEND, P.TOP_Z - P.ROOT
    adds = []
    for x, y in P.DOMES:                                        # posts grown out of the side wall, flush with the side block's end wall
        out = 1 if y > P.ROW_Y else -1
        near = (P.TAB_Y1 - P.SKIN) if out > 0 else (P.TAB_Y0 + P.SKIN)
        post_ = span(x - P.BOSS_R, wall, near, y + out * P.BOSS_R, P.DOME_BOSS_Z, high)
        adds.append(both(post_.fillet(P.PLAN_R, [e for e in pick(post_, bd.Axis.Z) if (e @ 0.5).X < x]) & outer))
        # 45 deg gusset instead of a square step where the post meets the wall
        x0, z, c = P.BODY_HW - P.SKIN - P.ROOT_R, P.DOME_BOSS_Z, wall - P.BODY_HW + P.SKIN + P.ROOT_R
        foot = bd.make_face(bd.Polyline((x0, z), (x0, z + P.ROOT), (x0 + c, z + P.ROOT), (x0 + c, z - c), close=True))
        y0, y1 = sorted((near, y + out * P.BOSS_R))
        adds.append(both((bd.Pos(0, y1, 0) * bd.extrude(bd.Plane.XZ * foot, y1 - y0)) & outer))
    adds.append(both(rod_z(P.HOLE_R + P.HOLE_WALL, P.FRONT_BOSS_Z, P.TOP_Z, P.HOLE_X, P.HOLE_Y) & outer))
    for a in adds:
        body += a
    for x, y in P.DOMES:
        body -= both(rod_z(P.M2_CLEAR / 2, 0, P.TOP_Z + 1, x, y))
    sink = bd.Pos(P.HOLE_X, P.HOLE_Y, P.FRONT_HEAD_Z - P.HOLE_R / 2) * bd.Cone(0, P.HOLE_R, P.HOLE_R)       # 90 deg seat of the countersunk head
    body -= both(rod_z(P.HOLE_R, P.FRONT_HEAD_Z, P.TOP_Z + 1, P.HOLE_X, P.HOLE_Y) + sink + rod_z(P.M2_CLEAR / 2, 0, P.TOP_Z, P.HOLE_X, P.HOLE_Y))
    g = P.SHAFT_ROOM
    for y in P.AXLES:
        slot = rod_x(g, P.BODY_HW - 2 * P.SKIN, P.BODY_HW + 1, y, P.AXLE_Z) + span(P.BODY_HW - 2 * P.SKIN, P.BODY_HW + 1, y - g, y + g, 0, P.AXLE_Z)
        body -= both(slot)
    core = body_form(P.SKIN / 2)

    def rounded(m):
        gusset = (abs(m.X) > P.BODY_HW - P.SKIN - P.ROOT_R - P.EPS and m.Z < P.DOME_BOSS_Z + P.EPS
                  and abs(m.Y - P.ROW_Y) < P.DOME_DY + P.BOSS_R + P.ROOT_R)
        return core.is_inside(m) and not gusset
    return round_inside(one(body), bd.Axis.Z, rounded)        # the outside keeps its crisp steps


# ------------------------------------------------------------------------------------------------ base
def post(x0, x1, y0, y1, top):
    """Rib or post standing on the floor."""
    return span(x0, x1, y0, y1, P.DECK_Z - P.ROOT, top)


def motor_cradles():
    """Per gearbox: ribs on both sides and a round saddle under the can, whose shoulders stop the gearbox sliding inward."""
    half, w = P.MOTOR_W / 2 + P.SNUG, P.RIB
    z0 = P.AXLE_Z - P.MOTOR_H / 2 - P.LIFT
    adds, cuts = [], []
    for y in P.AXLES:
        adds.append(both(post(P.SADDLE_X, P.BODY_HW, y - half - w, y + half + w, P.MOTOR_TOP - P.SKIN)))
        can = rod_x(half, P.SADDLE_X - 1, P.CRADLE_X0 + 1, y, P.AXLE_Z) & above(z0)
        cuts += [both(span(P.CRADLE_X0, P.BODY_HW, y - half, y + half, z0, P.TOP_Z)),
                 both(can + span(P.SADDLE_X - 1, P.CRADLE_X0 + 1, y - half, y + half, P.AXLE_Z, P.TOP_Z))]
    # behind the rear gearbox there is no rib, so the round saddle would run out in a knife edge: stop it at one rib's width
    rise = math.sqrt(half ** 2 - (half - w) ** 2)
    cuts.append(both(span(P.SADDLE_X - 1, P.BODY_HW, P.REAR_Y, P.AXLE_RY - half + w, P.AXLE_Z - rise, P.TOP_Z)))
    return adds, cuts


def pocket_ribs():
    """Stops round the pack and the board, in line with the cradle ribs of the two motor rows."""
    top_b, top_e = P.BAT_Z, P.ESC_Z + P.ESC_H / 2
    y0, y1 = P.ROW_HW, P.ROW_HW + P.RIB
    quarter, half = P.BAT_L / 4, P.ESC_L / 2
    left, right = P.BAT_X - P.BAT_L / 2, P.BAT_X + P.BAT_L / 2
    adds = []
    for s in (1, -1):
        adds.append(post(P.APART - P.SADDLE_X, P.APART - P.SADDLE_X + quarter / 2, P.ROW_Y + s * y0, P.ROW_Y + s * y1, top_b))
        adds.append(post(P.ESC_X - half / 2, P.SADDLE_X - P.APART, P.ROW_Y + s * (P.ESC_W / 2 + P.SNUG), P.ROW_Y + s * y1, top_e))
    # in front the end of the switch block is the other stop
    adds.append(post(right - quarter, right, P.ROW_Y - y0, P.ROW_Y - y1, top_b))
    adds.append(post(right + P.SNUG, P.ESC_X - half - P.SNUG, P.ROW_Y - P.RIB, P.ROW_Y + P.RIB, top_e))
    return adds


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
        adds.append(both(boss.fillet(P.TAB_R, [e for e in pick(boss, bd.Axis.Z) if abs((e @ 0.5).Y - near) < P.EPS])))
        cuts.append(both(rod_z(P.INSERT_R, P.BELLY_Z + P.ROOT, P.TOP_Z, x, y)))
        # the post above has a rounded root on the side wall
        c, z, wall = P.ROOT_R + P.FIT, P.DOME_BOSS_Z, P.BODY_HW - P.SKIN - P.FIT
        cuts.append(both(bd.Pos(0, y, 0) * bd.extrude(bd.Plane.XZ * bd.make_face(bd.Polyline(
            (wall - c, z + P.EPS), (wall + 2, z + P.EPS), (wall + 2, z - c - 2), close=True)), 2 * P.BOSS_R + P.RIB, both=True)))
    x, y = P.HOLE_X, P.HOLE_Y
    adds.append(both(rod_z(P.BOSS_R, P.BELLY_Z, P.FRONT_BOSS_Z, x, y)))
    cuts.append(both(rod_z(P.INSERT_R, P.BELLY_Z + P.ROOT, P.TOP_Z, x, y)))
    adds.append(both(post(x - P.BOSS_R, P.CRADLE_X0 + P.RIB, P.AXLE_FY + P.MOTOR_W / 2 + P.SNUG + P.RIB / 2, y, P.FRONT_BOSS_Z)))
    return adds, cuts


def base_room():
    """Everything the floor part may fill: inside the shell's walls, outer corners rounder than the walls' roots."""
    room = body_form(P.SKIN + P.FIT)
    y0 = P.REAR_Y + P.SKIN + P.FIT
    r = P.BLEND + P.SNUG
    room = one(room.fillet(r, [e for e in pick(room, bd.Axis.Z) if (e @ 0.5).Y < y0 + P.EPS]))
    return room


def base():
    """Flat floor that carries everything; it fits inside the shell's walls."""
    room = base_room()
    body = one(room & span(-P.NOSE_HW, P.NOSE_HW, P.REAR_Y, P.FLOOR_Y1, P.BELLY_Z, P.DECK_Z))
    nose = P.NOSE_Y0 + P.SKIN + P.FIT
    tips = [e for e in body.edges() if abs((e @ 0.5).X) > P.TAB_HW and abs((e @ 0.5).Y - nose) < P.EPS and abs((e @ 0).Z - (e @ 1).Z) > 1]
    body = one(body.fillet(P.BLEND + P.SNUG, tips))
    groups = [motor_cradles(), (pocket_ribs(), []), switch_block(), screw_bosses()]
    for adds, _ in groups:
        for a in adds:
            body += a & above(P.DECK_Z - P.ROOT)
    body = body & room
    for _, cuts in groups:
        for c in cuts:
            body -= c
    for x, y in P.DOMES:                                        # room for the shell's posts
        r = P.BOSS_R + P.SNUG + P.ROOT_R
        body -= both(span(x - r, P.BODY_HW, y - r, y + r, P.DOME_BOSS_Z, P.TOP_Z))
    return round_inside(one(body), bd.Axis.Z)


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
    half = P.WHEEL_W / 2
    band = rod_x(P.WHEEL_R, -half, half)
    band = band.solids()[0].fillet(P.TYRE_EDGE, band.edges().filter_by(bd.GeomType.CIRCLE))
    return one(band - rod_x(P.HUB_R, -half - 1, half + 1))


PARTS = {"base": base, "shell": shell, "bat_pad": bat_pad, "esc_pad": esc_pad, "hub_l": hub_r, "hub_r": lambda: one(mirrored(hub_r())),
         "tyre": tyre, "washer": lambda: one(washer())}
