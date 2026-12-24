"""Duck(ling) manufactured parts, built in world coordinates at rest (floor Z = 0)."""
import math

import build123d as bd

from robot.cad.rounding import at_mid, soften

from . import params as P

BIG = 200.0


# ------------------------------------------------------------------------------------------------------- helpers
def prism(yz, x0, x1):
    """Solid between x0 and x1 with the given (y, z) outline."""
    face = bd.make_face(bd.Polyline(*[(0, y, z) for y, z in yz], close=True))
    return bd.Pos(x0, 0, 0) * bd.extrude(face, amount=x1 - x0, dir=(1, 0, 0))


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def both(part):
    """The part and its mirror image across the centre plane."""
    return part + bd.mirror(part, bd.Plane.YZ)


def slab(u0, u1, v0, v1):
    """Outline of a rectangle in the deck frame."""
    return [P.slope(u0, v0), P.slope(u1, v0), P.slope(u1, v1), P.slope(u0, v1)]


def rod(x, yz, direction, r, length, back=0.0):
    """Cylinder starting `back` before the point (x, y, z) and running `length` along `direction`."""
    d = bd.Vector(*direction)
    o = bd.Vector(x, *yz) - d * back
    return bd.Plane(origin=o, z_dir=d) * bd.Cylinder(r, length + back, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def blind(x, yz, depth):
    """Insert bore into a deck boss, its blind end rounded so that it is no notch."""
    bore = bd.Cylinder(P.BORE_D / 2, depth + 1, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    bore = bd.fillet(bore.edges().sort_by(bd.Axis.Z)[-1], P.FIL)
    return bd.Plane(origin=(x, *yz), z_dir=P.INTO_DECK) * bd.Pos(0, 0, -1) * bore


def x_rod(x0, x1, yz, r):
    return rod(x0, yz, (1, 0, 0), r, x1 - x0)


def deck_plane(u, v=0.0):
    """Sketch plane on the deck: local x = robot right, local y = forward along the slope, z = deck normal."""
    return bd.Plane(origin=(0, *P.slope(u, v)), x_dir=(1, 0, 0), z_dir=P.NORMAL)


def under_deck(part):
    """Trim a tub feature so that it ends on the deck's underside."""
    return part - prism(slab(-P.TALL, BIG, -P.DECK_T, BIG), -BIG, BIG)


# --------------------------------------------------------------------------------------------------- screw tables
def nose_screws():
    """(x, (y, z) on the wedge plate's top) of the row of eight."""
    return [((i - (P.N_NOSE - 1) / 2) * P.NOSE_PITCH, P.wedge(P.NOSE_SCREW_D)) for i in range(P.N_NOSE)]


def fork_screws():
    """Three of the nine evenly spread holes carry a screw (photo AWS71)."""
    return [(x * P.FORK_SPAN / 2, P.wedge(P.NOSE_SCREW_D)) for x in (-1, 0, 1)]


def fork_holes():
    """The six countersunk holes left open."""
    n = P.FORK_HOLES - 1
    return [((i / n - 0.5) * P.FORK_SPAN, P.wedge(P.NOSE_SCREW_D)) for i in range(n) if i % (n // 2)]


def deck_screws():
    return [(s * P.CORNER_X, u) for s in (-1, 1) for u in (P.CORNER_U, P.MID_U)]


def cover_screws():
    return [(s * P.COVER_SCREW_X, P.COVER_SCREW_U) for s in (-1, 1)]


def hook_screws(side):
    return [(side * (P.HOOK_X + dx), u) for dx, u in P.HOOK_SCREWS]


def panel_screws(side):
    return [(side * P.ARM_SCREW_X, u) for u in P.ARM_SCREW_U]


def servo_screws():
    """(y, z) of the two servo ear holes."""
    return [P.hinge(P.SERVO_OUT + s * P.EAR_PITCH, 0.0) for s in (-1, 1)]


# --------------------------------------------------------------------------------------------------------- tub
def side_wall():
    """Right side wall: ramp, rail and rounded rear (photo AWS71)."""
    r, cy, cz = P.REAR_R, P.REAR_Y + P.REAR_R, P.RAIL_Z - P.REAR_R
    rail0 = P.slope(P.RAIL_U0, P.RAIL_H)
    top_y = P.NOSE_Y - (P.RAIL_Z - P.NOSE_H) / math.tan(P.A) + P.RAIL_H / math.sin(P.A)
    k = r * math.sin(P.ARC_MID)
    low = (cy - k, cz - k)
    with bd.BuildPart() as wall:
        with bd.BuildSketch(bd.Plane.YZ.offset(P.HALF_W - P.WALL)):
            with bd.BuildLine():
                bd.Polyline(low, (low[0] + low[1] - P.BELLY_Z, P.BELLY_Z), (P.NOSE_Y, P.BELLY_Z), (P.NOSE_Y, P.NOSE_H),
                            rail0, (max(top_y, cy + 1), P.RAIL_Z), (cy, P.RAIL_Z))
                bd.ThreePointArc((cy, P.RAIL_Z), (P.REAR_Y, cz), low)
            bd.make_face()
        bd.extrude(amount=P.WALL)
    return wall.part


def servo_post(d0, d1, drop):
    """Post from the floor whose face at d0 runs along the servo body end."""
    top = P.SERVO_W / 2 - drop
    a, b, foot = P.hinge(d0, top), P.hinge(d1, top), P.hinge(d0, -P.SERVO_W / 2)
    z = P.FLOOR_Z - P.FUSE
    return prism([a, b, (b[0], z), (foot[0], z), foot], P.POST_X - P.POST_W, P.POST_X)


def fence(x, y, sx, sy, h):
    """Low rib frame on the floor round a flat component."""
    inner = (sx + 2 * P.FENCE_GAP, sy + 2 * P.FENCE_GAP)
    frame = bd.Rectangle(inner[0] + 2 * P.FENCE_T, inner[1] + 2 * P.FENCE_T) - bd.Rectangle(*inner)
    return bd.extrude(bd.Pos(x, y, P.FLOOR_Z - P.FUSE) * frame, amount=h + P.FUSE)


def shell():
    """Floor, side walls, inner walls and screw bosses, trimmed under the deck."""
    in_x, rib, well_in = P.HALF_W - P.WALL + P.FUSE, P.RIB, P.WELL_X - P.RIB
    fl0, fl1 = P.BELLY_Z, P.FLOOR_Z
    t = box(-in_x, in_x, P.WELL_Y1, P.NOSE_Y, fl0, fl1) + box(-P.WELL_X, P.WELL_X, P.BODY_REAR_Y, P.WELL_Y1 + 1, fl0, fl1)
    t += both(side_wall())
    walls = box(-P.WELL_X, P.WELL_X, P.BODY_REAR_Y, P.BODY_REAR_Y + rib, fl0, P.TALL)
    walls += both(box(well_in, P.WELL_X, P.BODY_REAR_Y, P.WELL_Y1 + rib, fl0, P.TALL))
    walls += both(box(well_in, in_x, P.WELL_Y1, P.WELL_Y1 + rib, fl0, P.TALL))
    walls += box(-in_x, in_x, P.NOSE_Y - rib, P.NOSE_Y, fl0, P.TALL)
    r = P.BOSS_D / 2
    for u in (P.CORNER_U, P.MID_U):      # deck screw bosses, tied into the side walls
        y = P.slope(u, -P.DECK_T - P.INSERT_L / 2)[0]
        front = P.NOSE_Y - rib / 2 if u == P.CORNER_U else y + r      # no slit between front boss and nose wall
        walls += both(box(P.CORNER_X - r, in_x, y - r, front, fl0, P.TALL))
    # rear plate screw brackets, 45 deg underside off the rear wall
    y0, y1 = P.BODY_REAR_Y + rib / 2, P.slope(P.COVER_SCREW_U)[0] + r
    zt = P.deck_z(y1) - P.BRACKET_H
    low = max(zt - (y1 - y0), P.AXLE_Z + P.MOTOR_H / 2 + P.FUSE)
    walls += both(prism([(y0, low), (y1, zt), (y1, P.TALL), (y0, P.TALL)], P.COVER_SCREW_X - r, P.COVER_SCREW_X + r))
    return t + under_deck(walls)


def cradles():
    """Motor cradles: front wall, two saddles, end stop below the solder tabs."""
    z0, rib, well_in = P.FLOOR_Z - P.FUSE, P.RIB, P.WELL_X - P.RIB
    mb = P.AXLE_Z - P.MOTOR_H / 2 - P.CRADLE_GAP
    y0, y1 = P.WHEEL_Y - P.MOTOR_W / 2 - P.GAP, P.WHEEL_Y + P.MOTOR_W / 2 + P.GAP
    back = P.MOTOR_X - P.MOTOR_BACK - P.GAP
    c = box(back - rib, well_in + P.FUSE, y1, y1 + rib, z0, P.AXLE_Z - 1)
    for x in (back + P.CRADLE_SADDLE[0], well_in - P.CRADLE_SADDLE[1]):
        c += box(x, x + rib, y0 - P.FUSE, y1 + P.FUSE, z0, mb)
    c += box(back - rib, back, y0 - P.FUSE, y1 + P.FUSE, z0, P.AXLE_Z - P.CRADLE_LOW)
    return both(c)


def idler_post():
    """Post with an open-topped seat: the idler pin clicks in from above together with the panel."""
    x0, x1, r = -P.IDLER_POST_X0 - P.IDLER_POST_T, -P.IDLER_POST_X0, P.ARM_HUB_R
    y, z = P.HINGE_Y, P.HINGE_Z
    post = box(x0, x1, y - r, y + r, P.FLOOR_Z - P.FUSE, z + P.IDLER_HORN)
    post -= x_rod(x0 - 1, x1 + 1, (y, z), P.IDLER_D / 2 + P.HOLD_CLEAR)
    return post - box(x0 - 1, x1 + 1, y - P.IDLER_NECK / 2, y + P.IDLER_NECK / 2, z, z + r + P.IDLER_HORN)


def nose_ledge():
    """Ledge carrying lip and wedge plate."""
    w, v, y, half = P.wedge, -P.WEDGE_T - P.LIP_T, P.NOSE_Y - 1, P.HALF_W - P.WALL - 1
    return prism([(y, P.BELLY_Z), (w(P.NOSE_LAND, v)[0], P.BELLY_Z), w(P.NOSE_LAND, v), w(0, v), (y, w(0, v)[1])], -half, half)


def switch_seat():
    """Raised pad under the switch and the belly window that shows its slider."""
    l, w = P.SW_L / 2, P.SW_W / 2
    top = P.FLOOR_Z + P.SW_LIFT
    pad = box(-l - 1, l + 1, -w - 1, w + 1, P.FLOOR_Z - P.FUSE, top)
    window = box(-P.SW_SLOT[0] / 2, P.SW_SLOT[0] / 2, -P.SW_SLOT[1] / 2, P.SW_SLOT[1] / 2, 0, top + 1)
    m = P.SW_RELIEF[1]
    window += box(l + m - P.SW_RELIEF[0], l + m, -w - m, w + m, 0, top + 1)
    here = bd.Pos(P.SW_X, P.SW_Y, 0)
    return here * pad, here * window


def tub(front=nose_screws):
    t = shell() + nose_ledge()
    t += servo_post(P.POST_D[0], P.POST_D[0] + P.POST_T, P.POST_DROP[0]) + servo_post(P.POST_D[1], P.POST_D[1] - P.POST_T_REAR, P.POST_DROP[1])
    # the square gearbox stands in two of the rear corners: smaller radius there, floor edge left sharp
    def in_pocket(p):
        return p.Y < P.WHEEL_Y - P.MOTOR_W / 2 and abs(p.X) > P.MOTOR_X - P.MOTOR_BACK
    t = soften(t, P.POCKET_FIL, at_mid(lambda p: in_pocket(p) and p.Z > P.FLOOR_Z + 1))
    t = soften(t, P.FIL, at_mid(lambda p: not in_pocket(p))) + cradles() + idler_post()
    slot_r, well_in = P.SHAFT_D / 2 + P.SHAFT_CLEAR, P.WELL_X - P.RIB
    t -= both(x_rod(well_in - 1, P.WELL_X + 1, (P.WHEEL_Y, P.AXLE_Z), slot_r)
              + box(well_in - 1, P.WELL_X + 1, P.WHEEL_Y - slot_r, P.WHEEL_Y + slot_r, P.AXLE_Z, P.TALL))
    for yz in servo_screws():
        t -= x_rod(P.POST_X - P.POST_BORE, P.POST_X + 1, yz, P.TAP_D / 2)
    for x, yz in front():
        t -= rod(x, yz, P.WEDGE_IN, P.BORE_D / 2, P.TALL)
    for x, u in deck_screws() + cover_screws():
        t -= blind(x, P.slope(u, -P.DECK_T), P.INSERT_L + P.SCREW_ROOM)
    pad, window = switch_seat()
    t += fence(0, P.BAT_Y, P.BAT_L, P.BAT_W, P.FENCE_BAT) + fence(P.ESC_X, P.ESC_Y, P.ESC_W, P.ESC_L, P.FENCE_ESC)
    return t + fence(P.SW_X, P.SW_Y, P.SW_L, P.SW_W, P.FENCE_SW) + pad - window


# --------------------------------------------------------------------------------------------------------- deck
def hold_down(x, width, y0, y1, z):
    """Pair of ribs hanging from the deck to height z."""
    v = -P.HOLD_SINK
    return both(prism([(y0, z), (y1, z), (y1, P.deck_z(y1, v)), (y0, P.deck_z(y0, v))], x, x + width))


def deck():
    d = prism(slab(0, P.u_at(P.WELL_Y1 + P.RIB), -P.DECK_T, 0), -P.DECK_HALF, P.DECK_HALF)
    # underside bevelled along the rails: clears the rounded corner between rail and boss
    bottom = d.edges().filter_by(lambda e: math.isclose(abs((e @ 0.5).X), P.DECK_HALF, abs_tol=P.SHAFT_FIT)
                                 and (e @ 0.5).Z < P.deck_z((e @ 0.5).Y, -P.DECK_T / 2) and e.length > P.TALL)
    d = bd.chamfer(bottom, P.DECK_BEVEL)
    d += prism(slab(P.u_at(P.WELL_Y1) - P.BOSS_D, P.DECK_U1, -P.DECK_T, 0), -P.WELL_X, P.WELL_X)
    hooks = hook_screws(1) + hook_screws(-1)
    # one thick pad per hook for its three inserts
    r, xs, us = P.BOSS_D / 2, [x for x, _ in hook_screws(1)], [u for _, u in hook_screws(1)]
    d += both(prism(slab(min(us) - r, max(us) + r, -P.DECK_T - P.HOOK_BOSS_L, 0), min(xs) - r, max(xs) + r))
    # hold-downs: one block on each motor, two ribs on the battery
    y0, y1 = P.WHEEL_Y - P.HOLD_MOTOR_Y[0], P.WHEEL_Y + P.HOLD_MOTOR_Y[1]
    slot_x = P.PANEL_W / 2 + P.SLOT_SIDE
    d += hold_down(slot_x + P.RIB, P.HOLD_MOTOR_W, y0, y1, P.AXLE_Z + P.MOTOR_H / 2 + P.HOLD_CLEAR)
    reach = P.BAT_W / 2 - 1
    d += hold_down(P.HOLD_BAT_X, P.RIB, P.BAT_Y - reach, P.BAT_Y + reach, P.FLOOR_Z + P.BAT_H + P.HOLD_CLEAR)
    d -= prism(slab(*P.OPEN_U, -P.TALL, P.TALL), -P.OPEN_X, P.OPEN_X)
    d -= prism(slab(*P.SWEEP_SLOT_U, -P.DECK_T - 1, P.TALL), -slot_x, slot_x)
    d = soften(d, P.FIL)
    for x, u in hooks:
        d -= rod(x, P.slope(u), P.INTO_DECK, P.BORE_D / 2, P.TALL, back=1)
    for x, u in deck_screws() + cover_screws():
        d -= rod(x, P.slope(u), P.INTO_DECK, P.CLEAR_D / 2, P.INSERT_L, back=1)
    return d


def rear_plate():
    """Fixed plate behind the hinge seam, same colour as the panel (photo AWS71: two shades)."""
    c = prism(slab(P.HINGE_U + P.COVER_U0, P.DECK_U1, 0, P.PANEL_V1), -P.PANEL_W / 2, P.PANEL_W / 2)
    c -= x_rod(-BIG / 2, BIG / 2, (P.HINGE_Y, P.HINGE_Z), P.SWEEP_R + P.COVER_GAP)
    for x, u in cover_screws():
        c -= rod(x, P.slope(u, P.PANEL_V1), P.INTO_DECK, P.CLEAR_D / 2, P.TALL, back=1)
    return c


# ------------------------------------------------------------------------------------------------------ flipper
def _ink(sketch_plane_shape, depth=P.INK):
    return bd.extrude(deck_plane(P.FACE_U, P.PANEL_V1) * sketch_plane_shape, amount=-depth)


def _blob(points):
    return bd.make_face(bd.Spline(*points, periodic=True))


# param: organic duck drawing traced by eye from the panel in photo AWS67
def _bill():
    """Duck bill: narrow at the head, wide at the tip."""
    right = [(2.6, 1.6), (2.5, -3.0), (5.6, -8.0), (4.8, -12.0)]
    return _blob([(0, 2.4), *right, (0, -13.2), *[(-x, y) for x, y in reversed(right)]])


# param: organic duck drawing traced by eye from the panel in photo AWS67
def _shapes():
    head = bd.Pos(0, 7.0) * bd.Ellipse(8.4, 7.4)
    bill = _bill()
    eyes = [bd.Pos(s * 2.8, P.EYE_Y) * bd.Circle(1.2) for s in (-1, 1)]
    return {"rim": bd.Circle(P.FACE_R) - bd.Circle(P.FACE_R - P.RIM_T), "bill": bill,
            "head": head - bill - eyes[0] - eyes[1], "eyes": eyes[0] + eyes[1],
            "sky": bd.Circle(P.FACE_R - P.RIM_T) - head - bill}


def ink(name):
    """One colour of the drawing, inlaid flush in the panel top (multi-colour print)."""
    if name != "eyes":
        return _ink(_shapes()[name], P.INK + P.KEY)
    # joined under the white so the two dots print as one body
    tie = bd.extrude(deck_plane(P.FACE_U, P.PANEL_V1 - P.INK - P.KEY) * (bd.Pos(0, P.EYE_Y) * bd.Rectangle(*P.EYE_TIE)), amount=-P.INK)
    return _ink(_shapes()[name], P.INK + 2 * P.KEY) + tie


INKS = ("rim", "sky", "head", "bill", "eyes")


def panel(inks=INKS):
    p = prism(slab(P.PANEL_U0, P.HINGE_U + P.PANEL_TAIL, P.PANEL_V0, P.PANEL_V1), -P.PANEL_W / 2, P.PANEL_W / 2)
    axis = (P.HINGE_Y, P.HINGE_Z)
    behind = prism(slab(P.HINGE_U, P.HINGE_U + P.TALL, -P.TALL, P.TALL), -BIG / 2, BIG / 2)
    p -= behind - x_rod(-BIG / 2, BIG / 2, axis, P.SWEEP_R)
    p -= x_rod(-BIG / 2, BIG / 2, axis, P.SERVO_CLEAR_R)
    for x, u in panel_screws(1) + panel_screws(-1):
        p -= rod(x, P.slope(u, P.PANEL_V1), P.INTO_DECK, P.CLEAR_D / 2, P.TALL, back=1)
    for n in inks:
        p -= _ink(_shapes()[n])
    return p


def arm(side):
    """Flipper arm: +X on the servo spline, -X on the idler pin. The panel screws onto its block from above."""
    x0, x1 = P.ARM_X0, P.ARM_X0 + P.ARM_T
    axis = (P.HINGE_Y, P.HINGE_Z)
    bu0, bu1 = P.ARM_BLOCK_U
    v0 = P.PANEL_V0 - P.ARM_BLOCK_T
    a = x_rod(x0, x1, axis, P.ARM_HUB_R)
    a += prism([*(P.hinge(*q) for q in P.ARM_WEB), P.slope(bu0, v0 + 1), P.slope(bu0, P.PANEL_V0), P.slope(bu1, P.PANEL_V0)], x0, x1)
    a += prism(slab(bu0, bu1, v0, P.PANEL_V0), x0, x0 + P.ARM_BLOCK_W)
    a = soften(a, P.FIL)
    for x, u in panel_screws(1):
        a -= blind(x, P.slope(u, P.PANEL_V0), P.INSERT_L + P.SCREW_TIP)
    if side < 0:
        a -= x_rod(x0 - 1, x1 + 1, axis, P.IDLER_D / 2 - P.SHAFT_FIT)
        a = bd.mirror(a, bd.Plane.YZ)
    return a


def idler_pin():
    return x_rod(-P.IDLER_POST_X0 - P.IDLER_POST_T, -P.ARM_X0, (P.HINGE_Y, P.HINGE_Z), P.IDLER_D / 2)


# -------------------------------------------------------------------------------------------------------- hooks
def hook(side):
    """C hook on its screwed foot (photos AWS67 / 71): curls up and forward over the deck."""
    x0, x1 = side * P.HOOK_X - P.HOOK_W / 2, side * P.HOOK_X + P.HOOK_W / 2
    r0, r1 = P.HOOK_R - P.HOOK_T / 2, P.HOOK_R + P.HOOK_T / 2
    c = P.slope(P.HOOK_U, P.HOOK_V)
    ring = x_rod(x0, x1, c, r1) - x_rod(x0 - 1, x1 + 1, c, r0)
    far = P.TALL
    mouth = [c, P.slope(P.HOOK_U, P.HOOK_V - far), P.slope(P.HOOK_U - far, P.HOOK_V - far),
             P.slope(P.HOOK_U - far, P.HOOK_V + far * math.tan(math.pi - P.HOOK_TIP))]
    h = ring - prism(mouth, x0 - 1, x1 + 1)
    h += prism(slab(P.HOOK_BASE_U0, P.HOOK_U + P.HOOK_HEEL, 0, P.HOOK_BASE_T), x0, x1)
    for x, u in hook_screws(side):
        h -= rod(x, P.slope(u, P.HOOK_BASE_T), P.INTO_DECK, P.CLEAR_D / 2, P.INSERT_L, back=1)
    return h


# --------------------------------------------------------------------------------------------- wedge plate and lip
def csk_holes(p, holes):
    """Clearance holes with a countersink in a plate on the nose."""
    r0, r1, over = P.CSK_SEAT_D / 2, P.CLEAR_D / 2, P.CSK_OVER
    cone = bd.Pos(0, 0, -over) * bd.Cone(r0 + over, r1, r0 - r1 + over, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    for x, yz in holes:
        p -= rod(x, yz, P.WEDGE_IN, r1, P.TALL, back=1)
        p -= bd.Plane(origin=(x, *yz), z_dir=P.WEDGE_IN) * cone
    return p


def fork_bar():
    """Bar with three tines that takes the place of wedge plate and lip (photo AWS71)."""
    w, t = P.wedge, P.WEDGE_T + P.LIP_T
    bar, half, y0 = P.FORK_BAR, P.HALF_W, P.NOSE_Y + P.BUTT
    root, end = P.FORK_ROOT_W, P.FORK_TIP_W
    plan = bd.Pos(0, y0 + bar / 2) * bd.Rectangle(2 * half, bar)
    y1, y2 = y0 + bar - P.FUSE, P.NOSE_Y + P.FORK_L
    for side in (-1, 0, 1):          # the outer tines run straight along the body sides
        x, tip_x = side * (half - root / 2), side * (half - end / 2)
        plan += bd.make_face(bd.Polyline((x - root / 2, y1), (x + root / 2, y1), (tip_x + end / 2, y2), (tip_x - end / 2, y2), close=True))
    inner = [v for v in plan.vertices() if math.isclose(v.Y, y0 + bar) and abs(v.X) < half - 1]
    solid = bd.extrude(bd.fillet(inner, P.FORK_FIL), amount=P.TALL / 2)
    tip = P.LIP_GROUND + P.FORK_TIP_T
    step = P.NOSE_LAND + P.GAP        # the underside drops to the floor right ahead of the tub's ledge: full depth at the tine roots
    side = [w(-t), w(bar), (y2, tip), (y2, P.LIP_GROUND), (w(step, -t)[0], P.LIP_GROUND + 1), w(step, -t),
            w(P.FORK_BEVEL, -t), (y0, w(0, -t)[1] + P.FORK_BEVEL), (y0 - 1, w(0, -t)[1] + P.FORK_BEVEL)]
    return csk_holes(solid & prism(side, -BIG, BIG), fork_screws() + fork_holes())


def wedge_plate():
    w, t = P.wedge, P.WEDGE_T
    run, back = P.WEDGE_RUN - P.WEDGE_BACK, -P.WEDGE_T
    p = prism([w(back), w(run - P.WEDGE_TAPER), w(run, P.WEDGE_EDGE - t), w(run, -t), w(back, -t)], -P.HALF_W, P.HALF_W)
    d1 = P.WEDGE_RUN - P.LIP_BAND - P.SKIRT_BACK
    p += both(prism([w(back, -t / 2), w(d1, -t / 2), (w(d1)[0], P.SKIRT_Z), (w(back)[0], P.SKIRT_Z)], P.HALF_W - P.WALL, P.HALF_W))
    p -= box(-BIG / 2, BIG / 2, P.NOSE_Y - P.TALL, P.NOSE_Y + P.BUTT, -1, BIG)     # butts the tub's nose face
    return csk_holes(p, nose_screws())


def lip():
    """0.8 mm aluminium sheet under the wedge plate: front band, rear band with the 8 holes, webs between."""
    plane = bd.Plane(origin=(0, *P.wedge(0, -P.WEDGE_T)), x_dir=(1, 0, 0), z_dir=(0, math.sin(P.W), math.cos(P.W)))
    run, half, in_x = P.WEDGE_RUN, P.HALF_W + P.LIP_SIDE, P.HALF_W - P.WALL - P.LIP_IN
    band0, tip = run - P.LIP_BAND, P.LIP_TIP
    sk = bd.Pos(0, (run + tip) / 2) * bd.Rectangle(2 * in_x, run - tip) + bd.Pos(0, band0 + P.LIP_BAND / 2) * bd.Rectangle(2 * half, P.LIP_BAND)
    land = P.NOSE_LAND - tip
    pitch = (2 * in_x - P.LIP_WEB_W) / P.LIP_WEBS
    window = bd.RectangleRounded(pitch - P.LIP_WEB_W, band0 - land, P.LIP_WINDOW_R)
    sk -= bd.Pos(0, (land + band0) / 2) * bd.GridLocations(pitch, 0, P.LIP_WEBS, 1) * window
    for x, _ in nose_screws():
        sk -= bd.Pos(x, P.NOSE_SCREW_D) * bd.Circle(P.CLEAR_D / 2)

    def at(x, y0=-BIG):
        return [v for v in sk.vertices() if math.isclose(abs(v.X), x, abs_tol=P.SHAFT_FIT) and v.Y > y0]
    sk = bd.fillet(at(half), P.LIP_TIP_R)
    return bd.extrude(plane * bd.fillet(at(in_x, band0 - tip / 2), tip), amount=-P.LIP_T)


# ------------------------------------------------------------------------------------------------------- wheels
def wheel(side):
    """One-piece TPU wheel with gear tread and lightening holes, D-bore on the 3 mm shaft."""
    r, d = P.WHEEL_D / 2, P.SHAFT_D
    sk = bd.Circle(r) - bd.PolarLocations(r, P.TEETH) * bd.Rectangle(P.TOOTH_GAP, P.TOOTH_D)
    sk -= bd.PolarLocations(P.WHEEL_HOLE_PCR, P.WHEEL_HOLES) * bd.Circle(P.WHEEL_HOLE_R)
    bore = bd.Circle(d / 2 + P.SHAFT_FIT) & bd.Pos(0, -P.SHAFT_FLAT) * bd.Rectangle(2 * d, d)
    solid = bd.extrude(bd.Plane.YZ * (sk - bore), amount=P.WHEEL_W)
    return bd.Pos(side * P.WHEEL_X - P.WHEEL_W / 2, P.WHEEL_Y, P.AXLE_Z) * solid


# Parts that lie flat in a tilted frame are handed to the spec in that frame (so they print and cut flat).
TILT = {n: -P.DECK_DEG for n in ("deck", "rear_plate", "panel", "arm_drive", "arm_idler", "idler_pin", "hook_r", "hook_l", *(f"ink_{n}" for n in INKS))}
TILT |= {"panel_plain": -P.DECK_DEG, "fork_bar": -P.WEDGE_DEG, "wedge_plate": -P.WEDGE_DEG, "lip": -P.WEDGE_DEG}


def local(name):
    """The part in its own print / sheet frame; the spec turns it back by TILT about X."""
    return bd.Rot(-TILT.get(name, 0.0), 0, 0) * PARTS[name]()


PARTS = {
    "tub": tub, "deck": deck, "rear_plate": rear_plate, "panel": panel,
    "arm_drive": lambda: arm(1), "arm_idler": lambda: arm(-1), "idler_pin": idler_pin,
    "hook_r": lambda: hook(1), "hook_l": lambda: hook(-1), "wedge_plate": wedge_plate, "lip": lip,
    "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1),
    "tub_fork": lambda: tub(fork_screws), "panel_plain": lambda: panel(()), "fork_bar": fork_bar,
    **{f"ink_{n}": (lambda n=n: ink(n)) for n in INKS},
}
