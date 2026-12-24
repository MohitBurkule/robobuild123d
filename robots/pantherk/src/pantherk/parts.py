"""Every made part of Pantherk II as a build123d solid in world coordinates (wheels in their own axle frame)."""
import math

import build123d as bd

from robot.cad.parts_lib import both, span

from .params import *  # noqa: F401,F403

STEPS = 20                         # samples along an edge when a corner filler is fitted
UP = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


def rod(axis, r, at, length):
    """Cylinder of radius r starting at `at` and running `length` along +axis ('x', 'y' or 'z'); negative = -axis."""
    rot = {"x": bd.Rot(0, 90, 0), "y": bd.Rot(-90, 0, 0), "z": bd.Rot(0, 0, 0)}[axis]
    flip = bd.Rot(180, 0, 0) if length < 0 else bd.Rot(0, 0, 0)
    return bd.Pos(*at) * rot * flip * bd.Cylinder(r, abs(length), align=UP)


def prism_x(yz, x0, x1):
    """YZ outline extruded from x0 to x1."""
    face = bd.Plane.YZ * bd.make_face(bd.Polyline(*yz, close=True))
    return bd.Pos(x0, 0, 0) * bd.extrude(face, x1 - x0, dir=(1, 0, 0))


def prism_y(xz, y0, y1):
    """XZ outline extruded from y0 to y1."""
    face = bd.make_face(bd.Polyline(*[(x, y0, z) for x, z in xz], close=True))
    return bd.extrude(face, y1 - y0, dir=(0, 1, 0))


def prism_z(xy, z0, z1):
    """XY outline extruded from z0 to z1."""
    face = bd.make_face(bd.Polyline(*[(x, y, z0) for x, y in xy], close=True))
    return bd.extrude(face, z1 - z0, dir=(0, 0, 1))


def bore(at, direction, depth, r=BORE_R):
    """Blind hole with a rounded end, from just above the surface point `at` along `direction`."""
    pl = bd.Plane(origin=at, z_dir=direction)
    c = bd.Pos(0, 0, -1) * bd.Cylinder(r, depth + 1, align=UP)
    return pl * c.fillet(ROUND, c.edges().group_by(bd.Axis.Z)[-1])


def rounded(cutter, r=ROUND):
    """X-extruded cutter with every edge rounded, so the pocket it leaves has no sharp inside corner."""
    cutter = cutter.fillet(r, cutter.edges().filter_by(bd.Axis.X))
    ends = cutter.edges().group_by(bd.Axis.X)
    return cutter.fillet(r - END_STEP, ends[0] + ends[-1])


def _corner_fill(solid, edge, faces, r, eps=0.05):
    """Quarter-round filler for a straight 90 degree inside corner between two flat faces, or None."""
    if edge.geom_type != bd.GeomType.LINE or len(faces) != 2 or any(f.geom_type != bd.GeomType.PLANE for f in faces):
        return None
    mid, (u, v) = edge @ 0.5, [f.normal_at(f.center()) for f in faces]
    if abs(u.dot(v)) > eps or solid.is_inside(mid + (u + v) * eps):
        return None
    if not solid.is_inside(mid + u * eps - v * eps) or not solid.is_inside(mid + v * eps - u * eps):
        return None
    lands = [u * (r - eps) - v * eps, v * (r - eps) - u * eps]
    run = [t / STEPS for t in range(STEPS + 1) if all(solid.is_inside(edge @ min(max(t / STEPS, eps / STEPS), 1 - eps / STEPS) + p)
                                                      for p in lands)]
    if len(run) < 2:
        return None                                  # a face narrower than the radius
    a, b = edge @ run[0], edge @ run[-1]             # stop where a face gets narrower than the radius
    pl = bd.Plane(origin=a, x_dir=u, z_dir=b - a)
    side = 1 if pl.y_dir.dot(v) > 0 else -1
    size, length = r + eps, (b - a).length
    block = bd.Pos(size / 2 - eps, side * (size / 2 - eps), length / 2) * bd.Box(size, size, length)
    return pl * (block - bd.Pos(r, side * r, -1) * bd.Cylinder(r, length + 2, align=UP))


