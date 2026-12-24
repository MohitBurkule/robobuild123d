"""Tip and Pit parts, one function per made part, in world coordinates at rest."""
import math
from collections import Counter
from functools import partial

import build123d as bd

from robot.cad.parts_lib import both, mirror_of as mirrored, rod_x, rod_z, single as one, span

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def notches(solid):
    """Concave edges turning more than NOTCH_TURN."""
    faces = {}
    for f in solid.faces():
        for e in f.edges():
            faces.setdefault(hash(e), []).append((e, f))
    out = []
    for pair in faces.values():
        if len(pair) != 2:
            continue
        (e, f1), (_, f2) = pair
        p = e.position_at(0.5)
        n1, n2 = f1.normal_at(p), f2.normal_at(p)
        if n1.get_angle(n2) < P.NOTCH_TURN:
            continue
        u = n1.cross(e.tangent_at(0.5))
        if not f1.is_inside(p + u * P.EPS, P.EPS / 10):
            u = u * -1
        if u.dot(n2) > P.EPS:
            out.append(e)
    return out


def soften(solid, keep=()):
    """Round the inside corners of a print, all with one radius; corners the kernel refuses (three equal roundings can
    collapse into a ball) are tried again a little larger. Leaves out those inside the `keep` boxes."""
    for k in range(P.NOTCH_TRIES):
        group = [e for e in notches(solid) if not any(b.is_inside(e.position_at(0.5)) for b in keep)]
        solid = round_group(solid, group, P.NOTCH_R + k * P.NOTCH_STEP)
    return one(solid)


def closed(solid):
    """The solid's mesh has no open edge (a fillet can collapse a face without the kernel noticing)."""
    points, faces = solid.tessellate(P.MESH_TOL)
    key = [tuple(round(c, 5) for c in p) for p in points]
    count = Counter(frozenset((key[f[i]], key[f[i - 1]])) for f in faces for i in range(3))
    return all(n == 2 for edge, n in count.items() if len(edge) == 2)


def round_group(solid, edges, radius):
    """One fillet call, halved where the kernel refuses."""
    def rounded(group):
        try:
            new = solid.fillet(radius, group)
        except Exception:  # noqa: BLE001 - the kernel refuses some sets of corners
            return None
        return new if new.is_valid and len(new.solids()) == 1 and closed(new) else None

    best, taken, queue = solid, [], [edges]
    while queue:
        group = queue.pop(0)
        new = rounded(taken + group) if group else None
        if new is not None:
            best, taken = new, taken + group
        elif len(group) > 1:
            half = len(group) // 2
            queue[:0] = [group[:half], group[half:]]
    return best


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


def core():
    """Middle of the walls: ribs are clipped to it, so they root in the shell and never show outside."""
    return slab(body_section(P.WALL / 2, P.HALF_H - P.WALL / 2, P.WALL / 2 - P.HALF_H), P.HALF_W - P.WALL / 2)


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


def lid_zone(gap=0.0):
    """Space the lid owns: the top plate and the back above the axle."""
    out = P.HALF_W + 1
    return span(-out, out, P.REAR_Y - 1, P.FRONT_Y + 1, P.LID_Z - gap, P.WHEEL_R) + \
        span(-out, out, P.REAR_Y - 1, P.SPLIT_Y + gap, -gap, P.WHEEL_R)


def screw_spots():
    return [(sx * P.SCREW_X, y) for sx in (1, -1) for y in (P.SCREW_YF, P.SCREW_YR)]


def bearing_plate():
    """Plate the right gearbox bears on, open at the top for the shaft, and the column of the rear lid screw."""
    y1 = P.MOTOR_HY + P.FIT + P.RIB
    plate = span(P.PLATE_X, P.PLATE_X + P.PLATE_T, P.SPLIT_Y, y1, P.IN_BOT - P.ROOT, P.PLATE_TOP) - \
        span(P.PLATE_X - 1, P.PLATE_X + P.PLATE_T + 1, -P.COLLAR_R, P.COLLAR_R, 0, P.LID_Z)
    column = span(P.COLUMN_X, P.HALF_W - P.WALL / 2, P.SPLIT_Y, y1, P.IN_BOT - P.ROOT, P.LID_Z)
    return plate + column


def motor_seat():
    """Saddles under the right motor, a rib along its front side and a stop behind the gear train."""
    x0, x1 = P.MOTOR_X - P.MOTOR_BACK, P.PLATE_X
    y = P.MOTOR_HY + P.FIT
    low = -P.MOTOR_HZ - P.SLIDE
    saddles = span(x0 + 2 * P.RIB, x0 + 3 * P.RIB, P.REAR_Y + P.WALL / 2, y + P.RIB, P.IN_BOT - P.ROOT, low) + \
        span(x1 - 2 * P.RIB, x1 + P.PLATE_T / 2, P.REAR_Y + P.WALL / 2, y + P.RIB, P.IN_BOT - P.ROOT, low)
    side = span(x0 + 2 * P.RIB, x1 + P.PLATE_T / 2, y, y + P.RIB, P.IN_BOT - P.ROOT, P.MOTOR_HZ / 2)
    back = span(x0 + 2 * P.RIB, x1 + P.PLATE_T / 2, -y - P.RIB, -y, P.IN_BOT - P.WALL / 2, 0)
    return (saddles + side + back) & core()


