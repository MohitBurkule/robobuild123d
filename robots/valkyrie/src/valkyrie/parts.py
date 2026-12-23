"""Every made part, built in world coordinates (robot at rest)."""
import math

import build123d as bd

from . import params as P
from .screws import drill, table, tool


def cbox(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def cyl_x(r, x0, x1, y, z):
    x0, x1 = sorted((x0, x1))
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def prism(pts, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*pts, close=True)), z1 - z0)


def side_plate(pts, x0, x1):
    """(y, z) outline extruded along x between x0 and x1."""
    x0, x1 = sorted((x0, x1))
    f = bd.make_face(bd.Plane.YZ * bd.Polyline(*pts, close=True))
    return bd.Pos(x0, 0, 0) * bd.extrude(f, x1 - x0, dir=(1, 0, 0))


def plan(inset, front_y):
    """Body plan outline, inset from the shell's outer face, open end at front_y."""
    dx, dy = P.HALF_W - P.CHAMFER_X, P.CHAMFER_Y - P.REAR_Y
    n = math.hypot(dx, dy)
    w = P.HALF_W - inset
    # chamfer line offset inwards by `inset`: solve it at x = w and at y = rear
    def y_at(x):
        return P.CHAMFER_Y + (x - P.HALF_W) * dy / dx + inset * n / dx
    ry = P.REAR_Y + inset
    cx = P.HALF_W + (ry - P.CHAMFER_Y - inset * n / dx) * dx / dy
    return [(w, front_y), (w, y_at(w)), (cx, ry), (-cx, ry), (-w, y_at(w)), (-w, front_y)]


def round_corners(pts, idx, r):
    """Polyline -> closed face with corners `idx` rounded."""
    f = bd.make_face(bd.Polyline(*pts, close=True))
    vs = [v for v in f.vertices() if any(math.hypot(v.X - pts[i][0], v.Y - pts[i][1]) < 1e-6 for i in idx)]
    return bd.fillet(vs, r)


def rounded_plan(inset, front_y, r):
    return round_corners(plan(inset, front_y), (1, 2, 3, 4), r)


def shell():
    y1 = P.FRONT_BOT_Y + 1
    outer = rounded_plan(0, y1, P.SHELL_BEND + P.SHELL_T)
    inner = rounded_plan(P.SHELL_T, y1, P.SHELL_BEND)
    s = bd.Pos(0, 0, P.SHELL_BOT) * bd.extrude(outer - inner, P.SHELL_TOP - P.SHELL_BOT)
    big = 2 * P.HALF_W
    s -= side_plate([(P.FRONT_TOP_Y, P.SHELL_TOP + 1), (P.FRONT_TOP_Y, P.SHELL_TOP), (P.FRONT_BOT_Y, P.SHELL_BOT),
                     (P.FRONT_BOT_Y, P.SHELL_BOT - 1), (y1 + 1, P.SHELL_BOT - 1), (y1 + 1, P.SHELL_TOP + 1)], -big, big)
    # the wall steps up over the armour foot's fold
    s -= cbox(-big, big, P.ARM_Y0 - 1, y1 + 1, P.SHELL_BOT - 1, P.FOOT_Z + P.ARM_T + P.ARM_BEND + 0.1)
    return drill(s, "shell")


