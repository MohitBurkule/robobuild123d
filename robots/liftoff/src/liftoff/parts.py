"""Liftoff manufactured parts, built in world coordinates at rest (floor Z = 0)."""
import math
from functools import partial

import build123d as bd

from robot.cad import rounding
from robot.cad.rounding import somewhere

from . import params as P

soften = partial(rounding.soften, refind=True)

BIG = 200.0
MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


# ------------------------------------------------------------------------------------------------------- helpers
def prism(yz, x0, x1):
    """Solid between x0 and x1 with the given (y, z) outline."""
    face = bd.make_face(bd.Polyline(*[(0, y, z) for y, z in yz], close=True))
    return bd.Pos(x0, 0, 0) * bd.extrude(face, amount=x1 - x0, dir=(1, 0, 0))


def bar(xz, y0, y1):
    """Solid between y0 and y1 with the given (x, z) outline."""
    face = bd.make_face(bd.Polyline(*[(x, y0, z) for x, z in xz], close=True))
    return bd.extrude(face, amount=y1 - y0, dir=(0, 1, 0))


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def csk_holes(part, seats, direction, length=P.INSERT_L):
    """M2 clearance holes with a flush countersink at each seat."""
    r0, r1, over = P.CSK_SEAT_D / 2, P.CLEAR_D / 2, P.CSK_OVER
    cone = bd.Pos(0, 0, -over) * bd.Cone(r0 + over, r1, r0 - r1 + over, align=MIN)
    for at in seats:
        part -= rod(at, direction, r1, length, back=1) + bd.Plane(origin=at, z_dir=direction) * cone
    return part


def flip(part):
    return bd.mirror(part, bd.Plane.YZ)


def both(part):
    """The part and its mirror image across the centre plane."""
    return part + flip(part)


def rod(at, direction, r, length, back=0.0):
    """Cylinder starting `back` before `at` and running `length` along `direction`."""
    d = bd.Vector(*direction)
    return bd.Plane(origin=bd.Vector(*at) - d * back, z_dir=d) * bd.Cylinder(r, length + back, align=MIN)


def x_rod(x0, x1, yz, r):
    return rod((x0, *yz), (1, 0, 0), r, x1 - x0)


def blind(at, direction, depth):
    """Insert bore, its blind end rounded so that it is no notch."""
    bore = bd.Cylinder(P.BORE_D / 2, depth + 1, align=MIN)
    bore = bd.fillet(bore.edges().sort_by(bd.Axis.Z)[-1], P.BORE_FIL)
    return bd.Plane(origin=at, z_dir=direction) * bd.Pos(0, 0, -1) * bore


HINGE = (P.HINGE_Y, P.HINGE_Z)
DOWN, UP, BACK_IN = (0, 0, -1), (0, 0, 1), (0, 1, 0)


# --------------------------------------------------------------------------------------------------- screw tables
def wedge_pt(x, y, drop=0.0):
    """World point `drop` under the wedge face, straight in from the face point at (x, y)."""
    return (x, y + drop * P.WEDGE_IN[1], P.wedge_z(y) + drop * P.WEDGE_IN[2])


def columns():
    return [(s * P.COL_X, P.COL_Y) for s in (1, -1)]


def skirt_screws():
    """Head seats of the two screws through the cover's rear skirt."""
    return [(s * P.SKIRT_SCREW_X, P.TAIL_Y, P.SKIRT_SCREW_Z) for s in (1, -1)]


