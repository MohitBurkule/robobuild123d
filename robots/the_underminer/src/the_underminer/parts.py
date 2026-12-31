"""The Underminer parts, one function per made part, in world coordinates at rest (wheels: axle frame)."""
import math

import build123d as bd

from robot.cad.parts_lib import (
    extrude_z as plate, mirror_of as mirrored, one, rect, rod_x, rod_z, side_profile, span, Tyre,
)

from robot.cad.chassis import Chassis, Lid, MotorSeat, Plan, Post, Rails, ServoSeat, Shell, Stop

from . import params as P

V = bd.Vector


# ------------------------------------------------------------------------------------------------ helpers
def slab(x0, x1, y0, y1, z0, z1, r):
    """Plate with rounded plan corners."""
    outline = bd.RectangleRounded(abs(x1 - x0), abs(y1 - y0), r)
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * bd.extrude(outline, z1 - z0)


def soften(sketch, r):
    """Round the inside corners of an outline: grow it, then shrink it back."""
    return bd.offset(bd.offset(sketch, r), -r)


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


def switch_y():
    half = P.SW_W / 2 + P.SW_WALL
    return P.SW_Y - half, P.SW_Y + half


def kept():
    """(x0, x1, y0, y1) of what stands from the floor to the deck: channel walls, a long rib inside each motor, and behind
    each motor the screw columns and a post, which fill the room up to the end wall."""
    half, (x0, x1) = P.MOT.width / 2 + P.POCKET, (P.INNER_HW - P.RIB_RUN, P.BODY_HW)
    ear, end = P.SERVO_L / 2, P.BODY_HL
    out = [(P.CH_X0 - P.RIB, P.CH_X0, -end, end), (P.CH_X1, P.CH_X1 + P.RIB, -end, P.SERVO_Y - ear), (P.CH_X1, P.CH_X1 + P.RIB, P.SERVO_Y + ear, end)]
    x, y = P.SCREW_MID                                          # on the right it is one block with the switch housing
    out.append((P.CH_X1, x + P.COL_R, y - P.COL_R - P.EPS, switch_y()[1]))
    behind = [(P.SCREW_X - P.COL_R, x1), (x0, x0 + P.STOP)]
    for axle in (P.AXLE_F, P.AXLE_R):
        sy = math.copysign(1, axle)
        inner, outer = axle - sy * half, axle + sy * half
        rows = [(x0, x1, inner - sy * P.RIB, inner)] + [(a, b, outer, sy * end) for a, b in behind]
        if sy < 0:
            rows.append((P.SCREW_IN_X - P.COL_R, P.SCREW_IN_X + P.COL_R, outer, sy * end))
        out += [(*sorted((sx * a, sx * b)), *sorted((c, d))) for a, b, c, d in rows for sx in (1, -1)]
    return tuple(out)


def posts():
    """Screw columns that stand beside the motors; the generator runs them into the near wall."""
    screws = P.right_screws() + P.left_screws() + P.cover_screws()
    return tuple(Post(x, y, P.SIDE_COL_R if abs(x) == P.SCREW_X else P.COL_R, square=True) for x, y in screws if abs(y) != P.SCREW_FRONT_Y and (x, y) != P.SCREW_MID)


PLAN = Plan.rect(P.BODY_HW, -P.BODY_HL, P.BODY_HL, P.CORNER_R)
_BEARERS = tuple((P.INNER_HW - d - P.RIB / 2, P.INNER_HW - d + P.RIB / 2) for d in P.BEARER_X)
_EAR_FRONT = P.EAR_X - P.SERVO_EAR_T / 2 - P.POCKET - P.CH_X1        # the posts before the ears run on to the channel
CHASSIS = Chassis(
    Shell(PLAN, P.WALL, P.BELLY_Z, P.DECK_Z, P.LID_Z0, posts(), kept(), corner_r=0.0, notch_r=0.0),
    Lid(PLAN, P.LID_Z0, P.TOP_Z),
    motors=tuple(MotorSeat(name, P.MOT, P.MOTOR_X, y, P.AXLE_Z, _BEARERS, 0.0, P.POCKET, P.SNUG,
                           Stop(-1, P.MOTOR_STOP_HW, P.RIB, P.MOT.height / 2, P.SNUG), slot_gap=P.SHAFT_GAP, under=P.FIT / 2, way=0.0)
                 for name, y in (("front motor", P.AXLE_F), ("rear motor", P.AXLE_R))),
    bays=(Rails("battery", P.BAT_BOX, P.RIB, P.BAT_Z - P.DECK_Z, P.POCKET, lap=P.STOP),
          ServoSeat("servo", P.SERVO, (P.SERVO_X, P.SERVO_Y, P.SERVO_Z), (_EAR_FRONT, P.EAR_POST_X), P.LID_Z0 - P.SERVO_Z + P.SERVO_W / 2,
                    P.POCKET, P.FIT / 2)),
    loose=(("receiver", P.ESC_BOX),),
)


