"""Every made part of Pantherk II as a build123d solid in world coordinates (wheels in their own axle frame).

Tub and lid are robot.cad.chassis; the side pods, the switch tray and the front screw bosses are this robot's own.
"""
import math

import build123d as bd

from robot.cad import rounding
from robot.cad.chassis import Bracket, Chassis, Clamp, Lid, MotorSeat, Plan, Press, Rails, Shell, Stop
from robot.cad.parts_lib import BASE, BlindBore, both, rod_along, span
from robot.shapes import for_side, one, pair, prism_x, prism_y, prism_z

from .params import *  # noqa: F401,F403

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
BACK, DOWN = (0, -1, 0), (0, 0, -1)
SQUARE = 80                        # degrees: only corners at least this sharp are filled
INSERT_BORE = BlindBore(BORE_R, INSERT_L + ROUND, ROUND)       # heat-set hole with a rounded end


def rounded(cutter, r=ROUND):
    """X-extruded cutter with every edge rounded, so the pocket it leaves has no sharp inside corner."""
    cutter = cutter.fillet(r, cutter.edges().filter_by(bd.Axis.X))
    ends = cutter.edges().group_by(bd.Axis.X)
    return cutter.fillet(r - END_STEP, ends[0] + ends[-1])


def soften(part, points, reach):
    """Round the square inside corners within `reach` of a load point by filling them."""
    return rounding.coves(one(part), ROUND, rounding.near(points, reach), min_turn=SQUARE)


def along(points, direction, length=6):
    """Load points every 1 mm down each screw."""
    return [tuple(c + d * i for c, d in zip(p, direction)) for p in points for i in range(length + 1)]


def guard_screws(side, x=GUARD_X0):
    """Points on the outside of the lug and the pod where the guard's screws go in, `side` 1 right, -1 left."""
    return [(side * x, y, z) for y, z in GUARD_SCREWS]


# ------------------------------------------------------------------------------------------------ the shared chassis
class SunkLid(Lid):
    """A lid between the walls whose underside edge is rounded, and so is the foot of the seat that it sinks into."""

    def plate(self):
        p = super().plate()
        return p.fillet(LID_EDGE_R, p.edges().group_by(bd.Axis.Z)[0])

    def recess(self, top):
        r = super().recess(top)
        return r.fillet(ROUND, r.edges().group_by(bd.Axis.Z)[0])


def boss(x, y):
    """Lid screw boss that hangs off the nearest wall, its underside at 45 degrees."""
    return Bracket.at_wall(PLAN, WALL, x, y, BOSS_R, LID_Z0 - INSERT_L - 1.0, "+x" if x else "-y")


PLAN = Plan.rect(TUB_HX, -TUB_HY, TUB_HY)
PACK, BOARD = BATTERY.at(BAT_X, 0, IN_Z), ESC.at(ESC_X, 0, IN_Z)
CHASSIS = Chassis(
    Shell(PLAN, WALL, TUB_Z0, IN_Z, TUB_Z1, corner_r=SEAT_R, floor_r=ROUND),
    SunkLid(Plan.rect(IN_X, -IN_Y, IN_Y, LID_SEAT_R), LID_Z0, TUB_Z1, CLEAR),
    motors=tuple(MotorSeat(f"motor {end}", MOTOR, MOTOR_X, y, 0.0, SADDLES, RIB, FIT, slot_gap=SHAFT_PLAY, grip=MOTOR.height / 2 + RIB_TOP,
                           stop=Stop(-1, MOTOR.width / 2 + FIT, RIB, MOTOR.height / 2 - STOP_LOW), walls=(MOTOR_IN_X - RIB, IN_X))
                 for end, y in (("f", AXLE_Y), ("r", -AXLE_Y))),
    bays=(Rails("battery", PACK, FENCE_T, FENCE_H, 2 * FIT, lap="ring"), Rails("esc", BOARD, FENCE_T, FENCE_H, 2 * FIT, lap=ESC_LAP)),
    presses=tuple(Press(n, b, PAD_WALL, PAD_L, 1.5 * FIT) for n, b in (("battery", PACK), ("esc", BOARD))),
    clamp=Clamp(0, MOTOR_PAD_HW, over=TONGUE_PLAY),
    loose=(("switch", SWITCH.at(SW_X, SW_Y, SW_Z - SW_H / 2)),),
    brackets=tuple(boss(x, y) for x, y in LID_SCREWS if x >= 0),
)