# --------------------------------------------------------------------------------------------------------- tub
def pod():
    """Right pod: wide front block under the wedge and the ribbed strip, narrow rear beside the wheel."""
    x0, x1, z0, w = P.POD_X0, P.POD_X1, P.BELLY_Z, P.WALL
    front = bar([(x0, z0), (x1, z0), (x1, P.DECK_Z - P.CHAMFER_H), (P.RIB_X, P.DECK_Z), (x0, P.DECK_Z)], P.JOG_Y, 0)
    nose = prism([(-1, z0), (P.NOSE_Y, z0), (P.NOSE_Y, P.wedge_z(P.NOSE_Y, P.PLATE_T)), (0, P.wedge_z(0, P.PLATE_T)), (-1, P.wedge_z(0, P.PLATE_T))], x0, x1)
    d = (0, math.cos(P.W), -math.sin(P.W))      # the side chamfer runs on down the wedge
    tri = bd.make_face(bd.Polyline((x1 + 1, 0, 1), (x1 + 1, 0, -P.CHAMFER_H), (x1, 0, -P.CHAMFER_H), (P.RIB_X, 0, 0), (P.RIB_X, 0, 1), close=True))
    nose -= bd.Pos(0, 0, P.wedge_z(0, P.PLATE_T)) * bd.extrude(tri, amount=P.TALL, dir=d)
    p = front + nose + box(x0, P.REAR_X1, P.REAR_Y, P.JOG_Y + 1, z0, P.LID_Z)
    # cavities: the front one opens under the wedge plate, the main one under the lid
    fl, ix = P.FLOOR_Z, x0 + w
    p -= box(ix, P.CAV_X1, 0, P.NOSE_Y - w, fl, P.TALL)
    lx, top = P.LID_X - P.LID_REST, P.LID_Z
    p -= bar([(ix, fl), (x1 - w, fl), (x1 - w, top - P.CHAMFER_H), (x1 - w - P.LEDGE, top - P.LEDGE), (lx, top - P.LEDGE), (lx, top + 1), (ix, top + 1)],
             P.JOG_Y + w, -w)
    p -= box(ix, P.REAR_X1 - w, P.REAR_Y + w, P.JOG_Y + w + 1, fl, P.TALL)
    p -= bd.extrude(bd.Pos(0, 0, top) * bd.offset(lid_outline(), P.GAP), amount=P.TALL)      # seat of the lid
    p -= box(0, P.LID_X, P.REAR_Y - 1, 1, top, P.TALL)
    # wedge screw bosses on the inner side wall
    for x, y in P.WEDGE_SCREWS[:2]:
        r = P.R_BOSS
        b = box(x0 + P.FUSE, x + r, max(y - r - P.BORE_LEAN, -w / 2), y + r, fl - P.FUSE, P.TALL)
        p += b & prism([(-w, 0), (P.TOE_Y, 0), (P.TOE_Y, P.wedge_z(P.TOE_Y, P.PLATE_T)), (-w, P.wedge_z(-w, P.PLATE_T))], 0, BIG)
    # lid bosses: 45 deg bracket on the crest wall, post in the rear corner
    (fx, fy), (rx, ry) = P.LID_SCREWS
    r, low = P.R_BOSS, top - P.INSERT_L - P.SCREW_ROOM - 1
    y1 = -w / 2
    p += prism([(fy - r, low), (fy - r, top), (y1, top), (y1, low - (y1 - fy + r))], fx - r, fx + r)
    p += box(rx - r, P.REAR_X1 - w / 2, P.REAR_Y + w / 2, P.WHEEL_Y - P.MOTOR_W / 2 - P.SIDE_GAP, fl - P.FUSE, top)     # also the motor's rear stop
    return p


def cradle():
    """Gearmotor pocket: front rib and two saddles, the lid boss behind; pod walls close both ends, the lid closes the top."""
    y0, y1 = P.WHEEL_Y - P.MOTOR_W / 2 - P.SIDE_GAP, P.WHEEL_Y + P.MOTOR_W / 2 + P.SIDE_GAP
    ix, ox, z0 = P.POD_X0 + P.WALL - P.FUSE, P.REAR_X1 - P.WALL + P.FUSE, P.FLOOR_Z - P.FUSE
    c = box(P.MOTOR_X, ox, y1, y1 + P.WALL, z0, P.CRADLE_Z)
    for x in (P.MOTOR_X - P.SADDLE_W, ox - P.FUSE - 2 * P.SADDLE_W):
        c += box(x, x + P.SADDLE_W, y0 - P.FUSE, y1 + P.FUSE, z0, P.AXLE_Z - P.MOTOR_H / 2 - P.HOLD)
    return c


def tray(x, y, sx, sy, h):
    """Low rib frame on the floor round a flat component."""
    inner = (sx + 2 * P.FENCE_GAP, sy + 2 * P.FENCE_GAP)
    frame = bd.Rectangle(inner[0] + 2 * P.FENCE_T, inner[1] + 2 * P.FENCE_T) - bd.Rectangle(*inner)
    return bd.extrude(bd.Pos(x, y, P.FLOOR_Z - P.FUSE) * frame, amount=h + P.FUSE)