def wall_pads():
    """Shallow swells on the side walls that bear on the gearbox faces."""
    out, w0, w1 = [], P.INNER_HW + P.EPS, P.INNER_HW - P.PAD_T
    for y in (P.AXLE_F, P.AXLE_R):
        half = [(w0, P.PAD_HW + P.PAD_RUN), (P.INNER_HW, P.PAD_HW + P.PAD_RUN), (w1, P.PAD_HW)]
        swell = half + [(x, -b) for x, b in reversed(half)]
        out += [plate(bd.make_face(bd.Polyline(*[(sx * x, y + b) for x, b in swell], close=True)), P.DECK_Z - P.EPS, P.LID_Z0) for sx in (1, -1)]
    return out


def bearers():
    """Two low ribs under the battery, and a stop on the servo's back."""
    hx, x = P.BATTERY.size[0] / 2 + P.POCKET - 1, P.SERVO_OUTER + P.POCKET
    out = [post(P.BAT_X - hx, P.BAT_X + hx, y - P.RIB / 2, y + P.RIB / 2, P.DECK_Z + P.LIFT - P.FIT / 2)
           for y in (P.BAT_Y + s * P.BATTERY.size[1] / 4 for s in (1, -1))]
    return out + [post(x, x + P.RIB, P.SERVO_Y - P.STOP, P.SERVO_Y + P.STOP, P.SERVO_Z)]


def esc_posts():
    """Four posts with a ledge under the board, one stop at each end."""
    out = None
    ledge, top, w = P.ESC_Z - P.ESC_H / 2 - P.FIT / 2, P.ESC_Z + P.ESC_HOLD, P.ESC_POST_W / 2
    for sx in (1, -1):
        for sy in (1, -1):
            x, y = P.ESC_X + sx * P.ESC_POST_X, P.ESC_Y + sy * P.ESC_W / 2
            back = switch_y()[1] - P.EPS if sy < 0 else P.AXLE_F - P.MOT.width / 2 - P.POCKET - P.RIB / 2    # joined to switch house and motor rib
            leg = post(x - w, x + w, y - sy * P.ESC_LEDGE, back, ledge) + post(x - w, x + w, y + sy * P.POCKET, back, P.SW_TOP if sy < 0 else P.LID_Z0)
            out = leg if out is None else out + leg
        x = P.ESC_X + sx * (P.ESC_L / 2 + P.POCKET)
        y = P.ESC_Y if sx > 0 else P.ESC_Y - P.ESC_STOP_Y
        out += post(x, x + sx * P.RIB, y - w, y + w, top)
    return out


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


def tongues():
    """A tongue under each side wedge."""
    out = []
    for sx in (1, -1):
        tongue = plate(tongue_plan(sx) & rect(-2 * P.BODY_HW, 2 * P.BODY_HW, P.INNER_HL + P.EPS, P.TONGUE_Y1), P.TONGUE_Z0, P.TONGUE_Z0 + P.TONGUE_T)
        # its front end bears in the wedge's nose; the top edges clear the rounded corners there
        nosed = span(sx * P.TONGUE_XA, sx * P.TONGUE_XB, 0, P.TONGUE_Y1, 0, P.TONGUE_Z0 + P.TONGUE_T).solids()[0]
        rim = [e for e in nosed.edges().group_by(bd.Axis.Z)[-1] if e.center().Y > P.FIT]
        out.append(tongue & nosed.fillet(P.TONGUE_R, rim))
    return out


def pivot_lugs():
    """The two lugs for the arm's pin, rounded on top."""
    out = []
    for x0, x1 in ((P.CH_X1, P.PIN_X1), (P.PIN_X0, P.CH_X0)):
        lug = span(x0, x1, -P.BODY_HL, -P.BODY_HL + P.LUG_L, P.DECK_Z - P.EPS, P.LUG_TOP)
        out.append(lug.solids()[0].fillet(P.LUG_R, lug.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[-1]))
    return out


def opened_and_blended(body):
    """The arm's ways out through both end walls and the wire duct under it, then the loaded inside corners rounded."""
    hw, hl = P.BODY_HW, P.BODY_HL
    body -= span(P.CH_X0 - P.RIB - P.EPS, P.CH_X1 + P.RIB + P.EPS, P.DUCT_Y - P.DUCT_HW, P.DUCT_Y + P.DUCT_HW, P.DECK_Z, P.DUCT_TOP)
    # the arm leaves over the front wall; the rear wall drops for its swinging end
    body -= span(P.CH_X0, P.CH_X1, P.INNER_HL - P.EPS, hl + P.EPS, P.ARM_BOTTOM - P.RUN, P.LID_Z0 + P.EPS)
    body -= span(P.CH_X0, P.CH_X1, -hl - P.EPS, -P.INNER_HL + P.EPS, P.ARM_BOTTOM - P.RUN, P.LUG_TOP + P.EPS)
    spots = [(x, y, z) for x, y in P.right_screws() + P.left_screws() + P.cover_screws() for z in (P.DECK_Z, P.LID_Z0)]
    spots += [(P.SW_X + s * P.SW_HOLE, P.SW_Y + t * P.SW_W, P.DECK_Z) for s in (1, -1) for t in (1, -1)]
    spots += [(x, -hl + P.LUG_L, P.LID_Z0) for x in (P.CH_X0, P.CH_X1)]
    spots += [(x, -hl + k * P.LUG_L / 2, P.LID_Z0) for x in (P.PIN_X0, P.PIN_X1) for k in (0, 1, 2)]
    body = blend(body, spots)
    # corner fillers on the tongues end where the tongues do
    ahead = span(-hw, hw, hl, P.TONGUE_Y2, 0, P.LID_Z0)
    for sx in (1, -1):
        ahead -= plate(tongue_plan(sx), 0, P.LID_Z0)
    return one(body - ahead)