def soften(part, points, reach, r=ROUND):
    """Round the square inside corners within `reach` of a load point by fusing quarter-round fillers into them."""
    solid, targets, owners = part.solid(), [bd.Vertex(*p) for p in points], {}
    for f in solid.faces():
        for e in f.edges():
            owners.setdefault(e, []).append(f)
    near = [(e, fs) for e, fs in owners.items() if min(e.distance_to(t) for t in targets) <= reach]
    fills = [c for c in (_corner_fill(solid, e, fs, r) for e, fs in near) if c is not None]
    return solid.fuse(*fills).solid() if fills else solid


def along(points, direction, length=6):
    """Load points every 1 mm down each screw."""
    return [tuple(c + d * i for c, d in zip(p, direction)) for p in points for i in range(length + 1)]


# ------------------------------------------------------------------------------------------------------------ tub
def _lid_boss(x, y):
    """Insert boss hanging off the nearest wall, with a 45 degree underside so it prints without support.
    Runs up to the rim; the lid seat is cut out of it later."""
    top, body = TUB_Z1, INSERT_L + 1.0 + LID_T
    if x:
        s = 1 if x > 0 else -1
        root, tip = s * IN_X, x - s * BOSS_R
        run = abs(root - tip)
        prof = [(root, top), (tip, top), (tip, top - body), (root, top - body - run)]
        y0, y1 = (y - BOSS_R, y + BOSS_R) if abs(y) < IN_Y / 2 else sorted((y - BOSS_R * (1 if y > 0 else -1),
                                                                            IN_Y * (1 if y > 0 else -1)))
        return prism_y(prof, y0, y1)
    s = 1 if y > 0 else -1
    root, tip = s * IN_Y, y - s * BOSS_R
    prof = [(root, top), (tip, top), (tip, top - body), (root, top - body - abs(root - tip))]
    return prism_x(prof, -BOSS_R, BOSS_R)


def _cradle():
    """Right front motor cradle: two ribs, two floor rails and a rear stop; the lid pad closes the top."""
    y_in, y_out = AXLE_Y - MOTOR_HY - FIT, AXLE_Y + MOTOR_HY + FIT
    x0 = MOTOR_IN_X - RIB
    ribs = span(x0, IN_X, y_in - RIB, y_in, IN_Z, RIB_TOP) + span(x0, IN_X, y_out, y_out + RIB, IN_Z, RIB_TOP)
    rails = span(x0, IN_X, y_in, y_in + RIB, IN_Z, -MOTOR_HZ) + span(x0, IN_X, y_out - RIB, y_out, IN_Z, -MOTOR_HZ)
    stop = span(x0, x0 + RIB, y_in, y_out, IN_Z, -MOTOR_HZ / 2)
    stop += span(x0, x0 + RIB, y_in, y_in + SHELL, IN_Z, RIB_TOP) + span(x0, x0 + RIB, y_out - SHELL, y_out, IN_Z, RIB_TOP)
    return ribs + rails + stop


def _pod(x_out):
    """Side pod between the tyres, right hand side, solid outer end for the blade inserts, gabled cavity behind it."""
    body = span(IN_X, x_out, -POD_HY, POD_HY, TUB_Z0, POD_Z1)
    hy = POD_HY - WALL
    z_eave = POD_Z1 - WALL - hy
    cav = prism_x([(-hy, IN_Z), (hy, IN_Z), (hy, z_eave), (0, POD_Z1 - WALL), (-hy, z_eave)],
                  IN_X - 2 * WALL, x_out - INSERT_L - ROUND - WALL)
    return body, rounded(cav)