def lid():
    w = P.HALF_W - P.SHELL_T - 2 * P.FIT
    top = bd.Pos(0, 0, P.LID_BOT) * bd.extrude(rounded_plan(P.HALF_W - w, P.LID_FOLD_Y, P.SHELL_BEND - 2 * P.FIT), P.LID_T)
    # folded front: quarter bend about an x axis below the lid, then the sloped face
    a = P.rad(P.LID_FOLD_DEG)
    ri, ro = P.LID_BEND, P.LID_BEND + P.LID_T
    cy, cz = P.LID_FOLD_Y, P.LID_BOT - ri
    hw = P.LID_FACE_HALF_W
    bend = cyl_x(ro, -hw, hw, cy, cz) - cyl_x(ri, -hw - 1, hw + 1, cy, cz)
    wedge = [(cy, cz)] + [(cy + 9 * math.sin(a * k / 4), cz + 9 * math.cos(a * k / 4)) for k in range(5)]
    bend &= side_plate(wedge, -hw, hw)
    def at(r, d):  # point on the sloped face: radius r from the bend centre, d down the slope
        return (cy + r * math.sin(a) + d * math.cos(a), cz + r * math.cos(a) - d * math.sin(a))
    face = side_plate([at(ri, 0), at(ro, 0), at(ro, P.LID_FACE_L), at(ri, P.LID_FACE_L)], -hw, hw)
    s = top + bend + face
    for sx in (1, -1):
        s -= cbox(sx * (P.BULK_X + 0.1), sx * (P.HALF_W + 1), P.NOTCH_Y0, P.NOTCH_Y1, P.LID_BOT - 1, P.LID_TOP + 1)
    return drill(s, "lid")


def clip():
    """Bent aluminium strip: base on the tray shelf, two tabs leaning back over the lid's folded face."""
    a = P.rad(P.LID_FOLD_DEG)
    ri, ro = P.LID_BEND, P.LID_BEND + P.LID_T
    cy, cz = P.LID_FOLD_Y, P.LID_BOT - ri
    t = P.CLIP_T
    u, n = (-math.cos(a), math.sin(a)), (math.sin(a), math.cos(a))   # up the slope, outward normal
    p0 = (cy + (ro + 0.05) * n[0], cz + (ro + 0.05) * n[1])            # on the tab's inner face line
    zb = P.CLIP_SHELF_Z
    # inner bend: tangent to the tab's front face and the base's top face
    rb = P.CLIP_BEND
    f0 = (p0[0] + t * n[0], p0[1] + t * n[1])
    zc = zb + t + rb
    k = (zc - f0[1] - rb * n[1]) / u[1]
    c = (f0[0] + rb * n[0] + k * u[0], zc)
    ytan = c[0]
    top = (P.CLIP_TAB_TOP - p0[1]) / u[1]
    def on(base, d):
        return (base[0] + d * u[0], base[1] + d * u[1])
    foot = (c[0] - (rb + t) * n[0], c[1] - (rb + t) * n[1])
    d_foot = (foot[0] - p0[0]) * u[0] + (foot[1] - p0[1]) * u[1]
    hw = P.CLIP_X1
    tab = side_plate([on(p0, d_foot), on(f0, d_foot), on(f0, top), on(p0, top)], -hw, hw)
    ring = cyl_x(rb + t, -hw, hw, *c) - cyl_x(rb, -hw - 1, hw + 1, *c)
    # wedge from straight down (base) round to the tab direction
    w = [c]
    for i in range(6):
        g = a * i / 5
        w.append((c[0] - 9 * math.sin(g), c[1] - 9 * math.cos(g)))
    ring &= side_plate(w, -hw, hw)
    base = cbox(-hw, hw, ytan, P.TRAY_FRONT_Y - 0.3, zb, zb + t)
    s = base + ring + tab
    # between the tabs only the flat strip stays, set clear of the bends
    s -= cbox(-P.CLIP_X0, P.CLIP_X0, 0, ytan + 0.4, zb - 1, P.CLIP_TAB_TOP + 1)
    return drill(s, "clip")


def block(s, pid):
    top = P.SHELL_TOP - 0.6
    bot = P.FOOT_Z + P.ARM_T + 0.05
    prof = [(P.EAR_Y0, bot), (P.EAR_Y0, 2.0), (P.EAR_Y0 + 7.5, top), (P.FRONT_TOP_Y - 0.5, top), (P.FRONT_BOT_Y - 0.6, bot)]
    b = side_plate(prof, s * P.BLOCK_X0, s * P.BLOCK_X1)
    b -= cbox(s * 40, s * 60, 0, P.ARM_Y0 - 0.5, bot - 1, P.FLOOR_Z + 0.05)    # sits on the tray floor behind the foot
    b -= cyl_x(P.ROD_CATCH_R, s * 40, s * 60, P.AXIS_Y, P.AXIS_Z)
    return drill(b, pid)