def battery_ribs():
    """One low rib along each side of the pack, clear of the screw columns."""
    ring, k = tray(0, P.BAT_Y, P.BAT_L, P.BAT_W, P.FENCE_BAT), P.BAT_RIB
    rear = P.BAT_Y - P.BAT_W / 2
    return ring & (box(-k, k, P.REAR_Y, 0, 0, P.TALL) + box(-BIG, BIG, rear, rear + k, 0, P.TALL))


def switch_seat():
    """Raised pad under the switch and the belly window that shows its slider."""
    half, w, top, m = P.SW_L / 2, P.SW_W / 2, P.FLOOR_Z + P.SW_LIFT, P.SW_RELIEF[1]
    pad = box(-half - 1, half + 1, -w - 1, w + 1, P.FLOOR_Z - P.FUSE, top)
    window = box(-P.SW_SLOT[0] / 2, P.SW_SLOT[0] / 2, -P.SW_SLOT[1] / 2, P.SW_SLOT[1] / 2, 0, top + 1)
    window += box(half + m - P.SW_RELIEF[0], half + m, -w - m, w + m, 0, top + 1)
    here = bd.Pos(0, P.SW_Y, 0)
    return here * pad, here * window


def servo_bay():
    """(ribs, cut, pads, ear slot) of the left pod: the servo drops in from above, its ears between pod wall and ribs."""
    x0, x1, g = P.POD_X0, P.EAR_OUT + P.POST_GAP, P.POST_GAP + P.GAP
    y0, y1 = P.SERVO_Y - P.SERVO_L / 2 - g, P.SERVO_Y + P.SERVO_L / 2 + g
    e0, e1 = P.SERVO_Y - P.EAR_L / 2 - g, P.SERVO_Y + P.EAR_L / 2 + g
    z0 = P.FLOOR_Z - P.FUSE
    ribs = box(x0 + P.FUSE, x1 + P.WALL, P.JOG_Y + P.WALL - P.FUSE, y0, z0, P.LID_Z) + box(x0 + P.FUSE, x1 + P.WALL, y1, -P.WALL / 2, z0, P.LID_Z)
    cut = box(P.EAR_IN - P.POST_GAP, x1, e0, e1, P.FLOOR_Z, P.TALL) + box(x0 - 1, x1 + P.WALL + 1, y0, y1, P.FLOOR_Z, P.TALL)
    pads = bd.Part() + [box(P.LID_RIB_X0, P.LID_RIB_X1, y - P.HOLD_W / 2, y + P.HOLD_W / 2, z0, P.FLOOR_Z + P.SERVO_LIFT)
                        for y in (P.SERVO_Y - P.LID_RIB_PITCH / 2, P.SERVO_Y + P.LID_RIB_PITCH / 2)]
    ears = box(P.EAR_IN - P.POST_GAP, x1, e0, e1, P.FLOOR_Z + P.SERVO_LIFT, P.TALL)     # square again after rounding
    return ribs, cut, pads, ears


def servo_lead():
    """Points of the servo lead: over the pack's rear, into the left pod, forward outboard of the servo."""
    x = -(P.SERVO_X + P.SERVO_H / 2 + P.HUB_R)
    return [(-P.POD_X0 - P.WALL / 2, P.WIN_Y[1] - 1, P.AXLE_Z), (x, P.JOG_Y + P.HUB_R, P.HINGE_Z), (x, P.SERVO_Y, P.HINGE_Z)]


def pin_post():
    """Open-topped seat on the right pod wall: the hinge pin clicks in from above together with the lifter."""
    r, (y, z) = P.HUB_R, HINGE
    post = box(P.POD_X0 + P.FUSE, P.POST_X1, y - r, y + r, P.FLOOR_Z - P.FUSE, P.LID_Z)
    slot = x_rod(P.POD_X0 - 1, P.POST_X1 + 1, HINGE, P.PIN_D / 2 + P.HOLD)
    return post, slot + box(P.POD_X0 - 1, P.POST_X1 + 1, y - P.PIN_NECK / 2, y + P.PIN_NECK / 2, z, P.TALL)


def loaded(p):
    """Corners in a load path: round the screw bosses and where the floor meets the pods."""
    screws = [*P.WEDGE_SCREWS, *P.LID_SCREWS, (P.COL_X, P.COL_Y), (P.SKIRT_SCREW_X, P.BAY_REAR_Y)]
    return (p.Z < P.LID_Z and math.isclose(p.Y, -P.WALL, abs_tol=P.HOLD) or min(math.hypot(abs(p.X) - x, p.Y - y) for x, y in screws) < P.LOAD_R
            or math.isclose(abs(p.X), P.POD_X0, abs_tol=P.HOLD) and p.Z < P.FLOOR_Z + P.HOLD)