def _fence(x, w, l, gap):
    """Low ring round a floor-mounted board or pack; `gap` clears the ends where leads leave."""
    hx, hy = w / 2 + 2 * FIT, l / 2 + 2 * FIT
    ring = span(x - hx - FENCE_T, x + hx + FENCE_T, -hy - FENCE_T, hy + FENCE_T, IN_Z, IN_Z + FENCE_H)
    ring -= span(x - hx, x + hx, -hy, hy, IN_Z - 1, IN_Z + FENCE_H + 1)
    if gap:
        ring -= span(x - gap / 2, x + gap / 2, -hy - 2, hy + 2, IN_Z - 1, IN_Z + FENCE_H + 1)
    return ring


def _inside(z):
    """The space between the walls above height z, with rounded corners."""
    room = span(-IN_X, IN_X, -IN_Y, IN_Y, z, TUB_Z1 + 2 * WALL)
    room = room.fillet(SEAT_R, room.edges().filter_by(bd.Axis.Z))
    return room.fillet(ROUND, room.edges().group_by(bd.Axis.Z)[0])


def csk_hole(x):
    """Countersunk hole up through the floor tongue under the name plate."""
    cone = bd.Cone(CSK_SEAT_R, SCREW_R, CSK_H, align=UP)
    return bd.Pos(x, LEDGE_SCREW_Y, TUB_Z0) * cone + rod("z", SCREW_R, (x, LEDGE_SCREW_Y, TUB_Z0 - 1), LEDGE_T + 2)


def tub(white=False):
    """`white` is the AWS 66 build: a guard on both sides and a tongue that holds the name plate from below."""
    sides = (1, -1) if white else (1,)
    shell = span(-TUB_HX, TUB_HX, -TUB_HY, TUB_HY, TUB_Z0, TUB_Z1)
    shell -= _inside(IN_Z)
    pod_r, cav_r = _pod(POD_R_X)
    pod_l, cav_l = _pod(POD_R_X if white else POD_L_X)
    shell += pod_r + bd.mirror(pod_l, bd.Plane.YZ)
    shell -= cav_r + bd.mirror(cav_l, bd.Plane.YZ)
    quarter = both(_cradle())
    shell += quarter + bd.mirror(quarter, bd.Plane.XZ)
    for x, y in LID_SCREWS:
        shell += _lid_boss(x, y)
    boss_in = FRONT_Y0 - INSERT_L - ROUND - 1
    if white:
        ledge = span(-LEDGE_HX, LEDGE_HX, IN_Y, LEDGE_Y1, TUB_Z0, LEDGE_Z1)
        shell += ledge.fillet(LEDGE_EDGE_R, ledge.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[-1].sort_by(bd.Axis.Y)[-1:])
    for x in () if white else FRONT_SCREW_X:
        shell += span(x - BOSS_R, x + BOSS_R, boss_in, IN_Y + 1, FRONT_SCREW_Z - BOSS_R, FRONT_SCREW_Z + BOSS_R)
    # switch tray on the left wall: floor, ends and inner cheek; the lid closes it
    sx0, sx1 = SW_X - SW_W / 2 - FIT, SW_X + SW_W / 2 + FIT
    sy0, sy1 = SW_Y - SW_L / 2 - FIT, SW_Y + SW_L / 2 + FIT
    tray_top, seat = LID_Z0, SW_Z - SW_H / 2
    prof = [(-IN_X, TUB_Z1), (sx1 + RIB, TUB_Z1), (sx1 + RIB, seat - RIB),
            (-IN_X, seat - RIB - (sx1 + RIB + IN_X))]
    tray = prism_y(prof, sy0 - RIB, sy1 + RIB)
    tray -= span(sx0, sx1, sy0, sy1, seat, tray_top + 1)
    tray -= span(-IN_X, sx1, sy0 + RIB, sy1 - RIB, TUB_Z0, seat + 1)   # open under the tags for the wires
    tray -= span(-IN_X, sx1 + RIB + 1, sy0 + RIB, sy1 - RIB, TUB_Z0, seat)
    shell += tray
    shell += _fence(BAT_X, BAT_W, BAT_L, 0) + _fence(ESC_X, ESC_W, ESC_L, ESC_W - ESC_H)
    loads = along([(x, y, TUB_Z1) for x, y in LID_SCREWS], (0, 0, -1))
    loads += along([(x, LEDGE_SCREW_Y, TUB_Z0) for x in FRONT_SCREW_X], (0, 0, 1)) if white else \
        along([(x, FRONT_Y1, FRONT_SCREW_Z) for x in FRONT_SCREW_X], (0, -1, 0))
    for s in sides:
        loads += along([(s * (GUARD_X0 + GUARD_T), y, z) for y, z in GUARD_SCREWS[:2]], (-s, 0, 0))
    shell = soften(shell, loads, LOAD_REACH)
    # cuts: lid seat, shaft slots (motor drops in from the top), heat-set bores, tab notches
    shell -= _inside(LID_Z0)
    slot = span(IN_X - 1, TUB_HX + 1, AXLE_Y - SHAFT_SLOT_R, AXLE_Y + SHAFT_SLOT_R, 0, TUB_Z1 + 1)
    slot += rod("x", SHAFT_SLOT_R, (IN_X - 1, AXLE_Y, 0), WALL + 2)
    slots = both(slot)
    shell -= slots + bd.mirror(slots, bd.Plane.XZ)
    for x, y in LID_SCREWS:
        shell -= bore((x, y, LID_Z0), (0, 0, -1), INSERT_L + ROUND)
    for x in FRONT_SCREW_X:
        shell -= csk_hole(x) if white else bore((x, FRONT_Y0, FRONT_SCREW_Z), (0, -1, 0), INSERT_L + ROUND)
    for s in sides:
        for y, z in GUARD_SCREWS[:2]:
            shell -= bore((s * POD_R_X, y, z), (-s, 0, 0), INSERT_L + ROUND)
    if not white:
        shell -= both(span(TAB_X - TAB_W / 2 - CLEAR, TAB_X + TAB_W / 2 + CLEAR, IN_Y - 1, TUB_HY + 1, LID_Z0, TUB_Z1 + 1))
    return shell.solid()