def armour(s, pid):
    x0, x1 = s * P.HALF_W, s * (P.HALF_W + P.ARM_T)
    ri, t = P.ARM_BEND, P.ARM_T
    zb = P.FOOT_Z
    zc = zb + t + ri
    lean = (P.FRONT_BOT_Y - P.FRONT_TOP_Y) / (P.SHELL_TOP - P.SHELL_BOT)
    yf = lambda z: P.FRONT_TOP_Y + (P.SHELL_TOP - z) * lean + 0.6
    plate = side_plate([(P.ARM_Y0, zc), (P.ARM_Y0 - 0.0, 1.0), (P.ARM_Y0 + 1.2, P.SHELL_TOP - 0.8),
                        (yf(P.SHELL_TOP - 0.8), P.SHELL_TOP - 0.8), (yf(zc), zc)], x0, x1)
    cx = s * (P.HALF_W - ri)
    ring = bd.Pos(cx, 0, zc) * bd.Rot(90, 0, 0) * (bd.Cylinder(ri + t, 200) - bd.Cylinder(ri, 201))
    ring &= cbox(cx, s * (P.HALF_W + t + 1), P.ARM_Y0, yf(zc), zb - 1, zc)
    y0, y1 = P.ARM_Y0, yf(zc)
    fx = s * P.FOOT_X
    foot = prism([(cx, y0), (cx, y1), (s * (P.FOOT_X + 3), y1 - 4.0), (fx, y1 - 7), (fx, y0 + 6), (s * (P.FOOT_X + 6), y0)], zb, zb + t)
    return drill(plate + ring + foot, pid)


def to_drum_frame(solid):
    """World solid -> the drum's part frame (origin on the axis, y = window normal, z = tooth normal)."""
    return bd.Rot(-P.DRUM_POSE_DEG, 0, 0) * (bd.Pos(0, -P.AXIS_Y, -P.AXIS_Z) * solid)


def drill_rotor(solid, pid):
    """Screws are listed in world coordinates: turn each cutter into the drum frame."""
    for f in table().values():
        if pid in f["through"] or pid == f["thread"]:
            solid = solid - to_drum_frame(tool(f)[0])
    return solid


def drum():
    a, b, c = P.DRUM_A / 2, P.DRUM_B / 2, P.DRUM_CHAMFER
    L = P.DRUM_HALF_L
    d = side_plate([(a, b - c), (a - c, b), (c - a, b), (-a, b - c), (-a, c - b), (c - a, -b), (a - c, -b), (a, c - b)], -L, L)
    for s in (1, -1):
        for x in P.WINDOW_X:
            w = bd.Box(P.WINDOW_L, 40, P.WINDOW_B)
            d -= bd.Pos(s * x, 0, 0) * bd.fillet(w.edges().filter_by(bd.Axis.Y), P.WINDOW_R)
        d -= cyl_x(P.CAP_SPIGOT_R + 0.02, s * (L - P.CAP_SPIGOT_L - 1.5), s * (L + 1), 0, 0)
    d -= cyl_x(P.ROD_R + 0.25, -L, L, 0, 0)
    return drill_rotor(d, "drum")


def cap(s, pid):
    L = P.DRUM_HALF_L
    c = cyl_x(P.CAP_SPIGOT_R, s * (L - P.CAP_SPIGOT_L), s * L, 0, 0) + cyl_x(P.DRUM_A / 2, s * L, s * P.BELL_X, 0, 0)
    c -= cyl_x(P.ROD_R + 0.02, s * 10, s * 60, 0, 0)
    return drill_rotor(c, pid)


def rod():
    x = P.BLOCK_X1 - 0.1
    return cyl_x(P.ROD_R, -x, x, 0, 0)


def bay_half_y():
    return P.BAT["size"][1] / 2 + P.FIT + 0.05


