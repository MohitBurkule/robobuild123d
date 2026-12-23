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


FAN_R, FAN_N = 9.0, 5


def fan(y, z, angle, up):
    """Pie outline from straight up (up = 1) or straight down (-1), turned by `angle`: trims a tube to one bend."""
    return [(y, z)] + [(y + up * FAN_R * math.sin(angle * k / FAN_N), z + up * FAN_R * math.cos(angle * k / FAN_N))
                       for k in range(FAN_N + 1)]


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
    wedge = fan(cy, cz, a, 1)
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
    p0 = (cy + (ro + P.GAP) * n[0], cz + (ro + P.GAP) * n[1])            # on the tab's inner face line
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
    w = fan(*c, a, -1)
    ring &= side_plate(w, -hw, hw)
    base = cbox(-hw, hw, ytan, P.TRAY_FRONT_Y - 2 * P.FIT, zb, zb + t)
    s = base + ring + tab
    # between the tabs only the flat strip stays, set clear of the bends
    s -= cbox(-P.CLIP_X0, P.CLIP_X0, 0, ytan + P.CLIP_RELIEF, zb - 1, P.CLIP_TAB_TOP + 1)
    return drill(s, "clip")


def block(s, pid):
    lean = (P.FRONT_BOT_Y - P.FRONT_TOP_Y) / (P.SHELL_TOP - P.SHELL_BOT)
    top, bot = P.SHELL_TOP - P.BLOCK_EDGE, P.FOOT_Z + P.ARM_T + P.GAP
    edge = lambda z: P.FRONT_TOP_Y + (P.SHELL_TOP - z) * lean - P.BLOCK_EDGE
    prof = [(P.BLOCK_Y0, P.SHELL_BOT), (P.BLOCK_Y0, P.BLOCK_REAR_TOP), (P.BLOCK_Y0 + P.BLOCK_RISE, top), (edge(top), top), (edge(bot), bot),
            (P.ARM_Y0, bot)]
    b = side_plate(prof, s * P.BLOCK_X0, s * P.BLOCK_X1)
    b -= cyl_x(P.ROD_CATCH_R, 0, s * P.FAR, P.AXIS_Y, P.AXIS_Z)
    return drill(b, pid)


def armour(s, pid):
    x0, x1 = s * P.HALF_W, s * (P.HALF_W + P.ARM_T)
    ri, t, zb = P.ARM_BEND, P.ARM_T, P.FOOT_Z
    zc, zt = zb + t + ri, P.SHELL_TOP - P.ARM_TOP_DROP
    lean = (P.FRONT_BOT_Y - P.FRONT_TOP_Y) / (P.SHELL_TOP - P.SHELL_BOT)
    yf = lambda z: P.FRONT_TOP_Y + (P.SHELL_TOP - z) * lean + P.ARM_OVERHANG
    y0, y1 = P.ARM_Y0, yf(zc)
    plate = side_plate([(y0, zc), (y0, 1), (y0 + P.ARM_LEAN, zt), (yf(zt), zt), (y1, zc)], x0, x1)
    cx = s * (P.HALF_W - ri)
    ring = bd.Pos(cx, y0, zc) * bd.Rot(90, 0, 0) * (bd.Cylinder(ri + t, 2 * P.FAR) - bd.Cylinder(ri, 2 * P.FAR))
    ring &= cbox(cx, s * P.FAR, y0, y1, zb - 1, zc)
    fx, (nx, ny, nd) = P.FOOT_X, P.FOOT_NOSE
    foot = prism([(cx, y0), (cx, y1), (s * (fx + nx), y1 - ny), (s * fx, y1 - nd), (s * fx, y0 + P.FOOT_HEEL), (s * (fx + P.FOOT_HEEL), y0)],
                 zb, zb + t)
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
    window = bd.Box(P.WINDOW_L, 2 * P.DRUM_B, P.WINDOW_B)
    window = bd.fillet(window.edges().filter_by(bd.Axis.Y), P.WINDOW_R)
    for s in (1, -1):
        for x in P.WINDOW_X:
            d -= bd.Pos(s * x, 0, 0) * window
        d -= cyl_x(P.CAP_SPIGOT_R + P.PRESS, s * (L - P.CAP_SPIGOT_L - P.BORE_RELIEF), s * P.FAR, 0, 0)
    d -= cyl_x(P.DRUM_BORE_R, -L, L, 0, 0)
    return drill_rotor(d, "drum")