# ------------------------------------------------------------------------------------------------------------ lid
def _pad(x, y, w, l, z):
    """Hollow rectangular hold-down pad from the lid underside to height z."""
    outer = span(x - w / 2, x + w / 2, y - l / 2, y + l / 2, z, LID_Z0 + 0.5)
    inner = span(x - w / 2 + PAD_WALL, x + w / 2 - PAD_WALL, y - l / 2 + PAD_WALL, y + l / 2 - PAD_WALL, z - 1, LID_Z0)
    return outer - inner


def _slot(grow=0.0):
    """Opening over the switch slider, from below the lid to above it."""
    return span(SLOT_X[0] - grow, SLOT_X[1] + grow, SLOT_Y[0] - grow, SLOT_Y[1] + grow, LID_Z0 - 1, TUB_Z1 + 1)


def picture(root=True, white=False):
    """Colour panel printed into the top of the lid, sunk one layer into it so both colours fuse."""
    if white:
        p = span(-W_PIC_HX, W_PIC_HX, W_PIC_Y0, W_PIC_Y1, TUB_Z1 - PIC_T - (LAYER if root else 0), TUB_Z1)
        for x, y in LID_SCREWS:                       # open notches, so no thin tongue is left outside a screw
            r = HEAD_R + W_PIC_CLEAR
            p -= rod("z", r, (x, y, LID_Z0), LID_T + 1)
            p -= span(*sorted((x, x + math.copysign(r, x))) if x else (x - r, x + r), y - r, y + r, LID_Z0, TUB_Z1 + 1)
        p -= _slot(W_PIC_CLEAR)
        seams = {round(x, 3) for x, _ in LID_SCREWS if x}      # a notch's arc runs smoothly into its straight side there
        return p.fillet(ROUND - END_STEP, [e for e in p.edges().filter_by(bd.Axis.Z) if round(e.center().X, 3) not in seams])
    return span(-PIC_HX, PIC_HX, PIC_Y0, PIC_Y1, TUB_Z1 - PIC_T - (LAYER if root else 0), TUB_Z1)