# ------------------------------------------------------------------------------------------------------------ tub
def _pod(x_out):
    """Side pod between the tyres, right hand side, solid outer end for the blade inserts, gabled cavity behind it."""
    body = span(IN_X, x_out, -POD_HY, POD_HY, TUB_Z0, POD_Z1)
    hy = POD_HY - WALL
    z_eave = POD_Z1 - WALL - hy
    cav = prism_x([(-hy, IN_Z), (hy, IN_Z), (hy, z_eave), (0, POD_Z1 - WALL), (-hy, z_eave)],
                  IN_X - 2 * WALL, x_out - INSERT_L - ROUND - WALL)
    return body, rounded(cav)


def _switch_tray():
    """Tray on the left wall: floor, ends and inner cheek, open under the tags for the wires; the lid closes it."""
    x1, y0, y1 = SW_X + SW_W / 2 + FIT, SW_Y - SW_L / 2 - FIT, SW_Y + SW_L / 2 + FIT
    seat, edge = SW_Z - SW_H / 2, x1 + RIB
    prof = [(-IN_X, TUB_Z1), (edge, TUB_Z1), (edge, seat - RIB), (-IN_X, seat - RIB - (edge + IN_X))]
    return prism_y(prof, y0 - RIB, y1 + RIB) - [
        span(SW_X - SW_W / 2 - FIT, x1, y0, y1, seat, TUB_Z1 + 1),
        span(-IN_X, x1, y0 + RIB, y1 - RIB, TUB_Z0, seat + 1),
        span(-IN_X, edge + 1, y0 + RIB, y1 - RIB, TUB_Z0, seat)]


def tub(white=False):
    """`white` is the AWS 66 build: a guard on both sides, front screws that run out through the wall into the name plate."""
    pods = [for_side(s, side) for side in (1, -1) for s in _pod(POD_R_X if white or side > 0 else POD_L_X)]
    adds, cuts = [*pods[::2], _switch_tray()], pods[1::2]
    lid_screws = [(x, y, LID_Z0) for x, y in LID_SCREWS]
    guard = [(p, (-s, 0, 0)) for s in ((1, -1) if white else (1,)) for p in guard_screws(s)[:2]]
    front = [(x, FRONT_Y0, FRONT_SCREW_Z) for x in (W_FRONT_SCREW_X if white else FRONT_SCREW_X)]
    cuts += [INSERT_BORE.at(p, DOWN) for p in lid_screws] + [INSERT_BORE.at(*g) for g in guard]
    if white:
        cuts += [rod_along(p, BACK, SCREW_R, WALL + 1, 1) for p in front]
    else:
        adds += [span(x - BOSS_R, x + BOSS_R, y - INSERT_L - ROUND - 1, IN_Y + 1, z - BOSS_R, z + BOSS_R) for x, y, z in front]
        cuts += [INSERT_BORE.at(p, BACK) for p in front]
        cuts += pair(span(TAB_X - TAB_W / 2 - CLEAR, TAB_X + TAB_W / 2 + CLEAR, IN_Y - 1, TUB_HY + 1, LID_Z0, TUB_Z1 + 1))
    loads = along(lid_screws, DOWN) + along(front, BACK) + [q for p, d in guard for q in along([p], d)]
    roots = rounding.near([(x, IN_Y, z) for x, _, z in front], BOSS_R + CLEAR)      # of the front screw bosses, on the wall

    def finish(body):
        """Rounds the corners at the screws, and cuts the lid's seat again, which the fillers run up into."""
        return soften(rounding.soften(body, ROUND, roots), loads, LOAD_REACH) - CHASSIS.lid_plate.recess(TUB_Z1)
    return CHASSIS.tub(adds, cuts, finish=finish)