def tub():
    fl0, fl1, x0 = P.BELLY_Z, P.FLOOR_Z, P.POD_X0
    ribs, servo_cut, servo_pads, ears = servo_bay()
    post, slot = pin_post()
    t = both(pod() + cradle()) + box(-x0 - 1, x0 + 1, P.TAIL_Y, P.FLOOR_FRONT, fl0, fl1)
    r, yb = P.R_BOSS, P.BAY_REAR_Y
    t += box(-x0 - 1, x0 + 1, yb, yb + P.WALL, fl0, P.BAY_REAR_Z)
    t += both(box(P.COL_X - r, x0 + P.FUSE, P.COL_Y - r, P.COL_Y + r, fl0, P.COL_Z)
              + box(P.SKIRT_SCREW_X - r, x0 + P.FUSE, yb, yb + P.SKIRT_LAND, fl0, P.BAY_REAR_Z))
    t += flip(ribs) + post
    t -= both(box(x0 - 1, x0 + P.WALL + P.HOLD, *P.WIN_Y, *P.WIN_Z))
    t -= flip(servo_cut)
    t = soften(t, P.FIL, somewhere(loaded)) - slot
    t += flip(servo_pads)
    t -= flip(ears)
    # shaft slots, open at the top
    s = P.SHAFT_D / 2 + P.SHAFT_CLEAR
    ox = P.REAR_X1
    t -= both(x_rod(ox - P.WALL - 1, ox + 1, (P.WHEEL_Y, P.AXLE_Z), s) + box(ox - P.WALL - 1, ox + 1, P.WHEEL_Y - s, P.WHEEL_Y + s, P.AXLE_Z, P.TALL))
    for x, y in P.WEDGE_SCREWS:
        t -= both(blind(wedge_pt(x, y, P.PLATE_T), P.WEDGE_IN, P.INSERT_L + P.SCREW_ROOM))
    for x, y in P.LID_SCREWS:
        t -= both(blind((x, y, P.LID_Z), DOWN, P.INSERT_L + P.SCREW_ROOM))
    t = csk_holes(t, [(x, y, fl0) for x, y in columns()], UP, P.TALL)
    for x, _, z in skirt_screws():
        t -= blind((x, yb, z), BACK_IN, P.INSERT_L + P.SCREW_ROOM)
    hy, hz, hd = P.SIDE_HOLE
    t -= x_rod(-P.POD_X1 - 1, -P.CAV_X1 + 1, (hy, hz), hd / 2)
    for i in range(P.RIBS):         # grip ribs across the strip beside the lid
        y = P.RIB_Y0 - i * P.RIB_PITCH
        t -= both(box(P.LID_X + P.LEDGE, P.RIB_X, y - P.RIB_PITCH / 2, y, P.DECK_Z - P.RIB_CUT, P.TALL))
    pad, window = switch_seat()
    t += battery_ribs() + tray(P.ESC_X, P.ESC_Y, P.ESC_W, P.ESC_L, P.FENCE_ESC)
    return t + tray(0, P.SW_Y, P.SW_L, P.SW_W, P.FENCE_SW) + pad - window


# -------------------------------------------------------------------------------------------------- lids and cover
def lid_outline():
    """Plan of the right lid, with the rounded jog behind the ribbed strip."""
    g, x0, x1, x2 = P.GAP / 2, P.POD_X0, P.LID_X, P.LID_XR
    yj = P.JOG_Y - g
    sk = bd.make_face(bd.Polyline((x0, P.REAR_Y), (x2, P.REAR_Y), (x2, yj), (x1, yj), (x1, -g), (x0, -g), close=True))
    inner = [v for v in sk.vertices() if math.isclose(v.X, x1) and v.Y < -1 - g]
    return bd.fillet(inner, P.JOG_R)


