"""Every made part of Pantherk II as a build123d solid in world coordinates (wheels in their own axle frame)."""
import math

import build123d as bd

from .params import *  # noqa: F401,F403

UP = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


def span(x0, x1, y0, y1, z0, z1):
    """Axis-aligned box between two corners."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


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


def _inside_corner(solid, edge, probe=0.2):
    """True for a straight edge along X, Y or Z with material in three of the four quadrants around it."""
    if edge.geom_type != bd.GeomType.LINE:
        return False
    axes = [bd.Vector(1, 0, 0), bd.Vector(0, 1, 0), bd.Vector(0, 0, 1)]
    along = edge % 0.5
    across = [a for a in axes if abs(a.dot(along)) < 0.5]
    if len(across) != 2 or max(abs(a.dot(along)) for a in axes) < 1 - probe / 100:
        return False
    mid, (u, v) = edge @ 0.5, across
    return sum(solid.is_inside(mid + u * (a * probe) + v * (b * probe)) for a in (-1, 1) for b in (-1, 1)) == 3


def soften(part, points, reach, r=ROUND):
    """Fillet the inside corners within `reach` of a load point, edge by edge, skipping corners OCC refuses."""
    solid, targets, seen, again = part.solid(), [bd.Vertex(*p) for p in points], set(), True
    while again:
        again = False
        for e in solid.edges():
            key = tuple(round(v, 1) for v in e @ 0.5)
            if key in seen:
                continue
            seen.add(key)
            if min(e.distance_to(t) for t in targets) > reach or not _inside_corner(solid, e):
                continue
            try:
                new = solid.fillet(r, [e])
            except Exception:  # noqa: BLE001 - OCC refuses some corners
                continue
            if new.is_valid and len(new.solids()) == 1:
                solid, again = new.solid(), True
                break
    return solid


def along(points, direction, length=6):
    """Load points every 1 mm down each screw."""
    return [tuple(c + d * i for c, d in zip(p, direction)) for p in points for i in range(length + 1)]


def both(solid):
    """The solid and its mirror image across the centre plane."""
    return solid + bd.mirror(solid, bd.Plane.YZ)


# ------------------------------------------------------------------------------------------------------------ tub
def _lid_boss(x, y):
    """Insert boss hanging off the nearest wall, with a 45 degree underside so it prints without support."""
    top, body = LID_Z0, INSERT_L + 1.0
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
                  IN_X - 1, x_out - INSERT_L - WALL)
    return body, cav


def _fence(x, w, l, gap):
    """Low ring round a floor-mounted board or pack; `gap` clears the ends where leads leave."""
    hx, hy = w / 2 + 2 * FIT, l / 2 + 2 * FIT
    ring = span(x - hx - FENCE_T, x + hx + FENCE_T, -hy - FENCE_T, hy + FENCE_T, IN_Z, IN_Z + FENCE_H)
    ring -= span(x - hx, x + hx, -hy, hy, IN_Z - 1, IN_Z + FENCE_H + 1)
    if gap:
        ring -= span(x - gap / 2, x + gap / 2, -hy - 2, hy + 2, IN_Z - 1, IN_Z + FENCE_H + 1)
    return ring


def tub():
    shell = span(-TUB_HX, TUB_HX, -TUB_HY, TUB_HY, TUB_Z0, TUB_Z1)
    cavity = span(-IN_X, IN_X, -IN_Y, IN_Y, IN_Z, TUB_Z1 + WALL)
    shell -= cavity.fillet(ROUND, cavity.edges().filter_by(bd.Axis.Z) + cavity.edges().group_by(bd.Axis.Z)[0])
    pod_r, cav_r = _pod(POD_R_X)
    pod_l, cav_l = _pod(POD_L_X)
    shell += pod_r + bd.mirror(pod_l, bd.Plane.YZ)
    shell -= cav_r + bd.mirror(cav_l, bd.Plane.YZ)
    quarter = both(_cradle())
    shell += quarter + bd.mirror(quarter, bd.Plane.XZ)
    for x, y in LID_SCREWS:
        shell += _lid_boss(x, y)
    boss_in = FRONT_Y0 - INSERT_L - GUARD_T + 1
    for x in FRONT_SCREW_X:
        shell += rod("y", BOSS_R, (x, boss_in, FRONT_SCREW_Z), IN_Y - boss_in + 1)
    # switch tray on the left wall: floor, ends and inner cheek; the lid closes it
    sx0, sx1 = SW_X - SW_W / 2 - FIT, SW_X + SW_W / 2 + FIT
    sy0, sy1 = SW_Y - SW_L / 2 - FIT, SW_Y + SW_L / 2 + FIT
    tray_top, seat = LID_Z0, SW_Z - SW_H / 2
    prof = [(-IN_X, tray_top), (sx1 + RIB, tray_top), (sx1 + RIB, seat - RIB),
            (-IN_X, seat - RIB - (sx1 + RIB + IN_X))]
    tray = prism_y(prof, sy0 - RIB, sy1 + RIB)
    tray -= span(sx0, sx1, sy0, sy1, seat, tray_top + 1)
    tray -= span(-IN_X, sx1, sy0 + RIB, sy1 - RIB, TUB_Z0, seat + 1)   # open under the tags for the wires
    tray -= span(-IN_X, sx1 + RIB + 1, sy0 + RIB, sy1 - RIB, TUB_Z0, seat)
    shell += tray
    shell += _fence(BAT_X, BAT_W, BAT_L, 0) + _fence(ESC_X, ESC_W, ESC_L, ESC_W - ESC_H)
    # cuts: shaft slots (motor drops in from the top), heat-set bores, tab notches
    slot = span(IN_X - 1, TUB_HX + 1, AXLE_Y - SHAFT_SLOT_R, AXLE_Y + SHAFT_SLOT_R, 0, TUB_Z1 + 1)
    slot += rod("x", SHAFT_SLOT_R, (IN_X - 1, AXLE_Y, 0), WALL + 2)
    slots = both(slot)
    shell -= slots + bd.mirror(slots, bd.Plane.XZ)
    for x, y in LID_SCREWS:
        shell -= rod("z", BORE_R, (x, y, LID_Z0), -(INSERT_L + ROUND))
    for x in FRONT_SCREW_X:
        shell -= rod("y", BORE_R, (x, FRONT_Y0, FRONT_SCREW_Z), -(INSERT_L + ROUND))
    for y, z in GUARD_SCREWS[:2]:
        shell -= rod("x", BORE_R, (POD_R_X, y, z), -(INSERT_L + 1.5 * ROUND))
    shell -= both(span(TAB_X - TAB_W / 2 - CLEAR, TAB_X + TAB_W / 2 + CLEAR, IN_Y - 1, TUB_HY + 1, LID_Z0, TUB_Z1 + 1))
    loads = along([(x, y, TUB_Z1) for x, y in LID_SCREWS], (0, 0, -1))
    loads += along([(x, FRONT_Y1, FRONT_SCREW_Z) for x in FRONT_SCREW_X], (0, -1, 0))
    loads += along([(GUARD_X0 + GUARD_T, y, z) for y, z in GUARD_SCREWS[:2]], (-1, 0, 0))
    return soften(shell, loads, LOAD_REACH)


# ------------------------------------------------------------------------------------------------------------ lid
def _pad(x, y, w, l, z):
    """Hollow rectangular hold-down pad from the lid underside to height z."""
    outer = span(x - w / 2, x + w / 2, y - l / 2, y + l / 2, z, LID_Z0 + 0.5)
    inner = span(x - w / 2 + PAD_WALL, x + w / 2 - PAD_WALL, y - l / 2 + PAD_WALL, y + l / 2 - PAD_WALL, z - 1, LID_Z0)
    return outer - inner


def picture(root=True):
    """Colour panel with sloped edges (no sharp corner in the lid pocket). The panel print has a root that sinks
    slightly into the lid so both colours fuse."""
    face = bd.Plane.XY.offset(TUB_Z1) * bd.Rectangle(2 * PIC_HX, PIC_Y1 - PIC_Y0)
    face = bd.Pos(0, (PIC_Y0 + PIC_Y1) / 2, 0) * face
    panel = bd.extrude(face, PIC_T, dir=(0, 0, -1), taper=PIC_SLOPE)
    if root:
        inset = PIC_T * math.tan(math.radians(PIC_SLOPE)) + 1
        panel += span(-PIC_HX + inset, PIC_HX - inset, PIC_Y0 + inset, PIC_Y1 - inset, TUB_Z1 - PIC_T - HEAD_CLEAR, TUB_Z1)
    return panel


def lid():
    plate = span(-LID_HX, LID_HX, -LID_HY, LID_HY, LID_Z0, TUB_Z1)
    plate = plate.fillet(LID_CORNER_R, plate.edges().filter_by(bd.Axis.Z))
    plate = plate.chamfer(LID_CHAMFER, None, plate.edges().group_by(bd.Axis.Z)[0])
    y1 = FRONT_Y0 + TAB_OVER - 3 * CLEAR
    tab = span(TAB_X - TAB_W / 2, TAB_X + TAB_W / 2, LID_HY - 1, y1, LID_Z0, TUB_Z1)
    plate += both(tab)
    hy = SHAFT_SLOT_R - CLEAR
    corner = _pad(MOTOR_X, AXLE_Y, MOTOR_PAD_W, MOTOR_PAD_L, MOTOR_HZ + FIT)
    corner += span(LID_HX - PAD_WALL, TUB_HX, AXLE_Y - hy, AXLE_Y + hy, LID_Z0, TUB_Z1)
    corner += span(IN_X + CLEAR, TUB_HX, AXLE_Y - hy, AXLE_Y + hy, TONGUE_Z, TUB_Z1)
    quad = both(corner)
    plate += quad + bd.mirror(quad, bd.Plane.XZ)
    plate += _pad(BAT_X, 0, BAT_PAD_W, PAD_L, IN_Z + BAT_H + 1.5 * FIT)
    plate += _pad(ESC_X, 0, BAT_PAD_W, PAD_L, IN_Z + ESC_H + 1.5 * FIT)
    plate -= picture(root=False)
    plate -= span(*SLOT_X, *SLOT_Y, LID_Z0 - 1, TUB_Z1 + 1)
    for x, y in LID_SCREWS:
        plate -= rod("z", SCREW_R, (x, y, LID_Z0 - 1), LID_T + 2)
    return soften(plate, along([(x, y, TUB_Z1) for x, y in LID_SCREWS], (0, 0, -1)), LOAD_REACH)


# ---------------------------------------------------------------------------------------------------------- front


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
    # hollow prong, open at the back where the tub closes it; prints standing on its back face
    ramp = [(y - SHELL, z - SHELL) for y, z in RAMP[:-1]]
    zc = z0 + SHELL
    ramp = [p for p in ramp if zc < p[1] < CAV_Z1]
    (yt, zt), (yu, zu) = RAMP[0], RAMP[1]
    ramp.insert(0, (yt - SHELL + (zt - SHELL - CAV_Z1) * (yu - yt) / (zt - zu), CAV_Z1))
    (ya, za), (yb, zb) = ramp[-1], (RAMP[-1][0] - SHELL, RAMP[-1][1] - SHELL)
    y_end = ya + (za - zc) * (yb - ya) / (za - zb)
    cav = prism_x([(FRONT_Y0 - 1, zc), (FRONT_Y0 - 1, CAV_Z1), *ramp, (y_end, zc)], PRONG_IN + SHELL, hx - SHELL)
    cav -= _lip_cut(BOSS_R, -1, INSERT_L + 1 + SHELL)
    half -= cav
    half -= _lip_cut(BORE_R, -1, INSERT_L + 2)
    half -= span(TAB_X - TAB_W / 2 - CLEAR, TAB_X + TAB_W / 2 + CLEAR, FRONT_Y0 - 1, FRONT_Y0 + TAB_OVER - 2 * CLEAR,
                 LID_Z0 - CLEAR / 2, z1 + 1)
    whole = both(half)
    for x in FRONT_SCREW_X:
        whole -= rod("y", SCREW_R, (x, FRONT_Y0 - 1, FRONT_SCREW_Z), BLOCK_T + 2)
        whole -= rod("y", HEAD_R + HEAD_CLEAR, (x, FRONT_Y1 - HEAD_H, FRONT_SCREW_Z), HEAD_H + 1)
    # lug on the right prong that carries the front end of the side guard
    reach = GUARD_X0 - PRONG_OUT
    y_flare = FRONT_SIDE_Y + flare
    lug = prism_z([(PRONG_OUT - 1, y_flare - 1), (GUARD_X0, y_flare + reach), (GUARD_X0, LUG_Y1), (PRONG_OUT - 1, LUG_Y1)],
                  *LUG)
    whole += lug & prism_x(side, PRONG_OUT - 1, GUARD_X0)
    gy, gz = GUARD_SCREWS[2]
    whole -= rod("x", BORE_R, (GUARD_X0, gy, gz), -(INSERT_L + 1.5 * ROUND))
    (ly, lz), (dy, dz) = lip_screw()
    cx = PRONG_IN + (PRONG_W - NOSE_IN) / 2
    loads = along([(s * (cx + d), ly, lz) for s in (-1, 1) for d in (-LIP_SCREW_DX, LIP_SCREW_DX)], (0, dy, dz))
    loads += along([(x, FRONT_Y1, FRONT_SCREW_Z) for x in FRONT_SCREW_X], (0, -1, 0))
    loads += along([(GUARD_X0 + GUARD_T, gy, gz)], (-1, 0, 0))
    return soften(whole, loads, LOAD_REACH)


def lip_screw():
    """(y, z) of the lip screws on the ramp face and the unit (y, z) direction into the prong."""
    (y0, z0), (y1, z1) = RAMP[1], RAMP[2]
    n = ((y1 - y0) ** 2 + (z1 - z0) ** 2) ** 0.5
    return (y0 + LIP_SCREW_F * (y1 - y0), z0 + LIP_SCREW_F * (z1 - z0)), ((z1 - z0) / n, -(y1 - y0) / n)


def _lip_cut(r, start, length):
    """Two cylinders along the lip screw axes of the right prong, from `start` below the ramp face."""
    (y, z), (dy, dz) = lip_screw()
    cx = PRONG_IN + (PRONG_W - NOSE_IN) / 2
    out = None
    for x in (cx - LIP_SCREW_DX, cx + LIP_SCREW_DX):
        pl = bd.Plane(origin=(x, y + start * dy, z + start * dz), z_dir=(0, dy, dz))
        c = pl * bd.Cylinder(r, length, align=UP)
        out = c if out is None else out + c
    return out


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
    strip = bd.Pos(x, 0, 0) * bd.extrude(face, LIP_W, dir=(1, 0, 0)) - _lip_cut(SCREW_R, -2, 2 * SHELL)
    return strip if side > 0 else bd.mirror(strip, bd.Plane.YZ)


def side_guard():
    b = prism_x(GUARD_YZ, GUARD_X0, GUARD_X0 + GUARD_T)
    for y, z in GUARD_SCREWS:
        b -= rod("x", SCREW_R, (GUARD_X0 - 1, y, z), GUARD_T + 2)
        b -= rod("x", HEAD_R + HEAD_CLEAR, (GUARD_X0 + GUARD_T - HEAD_H, y, z), HEAD_H + 1)
    return b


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
    "tub": tub, "lid": lid, "picture": picture, "wedgelets": wedgelets, "side_guard": side_guard,
    "lip_r": lambda: lip(1), "lip_l": lambda: lip(-1),
    "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1),
}