# ------------------------------------------------------------------------------------------------------------ lid
def _slot():
    """Opening over the switch slider, from below the lid to above it."""
    return span(*SLOT_X, *SLOT_Y, LID_Z0 - 1, TUB_Z1 + 1)


def picture(root=True, white=False):
    """Colour panel printed into the top of the lid, sunk one layer into it so both colours fuse."""
    if white:
        plan = bd.Rectangle(2 * W_PIC_HX, W_PIC_Y1 - W_PIC_Y0).moved(bd.Location((0, (W_PIC_Y0 + W_PIC_Y1) / 2)))
        r = HEAD_R + W_PIC_CLEAR
        for x, y in LID_SCREWS:                       # open notches, so no thin tongue is left outside a screw
            out = (math.copysign(r, x), 0) if x else (0, math.copysign(r, y))
            plan -= bd.Pos(x, y) * bd.Circle(r)
            plan -= bd.Pos(x + out[0], y + out[1]) * bd.Rectangle(2 * r, 2 * r)
        plan -= bd.Pos(sum(SLOT_X) / 2, sum(SLOT_Y) / 2) * bd.Rectangle(SLOT_X[1] - SLOT_X[0] + 2 * W_PIC_CLEAR, SLOT_Y[1] - SLOT_Y[0] + 2 * W_PIC_CLEAR)
        for step in (-ROUND, 2 * ROUND, -ROUND):      # in, out, in again: rounds every corner of the outline
            plan = bd.offset(plan, step)
        depth = W_PIC_T + (LAYER if root else 0)
        p = bd.Pos(0, 0, TUB_Z1 - depth) * bd.extrude(plan, depth, dir=(0, 0, 1))
        return p.fillet(W_PIC_R, p.edges().group_by(bd.Axis.Z)[0])
    return span(-PIC_HX, PIC_HX, PIC_Y0, PIC_Y1, TUB_Z1 - PIC_T - (LAYER if root else 0), TUB_Z1)


def lid(white=False):
    tabs = [span(LID_HX - WALL, TUB_HX, y - w, y + w, LID_Z0, TUB_Z1)                 # carry the tongues in the shaft slots
            for w in (MOTOR.collar_r + SHAFT_PLAY - CLEAR,) for y in (AXLE_Y, -AXLE_Y)]
    if not white:
        tabs.append(span(TAB_X - TAB_W / 2, TAB_X + TAB_W / 2, LID_HY - 1, FRONT_Y0 + TAB_OVER - 3 * CLEAR, LID_Z0, TUB_Z1))
    cuts = [picture(False, white), _slot(), *(rod_along((x, y, LID_Z0), Z, SCREW_R, LID_T + 1, 1) for x, y in LID_SCREWS)]
    if white:
        cuts.append(span(-W_VENT_HX, W_VENT_HX, *W_VENT_Y, LID_Z0 - 1, TUB_Z1 + 1))
    return CHASSIS.lid([t for tab in tabs for t in pair(tab)], cuts)


# ---------------------------------------------------------------------------------------------------------- front


def _lug():
    """Lug on the right prong that carries the front end of the side guard, its roots rounded into the prong side."""
    reach, y0 = GUARD_X0 - PRONG_OUT, FRONT_SIDE_Y + PRONG_OUT - TUB_HX
    lug = prism_z([(PRONG_OUT - 1, y0 - 1), (GUARD_X0, y0 + reach), (GUARD_X0, LUG_Y1), (PRONG_OUT - 1, LUG_Y1)], *LUG)
    x0, y1 = PRONG_OUT - WALL, PRONG_Y - NOSE_BACK                               # prong and lug both start at the plane of the flare
    prong = prism_z([(x0, y0 - WALL), (PRONG_OUT, y0), (PRONG_OUT, y1), (x0, y1)], FRONT_Z0, TUB_Z1)
    return rounding.soften_chains(prong + lug, ROUND)