def lid(side):
    """Flat pod lid; ribs underneath hold the servo down."""
    p = bd.extrude(bd.Pos(0, 0, P.LID_Z) * lid_outline(), amount=P.LID_T)
    if side < 0:
        z = P.HINGE_Z + P.SERVO_W / 2 + P.HOLD
        for y in (P.SERVO_Y - P.LID_RIB_PITCH / 2, P.SERVO_Y + P.LID_RIB_PITCH / 2):
            p += box(P.LID_RIB_X0, P.LID_RIB_X1, y - P.HOLD_W / 2, y + P.HOLD_W / 2, z, P.LID_Z + P.FUSE)
    for x, y in P.LID_SCREWS:
        p -= rod((x, y, 0), UP, P.CLEAR_D / 2, P.TALL)
    return p if side > 0 else flip(p)


def cover():
    """Fixed black cap behind the seam, over battery and switch: screwed from the belly, no screws on top."""
    h, w, t = P.COVER_HALF, P.WALL, P.COVER_T
    z, y0, y1 = P.cover_z, P.TAIL_Y, P.COVER_EDGE_Y
    outline = [(y0, P.COVER_Z0), (y0, z(y0)), (y1, z(y1)), (y1, P.COVER_Z0)]
    c = prism(outline, -h, h)
    c -= prism([(y0 + w, 0), (y0 + w, z(y0 + w, t)), (y1 + 1, z(y1 + 1, t)), (y1 + 1, 0)], -h + w, h - w)
    c += prism([(y0, P.SKIRT_Z0), (y0, z(y0, t / 2)), (y0 + P.SKIRT_T, z(y0, t)), (y0 + P.SKIRT_T, P.SKIRT_Z0)], -P.SKIRT_HALF, P.SKIRT_HALF)
    r = P.R_BOSS
    for x, y in columns():
        in_x, low = P.COL_X - r, P.COL_X + r - P.COL_CLEAR
        side = prism([(y - r, P.COL_Z), (y + r, P.COL_Z), (P.BOSS_FRONT_Y, P.COVER_Z0 + 1), (P.BOSS_FRONT_Y, z(P.BOSS_FRONT_Y, t / 2)), (y - r, z(y - r, t / 2))], -h, h)
        lean = bar([(in_x, P.COL_Z), (low, P.COL_Z), (h, P.COVER_Z0), (h, P.TALL), (in_x, P.TALL)], y - P.TALL, 0)
        c += side & (lean if x > 0 else flip(lean))
    top = P.FLOOR_Z + P.BAT_H + P.HOLD      # two ribs down onto the battery
    ya, yb = P.BAT_Y - P.BAT_W / 3, P.BAT_Y + P.BAT_W / 3
    c = soften(c, P.FIL)
    c += both(prism([(ya, top), (yb, top), (yb, z(yb, t / 2)), (ya, z(ya, t / 2))], P.HOLD_BAT_X, P.HOLD_BAT_X + P.HOLD_W))
    c -= x_rod(-BIG / 2, BIG / 2, HINGE, P.SWEEP_R + P.COVER_GAP)
    for x, y in columns():
        c -= blind((x, y, P.COL_Z), UP, P.INSERT_L + P.SCREW_ROOM + 1)
    return csk_holes(c, skirt_screws(), BACK_IN)


# ------------------------------------------------------------------------------------------------------ lifter
def lifter():
    """One extruded section printed on its side: ramp, flat, hinge tube and the web between them."""
    n, back = P.ARM_NOSE_Y, P.SEAM_Y - P.HUB_R
    tan = (P.CREASE_Z - P.ARM_NOSE_Z1) / (n - P.CREASE_Y)
    drop = P.ARM_T * math.hypot(1, tan)
    heel = 2 * P.HUB_R          # the ramp thickens over this length into the rounded nose
    a = prism([(n, P.ARM_NOSE_Z0), (n, P.ARM_NOSE_Z1), (P.CREASE_Y, P.CREASE_Z), (P.SEAM_Y, P.SEAM_Z), (back, P.SEAM_Z),
               (back, P.SEAM_Z - P.ARM_T), (P.SEAM_Y, P.SEAM_Z - P.ARM_T), (P.CREASE_Y, P.CREASE_Z - drop),
               (n - heel, P.ARM_NOSE_Z1 + heel * tan - drop)], -P.ARM_HALF, P.ARM_HALF)
    front = [e for e in a.edges().filter_by(bd.Axis.X) if math.isclose((e @ 0.5).Y, n, abs_tol=P.SHAFT_FIT)]
    a = bd.fillet(front, P.NOSE_R)
    y, z = HINGE
    web = P.HUB_R - P.FUSE
    tube = prism([(y - web, z), (y + web, z), (y + web, P.SEAM_Z - 1), (y - web, P.SEAM_Z - 1)], -P.ARM_HALF, P.ARM_HALF)
    tube += x_rod(-P.ARM_HALF, P.ARM_HALF, HINGE, P.HUB_R)
    tube -= box(-BIG, BIG, y - web + P.WALL, y + web - P.WALL, z + P.HUB_R, P.SEAM_Z - P.ARM_T)
    a = soften(a + tube, P.FIL)
    a -= box(-BIG, BIG, y - P.TALL, y, 0, P.TALL) - x_rod(-BIG / 2, BIG / 2, HINGE, P.SWEEP_R)
    a -= box(-BIG, BIG, back - 1, P.ARM_TAIL_Y, 0, P.TALL)
    a += both(x_rod(P.ARM_HALF - 1, P.HUB_X, HINGE, P.HUB_R))
    return a - x_rod(P.HUB_X - P.PIN_IN, P.HUB_X + 1, HINGE, P.PIN_D / 2 - P.SHAFT_FIT)