def tray():
    z0, zf = P.SHELL_BOT, P.FLOOR_Z
    zt = P.LID_BOT - 0.1
    outline = rounded_plan(P.SHELL_T + P.FIT, P.TRAY_FRONT_Y, P.SHELL_BEND - P.FIT)
    t = bd.Pos(0, 0, z0) * bd.extrude(outline, P.FLOOR_T)
    env = bd.Pos(0, 0, z0) * bd.extrude(outline, 40)
    W = P.WALL
    wx0, wx1 = P.BULK_X, P.BULK_X + P.BULK_T
    wy0, wy1 = P.WHEEL_Y - P.WELL_R, P.WHEEL_Y + P.WELL_R
    chord = math.sqrt(P.WELL_R ** 2 - P.FLOOR_Z ** 2)
    bat, rx, we = P.BAT, P.RX, P.WESC
    g = P.FIT + 0.05
    low = zf + 3.0                                  # locator height
    add = []
    for s in (1, -1):
        add += [cbox(s * wx0, s * wx1, wy0 - W, wy1 + W, z0, zt),
                cbox(s * wx0, s * 60, wy0 - W, wy0, z0, zt), cbox(s * wx0, s * 60, wy1, wy1 + W, z0, zt)]
        # motor cradle: two ribs under the can, a stop behind it, locators for the white mount block
        xi = wx0 - 2 * P.MOTOR_HALF_L - g
        for dy in (-3.4, 3.4):
            add.append(cbox(s * xi, s * wx0, P.WHEEL_Y + dy - W / 2, P.WHEEL_Y + dy + W / 2, z0, -P.MOTOR_H / 2 - 0.1))
        add.append(cbox(s * xi, s * (xi - W), P.WHEEL_Y - 5, P.WHEEL_Y + 5, z0, -2.2))
        reach = P.MOUNT_HALF_Y + g
        for dy in (-1, 1):
            for x0 in (P.MOUNT_X0 - g - W, P.MOUNT_X1 + g):
                add.append(cbox(s * x0, s * (x0 + W), P.WHEEL_Y + dy * 5.4, P.WHEEL_Y + dy * (reach + W), z0, low))
            add.append(cbox(s * (P.MOUNT_X0 - g), s * (P.MOUNT_X1 + g), P.WHEEL_Y + dy * reach, P.WHEEL_Y + dy * (reach + W), z0, low))
        # rear corner post: lid screw from above, shell screw through the chamfer
        px, py = P.LID_POST
        (cx, cy), (nx, ny), depth = P.chamfer_frame(s)
        ang = math.degrees(math.atan2(ny, nx))
        add += [bd.Pos(s * px, py, (z0 + zt) / 2) * bd.Cylinder(3.3, zt - z0),
                bd.Pos(cx + nx * depth / 2, cy + ny * depth / 2, (z0 - 0.6) / 2) * bd.Rot(0, 0, ang) * bd.Box(depth, 6.6, -0.6 - z0)]
        # ear the cheek block bolts to
        add.append(cbox(s * P.EAR_X0, s * (P.BLOCK_X0 - 0.05), P.EAR_Y0, P.EAR_Y1, z0, 2.8))
        # clip shelf boss
        add.append(cbox(s * (P.CLIP_SCREW_X - 3.3), s * (P.CLIP_SCREW_X + 3.3), P.TRAY_WALL_Y, P.TRAY_FRONT_Y, z0, P.CLIP_SHELF_Z))
        # weapon ESC locators
        ex, ey = s * we["at"][0], we["at"][1]
        hy = we["size"][1] / 2 + g
        add += [cbox(ex - 6, ex + 6, ey - hy - W, ey - hy, z0, low), cbox(ex - 6, ex + 6, ey + hy, ey + hy + W, z0, low)]
        # low front wall under the lid's folded edge, open next to the ear for the phase leads
        add.append(cbox(0, s * 34, P.TRAY_WALL_Y, P.TRAY_WALL_Y + W, z0, P.CLIP_SHELF_Z))
    # battery bay, open in the middle for the lead; the pad drops in a notch of the front wall
    hx, hy = bat["size"][0] / 2 + g, bay_half_y()
    bx, by = bat["at"]
    for s in (1, -1):
        add += [cbox(bx + s * 3.5, bx + s * (hx + W), by + hy, by + hy + W, z0, zf + 7),
                cbox(bx + s * hx, bx + s * (hx + W), by - 5, by + hy, z0, zf + 7)]
    px0, px1 = P.PAD_X
    add.append(cbox(px0 - 2, px1 + 2, by + hy, by + hy + W, z0, zt - 1))
    # receiver end stops, switch pad
    qx, qy = rx["at"]
    hy = rx["size"][1] / 2 + g
    sx, sy = P.SWITCH_AT
    add += [cbox(qx - 7, qx - 3, qy + hy, qy + hy + W, z0, low), cbox(qx + 3, qx + 7, qy + hy, qy + hy + W, z0, low),
            cbox(sx - 10.5, sx + 10.5, sy - 3.7, sy + 3.7, z0, P.SWITCH_SEAT_Z)]
    for a in add:
        t += (a & env)
    for s in (1, -1):
        t -= cbox(s * wx1, s * 60, P.WHEEL_Y - chord, P.WHEEL_Y + chord, z0 - 1, zf + 0.5)
        t -= cbox(s * (wx0 - 1), s * (wx1 + 1), P.WHEEL_Y - 1.8, P.WHEEL_Y + 1.8, 0, 20)      # shaft drops in from above
        t -= cyl_x(1.8, s * (wx0 - 1), s * (wx1 + 1), P.WHEEL_Y, 0)
    for s in (1, -1):                                  # the armour foot folds in under the motor, in front of the floor
        t -= cbox(s * (P.FOOT_X - 1), s * 60, P.ARM_Y0 - P.FOOT_GAP, P.TRAY_FRONT_Y + 1, z0 - 1, 20)
    t -= cbox(px0 - g, px1 + g, by + bay_half_y() - 0.1, by + bay_half_y() + W + 0.1, zf + bat["size"][2] + 0.2, 20)
    t -= cbox(sx - 4.5, sx + 4.5, sy - 1.9, sy + 1.9, z0 - 1, 0)
    return drill(t, "tray", host_inserts=[f["thread"] for f in table().values() if str(f["thread"]).startswith("ins_")])