def _front_pocket(ramp_pts):
    """Cavity of the right half of a front block, open at the back where the tub closes it; prints on its back face."""
    ramp = [(y - SHELL, z - SHELL) for y, z in ramp_pts[:-1]]
    zc = FRONT_Z0 + SHELL
    ramp = [p for p in ramp if zc < p[1] < CAV_Z1]
    (yt, zt), (yu, zu) = ramp_pts[0], ramp_pts[1]
    ramp.insert(0, (yt - SHELL + (zt - SHELL - CAV_Z1) * (yu - yt) / (zt - zu), CAV_Z1))
    (ya, za), (yb, zb) = ramp[-1], (ramp_pts[-1][0] - SHELL, ramp_pts[-1][1] - SHELL)
    y_end = ya + (za - zc) * (yb - ya) / (za - zb)
    return prism_x([(FRONT_Y0 - 2 * SHELL, zc), (FRONT_Y0 - 2 * SHELL, CAV_Z1), *ramp, (y_end, zc)],
                  PRONG_IN + SHELL, TUB_HX - SHELL)


def nameplate_wedgelet():
    """Front of the AWS 66 build: one full-width wedge with the name on its face, screwed on from inside the tub, so its face stays free of screws."""
    half = prism_z([(0, FRONT_Y0), (TUB_HX, FRONT_Y0), (TUB_HX, FRONT_SIDE_Y), (PRONG_OUT, FRONT_SIDE_Y + PRONG_OUT - TUB_HX),
                    (PRONG_OUT, NAME_RAMP[-1][0]), (0, NAME_RAMP[-1][0])], FRONT_Z0, TUB_Z1)
    side = prism_x([(FRONT_Y0 - 1, FRONT_Z0), (FRONT_Y0 - 1, TUB_Z1), *NAME_RAMP, (NAME_RAMP[-1][0], FRONT_Z0)], -1, GUARD_X0)
    half = (half & side) - rounded(_front_pocket(NAME_RAMP))
    half += _lug() & side & span(PRONG_OUT - 1, GUARD_X0, FRONT_Y0, LUG_Y1 + ROUND, FRONT_Z0, TUB_Z1)
    whole = both(half)
    for x in W_FRONT_SCREW_X:
        whole -= INSERT_BORE.at((x, FRONT_Y0, FRONT_SCREW_Z), Y)
    for s in (1, -1):
        whole -= INSERT_BORE.at(guard_screws(s)[2], (-s, 0, 0))
    return (whole - name(False)).solid()


def name(root=True):
    """PANTHERK II as dark strokes flush in the ramp, joined by a hidden sheet under the face (one print body)."""
    (y0, z0), (y1, z1) = NAME_RAMP[:2]
    n = math.hypot(y1 - y0, z1 - z0)
    face = bd.Plane(origin=(0, y0, z0), x_dir=(-1, 0, 0), z_dir=(0, (z0 - z1) / n, (y1 - y0) / n))    # read from the front, y up the ramp
    ink, sheets = [], []
    for text, down, h, w, pitch in NAME_ROWS:
        t = NAME_STROKE if len(text) > 2 else NAME_II_STROKE
        for i, ch in enumerate(text):
            x0 = (i - (len(text) - 1) / 2) * pitch - w / 2 + t / 2
            for a, b in GLYPHS[ch]:
                a, b = (bd.Vector(x0 + u * (w - t), v * (h - t) - down - h / 2 + t / 2) for u, v in (a, b))
                d = b - a
                bar = bd.Rectangle(d.length + t, t)
                ink.append(bd.Pos(*((a + b) / 2)) * bd.Rot(0, 0, math.degrees(math.atan2(d.Y, d.X))) * bar)
        foot = -down - h / 2 + NAME_SPINE_AT                 # a low spine: the enclosed counters of P, A and R stay part of the plate
        sheets.append(bd.Pos(0, foot) * bd.Rectangle((len(text) - 1) * pitch + w - t, NAME_SPINE))
    top, low = (-down - h / 2 + NAME_SPINE_AT for _, down, h, _, _ in NAME_ROWS)
    sheets.append(bd.Pos(0, (top + low) / 2) * bd.Rectangle(NAME_SPINE, top - low))
    letters = bd.extrude(bd.Sketch() + ink, -NAME_T - NAME_WEB / 2)       # ends inside the spine: feet flush with its top left the plate's mesh open
    web = bd.Pos(0, 0, -NAME_T) * bd.extrude(bd.Sketch() + sheets, -NAME_WEB - (LAYER if root else 0))
    return face * (letters + web)