def lid(white=False):
    plate = span(-LID_HX, LID_HX, -LID_HY, LID_HY, LID_Z0, TUB_Z1)
    plate = plate.fillet(LID_CORNER_R, plate.edges().filter_by(bd.Axis.Z))
    plate = plate.fillet(LID_EDGE_R, plate.edges().group_by(bd.Axis.Z)[0])
    y1 = FRONT_Y0 + TAB_OVER - 3 * CLEAR
    tab = span(TAB_X - TAB_W / 2, TAB_X + TAB_W / 2, LID_HY - 1, y1, LID_Z0, TUB_Z1)
    if white:
        plate -= span(-W_VENT_HX, W_VENT_HX, *W_VENT_Y, LID_Z0 - 1, TUB_Z1 + 1)
    else:
        plate += both(tab)
    hy = SHAFT_SLOT_R - CLEAR
    corner = _pad(MOTOR_X, AXLE_Y, MOTOR_PAD_W, MOTOR_PAD_L, MOTOR_HZ + FIT)
    corner += span(LID_HX - PAD_WALL, TUB_HX, AXLE_Y - hy, AXLE_Y + hy, LID_Z0, TUB_Z1)
    corner += span(IN_X + CLEAR, TUB_HX, AXLE_Y - hy, AXLE_Y + hy, TONGUE_Z, TUB_Z1)
    quad = both(corner)
    plate += quad + bd.mirror(quad, bd.Plane.XZ)
    plate += _pad(BAT_X, 0, BAT_PAD_W, PAD_L, IN_Z + BAT_H + 1.5 * FIT)
    plate += _pad(ESC_X, 0, BAT_PAD_W, PAD_L, IN_Z + ESC_H + 1.5 * FIT)
    plate -= picture(False, white)
    plate -= _slot()
    for x, y in LID_SCREWS:
        plate -= rod("z", SCREW_R, (x, y, LID_Z0 - 1), LID_T + 2)
    return soften(plate, along([(x, y, TUB_Z1) for x, y in LID_SCREWS], (0, 0, -1)), LOAD_REACH)


# ---------------------------------------------------------------------------------------------------------- front