def battery_seat():
    """Ribs at both ends of the pack; the receiver board lies on their tops."""
    x = P.BAT_L / 2 + P.FIT
    top = P.ESC_Z - P.ESC_T / 2
    ends = span(x, x + P.RIB, P.MOTOR_HY + P.FIT, P.IN_F - 3 * P.NOTCH_R, P.IN_BOT - P.ROOT, top)
    # keeps the pack off the motors, open in the middle for its lead
    y = P.BAT_Y - P.BAT_W / 2 - P.FIT
    behind = span(x - 2 * P.RIB, x + P.RIB, y - P.RIB, y, P.IN_BOT - P.ROOT, top)
    pad = span(x - 2 * P.RIB, x + P.RIB, P.BAT_Y + P.BAT_W / 2 + P.FIT, P.IN_F + P.ROOT, P.IN_BOT - P.ROOT, top - P.NOTCH_R - P.FIT)
    return ends + behind + pad


def board_posts():
    """End stops for the receiver board, clear of its solder pads."""
    x = P.ESC_L / 2 + P.FIT
    top = P.ESC_Z + P.ESC_T / 2
    x_in = P.BAT_L / 2 + P.FIT
    post = span(x, x + P.RIB, P.ESC_Y - P.RIB, P.ESC_Y + P.RIB, P.IN_BOT - P.ROOT, top)
    foot = span(x_in, x + P.RIB, P.ESC_Y - P.RIB, P.ESC_Y + P.RIB, P.IN_BOT - P.ROOT, P.ESC_Z - P.ESC_T / 2)
    rear = P.ESC_Y - P.ESC_W / 2 - P.FIT
    # stop at the board's rear edge, standing on the rib behind the pack
    heel = span(x_in - 2 * P.RIB, x_in + P.RIB, rear - P.RIB, rear, P.IN_BOT - P.ROOT, top)
    return post + foot + heel


def switch_block():
    """Pocket that boxes the slide switch on the floor."""
    x, y = P.SW_W / 2 + P.SW_FIT, P.SW_L / 2 + P.SW_FIT
    top = P.SW_Z + P.SW_H / 2 - 1.0
    block = span(-x - P.RIB, x + P.RIB, -y - P.RIB, y + P.RIB, P.IN_BOT - P.WALL / 2, top)
    return bd.Pos(P.SW_X, P.SW_Y, 0) * block


def switch_cuts():
    x, y, slot = P.SW_W / 2 + P.SW_FIT, P.SW_L / 2 + P.SW_FIT, P.SW_SLOT_W / 2
    cut = span(-x, x, -y, y, P.IN_BOT, P.LID_Z) + \
        span(-slot, slot, -P.SW_SLOT_L / 2, y, -P.HALF_H - 1, P.IN_BOT + P.EPS) + \
        span(-x, x, P.SW_L / 2 - P.SW_SLOT_END, y, -P.HALF_H - 1, P.IN_BOT + P.EPS)
    return bd.Pos(P.SW_X, P.SW_Y, 0) * cut


def lug(x):
    """Hinge lug on the front wall: round nose on a wedge-shaped root."""
    nose = rod_x(P.LUG_R, x - P.LUG_W / 2, x + P.LUG_W / 2, P.HINGE_Y, P.HINGE_Z)
    root = span(x - P.LUG_W / 2, x + P.LUG_W / 2, P.FRONT_Y - P.ROOT, P.HINGE_Y, P.HINGE_Z - P.LUG_R, P.HINGE_Z + P.LUG_R)
    return nose + root


def bought_boxes():
    """Bought parts with their play: no rounding reaches into these."""
    g = 2 * P.FIT
    motor = span(P.MOTOR_X - P.MOTOR_BACK - g, P.PLATE_X + g, -P.MOTOR_HY - g, P.MOTOR_HY + g, -P.MOTOR_HZ - g, P.MOTOR_HZ + g)
    g = P.FIT + P.EPS
    pack = span(-P.BAT_L / 2 - g, P.BAT_L / 2 + g, P.BAT_Y - P.BAT_W / 2 - g, P.BAT_Y + P.BAT_W / 2 + g, P.IN_BOT - g, P.ESC_Z + g)
    board = span(-P.ESC_L / 2 - g, P.ESC_L / 2 + g, P.ESC_Y - P.ESC_W / 2 - g, P.ESC_Y + P.ESC_W / 2 + g, P.ESC_Z - P.ESC_T, P.ESC_Z + P.ESC_T)
    switch = bd.Pos(P.SW_X, P.SW_Y, P.SW_Z) * bd.Box(P.SW_W + 4 * P.FIT, P.SW_L + 4 * P.FIT, 2 * P.SW_H)
    return [motor, bd.mirror(motor, bd.Plane.YZ), pack, board, switch]