def wedgelets():
    hx, z0, z1 = TUB_HX, FRONT_Z0, TUB_Z1
    flare = PRONG_OUT - hx
    plan = [(0, FRONT_Y0), (hx, FRONT_Y0), (hx, FRONT_SIDE_Y), (PRONG_OUT, FRONT_SIDE_Y + flare),
            (PRONG_OUT, PRONG_Y - NOSE_BACK), (PRONG_OUT - NOSE_IN, PRONG_Y), (PRONG_IN, PRONG_Y), (PRONG_IN, FRONT_Y1), (0, FRONT_Y1)]
    half = prism_z(plan, z0, z1)
    side = [(FRONT_Y0 - 1, z0), (FRONT_Y0 - 1, z1), *RAMP, (PRONG_Y, z0)]
    half &= prism_x(side, -1, PRONG_OUT + 1)
    half -= prism_y([(PRONG_OUT + 1, z1 + 1), (PRONG_OUT - BEVEL - 1, z1 + 1), (PRONG_OUT + 1, z1 - BEVEL - 1)],
                    FRONT_Y0 - 1, PRONG_Y + 1)
    pocket = _front_pocket(RAMP) - _lip_bar()
    half -= rounded(max(pocket.solids(), key=lambda b: b.volume))
    _, (dy, dz) = lip_screw()
    half -= [INSERT_BORE.at(p, (0, dy, dz)) for p in _lip_screws()]
    half -= span(TAB_X - TAB_W / 2 - CLEAR, TAB_X + TAB_W / 2 + CLEAR, FRONT_Y0 - 1, FRONT_Y0 + TAB_OVER - 2 * CLEAR,
                 LID_Z0 - CLEAR / 2, z1 + 1)
    whole = both(half) + (_lug() & prism_x(side, PRONG_OUT - 1, GUARD_X0))
    for x in FRONT_SCREW_X:
        whole -= rod_along((x, FRONT_Y0, FRONT_SCREW_Z), Y, SCREW_R, BLOCK_T + 1, 1)
    loads = along([(s * x, y, z) for s in (-1, 1) for x, y, z in _lip_screws()], (0, dy, dz))
    loads += along([(x, FRONT_Y1, FRONT_SCREW_Z) for x in FRONT_SCREW_X], (0, -1, 0))
    whole = soften(whole, loads, LOAD_REACH)
    return (whole - INSERT_BORE.at(guard_screws(1)[2], (-1, 0, 0))).solid()


def lip_screw():
    """(y, z) of the lip screws on the ramp face and the unit (y, z) direction into the prong."""
    (y0, z0), (y1, z1) = RAMP[1], RAMP[2]
    n = ((y1 - y0) ** 2 + (z1 - z0) ** 2) ** 0.5
    return (y0 + LIP_SCREW_F * (y1 - y0), z0 + LIP_SCREW_F * (z1 - z0)), ((z1 - z0) / n, -(y1 - y0) / n)


def _lip_bar():
    """Solid bar across the prong cavity, square to the ramp, that takes both lip inserts."""
    (y, z), (dy, dz) = lip_screw()
    pl = bd.Plane(origin=(PRONG_IN + PRONG_W / 2, y, z), x_dir=(1, 0, 0), z_dir=(0, dy, dz))
    return pl * bd.Box(2 * PRONG_W, LIP_BAR, INSERT_L + 1 + SHELL, align=BASE)


def _lip_screws():
    """Where the two lip screws of the right prong enter the ramp face."""
    cx = PRONG_IN + (PRONG_W - NOSE_IN) / 2
    return [(x, *lip_screw()[0]) for x in (cx - LIP_SCREW_DX, cx + LIP_SCREW_DX)]