def mount(s):
    """White block straddling a gearmotor: legs on the tray, bridge under the lid, round recess on top."""
    zt = P.LID_BOT - 0.05
    m = cbox(s * P.MOUNT_X0, s * P.MOUNT_X1, P.WHEEL_Y - P.MOUNT_HALF_Y, P.WHEEL_Y + P.MOUNT_HALF_Y, P.FLOOR_Z + 0.05, zt)
    return m - cbox(s * 10, s * 45, P.WHEEL_Y - P.MOTOR_W / 2 - 0.1, P.WHEEL_Y + P.MOTOR_W / 2 + 0.1, P.FLOOR_Z - 1, P.MOTOR_H / 2 + 0.1)


def pad():
    """Block between the battery and the lid; its front end drops in a notch of the bay wall."""
    y = P.BAT["at"][1]
    z0 = P.FLOOR_Z + 0.2 + P.BAT["size"][2]
    return cbox(*P.PAD_X, y - 6, y + bay_half_y() + P.WALL, z0 + 0.1, P.LID_BOT - 0.05)


PARTS = {
    "tray": tray, "shell": shell, "lid": lid, "clip": clip, "drum": drum, "rod": rod, "battery_pad": pad,
    "block_r": lambda: block(1, "block_r"), "block_l": lambda: block(-1, "block_l"),
    "armour_r": lambda: armour(1, "armour_r"), "armour_l": lambda: armour(-1, "armour_l"),
    "cap_r": lambda: cap(1, "cap_r"), "cap_l": lambda: cap(-1, "cap_l"),
    "mount_r": lambda: mount(1), "mount_l": lambda: mount(-1),
}