def cap(s, pid):
    L = P.DRUM_HALF_L
    c = cyl_x(P.CAP_SPIGOT_R, s * (L - P.CAP_SPIGOT_L), s * L, 0, 0) + cyl_x(P.DRUM_A / 2, s * L, s * P.BELL_X, 0, 0)
    c -= cyl_x(P.ROD_R + P.PRESS, 0, s * P.FAR, 0, 0)
    n = pid[-1]
    for k in (0, 1):                                    # match-tapped with the drum
        c -= to_drum_frame(tool(table()[f"s_tooth_{n}{len(P.TOOTH_X) - 1}{k}"])[0])
    return drill_rotor(c, pid)


def rod():
    x = P.BLOCK_X1 - P.ROD_END_GAP
    return cyl_x(P.ROD_R, -x, x, 0, 0)


# ---- tray: one function per feature group; each returns blocks for the right (s = 1) or left (s = -1) side
def bay_half_y():
    return P.BAT["size"][1] / 2 + P.SLIP


Z0, ZF, ZT = P.SHELL_BOT, P.FLOOR_Z, P.LID_BOT - 2 * P.GAP
LOW = ZF + P.LOW_WALL
WHEEL_X0, WHEEL_X1 = P.BULK_X, P.BULK_X + P.BULK_T
W = P.WALL