def lip(side):
    """Clear lip: lies on the ramp from the middle face to the tip, then runs flat just above the floor."""
    (y0, z0), (y1, z1), (y2, z2) = RAMP[1:]
    slope = (z1 - z2) / (y2 - y1)
    top = (y1 + (y0 - y1) * LIP_HOLD, z1 + (z0 - z1) * LIP_HOLD)
    y_floor = y2 + (z2 - LIP_Z) / slope
    line = bd.Plane.YZ * bd.FilletPolyline(top, (y1, z1), (y_floor, LIP_Z), (PRONG_Y + LIP_OVER, LIP_Z), radius=LIP_BEND)
    face = bd.make_face(bd.offset(line, LIP_T, side=bd.Side.LEFT))
    if (face.center().Z < line.center().Z):
        face = bd.make_face(bd.offset(line, LIP_T, side=bd.Side.RIGHT))
    x = PRONG_IN + (PRONG_W - NOSE_IN - LIP_W) / 2
    strip = bd.Pos(x, 0, 0) * bd.extrude(face, LIP_W, dir=(1, 0, 0)) - [
        rod_along(p, (0, *lip_screw()[1]), SCREW_R, 2 * SHELL, 2 * SHELL) for p in _lip_screws()]
    return for_side(strip, side)


def side_guard():
    b = prism_x(GUARD_YZ, GUARD_X0, GUARD_X0 + GUARD_T)
    b -= [rod_along(p, X, SCREW_R, GUARD_T + 1, 1) for p in guard_screws(1)]
    return b - [rod_along(p, X, HEAD_R + HEAD_CLEAR, HEAD_H + 1) for p in guard_screws(1, GUARD_X0 + GUARD_T - HEAD_H)]


def guard_white(side):
    """Clear sheet guard of the AWS 66 build: one flat outline with three screw holes."""
    b = prism_x(W_GUARD_YZ, GUARD_X0, GUARD_X0 + W_GUARD_T) - [rod_along(p, X, SCREW_R, GUARD_T + 1, 1) for p in guard_screws(1)]
    return for_side(b, side)


# ---------------------------------------------------------------------------------------------------------- wheel
def wheel(side):
    """Gear-tread wheel in its axle frame, outer face towards +X (right) or -X (left); D bore on the motor shaft."""
    w = rod_along((-WHEEL_W / 2, 0, 0), X, WHEEL_R, WHEEL_W)
    groove = bd.Pos(0, 0, WHEEL_R) * bd.Box(WHEEL_W + 2, WHEEL_R * math.pi / TREAD_N, 2 * TREAD_D)
    grooves = [bd.Rot(360 / TREAD_N * i, 0, 0) * groove for i in range(TREAD_N)]
    w -= grooves
    ring = rod_along((WHEEL_W / 2 - WINDOW_DEPTH, 0, 0), X, RIM_R, WINDOW_DEPTH + 1) \
        - rod_along((WHEEL_W / 2 - WINDOW_DEPTH - 1, 0, 0), X, HUB_R, WINDOW_DEPTH + 2)
    for i in range(SPOKES):
        ring -= bd.Rot(360 / SPOKES * i, 0, 0) * span(-WHEEL_W, WHEEL_W, -SPOKE_W / 2, SPOKE_W / 2, 0, WHEEL_R)
    w -= ring
    sr = MOTOR.shaft_r + SHAFT_GAP
    depth = MOTOR_X + MOTOR.tip - (WHEEL_X - WHEEL_W / 2) + 2 * CLEAR
    bore = rod_along((-WHEEL_W / 2 - 1, 0, 0), X, sr, depth + 1) & span(-WHEEL_W, WHEEL_W, -BORE_HALF, BORE_HALF, -BORE_HALF,
                                                                    BORE_FLAT)
    w -= bore
    return for_side(w, side)


PARTS = {
    "tub": tub, "lid": lid, "picture": picture, "wedgelets": wedgelets, "nameplate_wedgelet": nameplate_wedgelet, "side_guard": side_guard,
    "tub_white": lambda: tub(True), "lid_white": lambda: lid(True), "picture_white": lambda: picture(white=True), "name": name,
    "guard_white_r": lambda: guard_white(1), "guard_white_l": lambda: guard_white(-1),
    "lip_r": lambda: lip(1), "lip_l": lambda: lip(-1),
    "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1),
}