def tub():
    """The generator's tub (shell, channel walls, motor, servo and battery seats, screw columns) with this robot's own: arm
    channel openings, pivot lugs, wire duct, board posts, switch house and the tongues under the side wedges."""
    duct = span(P.CH_X0 - P.RIB, P.CH_X1 + P.RIB, P.DUCT_Y - P.DUCT_HW - P.RIB, P.DUCT_Y + P.DUCT_HW + P.RIB, P.DECK_Z - P.EPS, P.DUCT_TOP + P.RIB)
    adds = [*tongues(), *pivot_lugs(), *wall_pads(), *bearers(), esc_posts(), switch_house(), duct]
    cuts = [rod_z(P.M2_CLEAR / 2, P.TONGUE_Z0 - P.EPS, P.TONGUE_Z0 + P.TONGUE_T + P.EPS, sx * x, y) for x, y in P.WEDGE_SCREWS for sx in (1, -1)]
    cuts += [rod_z(P.M2_TAP / 2, P.TOP_Z - P.LID_SCREW_L - P.CHIP_ROOM, P.LID_Z0 + P.EPS, x, y)
             for x, y in P.right_screws() + P.left_screws() + P.cover_screws()]
    cuts += [rod_x(P.PIN_R, P.PIN_X0 - P.EPS, P.PIN_X1 + P.EPS, P.PIVOT_Y, P.PIVOT_Z), switch_pocket()]
    return CHASSIS.tub(adds, cuts, finish=opened_and_blended)


# ------------------------------------------------------------------------------------------------ lids
def half_deck(sx, screws, window):
    """One half of the generator's deck: up to the channel edge, with a notch round its pivot lug, a window and screw holes."""
    ch = P.CH_X1 if sx > 0 else P.CH_X0
    beyond = span(ch, -sx * (P.BODY_HW + P.EPS), -P.BODY_HL - P.EPS, P.BODY_HL + P.EPS, 0, P.LUG_TOP)
    out, end = ch + sx * (P.LUG_W + P.COVE + P.FIT), -P.BODY_HL + P.LUG_L + P.COVE + P.FIT
    notch = slab(-out, out, end - 2 * P.LUG_L, end, 0, P.LUG_TOP, P.BLEND)
    return CHASSIS.lid(cuts=[beyond, notch, window, *holes(screws, P.TOP_Z)])


def holes(screws, z1):
    return [rod_z(P.M2_CLEAR / 2, P.LID_Z0 - P.EPS, z1 + P.EPS, x, y) for x, y in screws]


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
    return half_deck(1, P.right_screws(), window)


def lid_left():
    """Left deck, open under the raised battery cover."""
    m = P.LID_LEDGE
    hole = slab(-P.COVER_X1 + m, -P.COVER_X0 - m, P.COVER_Y0 + m / 2, P.COVER_Y1 - m / 2, P.LID_Z0 - 1, P.TOP_Z + 1, P.CORNER_R)
    return half_deck(-1, P.left_screws() + P.cover_screws(), hole)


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
    return one(body.fillet(P.BLEND, foot) - holes(P.cover_screws(), z1))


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
    end = P.MOTOR_X + P.MOT.tip - P.WHEEL_X + P.FIT
    return one(body - P.MOT.d_bore(-half - P.EPS, end, 0, 0, P.BORE_FIT))


def tyre():
    """Soft tyre with cross ribs."""
    return Tyre(P.WHEEL_D / 2, P.WHEEL_W, P.HUB_R, rib_h=P.RIB_H, ribs=P.RIB_N).build()


PARTS = {
    "tub": tub, "lid_right": lid_right, "lid_left": lid_left, "cover": cover, "arm": arm, "pin": pin, "horn": horn, "scoop": scoop,
    "wedge_r": wedge_r, "wedge_l": mirrored(wedge_r), "hub_r": hub_r, "hub_l": mirrored(hub_r), "tyre": tyre,
    **{f"led_{i}": (lambda i=i: led(i)) for i in range(len(P.LED_XY))},
    **{f"letter_{i}": (lambda i=i: letter(i)) for i in range(P.LETTERS)},
}