def tub():
    shell = body() - cavity()
    front_boss = rod_z(P.BOSS_OD / 2, P.LID_Z - P.BOSS_H, P.LID_Z, P.SCREW_X, P.SCREW_YF) + \
        span(P.SCREW_X, P.IN_X + P.ROOT, P.SCREW_YF - P.BOSS_OD / 2, P.IN_F + P.ROOT, P.LID_Z - P.BOSS_H, P.LID_Z) + \
        span(P.SCREW_X - P.BOSS_OD / 2, P.IN_X + P.ROOT, P.SCREW_YF, P.IN_F + P.ROOT, P.LID_Z - P.BOSS_H, P.LID_Z)
    solid = shell + bearing_plate() + motor_seat() + battery_seat() + board_posts() + (front_boss & body())
    solid -= lid_zone() + corner_relief(True)
    solid -= rod_x(P.SPIGOT_HOLE, P.PLATE_X + P.PLATE_T, P.HALF_W + 1) + rod_x(P.COLLAR_R, P.PLATE_X - 1, P.HALF_W + 1)
    for x in P.LUG_XS:
        solid += lug(x)
    # the right half is rounded once and mirrored; the switch pocket is on the right only
    out = 2 * P.HALF_W
    half = soften(one(solid & span(0, out, -out, out, -out, out)), bought_boxes())
    solid = both(half) + switch_block() - switch_cuts()
    for x, y in screw_spots():
        # open below, the rear ones into the shaft hole
        solid -= rod_z(P.INSERT_BORE_R, 0, P.LID_Z + 1, x, y)
    solid -= rod_x(P.PIN_R, -P.HALF_W, P.HALF_W, P.HINGE_Y, P.HINGE_Z)
    for pocket in ink_on("tub"):
        solid -= pocket
    return one(solid)


def lid_ribs():
    """Ribs under the lid: locate it in the tub and press the motors, the board and the switch down."""
    top = P.LID_Z + P.ROOT
    g = P.FIT + P.NOTCH_R + 2 * P.NOTCH_STEP     # room for the rounded root next to the tub's walls
    # stiffening rib behind the front wall, between the screw bosses, over the board's front edge
    front = span(-P.SCREW_X + P.BOSS_OD, P.SCREW_X - P.BOSS_OD, P.IN_F - g - P.RIB, P.IN_F - g, P.ESC_Z + P.ESC_T / 2 + P.SLIDE, top)
    side = span(P.IN_X - g - P.RIB, P.IN_X - g, P.MOTOR_HY + 3 * P.RIB, P.SCREW_YF - P.BOSS_OD, P.LID_Z - P.LIP, top)
    hold = span(P.MOTOR_X, P.MOTOR_X + P.RIB, P.SPLIT_Y, P.MOTOR_HY / 2, P.MOTOR_HZ + P.SLIDE, top) + \
        span(P.PLATE_X - 2 * P.RIB, P.PLATE_X - P.RIB, P.SPLIT_Y, P.MOTOR_HY / 2, P.MOTOR_HZ + P.SLIDE, top)
    board = span(P.BAT_L / 2 - P.RIB, P.BAT_L / 2, P.ESC_Y - P.ESC_W / 4, P.ESC_Y + P.ESC_W / 4, P.ESC_Z + P.ESC_T / 2 + P.SLIDE, top)
    post = span(P.SW_X - P.RIB, P.SW_X + P.RIB, P.SW_Y - P.RIB, P.SW_Y + P.RIB, P.SW_Z + P.SW_H / 2 + P.SLIDE, top)
    # stop behind the can, above its terminals: keeps the motor from backing out of the plate
    back = P.MOTOR_X - P.MOTOR_BACK - P.SLIDE
    stop = span(back - P.RIB, back, P.SPLIT_Y, P.MOTOR_HY / 2, P.MOTOR_HZ / 2, top)
    return front + both(side + hold + board + stop) + post


def lid():
    shell = ((body() - cavity()) & lid_zone()) - corner_relief(False)
    solid = soften(one(shell + lid_ribs()), bought_boxes())
    for x, y in screw_spots():
        solid -= rod_z(P.M2_CLEAR / 2, P.LID_Z - 1, P.HALF_H + 1, x, y)
        r = P.CSK_DK / 2 + P.CSK_FIT   # 90 degree countersink, flush at the lid face
        solid -= bd.Pos(x, y, P.HALF_H - r / 2) * bd.Cone(0, r, r)
    return one(solid - ink_field(0) - list(letters(0).values()) - ink_on("lid"))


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
    inner = notches(ink)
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
    r = P.SHAFT_R + P.BORE_FIT
    end = P.PLATE_X + P.MOTOR_SHAFT + P.FIT
    bore = rod_x(r, P.SPIGOT_IN - 1, end) & span(P.SPIGOT_IN - 1, end, -r, r, -r, P.FLAT_Z + P.BORE_FIT)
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