def hinge_pin():
    return x_rod(P.HUB_X - P.PIN_IN, P.POD_X0 + P.PIN_OUT, HINGE, P.PIN_D / 2)


# ------------------------------------------------------------------------------------------------- wedge plates
def wedge_plate(side):
    """Screwed wear plate on the pod's wedge. Ahead of the pod it is solid down to toe level, and the back of that toe
    block bears on the pod's nose, so a hit on the toe goes into the pod and does not bend the plate."""
    t, back, nose, low = P.PLATE_T, P.GAP / 2, P.NOSE_Y, P.TIP_Z0
    p = prism([(back, P.wedge_z(back)), (P.TOE_Y, P.TIP_Z1), (P.TOE_Y, low), (nose, low), (nose, P.wedge_z(nose, t)), (back, P.wedge_z(back, t))],
              P.PLATE_X0, P.PLATE_X1)
    p = csk_holes(p, [wedge_pt(x, y) for x, y in (*P.WEDGE_SCREWS, P.WEDGE_OPEN)], P.WEDGE_IN)
    return p if side > 0 else flip(p)


# ------------------------------------------------------------------------------------------------------- wheels
def wheel(side):
    """TPU wheel with fine ribbed tread and three marks on the outer face, D-bore on the 3 mm shaft."""
    r, d = P.WHEEL_D / 2, P.SHAFT_D
    sk = bd.Circle(r) - bd.PolarLocations(r, P.TEETH) * bd.Rectangle(2 * P.TOOTH_D, P.TOOTH_GAP)
    bore = bd.Circle(d / 2 - P.SHAFT_FIT) & bd.Pos(0, -P.SHAFT_FLAT - P.SHAFT_FIT) * bd.Rectangle(2 * d, d)
    inner = 0 if side > 0 else P.WHEEL_W - P.HUB_DEPTH
    solid = bd.extrude(bd.Plane.YZ * sk, amount=P.WHEEL_W) - bd.Pos(inner, 0, 0) * bd.extrude(bd.Plane.YZ * bore, amount=P.HUB_DEPTH)
    marks = bd.extrude(bd.Plane.YZ * (bd.Sketch() + bd.PolarLocations(P.FACE_CUT_PCR, 3, 90) * bd.Circle(P.FACE_CUT_R)), amount=P.FACE_CUT)
    solid -= bd.Pos(P.WHEEL_W - P.FACE_CUT if side > 0 else 0, 0, 0) * marks
    return bd.Pos(side * P.WHEEL_X - P.WHEEL_W / 2, P.WHEEL_Y, P.AXLE_Z) * solid


# Parts that lie flat in a tilted frame are handed to the spec in that frame (so they print flat).
TILT = {"wedge_r": -P.WEDGE_DEG, "wedge_l": -P.WEDGE_DEG, "cover": -P.TAIL_DEG}


def local(name):
    """The part in its own print frame; the spec turns it back by TILT about X."""
    return bd.Rot(-TILT.get(name, 0.0), 0, 0) * PARTS[name]()


PARTS = {
    "tub": tub, "cover": cover, "lifter": lifter, "hinge_pin": hinge_pin,
    "lid_r": lambda: lid(1), "lid_l": lambda: lid(-1), "wedge_r": lambda: wedge_plate(1), "wedge_l": lambda: wedge_plate(-1),
    "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1),
}