def _lug():
    """Lug on the right prong that carries the front end of the side guard, its roots rounded into the prong side."""
    reach, y0 = GUARD_X0 - PRONG_OUT, FRONT_SIDE_Y + PRONG_OUT - TUB_HX
    lug = prism_z([(PRONG_OUT - 1, y0 - 1), (GUARD_X0, y0 + reach), (GUARD_X0, LUG_Y1), (PRONG_OUT - 1, LUG_Y1)], *LUG)
    prong = span(PRONG_OUT - WALL, PRONG_OUT, y0, PRONG_Y - NOSE_BACK, FRONT_Z0, TUB_Z1)
    y, z = GUARD_SCREWS[2]
    return soften(prong + lug, along([(GUARD_X0, y, z)], (-1, 0, 0)), 2 * LOAD_REACH)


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
    """Front of the AWS 66 build: one full-width wedge with the name on its face, screwed on from below."""
    half = prism_z([(0, FRONT_Y0), (TUB_HX, FRONT_Y0), (TUB_HX, FRONT_SIDE_Y), (PRONG_OUT, FRONT_SIDE_Y + PRONG_OUT - TUB_HX),
                    (PRONG_OUT, NAME_RAMP[-1][0]), (0, NAME_RAMP[-1][0])], FRONT_Z0, TUB_Z1)
    side = prism_x([(FRONT_Y0 - 1, FRONT_Z0), (FRONT_Y0 - 1, TUB_Z1), *NAME_RAMP, (NAME_RAMP[-1][0], FRONT_Z0)], -1, GUARD_X0)
    half = (half & side) - rounded(_front_pocket(NAME_RAMP))
    half += _lug() & side & span(PRONG_OUT - 1, GUARD_X0, FRONT_Y0, LUG_Y1 + ROUND, FRONT_Z0, TUB_Z1)
    whole = both(half)
    seat = span(-LEDGE_HX - CLEAR, LEDGE_HX + CLEAR, FRONT_Y0 - 1, LEDGE_Y1 + CLEAR, FRONT_Z0 - 1, LEDGE_Z1)
    whole -= seat.fillet(ROUND, seat.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[-1].sort_by(bd.Axis.Y)[-1:])
    for x in FRONT_SCREW_X:
        whole -= bore((x, LEDGE_SCREW_Y, LEDGE_Z1), (0, 0, 1), INSERT_L + ROUND)
    y, z = GUARD_SCREWS[2]
    for s in (1, -1):
        whole -= bore((s * GUARD_X0, y, z), (-s, 0, 0), INSERT_L + ROUND)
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
    letters = bd.extrude(bd.Sketch() + ink, -NAME_T - (LAYER / 2 if root else 0))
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
    half -= _lip_cut(BORE_R, INSERT_L + ROUND)
    half -= span(TAB_X - TAB_W / 2 - CLEAR, TAB_X + TAB_W / 2 + CLEAR, FRONT_Y0 - 1, FRONT_Y0 + TAB_OVER - 2 * CLEAR,
                 LID_Z0 - CLEAR / 2, z1 + 1)
    whole = both(half) + (_lug() & prism_x(side, PRONG_OUT - 1, GUARD_X0))
    for x in FRONT_SCREW_X:
        whole -= rod("y", SCREW_R, (x, FRONT_Y0 - 1, FRONT_SCREW_Z), BLOCK_T + 2)
    gy, gz = GUARD_SCREWS[2]
    (ly, lz), (dy, dz) = lip_screw()
    cx = PRONG_IN + (PRONG_W - NOSE_IN) / 2
    loads = along([(s * (cx + d), ly, lz) for s in (-1, 1) for d in (-LIP_SCREW_DX, LIP_SCREW_DX)], (0, dy, dz))
    loads += along([(x, FRONT_Y1, FRONT_SCREW_Z) for x in FRONT_SCREW_X], (0, -1, 0))
    whole = soften(whole, loads, LOAD_REACH)
    return (whole - bore((GUARD_X0, gy, gz), (-1, 0, 0), INSERT_L + ROUND)).solid()


def lip_screw():
    """(y, z) of the lip screws on the ramp face and the unit (y, z) direction into the prong."""
    (y0, z0), (y1, z1) = RAMP[1], RAMP[2]
    n = ((y1 - y0) ** 2 + (z1 - z0) ** 2) ** 0.5
    return (y0 + LIP_SCREW_F * (y1 - y0), z0 + LIP_SCREW_F * (z1 - z0)), ((z1 - z0) / n, -(y1 - y0) / n)


def _lip_bar():
    """Solid bar across the prong cavity, square to the ramp, that takes both lip inserts."""
    (y, z), (dy, dz) = lip_screw()
    pl = bd.Plane(origin=(PRONG_IN + PRONG_W / 2, y, z), x_dir=(1, 0, 0), z_dir=(0, dy, dz))
    return pl * bd.Box(2 * PRONG_W, LIP_BAR, INSERT_L + 1 + SHELL, align=UP)


