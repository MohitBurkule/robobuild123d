"""The Underminer parts, one function per made part, in world coordinates at rest (wheels: axle frame)."""
import math

import build123d as bd

from . import params as P

V = bd.Vector


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits, in any order."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def side_profile(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def slab(x0, x1, y0, y1, z0, z1, r):
    """Plate with rounded plan corners."""
    outline = bd.RectangleRounded(abs(x1 - x0), abs(y1 - y0), r)
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * bd.extrude(outline, z1 - z0)


def soften(sketch, r):
    """Round the inside corners of an outline: grow it, then shrink it back."""
    return bd.offset(bd.offset(sketch, r), -r)


def plate(sketch, z0, z1):
    return bd.extrude(bd.Pos(0, 0, z0) * sketch, z1 - z0, dir=(0, 0, 1))


def rect(x0, x1, y0, y1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rectangle(abs(x1 - x0), abs(y1 - y0))


def near(point, spots, r):
    return any((point - V(*q)).length < r for q in spots)


def concave(solid, eps=0.02):
    """Straight inside edges: [(edge, normal of face 1, normal of face 2)], both normals pointing out of the solid."""
    owner, out = {}, []
    for f in solid.faces():
        for e in f.edges():
            key = tuple(round(c, 3) for c in (*(e @ 0.5), e.length))
            owner.setdefault(key, (e, []))[1].append(f)
    for e, faces in owner.values():
        if len(faces) != 2 or e.geom_type != bd.GeomType.LINE:
            continue
        p = e @ 0.5
        n1, n2 = (f.normal_at(p) for f in faces)
        if abs(n1.dot(n2)) < 1 / 2 and solid.is_inside(p + n1 * eps - n2 * eps / 2) and solid.is_inside(p + n2 * eps - n1 * eps / 2):
            out.append((e, n1, n2))
    return out


def lost(before, after):
    """Volume of `before` that `after` no longer has."""
    gone = before - after
    return gone.volume if gone else 0.0


def try_fillet(solid, points, r):
    """The solid with the edges at `points` rounded, or None where the kernel finds no room."""
    edges = [e for e in solid.edges().filter_by(bd.GeomType.LINE) if near(e @ 0.5, points, P.FIT / 10)]
    if not edges:
        return solid
    try:
        trial = one(solid.fillet(r, edges))
    except Exception:
        return None
    # rounding an inside corner only adds material: less means the kernel dropped a nearby feature
    return trial if trial.is_valid and lost(solid, trial) < P.FIT ** 3 else None


def fillet_groups(solid, points, r):
    """Round what can be rounded: edges that fail alone are left out, a group that fails is split in two and retried."""
    groups = [[p for p in points if try_fillet(solid, [p], r) is not None]]
    while groups:
        now = groups.pop()
        trial = try_fillet(solid, now, r)
        if trial is not None:
            solid = trial
        elif len(now) > 1:
            half = len(now) // 2
            groups += [now[half:], now[:half]]
    return solid


def backed(solid, e, n1, n2):
    """(start, end) of the stretch of inside corner whose two faces are both high enough to carry a filler, or None.
    Past the end of a wall, over the toe of the next fillet, a filler would stand free as a sliver."""
    n = 2 + int(e.length / P.FIT)
    where = [e @ ((k + 1 / 2) / n) for k in range(n)]
    good = [p for p in where if all(solid.is_inside(p + u * (P.COVE - P.FIT) - v * P.FIT / 2) for u, v in ((n1, n2), (n2, n1)))]
    if good and good[0] == where[0]:
        good[0] = e @ 0
    if good and good[-1] == where[-1]:
        good[-1] = e @ 1
    return (good[0], good[-1]) if len(good) > 1 and (good[-1] - good[0]).length > P.COVE / 2 else None


def cove(a, b, n1, n2):
    """Filler for the inside corner from a to b: a square rod in the corner less a round one."""
    r = P.COVE
    d = (b - a).normalized()
    corner = bd.Polyline(a, a + n1 * r, a + n1 * r + n2 * r, a + n2 * r, close=True)
    rod = bd.extrude(bd.make_face(corner), (b - a).length, dir=d)
    return rod - bd.extrude(bd.Plane(a - d + (n1 + n2) * r, z_dir=d) * bd.Circle(r), (b - a).length + 2)


def blend(part, spots=None, coves=True):
    """Round inside corners: every upright one, and any other within LOAD_R of `spots` (screws, joints). Where the
    kernel finds no fillet and the corner is loaded, a cove fills it."""
    solid = one(part)
    upright = [e @ 0.5 for e, *_ in concave(solid) if abs((e % 0.5).Z) > 1 - P.FIT / 10]
    solid = fillet_groups(solid, upright, P.BLEND_UP)
    if not spots:
        return solid
    loaded = lambda e: any(near(e @ (k / n), spots, P.LOAD_R) for n in [2 + int(e.length)] for k in range(n + 1))  # noqa: E731
    solid = fillet_groups(solid, [e @ 0.5 for e, *_ in concave(solid) if loaded(e)], P.BLEND)
    for e, n1, n2 in concave(solid) if coves else []:
        ends = backed(solid, e, n1, n2) if loaded(e) and abs(n1.dot(n2)) < P.FIT else None
        if ends:
            try:
                trial = one(solid + cove(*ends, n1, n2))
            except AssertionError:
                continue
            solid = trial if trial.is_valid else solid
    return solid


# ------------------------------------------------------------------------------------------------ tub
def post(x0, x1, y0, y1, z1):
    """Column standing on the tub floor."""
    return span(x0, x1, y0, y1, P.DECK_Z - P.EPS, z1)


def column(x, y):
    """Lid screw column, squared off into the nearest wall so no thin gap is left behind it."""
    sx, sy = math.copysign(1, x), math.copysign(1, y)
    if abs(y) == P.SCREW_FRONT_Y:                               # behind a gearbox: fills the room between pocket and wall
        side = sx * (P.INNER_HW + P.EPS) if abs(x) == P.SCREW_X else x + sx * P.COL_R
        return post(x - sx * P.COL_R, side, y_pocket(y), sy * (P.INNER_HL + P.EPS), P.LID_Z0)
    if abs(x) != P.SCREW_X:                                     # on the right it is one block with the switch housing
        y1 = switch_y()[1] if x > 0 else y + P.COL_R
        return post(x + sx * P.COL_R, (P.CH_X1 if x > 0 else P.CH_X0) + sx * P.EPS, y - P.COL_R - P.EPS, y1, P.LID_Z0)
    out = rod_z(P.COL_R, P.DECK_Z - P.EPS, P.LID_Z0, x, y)
    if abs(x) == P.SCREW_X:
        return out + post(x, sx * (P.INNER_HW + P.EPS), y - P.COL_R, y + P.COL_R, P.LID_Z0)
    return out + post(x, (P.CH_X1 if x > 0 else P.CH_X0) + sx * P.EPS, y - P.COL_R, y + P.COL_R, P.LID_Z0)


def y_pocket(y):
    """Outer edge of the gearbox pocket at the same end of the robot."""
    return math.copysign(P.AXLE_F + P.MOTOR_W / 2 + P.POCKET, y)


def motor_cradle(sx, y):
    """Ribs in front of and behind one gearbox, bearers under it and a stop behind it."""
    sy = math.copysign(1, y)
    half, wall = P.MOTOR_W / 2 + P.POCKET, P.INNER_HW + P.EPS
    x0 = P.INNER_HW - P.RIB_RUN                                 # ribs run beside the gearbox, clear of the leads
    inner = y - sy * half
    out = post(sx * x0, sx * wall, inner, inner - sy * P.RIB, P.LID_Z0)
    outer = y + sy * half
    out += post(sx * x0, sx * (x0 + P.STOP), outer, sy * (P.INNER_HL + P.EPS), P.LID_Z0)
    bottom = P.AXLE_Z - P.MOTOR_H / 2 - P.FIT / 2
    for x in (P.INNER_HW - d for d in P.BEARER_X):
        out += post(sx * (x - P.RIB / 2), sx * (x + P.RIB / 2), y - P.BEARER_HW, y + P.BEARER_HW, bottom)
    w0, w1 = P.INNER_HW + P.EPS, P.INNER_HW - P.PAD_T
    swell = [(w0, y - P.PAD_HW - P.PAD_RUN), (P.INNER_HW, y - P.PAD_HW - P.PAD_RUN), (w1, y - P.PAD_HW), (w1, y + P.PAD_HW),
             (P.INNER_HW, y + P.PAD_HW + P.PAD_RUN), (w0, y + P.PAD_HW + P.PAD_RUN)]
    face = bd.make_face(bd.Polyline(*[(sx * a, b) for a, b in swell], close=True))
    out += bd.extrude(bd.Pos(0, 0, P.DECK_Z - P.EPS) * face, P.LID_Z0 - P.DECK_Z + P.EPS, dir=(0, 0, 1))
    x1 = P.MOTOR_CAN_END - P.SNUG
    for s in (1, -1):
        out += post(sx * (x1 - P.WALL), sx * x1, y + s * P.STOP_Y[0] - s * 1, y + s * P.STOP_Y[1], P.AXLE_Z)
    return out


def servo_cradle():
    """A post on each side of each servo ear; the servo drops in from above and stands on two bearers."""
    e0, e1 = P.EAR_X - P.SERVO_EAR_T / 2 - P.POCKET, P.EAR_X + P.SERVO_EAR_T / 2 + P.POCKET
    top = P.LID_Z0
    out = None
    for s in (1, -1):
        y0, y1 = P.SERVO_Y + s * (P.SERVO_CASE / 2 + P.CASE_GAP), P.SERVO_Y + s * (P.SERVO_L / 2 + P.EAR_END)
        pair = post(P.CH_X1, e0, y0, y1, top) + post(e1, e1 + P.EAR_POST_X, y0, y1, top)
        out = pair if out is None else out + pair
        y = P.SERVO_Y + s * P.SERVO_CASE / 4
        out += post(P.SERVO_FACE + 2, P.SERVO_OUTER - 2, y - P.RIB / 2, y + P.RIB / 2, P.SERVO_Z - P.SERVO_W / 2 - P.FIT / 2)
    y = P.SERVO_Y
    x = P.SERVO_OUTER + P.POCKET
    out += post(x, x + P.RIB, y - P.STOP, y + P.STOP, P.SERVO_Z)
    return out


def battery_bay():
    """Four corner posts and two bearers."""
    hx, hy = P.BAT_W / 2 + P.POCKET, P.BAT_L / 2 + P.POCKET
    out = None
    for sx in (1, -1):
        for sy in (1, -1):
            x, y = P.BAT_X + sx * hx, P.BAT_Y + sy * hy
            corner = post(x - sx * P.STOP, x + sx * P.RIB, y, y + sy * P.RIB, P.BAT_Z) + \
                post(x, x + sx * P.RIB, y + sy * P.RIB, y - sy * P.STOP, P.BAT_Z)
            out = corner if out is None else out + corner
    for sy in (1, -1):
        y = P.BAT_Y + sy * P.BAT_L / 4
        out += post(P.BAT_X - hx + 1, P.BAT_X + hx - 1, y - P.RIB / 2, y + P.RIB / 2, P.DECK_Z + P.LIFT - P.FIT / 2)
    return out


def esc_posts():
    """Four posts with a ledge under the board, one stop at each end."""
    out = None
    ledge, top, w = P.ESC_Z - P.ESC_H / 2 - P.FIT / 2, P.ESC_Z + P.ESC_HOLD, P.ESC_POST_W / 2
    for sx in (1, -1):
        for sy in (1, -1):
            x, y = P.ESC_X + sx * P.ESC_POST_X, P.ESC_Y + sy * P.ESC_W / 2
            back = switch_y()[1] - P.EPS if sy < 0 else P.AXLE_F - P.MOTOR_W / 2 - P.POCKET - P.RIB / 2    # joined to switch house and motor rib
            leg = post(x - w, x + w, y - sy * P.ESC_LEDGE, back, ledge) + post(x - w, x + w, y + sy * P.POCKET, back, P.SW_TOP if sy < 0 else P.LID_Z0)
            out = leg if out is None else out + leg
        x = P.ESC_X + sx * (P.ESC_L / 2 + P.POCKET)
        y = P.ESC_Y if sx > 0 else P.ESC_Y - P.ESC_STOP_Y
        out += post(x, x + sx * P.RIB, y - w, y + w, top)
    return out


def switch_y():
    half = P.SW_W / 2 + P.SW_WALL
    return P.SW_Y - half, P.SW_Y + half


def switch_house():
    """Block round the switch; it runs on to the channel wall and takes the middle screw column in."""
    return slab(P.CH_X1 + P.RIB / 2, P.SW_X + P.SW_L / 2 + P.SW_WALL, *switch_y(), P.BELLY_Z,
                P.SW_TOP, 1.0)


def switch_pocket():
    """Cut for the switch: room for flange and lever from below, narrower pocket for its case, open on top for the leads."""
    middle = bd.Pos(P.SW_X, P.SW_Y, 0)
    fx, fy = P.SW_L + 2 * P.SW_ROOM, P.SW_W + 2 * P.SW_ROOM            # room for the rounded inside corner beside the flange
    cut = bd.extrude(bd.RectangleRounded(fx, fy, P.CORNER_R), P.SW_SEAT - P.BELLY_Z + P.EPS)
    cut = middle * bd.Pos(0, 0, P.BELLY_Z - P.EPS) * cut.fillet(P.BLEND, cut.edges().group_by(bd.Axis.Z)[-1])
    cx, fy = P.SW_BODY_L + 2 * P.POCKET, P.SW_W + 2 * P.POCKET
    cut += middle * bd.Pos(0, 0, P.SW_SEAT - P.EPS) * bd.extrude(bd.RectangleRounded(cx, fy, P.BLEND), P.LID_Z0)
    for s in (1, -1):
        cut += rod_z(P.M2_TAP / 2, P.SW_SEAT - P.EPS, P.SW_SEAT + P.SWITCH_SCREW_L + P.LID_T, P.SW_X + s * P.SW_HOLE, P.SW_Y)
    return cut


def tongue_plan(sx):
    """Outline of the tub floor with one tongue, its root rounded into the front wall. In front of the wheel the
    tongue fills the wedge from side to side, so its whole nose is carried."""
    tongue = rect(sx * P.TONGUE_X0, sx * P.TONGUE_X1, 0, P.TONGUE_Y1) + rect(sx * P.TONGUE_XA, sx * P.TONGUE_XB, P.TONGUE_Y2, P.TONGUE_Y1)
    tongue = bd.fillet(tongue.vertices().group_by(bd.Axis.Y)[-1], P.TONGUE_R)
    return soften(tongue + bd.RectangleRounded(2 * P.BODY_HW, 2 * P.BODY_HL, P.CORNER_R), P.TONGUE_R)


def tub():
    """Printed tub: floor, walls, arm channel with pivot lugs, cradles, screw columns, a tongue under each side wedge."""
    hw, hl = P.BODY_HW, P.BODY_HL
    body = slab(-hw, hw, -hl, hl, P.BELLY_Z, P.LID_Z0, P.CORNER_R)
    body -= slab(-P.INNER_HW, P.INNER_HW, -P.INNER_HL, P.INNER_HL, P.DECK_Z, P.LID_Z0 + P.EPS, P.BLEND)
    wall = P.INNER_HL + P.EPS
    body += post(P.CH_X0, P.CH_X0 - P.RIB, -wall, wall, P.LID_Z0)
    ear = P.SERVO_L / 2 + P.EAR_END
    body += post(P.CH_X1, P.CH_X1 + P.RIB, -wall, P.SERVO_Y - ear + P.EPS, P.LID_Z0)
    body += post(P.CH_X1, P.CH_X1 + P.RIB, P.SERVO_Y + ear - P.EPS, wall, P.LID_Z0)
    for sx in (1, -1):
        for y in (P.AXLE_F, P.AXLE_R):
            body += motor_cradle(sx, y)
        tongue = plate(tongue_plan(sx) & rect(-2 * hw, 2 * hw, P.INNER_HL + P.EPS, P.TONGUE_Y1), P.TONGUE_Z0, P.TONGUE_Z0 + P.TONGUE_T)
        # its front end bears in the wedge's nose; the top edges clear the rounded corners there
        nosed = span(sx * P.TONGUE_XA, sx * P.TONGUE_XB, 0, P.TONGUE_Y1, 0, P.TONGUE_Z0 + P.TONGUE_T).solids()[0]
        rim = [e for e in nosed.edges().group_by(bd.Axis.Z)[-1] if e.center().Y > P.FIT]
        body += tongue & nosed.fillet(P.TONGUE_R, rim)
    for x, y in P.right_screws() + P.left_screws() + P.cover_screws():
        body += column(x, y)
    # pivot lugs, rounded on top about the pin's end of the block
    for x0, x1 in ((P.CH_X1, P.PIN_X1), (P.PIN_X0, P.CH_X0)):
        lug = span(x0, x1, -hl, -hl + P.LUG_L, P.DECK_Z - P.EPS, P.LUG_TOP)
        body += lug.solids()[0].fillet(P.LUG_R, lug.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[-1])
    body += servo_cradle() + battery_bay() + esc_posts() + switch_house()
    # covered wire duct under the arm
    d0, d1 = P.DUCT_Y - P.DUCT_HW, P.DUCT_Y + P.DUCT_HW
    body += span(P.CH_X0 - P.RIB, P.CH_X1 + P.RIB, d0 - P.RIB, d1 + P.RIB, P.DECK_Z - P.EPS, P.DUCT_TOP + P.RIB)
    body -= span(P.CH_X0 - P.RIB - P.EPS, P.CH_X1 + P.RIB + P.EPS, d0, d1, P.DECK_Z, P.DUCT_TOP)
    # the arm leaves over the front wall; the rear wall drops for its swinging end
    body -= span(P.CH_X0, P.CH_X1, P.INNER_HL - P.EPS, hl + P.EPS, P.ARM_BOTTOM - P.RUN, P.LID_Z0 + P.EPS)
    body -= span(P.CH_X0, P.CH_X1, -hl - P.EPS, -P.INNER_HL + P.EPS, P.ARM_BOTTOM - P.RUN, P.LUG_TOP + P.EPS)
    screws = P.right_screws() + P.left_screws() + P.cover_screws()
    spots = [(x, y, z) for x, y in screws for z in (P.DECK_Z, P.LID_Z0)]
    spots += [(P.SW_X + s * P.SW_HOLE, P.SW_Y + t * P.SW_W, P.DECK_Z) for s in (1, -1) for t in (1, -1)]
    spots += [(x, -hl + P.LUG_L, P.LID_Z0) for x in (P.CH_X0, P.CH_X1)]
    spots += [(x, -hl + k * P.LUG_L / 2, P.LID_Z0) for x in (P.PIN_X0, P.PIN_X1) for k in (0, 1, 2)]
    body = blend(body, spots)
    # corner fillers on the tongues end where the tongues do
    ahead = span(-hw, hw, hl, P.TONGUE_Y2, 0, P.LID_Z0)
    for sx in (1, -1):
        ahead -= plate(tongue_plan(sx), 0, P.LID_Z0)
    body = one(body - ahead)
    for sx in (1, -1):
        for y in (P.AXLE_F, P.AXLE_R):
            x0, x1 = sx * (P.INNER_HW - 2 * P.PAD_T), sx * (P.BODY_HW + P.EPS)
            body -= span(x0, x1, y - P.SHAFT_SLOT / 2, y + P.SHAFT_SLOT / 2, P.AXLE_Z, P.LID_Z0 + P.EPS)
            body -= rod_x(P.SHAFT_SLOT / 2, min(x0, x1), max(x0, x1), y, P.AXLE_Z)
        for x, y in P.WEDGE_SCREWS:
            body -= rod_z(P.M2_CLEAR / 2, P.TONGUE_Z0 - P.EPS, P.TONGUE_Z0 + P.TONGUE_T + P.EPS, sx * x, y)
    for x, y in screws:
        body -= rod_z(P.M2_TAP / 2, P.TOP_Z - P.LID_SCREW_L - P.CHIP_ROOM, P.LID_Z0 + P.EPS, x, y)
    body -= rod_x(P.PIN_R, P.PIN_X0 - P.EPS, P.PIN_X1 + P.EPS, P.PIVOT_Y, P.PIVOT_Z)
    return one(body - switch_pocket())


# ------------------------------------------------------------------------------------------------ lids
def half_deck(sx):
    """One half of the deck, with the channel edge and the notch round its pivot lug."""
    ch = P.CH_X1 if sx > 0 else P.CH_X0
    body = slab(-P.BODY_HW, P.BODY_HW, -P.BODY_HL, P.BODY_HL, P.LID_Z0, P.TOP_Z, P.CORNER_R)
    body = body & span(ch, sx * P.BODY_HW * 1.1, -P.BODY_HL, P.BODY_HL, 0, P.LUG_TOP)
    out, end = ch + sx * (P.LUG_W + P.COVE + P.FIT), -P.BODY_HL + P.LUG_L + P.COVE + P.FIT
    notch = slab(-out, out, end - 2 * P.LUG_L, end, 0, P.LUG_TOP, P.BLEND)
    body -= notch
    return body


def drill(body, screws, z1):
    for x, y in screws:
        body -= rod_z(P.M2_CLEAR / 2, P.LID_Z0 - P.EPS, z1 + P.EPS, x, y)
    return body


def glyphs():
    """Outline faces of the name's letters in plan, reading from the front as on the real deck."""
    out = []
    for word, x, y in P.TEXT_LINES:
        text = bd.Pos(x, y, 0) * bd.Rot(0, 0, 180) * bd.Text(word, font_size=P.TEXT_H, font_style=bd.FontStyle.BOLD)
        out += sorted(text.faces(), key=lambda f: (round(f.center().X, 2), round(f.center().Y, 2)))     # same order every run
    return out


def letter(i):
    """One white letter: stands proud of the deck, its root runs into the lid (one print, two colours)."""
    face = bd.offset(glyphs()[i], P.TEXT_FAT).faces().sort_by(bd.SortBy.AREA)[-1]
    root = max(P.TEXT_KEY, P.TEXT_KEY_MM3 / face.area)
    return one(bd.extrude(bd.Pos(0, 0, P.TOP_Z - root) * face, root + P.TEXT_PROUD, dir=(0, 0, 1)))


def led(i):
    x, y = P.LED_XY[i]
    return one(rod_z(P.LED_R, P.TOP_Z - P.TEXT_KEY, P.TOP_Z + P.TEXT_PROUD, x, y))


def lid_right():
    """Right deck: window for the servo, whose ears it holds down; it also closes the ESC's posts from above."""
    g = P.POCKET
    window = slab(-P.BODY_HW, P.SERVO_OUTER + g, P.SERVO_REAR_Y - g, P.SERVO_REAR_Y + P.SERVO_CASE + g, P.LID_Z0 - 1, P.TOP_Z + 1, P.BLEND)
    return one(drill(half_deck(1) - window, P.right_screws(), P.TOP_Z))


def lid_left():
    """Left deck, open under the raised battery cover."""
    m = P.LID_LEDGE
    body = half_deck(-1)
    hole = slab(-P.COVER_X1 + m, -P.COVER_X0 - m, P.COVER_Y0 + m / 2, P.COVER_Y1 - m / 2, P.LID_Z0 - 1, P.TOP_Z + 1, P.CORNER_R)
    return one(drill(body - hole, P.left_screws() + P.cover_screws(), P.TOP_Z))


def cover():
    """Raised battery cover with three screw lugs: top skin, rim, two ribs that hold the battery down."""
    x0, x1, y0, y1, z0, z1, t = -P.COVER_X1, -P.COVER_X0, P.COVER_Y0, P.COVER_Y1, P.TOP_Z, P.TOP_Z + P.COVER_H, P.SIDE_T
    mid, r = bd.Pos((x0 + x1) / 2, (y0 + y1) / 2), P.COVER_LUG_R
    outline, room = mid * bd.RectangleRounded(x1 - x0, y1 - y0, P.COVER_R), mid * bd.RectangleRounded(x1 - x0 - 2 * t, y1 - y0 - 2 * t, P.COVER_RI)
    for x, y in P.cover_screws():
        outline += bd.Pos(x, y) * bd.Circle(r)
        if y > y1:
            outline += rect(x - r, x + r, y1 - r, y)
        room -= bd.Pos(x, y) * bd.Circle(r)
    outline = soften(outline, P.COVE) & bd.Pos(-P.BODY_HW, 0) * bd.Rectangle(2 * P.BODY_HW, 2 * P.BODY_HL)
    room = bd.offset(bd.offset(room, -P.COVE), P.COVE)                        # a corner of the room is an inside corner of the print
    cavity = plate(room, z0 - 1, z1 - t).solids().sort_by(bd.SortBy.VOLUME)[-1]
    cavity = cavity.fillet(P.BLEND, cavity.faces().sort_by(bd.Axis.Z)[-1].edges())
    body = one(plate(outline, z0, z1) - cavity)
    for s in (1, -1):
        y = P.BAT_Y + s * P.BAT_RIB_Y
        body += span(P.BAT_X - P.BAT_RIB_HW, P.BAT_X + P.BAT_RIB_HW, y - P.RIB / 2, y + P.RIB / 2, P.BAT_TOP + P.FIT, z1 - t / 2)
    body = one(body)
    foot = [e for e in body.edges() if abs(e.center().Z - z1 + t) < P.FIT / 10 and abs(abs(e.center().Y - P.BAT_Y) - P.BAT_RIB_Y) < P.RIB]
    return one(drill(body.fillet(P.BLEND, foot), P.cover_screws(), z1))


# ------------------------------------------------------------------------------------------------ arm, horn, pin
def face_line(z, tip, angle, inset=0.0):
    """(y, z) on a front face moved `inset` inwards along its normal."""
    a = math.radians(angle)
    return P.slope(tip, angle, z) - inset / math.sin(a), z


def scoop_screw(i, depth=0.0):
    """Point on the scoop's face at screw i, moved `depth` into the robot; (y, z)."""
    a = math.radians(P.SCOOP_ANGLE)
    y = P.SCOOP_SCREWS_Y[i]
    z = P.LIP_Z + P.LIP_T + (P.SCOOP_TIP_Y - y) * math.tan(a)
    return y - depth * math.sin(a), z - depth * math.cos(a)


def bore(r, i, d0, d1):
    """Hole square to the scoop's face at screw i, between two depths."""
    y, z = scoop_screw(i, (d0 + d1) / 2)
    return bd.Pos(0, y, z) * bd.Rot(-P.SCOOP_ANGLE, 0, 0) * bd.Cylinder(r, d1 - d0)


def arm_x():
    return (P.ARM_X0 + P.ARM_X1) / 2


def arm():
    """Lifter arm: bar from the rear pin to a nose that fills the scoop's inside slope. The servo horn works in a slot
    cut from below and open towards the servo, which also lets the arm print on its closed side."""
    top, low, slope = P.ARM_TOP, P.ARM_BOTTOM, math.radians(P.SCOOP_ANGLE)
    at_top = face_line(top, P.SCOOP_TIP_Y, P.SCOOP_ANGLE, P.SKIN)
    tip_z = P.LIP_Z + P.LIP_T + (P.SCOOP_TIP_Y - P.NOSE_TIP_Y) * math.tan(slope) - P.SKIN / math.cos(slope)
    front, rear = P.SCOOP_BACK + P.RUN, P.PIVOT_Y - P.EYE_R
    pts = [(rear, low), (rear, P.PIVOT_Z), (P.PIVOT_Y, top), at_top, (P.NOSE_TIP_Y, tip_z), (P.NOSE_TIP_Y, P.NOSE_Z0),
           (front + P.SCOOP_LEDGE, P.NOSE_Z0), (front, low)]
    body = side_profile(pts, P.ARM_X0, P.ARM_X1) + rod_x(P.EYE_R, P.ARM_X0, P.ARM_X1, P.PIVOT_Y, P.PIVOT_Z)
    # front flank of the eye runs down to the bar
    body += side_profile([(P.PIVOT_Y, P.PIVOT_Z + P.EYE_R), (P.PIVOT_Y + 2 * P.EYE_R, top), (P.PIVOT_Y, top)], P.ARM_X0, P.ARM_X1)
    slot = span(P.HORN_X0 - P.RUN, P.ARM_X1 + 2 * P.COVE, P.HORN_SLOT_Y0, P.HORN_SLOT_Y1, low - 2 * P.COVE, top - P.ROOF_T)
    ends = [e for e in slot.edges() if e.center().X < P.ARM_X1 and e.center().Z > low]
    body -= slot.solids()[0].fillet(P.BLEND, ends)
    body -= rod_x(P.PIN_R + P.SNUG, P.ARM_X0 - 1, P.ARM_X1 + 1, P.PIVOT_Y, P.PIVOT_Z)
    for i in range(len(P.SCOOP_SCREWS_Y)):
        body -= bd.Pos(arm_x(), 0, 0) * bore(P.M2_TAP / 2, i, 0, P.SCOOP_SCREW_L + P.CHIP_ROOM)
    return one(body)


def pin():
    return one(rod_x(P.PIN_R, P.PIN_X0, P.PIN_X1, P.PIVOT_Y, P.PIVOT_Z))


def horn():
    """Servo horn: hub on the spline, bar inside the arm, rounded end that slides under the arm's roof."""
    y0, z0, y1, z1 = P.SERVO_OUT_Y, P.SERVO_Z, P.ROLL_Y, P.ROLL_Z
    bar1 = P.HORN_X0 + P.HORN_T
    body = rod_x(P.HORN_HUB_R, P.HORN_X0, P.HORN_X1, y0, z0) + rod_x(P.ROLL_R, P.HORN_X0, bar1, y1, z1)
    a = math.radians(P.HORN_REST)
    n = (-math.sin(a) * P.ROLL_R, math.cos(a) * P.ROLL_R)
    body += side_profile([(y0 + n[0], z0 + n[1]), (y1 + n[0], z1 + n[1]), (y1 - n[0], z1 - n[1]), (y0 - n[0], z0 - n[1])], P.HORN_X0, bar1)
    return one(body - rod_x(P.SPLINE_R, P.SERVO_FACE - P.SPLINE_L - P.FIT, P.SERVO_FACE, y0, z0))


# ------------------------------------------------------------------------------------------------ scoop and side wedges
def ramp(x0, x1, back, top, tip, angle, r_side, r_top, inset=0.0):
    """Block with one sloped front face; its slope and top edges are rounded. `inset` gives the inner cavity."""
    lip = P.LIP_Z + P.LIP_T
    pts = [(back, P.LIP_Z), (back, top), (P.slope(tip, angle, top), top), (tip, lip), (tip, P.LIP_Z)]
    body = side_profile(pts, x0, x1).solids()[0]
    crest = [e for e in body.edges().filter_by(bd.Axis.X) if abs(e.center().Z - top) < P.FIT and e.center().Y > back + P.FIT]
    body = body.fillet(r_top, crest)
    front = [f for f in body.faces() if f.normal_at(f.center()).Y > P.FIT or f.normal_at(f.center()).Z > 1 - P.FIT]
    edges = [e for f in front for e in f.edges() if min(abs(e.center().X - x0), abs(e.center().X - x1)) < P.FIT / 10 and e.center().Z > lip]
    keep = []
    for e in edges:
        if all((e.center() - k.center()).length > P.FIT / 10 for k in keep):
            keep.append(e)
    body = body.fillet(r_side, keep)
    # the rounded sides would run out to a feather at the tip: upright lip all the way round instead
    foot = bd.section(body, bd.Plane.XY.offset(lip))
    return one(body & plate(foot, -lip, top))


def hollow(x0, x1, back, top, tip, angle, low):
    """Cavity of a front block: open at the back, down to `low`."""
    zt, y0 = top - P.SKIN, back - P.OPEN

    def y_at(z):
        return face_line(z, tip, angle, P.SKIN)[0]

    pts = [(y0, low), (y0, zt), (y_at(zt), zt), (y_at(low), low)]
    xa, xb = x0 + P.SIDE_T, x1 - P.SIDE_T
    body = side_profile(pts, xa, xb).solids()[0]
    roof = [e for e in body.edges() if min(abs(e.center().X - xa), abs(e.center().X - xb)) < P.FIT / 10
            and e.center().Z > (low + top) / P.OPEN and e.center().Y > y0 + P.FIT]
    return body.fillet(P.BLEND, roof)


def scoop():
    """Centre scoop: thin box behind a 37 deg face, screwed to the arm's nose. Its top reaches back over the deck."""
    back = P.slope(P.SCOOP_TIP_Y, P.SCOOP_ANGLE, P.SCOOP_TOP) - P.SCOOP_LEDGE
    args = (-P.SCOOP_HW, P.SCOOP_HW, back, P.SCOOP_TOP, P.SCOOP_TIP_Y, P.SCOOP_ANGLE)
    body = ramp(*args, P.SCOOP_R, P.SCOOP_TOP_R) - hollow(*args, P.LIP_Z + P.BASE_T)
    body -= span(-P.BODY_HL, P.BODY_HL, 0, P.SCOOP_BACK, 0, P.SCOOP_BACK_Z)
    inside = ramp(*args, P.SCOOP_R, P.SCOOP_TOP_R)
    for sx in (1, -1):
        body += span(sx * P.SCOOP_WEB_X, sx * (P.SCOOP_WEB_X + P.SIDE_T), P.SCOOP_BACK, P.SCOOP_TIP_Y, P.LIP_Z, P.SCOOP_TOP) & inside
    for i in range(len(P.SCOOP_SCREWS_Y)):
        body -= bd.Pos(arm_x(), 0, 0) * bore(P.M2_CLEAR / 2, i, -1, P.SKIN + 1)
    return one(body)


def wedge_r():
    """Right side wedge: shell with a solid nose in front of the wheel, dropped over the tub's tongue. Two posts stand on
    the tongue; the screws come up through the tongue into them."""
    args = (P.WEDGE_BACK, P.WEDGE_TOP, P.WEDGE_TIP_Y + P.WEDGE_BLUNT, P.WEDGE_ANGLE)
    outer = ramp(P.WEDGE_X0, P.WEDGE_X1, *args, P.SCOOP_R, P.SCOOP_TOP_R) & span(P.WEDGE_X0, P.WEDGE_X1, 0, P.WEDGE_TIP_Y, 0, P.WEDGE_TOP)
    seat = P.TONGUE_Z0 + P.TONGUE_T
    (xa, ya), (xb, yb) = P.WEDGE_SCREWS
    # solid nose: a thin skin would fold under a hit on the tip. It starts at the front post; below, the tongue slides under it
    inside = (P.WEDGE_X0 + P.SIDE_T, P.WEDGE_X1 - P.SIDE_T)
    behind = span(*inside, 0, yb, -P.OPEN, P.WEDGE_TOP) + span(*inside, 0, P.TONGUE_Y1 + P.POCKET / 2, -P.OPEN, seat)
    cavity = one(hollow(P.WEDGE_X0, P.WEDGE_X1, *args, -P.OPEN) & behind)
    corners = [e for e in cavity.edges().filter_by(bd.GeomType.LINE)
               if e.center().Y > yb - P.FIT and max((e @ 0).Z, (e @ 1).Z) > P.LIP_Z]
    body = outer - cavity.fillet(P.BLEND, corners)
    r, wall = P.WEDGE_BOSS_R, P.WEDGE_X0 + P.SIDE_T
    # rear post: carried by the inner side wall, free on top
    plan = bd.Pos(xa, ya) * bd.Circle(r) + rect(wall - P.EPS, xa, ya - r, ya + r) + rect(wall - P.EPS, wall, ya - 2 * r, ya + 2 * r)
    body += plate(soften(plan, P.COVE), seat, P.WEDGE_POST_Z) & outer
    # front post: half sunk into the solid nose
    plan = bd.Pos(xb, yb) * bd.Circle(r) + rect(*inside, yb, yb + r)
    body += plate(soften(plan, P.COVE), seat, P.WEDGE_TOP) & outer
    body = one(body - span(P.BODY_HW, P.WEDGE_X1 + 1, 0, P.WEDGE_BACK_OUT, -1, P.WEDGE_TOP + 1))
    root = [e for e in body.edges() if seat + P.FIT < e.center().Z and e.geom_type != bd.GeomType.LINE
            and all(abs(math.hypot((e @ k).X - xb, (e @ k).Y - yb) - r) < P.FIT / 10 for k in (0, 0.5, 1))]
    body = one(body.fillet(P.BLEND, root))
    for x, y in P.WEDGE_SCREWS:
        body -= rod_z(P.M2_TAP / 2, seat - P.EPS, P.TONGUE_Z0 + P.WEDGE_SCREW_L + P.CHIP_ROOM, x, y)
    return one(body)


# ------------------------------------------------------------------------------------------------ wheels (axle frame, axle on X)
def hub_r():
    """White printed hub: rim, closed outer web, boss with a D bore pressed on the shaft."""
    half = P.WHEEL_W / 2
    body = rod_x(P.HUB_R, -half, half) - rod_x(P.HUB_R - P.RIM_T, -half - P.EPS, half + P.EPS)
    out = half - P.WEB_IN
    body += rod_x(P.HUB_R - P.EPS, out - P.WEB_T, out) + rod_x(P.BOSS_R, -half + P.EPS, out)
    r = P.SHAFT_R + P.BORE_FIT
    end = P.MOTOR_X + P.SHAFT["at"][0] + P.SHAFT["len"] - P.WHEEL_X + P.FIT
    hole = rod_x(r, -half - P.EPS, end) & span(-half - P.EPS, half, -r, r, -r, P.FLAT_Z + P.BORE_FIT)
    return one(body - hole)


def tyre():
    """Soft tyre with cross ribs."""
    r1, half = P.WHEEL_D / 2, P.WHEEL_W / 2
    band = rod_x(r1 - P.RIB_H, -half, half)
    width = math.pi * r1 / P.RIB_N
    rib = span(-half, half, -width / 2, width / 2, r1 - 2 * P.RIB_H, r1) & rod_x(r1, -half, half)
    for k in range(P.RIB_N):
        band += bd.Rot(360 * k / P.RIB_N, 0, 0) * rib
    return one(band - rod_x(P.HUB_R, -half - P.EPS, half + P.EPS))


def mirrored(fn):
    return lambda: one(bd.mirror(fn(), bd.Plane.YZ))


PARTS = {
    "tub": tub, "lid_right": lid_right, "lid_left": lid_left, "cover": cover, "arm": arm, "pin": pin, "horn": horn, "scoop": scoop,
    "wedge_r": wedge_r, "wedge_l": mirrored(wedge_r), "hub_r": hub_r, "hub_l": mirrored(hub_r), "tyre": tyre,
    **{f"led_{i}": (lambda i=i: led(i)) for i in range(len(P.LED_XY))},
    **{f"letter_{i}": (lambda i=i: letter(i)) for i in range(P.LETTERS)},
}