def rect(x0, x1, y0, y1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rectangle(abs(x1 - x0), abs(y1 - y0))


def rounded_cut(x0, x1, y0, y1, z0, z1):
    """Cutter with rounded upright corners, so it leaves no sharp inside corner."""
    return bd.Pos(0, 0, z0) * bd.extrude(bd.fillet(rect(x0, x1, y0, y1).vertices(), P.ROOT_R), z1 - z0)


def rooted(sketch, top):
    """Wall group standing on the floor: inside corners of its plan rounded, foot flared into the floor."""
    r, eps = P.ROOT_R, P.GAP
    face = sketch.faces()[0]
    inner = [v for v in sketch.vertices()
             if sum(face.is_inside(bd.Vector(v.X + eps * dx, v.Y + eps * dy, 0)) for dx in (1, -1) for dy in (1, -1)) > 2]
    if inner:
        sketch = bd.fillet(inner, P.PLAN_R)
    b = sketch.bounding_box()
    plate = cbox(b.min.X - 2 * r, b.max.X + 2 * r, b.min.Y - 2 * r, b.max.Y + 2 * r, Z0, ZF)
    body = plate + bd.Pos(0, 0, Z0) * bd.extrude(sketch, top - Z0)
    c = plate.bounding_box()
    foot = [e for e in body.edges() if abs(e.bounding_box().min.Z - ZF) < eps and abs(e.bounding_box().max.Z - ZF) < eps
            and c.min.X + eps < e.position_at(0.5).X < c.max.X - eps and c.min.Y + eps < e.position_at(0.5).Y < c.max.Y - eps]
    return bd.fillet(foot, r) - plate


def wheel_box(s):
    """Bulkhead between bay and wheel, with a cross wall in front of and behind the tyre."""
    y0, y1, x1 = P.WHEEL_Y - P.WELL_R, P.WHEEL_Y + P.WELL_R, P.CROSS_WALL_X
    return [cbox(s * WHEEL_X0, s * WHEEL_X1, y0 - W, y1 + W, Z0, ZT),
            cbox(s * WHEEL_X0, s * x1, y0 - W, y0, Z0, ZT), cbox(s * WHEEL_X0, s * x1, y1, y1 + W, Z0, ZT)]


def motor_cradle(s):
    """Two ribs under the gearmotor and a stop behind it."""
    x = WHEEL_X0 - 2 * P.MOTOR_HALF_L - P.SLIP
    ribs = [cbox(s * x, s * WHEEL_X0, P.WHEEL_Y + d * P.CRADLE_RIB_Y - W / 2, P.WHEEL_Y + d * P.CRADLE_RIB_Y + W / 2,
                 Z0, -P.MOTOR_H / 2 - 2 * P.GAP) for d in (1, -1)]
    return ribs + [cbox(s * x, s * (x - W), P.WHEEL_Y - P.CRADLE_STOP_HALF, P.WHEEL_Y + P.CRADLE_STOP_HALF, Z0, P.CRADLE_STOP_Z)]


def mount_locators(s):
    out = []
    far, near = P.MOUNT_HALF_Y + P.SLIP, P.MOTOR_W / 2 + 2 * P.SLIP
    x0, x1 = P.MOUNT_X0 - P.SLIP, P.MOUNT_X1 + P.SLIP
    for d in (1, -1):
        out += [cbox(s * (x0 - W), s * x0, P.WHEEL_Y + d * near, P.WHEEL_Y + d * (far + W), Z0, LOW),
                cbox(s * x1, s * (x1 + W), P.WHEEL_Y + d * near, P.WHEEL_Y + d * (far + W), Z0, LOW),
                cbox(s * x0, s * x1, P.WHEEL_Y + d * far, P.WHEEL_Y + d * (far + W), Z0, LOW)]
    return out


def corner_post(s):
    """Boss for the lid screw (from above) and the shell screw (through the rear chamfer): a slot in plan."""
    (cx, cy), (nx, ny), depth = P.chamfer_frame(s)
    lug = bd.Pos(cx + nx * depth / 2, cy + ny * depth / 2) * bd.Rot(0, 0, math.degrees(math.atan2(ny, nx))) * bd.Rectangle(depth, 2 * P.POST_R)
    return [rooted(lug + bd.Pos(*(s * P.LID_POST[0], P.LID_POST[1])) * bd.Circle(P.POST_R), ZT)]


def front_walls():
    """Low front wall under the lid's fold with the clip bosses, and the ears the cheek blocks bolt to."""
    y, ex = P.TRAY_WALL_Y, P.BLOCK_X0 - P.GAP
    plan = rect(-ex, ex, y, y + W)
    for s in (1, -1):
        plan += rect(s * (P.CLIP_SCREW_X - P.POST_R), s * (P.CLIP_SCREW_X + P.POST_R), y, P.TRAY_FRONT_Y)
        plan += rect(s * P.EAR_X0, s * ex, P.EAR_Y0, P.EAR_Y1)
        plan += rect(s * P.TUNNEL_X0, s * (P.TUNNEL_X0 + W), y, P.EAR_Y1)
    return rooted(plan, P.CLIP_SHELF_Z)


def lead_tunnel(s):
    """Cover over the phase leads: the ear carried up to a roof (thicker where the low wall runs into it), and an outer wall."""
    y, tx, tz, zw, r = P.TRAY_WALL_Y, P.TUNNEL_X0, P.TUNNEL_TOP, P.CLIP_SHELF_Z, P.ROOT_R
    ex, thick = P.EAR_X0, P.EAR_X0 - P.PLAN_R
    step = cbox(s * thick, s * (thick - r), y, y + W, zw, zw + r) - \
        bd.Pos(s * (thick - r), y, zw + r) * bd.Rot(90, 0, 0) * bd.Cylinder(r, P.FAR)
    return [cbox(s * thick, s * (P.BLOCK_X0 - P.GAP), P.EAR_Y0, P.EAR_Y1, zw, tz), step,
            cbox(s * tx, s * (tx + W), y, P.TUNNEL_Y1, zw, tz), cbox(s * tx, s * (ex + W), P.TUNNEL_Y0, P.EAR_Y1, tz - W, tz),
            cbox(s * tx, s * P.ROOF_X1, P.TUNNEL_Y0, P.TUNNEL_Y1, tz - W, tz)]


def esc_stops(s):
    ex, ey = s * P.WESC["at"][0], P.WESC["at"][1]
    e = P.WESC["size"][1] / 2 + P.SLIP
    return [cbox(ex - P.ESC_LOC_HALF, ex + P.ESC_LOC_HALF, ey + d * e, ey + d * (e + W), Z0, LOW) for d in (1, -1)]


def battery_bay(s):
    """Open in the middle for the lead; higher where the pad hooks on."""
    bx, by = P.BAT["at"]
    hx, hy, top = P.BAT["size"][0] / 2 + P.SLIP, bay_half_y(), ZF + P.BAY_WALL
    x0, x1 = P.PAD_X
    return [cbox(bx + s * P.LEAD_HALF, bx + s * (hx + W), by + hy, by + hy + W, Z0, top),
            cbox(bx + s * hx, bx + s * (hx + W), by, by + hy, Z0, top),
            cbox(x0 - W, x1 + W, by + hy, by + hy + W, Z0, ZT - 1)]


def switch_pad():
    """Seat for the switch; its rounded foot stops the receiver."""
    x, y0 = P.SWITCH_AT[0], P.RX["at"][1] + P.RX["size"][1] / 2 + P.SLIP + P.ROOT_R
    return rooted(rect(x - P.SWITCH_HALF_L, x + P.SWITCH_HALF_L, y0, P.SWITCH_PAD_Y1), P.SWITCH_SEAT_Z)


def tray_cuts(s):
    """Tyre slot, shaft slot (the motor drops in from above), room for the armour foot and the cheek block, pad notch, lever slot."""
    chord = math.sqrt(P.WELL_R ** 2 - ZF ** 2)
    r, far = P.SHAFT_SLOT_R, P.FAR
    x, y = P.SWITCH_AT
    y1 = P.BAT["at"][1] + bay_half_y()
    p0, p1 = P.PAD_X[0] + P.PAD_SHOULDER - P.FIT, P.PAD_X[1] - P.PAD_SHOULDER + P.FIT
    return [rounded_cut(s * WHEEL_X1, s * far, P.WHEEL_Y - chord, P.WHEEL_Y + chord, Z0 - 1, ZF + 0.5),
            cbox(s * (WHEEL_X0 - 1), s * (WHEEL_X1 + 1), P.WHEEL_Y - r, P.WHEEL_Y + r, 0, far),
            cyl_x(r, s * (WHEEL_X0 - 1), s * (WHEEL_X1 + 1), P.WHEEL_Y, 0),
            rounded_cut(s * (P.FOOT_X - 1), s * far, P.ARM_Y0 - P.FOOT_GAP, far, Z0 - 1, P.CLIP_SHELF_Z),
            rounded_cut(s * (P.BLOCK_X0 - P.GAP), s * far, P.BLOCK_Y0 - P.FOOT_GAP, far, Z0 - 1, P.CLIP_SHELF_Z),
            cbox(p0, p1, y1 - 1, y1 + W + 1, ZF + P.BAT["size"][2] + P.SLIP, far),
            rounded_cut(x - P.LEVER_HALF_L, x + P.LEVER_HALF_L, y - P.LEVER_HALF_W, y + P.LEVER_HALF_W, Z0 - 1, 0)]


def bore_through(f):
    """Insert bores run on through the boss."""
    r = tool(f)[1].hole["insert_d"] / 2
    d = bd.Vector(*f["axis"])
    L = P.FAR if abs(d.Z) > 0.5 else P.EAR_BORE if abs(d.X) == 1 else P.BORE_THROUGH
    return bd.Plane(origin=bd.Vector(*f["at"]) + d * L / 2, z_dir=d) * bd.Cylinder(r, L)


def tray():
    outline = rounded_plan(P.SHELL_T + P.FIT, P.TRAY_FRONT_Y, P.SHELL_BEND - P.FIT)
    env = bd.Pos(0, 0, Z0) * bd.extrude(outline, P.FAR)
    t = bd.Pos(0, 0, Z0) * bd.extrude(outline, P.FLOOR_T) + (switch_pad() & env) + (front_walls() & env)
    for s in (1, -1):
        for f in (wheel_box, motor_cradle, mount_locators, corner_post, lead_tunnel, esc_stops, battery_bay):
            for b in f(s):
                t += b & env
    for s in (1, -1):
        for c in tray_cuts(s):
            t -= c
    hosted = [f for f in table().values() if str(f["thread"]).startswith("ins_")]
    for f in hosted:
        t -= bore_through(f)
    return drill(t, "tray", host_inserts=[f["thread"] for f in hosted])


def mount(s):
    """White block straddling a gearmotor: legs on the tray, bridge under the lid."""
    y, h, w = P.WHEEL_Y, P.MOUNT_HALF_Y, P.MOTOR_W / 2 + 2 * P.GAP
    m = cbox(s * P.MOUNT_X0, s * P.MOUNT_X1, y - h, y + h, P.FLOOR_Z + P.GAP, P.LID_BOT - P.GAP)
    return m - cbox(0, s * P.FAR, y - w, y + w, P.FLOOR_Z - 1, P.MOTOR_H / 2 + 2 * P.GAP)


def pad():
    """Block between the battery and the lid; a tongue drops in the bay wall's notch and the head hooks behind it."""
    x0, x1 = P.PAD_X
    y1 = P.BAT["at"][1] + bay_half_y()
    z0, z1 = P.FLOOR_Z + P.BAT["size"][2] + P.SLIP + 2 * P.GAP, P.LID_BOT - P.GAP
    back, front = y1 - P.FIT, y1 + P.WALL + P.FIT
    return cbox(x0, x1, y1 - P.PAD_DEPTH, back, z0, z1) + cbox(x0, x1, front, front + P.WALL, z0, z1) + \
        cbox(x0 + P.PAD_SHOULDER, x1 - P.PAD_SHOULDER, back, front, z0, z1)


PARTS = {
    "tray": tray, "shell": shell, "lid": lid, "clip": clip, "drum": drum, "rod": rod, "battery_pad": pad,
    "block_r": lambda: block(1, "block_r"), "block_l": lambda: block(-1, "block_l"),
    "armour_r": lambda: armour(1, "armour_r"), "armour_l": lambda: armour(-1, "armour_l"),
    "cap_r": lambda: cap(1, "cap_r"), "cap_l": lambda: cap(-1, "cap_l"),
    "mount_r": lambda: mount(1), "mount_l": lambda: mount(-1),
}