def _lip_cut(r, depth, through=False):
    """Two holes along the lip screw axes of the right prong, `depth` below the ramp face, blind or through."""
    (y, z), d = lip_screw()
    cx = PRONG_IN + (PRONG_W - NOSE_IN) / 2
    ats = [(x, y, z) for x in (cx - LIP_SCREW_DX, cx + LIP_SCREW_DX)]
    if through:
        return [bd.Plane(origin=at, z_dir=(0, *d)) * bd.Cylinder(r, 2 * depth) for at in ats]
    return [bore(at, (0, *d), depth, r) for at in ats]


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
    strip = bd.Pos(x, 0, 0) * bd.extrude(face, LIP_W, dir=(1, 0, 0)) - _lip_cut(SCREW_R, 2 * SHELL, through=True)
    return strip if side > 0 else bd.mirror(strip, bd.Plane.YZ)


def side_guard():
    b = prism_x(GUARD_YZ, GUARD_X0, GUARD_X0 + GUARD_T)
    for y, z in GUARD_SCREWS:
        b -= rod("x", SCREW_R, (GUARD_X0 - 1, y, z), GUARD_T + 2)
        b -= rod("x", HEAD_R + HEAD_CLEAR, (GUARD_X0 + GUARD_T - HEAD_H, y, z), HEAD_H + 1)
    return b


def guard_white(side):
    """Clear sheet guard of the AWS 66 build: one flat outline with three screw holes."""
    b = prism_x(W_GUARD_YZ, GUARD_X0, GUARD_X0 + W_GUARD_T) - [rod("x", SCREW_R, (GUARD_X0 - 1, y, z), GUARD_T + 2) for y, z in GUARD_SCREWS]
    return b if side > 0 else bd.mirror(b, bd.Plane.YZ)


# ---------------------------------------------------------------------------------------------------------- wheel
def wheel(side):
    """Gear-tread wheel in its axle frame, outer face towards +X (right) or -X (left); D bore on the motor shaft."""
    w = rod("x", WHEEL_R, (-WHEEL_W / 2, 0, 0), WHEEL_W)
    groove = bd.Pos(0, 0, WHEEL_R) * bd.Box(WHEEL_W + 2, WHEEL_R * math.pi / TREAD_N, 2 * TREAD_D)
    grooves = [bd.Rot(360 / TREAD_N * i, 0, 0) * groove for i in range(TREAD_N)]
    w -= grooves
    ring = rod("x", RIM_R, (WHEEL_W / 2 - WINDOW_DEPTH, 0, 0), WINDOW_DEPTH + 1) \
        - rod("x", HUB_R, (WHEEL_W / 2 - WINDOW_DEPTH - 1, 0, 0), WINDOW_DEPTH + 2)
    for i in range(SPOKES):
        ring -= bd.Rot(360 / SPOKES * i, 0, 0) * span(-WHEEL_W, WHEEL_W, -SPOKE_W / 2, SPOKE_W / 2, 0, WHEEL_R)
    w -= ring
    sr = MOTOR_SHAFT["dia"] / 2 + SHAFT_GAP
    depth = MOTOR_X + MOTOR_SHAFT["at"][0] + MOTOR_SHAFT["len"] - (WHEEL_X - WHEEL_W / 2) + 2 * CLEAR
    bore = rod("x", sr, (-WHEEL_W / 2 - 1, 0, 0), depth + 1) & span(-WHEEL_W, WHEEL_W, -BORE_HALF, BORE_HALF, -BORE_HALF,
                                                                    BORE_FLAT)
    w -= bore
    return w if side > 0 else bd.mirror(w, bd.Plane.YZ)


PARTS = {
    "tub": tub, "lid": lid, "picture": picture, "wedgelets": wedgelets, "nameplate_wedgelet": nameplate_wedgelet, "side_guard": side_guard,
    "tub_white": lambda: tub(True), "lid_white": lambda: lid(True), "picture_white": lambda: picture(white=True), "name": name,
    "guard_white_r": lambda: guard_white(1), "guard_white_l": lambda: guard_white(-1),
    "lip_r": lambda: lip(1), "lip_l": lambda: lip(-1),
    "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1),
}
