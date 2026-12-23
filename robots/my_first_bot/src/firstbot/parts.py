"""My First Bot manufactured parts, built in world coordinates at rest (floor Z = 0)."""
import math

import build123d as bd

from . import params as P
from .soften import soften

BIG = 200.0
MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
DIAG = math.sqrt(0.5)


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


def slab(b0, b1, v0, v1):
    """Outline of a rectangle in the deck frame, from b0 to b1 behind the front edge."""
    return [P.deck(b0, v0), P.deck(b1, v0), P.deck(b1, v1), P.deck(b0, v1)]


def rod(x, yz, direction, r, length, back=0.0):
    """Cylinder starting `back` before the point (x, y, z) and running `length` along `direction`."""
    d = bd.Vector(*direction)
    return bd.Plane(origin=bd.Vector(x, *yz) - d * back, z_dir=d) * bd.Cylinder(r, length + back, align=MIN)


def x_rod(x0, x1, yz, r):
    return rod(x0, yz, (1, 0, 0), r, x1 - x0)


def deck_plane(back, v=0.0, x=0.0):
    """Sketch plane on the deck: local x = robot right, local y = forward down the slope, z = deck normal."""
    return bd.Plane(origin=(x, *P.deck(back, v)), x_dir=(1, 0, 0), z_dir=P.NORMAL)


def above_deck(v):
    """Everything above the deck plane shifted by v."""
    return prism(slab(-P.TALL, BIG, v, BIG), -BIG, BIG)


def servo_box(d0, d1, grow, x0, x1):
    """Box round the servo section, in its tilted frame."""
    h = P.SERVO_W / 2 + grow
    return prism([P.servo_pt(d0, -h), P.servo_pt(d1, -h), P.servo_pt(d1, h), P.servo_pt(d0, h)], x0, x1)


# --------------------------------------------------------------------------------------------------- screw tables
def lid_screws():
    return [(s * P.SCREW_X, b) for s in (-1, 1) for b in P.SCREW_BACK]


def nose_screws():
    """x of the four countersunk belly screws into the front wedge."""
    return [s * x for s in (-1, 1) for x in P.NOSE_SCREW_X]


# --------------------------------------------------------------------------------------------------------- tub
def body_outline():
    """Side view of the tub: deck line, step up to the rounded rear ridge, rear wall (photo AWS71)."""
    y0, y1, r = P.LID_END_Y, P.REAR_Y, P.REAR_R
    with bd.BuildSketch(bd.Plane.YZ) as sk:
        with bd.BuildLine():
            k = r * DIAG
            bd.Polyline((y1, P.REAR_TOP - r), (y1, P.BELLY_Z), (P.SEAM_Y, P.BELLY_Z), (P.SEAM_Y, P.deck_z(P.SEAM_Y)),
                        (y0, P.deck_z(y0)), (y0, P.REAR_TOP), (y1 + r, P.REAR_TOP))
            bd.ThreePointArc((y1 + r, P.REAR_TOP), (y1 + r - k, P.REAR_TOP - r + k), (y1, P.REAR_TOP - r))
        bd.make_face()
    return sk.sketch


def cavity():
    """Inside of the tub: open under the lid, 45 degree roof under the ridge so that it prints and the wheels slide out."""
    y0, y1 = P.REAR_Y + P.REAR_WALL, P.SEAM_Y - P.RIB
    lip = P.deck_z(P.LID_END_Y) - P.FUSE
    return [(y1, P.FLOOR_Z), (y1, P.TALL), (P.LID_END_Y, P.TALL), (P.LID_END_Y, lip), (y0, lip - (P.LID_END_Y - y0)), (y0, P.FLOOR_Z)]


def shell():
    x_in = P.HALF_W - P.WALL
    t = bd.extrude(bd.Pos(-P.HALF_W, 0, 0) * body_outline(), amount=2 * P.HALF_W, dir=(1, 0, 0))
    t -= prism(cavity(), -x_in, x_in)
    t -= prism(slab(P.LID_FRONT - P.GAP - 1, P.LID_END, -P.LID_T, P.TALL), -x_in, x_in)       # lid seat
    # wheel wells: open belly, inner wall, low sloped front wall on the wheel's way out
    y0, y1, z1 = P.REAR_Y + P.REAR_WALL, P.WELL_Y1, P.WHEEL_D / 4
    t -= both(box(P.WELL_X, x_in, y0, y1, 0, P.FLOOR_Z + 1))
    walls = box(P.WELL_X - P.RIB, P.WELL_X, y0 - P.FUSE, y1 + P.RIB, P.BELLY_Z, P.TALL)
    walls -= above_deck(-P.LID_T)
    walls += prism([(y1, P.BELLY_Z), (y1, z1), (y1 + P.RIB, z1), (y1 + P.RIB, P.BELLY_Z)], P.WELL_X - P.FUSE, x_in + P.FUSE)
    inside = prism([(y0 - P.FUSE, 0), (y0 - P.FUSE, cavity()[4][1]), (P.LID_END_Y, cavity()[3][1] + P.FUSE), (P.LID_END_Y, P.TALL),
                    (P.SEAM_Y, P.TALL), (P.SEAM_Y, 0)], -BIG, BIG)
    t += both(walls & inside)
    # shelf under the front wedge
    return t + box(-P.HALF_W + P.WALL, P.HALF_W - P.WALL, P.SEAM_Y - P.FUSE, P.SEAM_Y + P.SHELF, P.BELLY_Z, P.BELLY_Z + P.SHELF_T)


def lid_bosses():
    """Columns under the four lid screws, tied into the side walls."""
    r, x_in = P.BOSS_R, P.HALF_W - P.WALL + P.FUSE
    out = None
    for b in P.SCREW_BACK:
        y = P.deck(b, -P.LID_T - P.BOSS_DEEP / 2)[0]
        front = P.SEAM_Y - P.RIB / 2 if b == P.SCREW_BACK[0] else y + r
        c = box(P.SCREW_X - r, x_in, y - r, front, P.FLOOR_Z - P.FUSE, P.TALL) - above_deck(-P.LID_T)
        out = c if out is None else out + c
    return both(out) - way_out()


def way_out():
    """Space the wheels sweep on their 45 degree way out from under the rear ridge."""
    r = (P.WHEEL_D / 2 + P.GAP) * DIAG
    y, z, far = P.WHEEL_Y + r, P.AXLE_Z - r, P.TALL
    return prism([(y, z), (y + far, z + far), (y, z + far)], -BIG, BIG)


def cradles():
    """Motor saddles, stop behind the gearbox, end stop below the solder tabs. The lid legs close front and top."""
    z0, rib, well_in = P.FLOOR_Z - P.FUSE, P.RIB, P.WELL_X - P.RIB
    mb = P.AXLE_Z - P.MOTOR_H / 2 - P.CRADLE_GAP
    y0, y1 = P.WHEEL_Y - P.MOTOR_W / 2 - P.CRADLE_GAP, P.WHEEL_Y + P.MOTOR_W / 2
    back, wall = P.MOTOR_X - P.MOTOR_BACK - P.CRADLE_GAP, P.REAR_Y + P.REAR_WALL - P.FUSE
    c = None
    for x in (back + P.SADDLE[0], well_in - P.SADDLE[1]):
        s = box(x, x + rib, wall, y1, z0, mb) + box(x, x + rib, wall, y0, z0, P.AXLE_Z)
        c = s if c is None else c + s
    c += box(back - rib, back, wall, y1, z0, P.AXLE_Z - P.STOP_LOW)
    return both(c)


def servo_seat():
    """Ear ribs and bed of the tilted servo; it drops in along the deck normal and the lid closes it."""
    x0, x1 = P.EAR_WX[0] - P.EAR_FIT, P.EAR_WX[1] + P.EAR_FIT
    front, rear = P.SERVO_W / 2, P.SERVO_W / 2 - P.SERVO_L
    z = P.FLOOR_Z - P.FUSE
    low = -P.SERVO_W / 2 - P.HOLD_CLEAR
    # bed: two ribs along the servo, 45 degree free, down to the floor
    a, b = P.servo_pt(front, low), P.servo_pt(rear + P.BED_SHORT, low)
    bed = None
    for x in (P.SERVO_X, P.SERVO_X1 - P.RIB):
        r = prism([(a[0], z), a, b, (b[0], z)], x, x + P.RIB)
        bed = r if bed is None else bed + r
    # rear fence with the ear rib in front of the slab's outer face
    h = P.SERVO_W / 2 - 2
    c, foot = P.servo_pt(rear - P.HOLD_CLEAR, h), P.servo_pt(rear - P.HOLD_CLEAR, low)
    y = foot[0] - P.POST_T
    fence = prism([(y, z), (y, c[1]), c, foot, (foot[0], z)], x1, P.MOTOR_X - P.MOTOR_TAIL - P.GAP)        # beside the motor's way out
    e = P.servo_pt(front + P.HOLD_CLEAR, h)
    toe = P.servo_pt(front + P.HOLD_CLEAR, low)
    fence += prism([(toe[0], z), toe, e, (e[0] + P.POST_T, e[1]), (e[0] + P.POST_T, z)], x1, x1 + P.EAR_POST_L)
    return bed + fence, box(x0, x1, P.servo_pt(front, low)[0], P.servo_pt(P.EAR_L / 2 - P.SERVO_OUT + P.GAP, low)[0], 0, P.FLOOR_Z)


def switch_seat():
    """Raised pad under the switch and the belly window that shows its slider."""
    half_l, w = P.SW_L / 2, P.SW_W / 2
    top = P.FLOOR_Z + P.SW_LIFT
    pad = box(-half_l - 1, half_l + 1, -w - 1, w + 1, P.FLOOR_Z - P.FUSE, top)
    window = box(-P.SW_SLOT[0] / 2, P.SW_SLOT[0] / 2, -P.SW_SLOT[1] / 2, P.SW_SLOT[1] / 2, 0, top + 1)
    m = P.SW_RELIEF[1]
    window += box(half_l + m - P.SW_RELIEF[0], half_l + m, -w - m, w + m, 0, top + 1)
    here = bd.Pos(P.SW_X, P.SW_Y, 0)
    return here * pad, here * window


def fence(x, y, sx, sy, h):
    """Low rib frame on the floor round a flat component."""
    inner = (sx + 2 * P.FENCE_GAP, sy + 2 * P.FENCE_GAP)
    frame = bd.Rectangle(inner[0] + 2 * P.FENCE_T, inner[1] + 2 * P.FENCE_T) - bd.Rectangle(*inner)
    return bd.extrude(bd.Pos(x, y, P.FLOOR_Z - P.FUSE) * frame, amount=h + P.FUSE)


def tub():
    t = soften(shell() + lid_bosses(), P.FIL)
    # rounded corners must not stand into the wedge
    x_in, y0 = P.HALF_W - P.WALL, P.SEAM_Y
    t -= box(-P.HALF_W, P.HALF_W, y0, y0 + P.TALL, P.BELLY_Z + P.SHELF_T, P.TALL)
    t -= both(box(x_in, P.HALF_W + 1, y0, y0 + P.TALL, 0, P.TALL))
    seat, ear_slot = servo_seat()
    t += cradles() + seat
    # the shaft leaves along the 45 degree way out of the wheel
    slot, well_in = P.SHAFT_SLOT / 2, P.WELL_X - P.RIB
    way = P.TALL
    k = slot * DIAG
    cy, cz = P.WHEEL_Y, P.AXLE_Z
    t -= both(x_rod(well_in - 1, P.WELL_X + 1, (cy, cz), slot)
              + prism([(cy - k, cz + k), (cy + k, cz - k), (cy + k + way, cz - k + way), (cy - k + way, cz + k + way)], well_in - 1, P.WELL_X + 1))
    for x, b in lid_screws():
        t -= rod(x, P.deck(b, -P.LID_T), P.INTO_DECK, P.TAP3_D / 2, P.BOSS_DEEP, back=1)
    for x in nose_screws():
        y, up = P.at_back(P.NOSE_SCREW_BACK), (0, 0, 1)
        t -= rod(x, (y, P.BELLY_Z), up, P.CLEAR_D / 2, P.INSERT_L, back=1)
        r0, r1 = P.CSK_SEAT_D / 2, P.CLEAR_D / 2
        t -= bd.Pos(x, y, P.BELLY_Z - 1) * bd.Cylinder(r0, 1, align=MIN)
        t -= bd.Pos(x, y, P.BELLY_Z) * bd.Cone(r0, r1, r0 - r1, align=MIN)
    pad, window = switch_seat()
    t += fence(P.BAT_X, P.BAT_Y, P.BAT_L, P.BAT_W, P.FENCE_BAT) + fence(P.SW_X, P.SW_Y, P.SW_L, P.SW_W, P.FENCE_SW) + pad
    t += box(P.ESC_X - P.ESC_PAD[0] / 2, P.ESC_X + P.ESC_PAD[0] / 2, P.ESC_Y - P.ESC_PAD[1] / 2, P.ESC_Y + P.ESC_PAD[1] / 2, P.FLOOR_Z - P.FUSE, P.FLOOR_Z + P.ESC_LIFT)
    return t - window - ear_slot


# --------------------------------------------------------------------------------------------------------- lid
def lid():
    d = prism(slab(P.LID_FRONT, P.LID_BACK, -P.LID_T, 0), -P.LID_HALF, P.LID_HALF)
    mid = P.deck((P.LID_FRONT + P.LID_BACK) / 2, -P.LID_T)
    under = d.faces().sort_by_distance((0, *mid))[0]
    d = bd.chamfer(under.edges(), P.LID_BEVEL)
    top = P.AXLE_Z + P.MOTOR_H / 2 + P.HOLD_CLEAR
    f0 = P.WHEEL_Y + P.MOTOR_W / 2 + P.HOLD_CLEAR
    rear, sink = P.WHEEL_Y + P.HOLD_AHEAD, -P.LID_T / 2
    g = P.LEG_GROOVE

    def hang(points, x0, x1):
        """Rib with the given bottom outline (rear to front), sunk into the lid plate."""
        ya, yb = points[0][0], points[-1][0]
        return prism([*points, (yb, P.deck_z(yb, sink)), (ya, P.deck_z(ya, sink))], x0, x1)
    d += both(hang([(rear, top), (f0 - g, top), (f0 - g, top + g / 2), (f0, top + g / 2), (f0, P.LEG_Z), (f0 + P.LEG_T, P.LEG_Z)], *P.LEG_X))
    bz, reach = P.FLOOR_Z + P.BAT_H + P.HOLD_CLEAR, P.BAT_W / 2 - 1
    for s in (-1, 1):
        x = P.BAT_X + s * P.HOLD_BAT_X
        d += hang([(P.BAT_Y - reach, bz), (P.BAT_Y + reach, bz)], x - P.RIB / 2, x + P.RIB / 2)
    # skirts hide the electronics from the arm slot
    for x, b1 in ((-P.SLOT_W / 2 - P.SKIRT_T, P.SKIRT_BACK[1]), (P.SLOT_W / 2, P.SKIRT_RIGHT)):
        d += hang([(P.at_back(b1), P.SKIRT_Z), (P.at_back(P.SKIRT_BACK[0]), P.SKIRT_Z)], x, x + P.SKIRT_T)
    side = P.POCKET_SIDE
    d -= servo_box(P.SERVO_W / 2 + side, P.SERVO_W / 2 - P.SERVO_L - side, P.HOLD_CLEAR, P.SLOT_W / 2 - 1, P.SERVO_X1 + side)
    d = soften(d, P.FIL)
    ear = P.EAR_L / 2 + P.GAP
    d -= servo_box(ear - P.SERVO_OUT, -ear - P.SERVO_OUT, P.HOLD_CLEAR, P.EAR_WX[0] - P.GAP, P.EAR_WX[1] + P.GAP)
    d -= prism(slab(*P.SLOT_BACK, -P.TALL, P.TALL), P.ARM_X - P.SLOT_W / 2, P.ARM_X + P.SLOT_W / 2)
    for s in (-1, 1):
        d -= deck_plane(P.EYE_BACK, 0, s * P.EYE_X) * bd.Pos(0, 0, -P.EYE_SINK) * bd.Cylinder(P.EYE_R + P.HOLD_CLEAR, P.TALL, align=MIN)
    for x, b in lid_screws():
        d -= rod(x, P.deck(b), P.INTO_DECK, P.CLEAR3_D / 2, P.INSERT_L, back=1)
    for x, b in P.PIN_HOLES:
        d -= rod(x, P.deck(b), P.INTO_DECK, P.PIN_D / 2, P.INSERT_L, back=1)
    return d


# -------------------------------------------------------------------------------------------------------- eyes
def dome(r, h, flat):
    """Spherical cap with base radius r cut flat at height h, where it is `flat` in radius."""
    drop = (r * r - flat * flat - h * h) / (2 * h)
    ball = bd.Pos(0, 0, -drop) * bd.Sphere(math.hypot(r, drop))
    return ball & bd.Cylinder(2 * r, h, align=MIN)


def eye(side):
    e = dome(P.EYE_R, P.EYE_H, P.PUPIL_D / 2) - dome(P.EYE_R - P.EYE_WALL, P.EYE_H - P.EYE_WALL - P.PUPIL_T, P.PUPIL_D / 2)
    e += bd.Cylinder(P.EYE_R - 1, P.EYE_FLOOR, align=MIN)
    e += bd.Pos(0, 0, -P.EYE_SINK) * bd.Cylinder(P.EYE_R, P.EYE_SINK, align=MIN)
    e -= bd.Pos(0, 0, P.EYE_H - P.PUPIL_T) * bd.Cylinder(P.PUPIL_D / 2 - P.FUSE, P.TALL, align=MIN)
    return deck_plane(P.EYE_BACK, 0, side * P.EYE_X) * e


def pupil(side):
    deep = P.PUPIL_T + P.PUPIL_KEY          # keyed into the white below the pocket: one two-colour print
    disc = bd.Pos(0, 0, P.EYE_H - deep) * bd.Cylinder(P.PUPIL_D / 2 - P.FUSE, deep, align=MIN)
    return deck_plane(P.EYE_BACK, 0, side * P.EYE_X) * disc


# --------------------------------------------------------------------------------------------------- front wedge
def gill():
    """Almond outline: two equal arcs."""
    h, w = P.GILL_L / 2, P.GILL_W / 2
    r = (h * h + w * w) / (2 * w)
    return (bd.Pos(0, r - w) * bd.Circle(r)) & (bd.Pos(0, w - r) * bd.Circle(r))


def wedge(gills=True):
    """Solid front wedge; `gills` are the almond pockets of AWS71, without them it takes the AWS67 plate screws."""
    y0, y1 = P.SEAM_Y + P.GAP / 2, P.FRONT_Y
    z0, z1 = P.BELLY_Z, P.BELLY_Z + P.SHELF_T + P.HOLD_CLEAR
    edge = P.SEAM_Y + P.SHELF + P.GAP
    toe = 0.3
    w = prism([(y1, toe), (y1, P.deck_z(y1)), (y0, P.deck_z(y0)), (y0, z0), (y1 - P.SHELF, z0)], -P.HALF_W, P.HALF_W)
    w -= box(-P.HALF_W + P.WALL - P.GAP, P.HALF_W - P.WALL + P.GAP, y0 - 1, edge, 0, z1)
    if gills:
        n = P.N_GILL - 1
        for i in range(P.N_GILL):
            here = deck_plane(P.GILL_BACK, 0, (2 * i / n - 1) * P.GILL_X)
            cut = bd.extrude(bd.Rot(0, 0, P.GILL_DEG) * gill(), amount=-P.GILL_DEEP)
            w -= here * bd.fillet(cut.edges().group_by(bd.Axis.Z)[0], P.GILL_ROUND)
    for x in nose_screws():
        bore = bd.Cylinder(P.BORE_D / 2, P.INSERT_L + P.BORE_ROOM + 1, align=MIN)
        bore = bd.fillet(bore.edges().sort_by(bd.Axis.Z)[-1], P.FIL)
        w -= bd.Pos(x, P.at_back(P.NOSE_SCREW_BACK), z1 - 1) * bore
    if not gills:
        for x, b in P.PLATE_SCREWS:
            w -= rod(x, P.deck(b), P.INTO_DECK, P.BORE_D / 2, P.TALL, back=1)
        # the blade lies flush in the slope; the printed edge stops short of its bend
        w -= prism(slab(-P.TALL, P.BLADE_IN + P.GAP, -P.BLADE_T, P.TALL), -BIG, BIG)
        w -= box(-BIG, BIG, P.FRONT_Y - P.EDGE_SHORT, BIG, -1, BIG)
    return w


# ------------------------------------------------------------------------------- AWS67: clear plate over steel blade
def blade():
    """0.5 mm steel strip on the slope, bent flat at the front edge so that its tip runs just over the floor."""
    t, lay = P.BLADE_T, P.FRONT_Y - 1.0
    tip = (P.FRONT_Y + P.BLADE_OUT, P.BLADE_GROUND + t / 2)
    start = P.deck(P.BLADE_IN, -t / 2)
    corner = (lay, P.deck_z(lay, -t / 2))
    with bd.BuildSketch(bd.Plane.YZ) as sk:
        with bd.BuildLine():
            bd.FilletPolyline(start, corner, tip, radius=P.BLADE_BEND_R)
        bd.trace(line_width=t)
    strip = bd.extrude(bd.Pos(-P.BLADE_W / 2, 0, 0) * sk.sketch, amount=P.BLADE_W, dir=(1, 0, 0))
    for x, b in P.PLATE_SCREWS:
        if b < P.BLADE_IN:
            strip -= rod(x, P.deck(b), P.INTO_DECK, P.CLEAR_D / 2, P.INSERT_L, back=1)
    return strip


def plate():
    """Clear polycarbonate cover on the wedge; it clamps the blade."""
    b0, b1 = P.PLATE_BACK
    half = P.HALF_W - 1
    p = bd.extrude(deck_plane(0) * (bd.Pos(0, -(b0 + b1) / 2 / math.cos(P.A)) * bd.Rectangle(2 * half, (b1 - b0) / math.cos(P.A))), amount=P.PLATE_T)
    for x, b in P.PLATE_SCREWS:
        p -= rod(x, P.deck(b, P.PLATE_T), P.INTO_DECK, P.CLEAR_D / 2, P.INSERT_L, back=1)
    return p


# --------------------------------------------------------------------------------------------------------- arm
def arm():
    """Cranked arm on the servo spline: hub, elbow low in the slot, long leg up to the propeller peg (photo AWS71)."""
    x0, x1 = P.ARM_X - P.ARM_W / 2, P.ARM_X + P.ARM_W / 2
    elbow, bend, top = ((P.at_back(b), z) for b, z in (P.ARM_ELBOW, P.ARM_BEND, P.ARM_TOP))
    pts = [(P.PIVOT_Y, P.PIVOT_Z), elbow, bend, top]
    r = P.ARM_T / 2
    a = x_rod(x0, x1, pts[0], P.ARM_HUB_R)
    for p, q in zip(pts, pts[1:]):
        d = bd.Vector(0, q[0] - p[0], q[1] - p[1])
        n = bd.Vector(0, -d.Z, d.Y).normalized() * r
        a += prism([(p[0] + n.Y, p[1] + n.Z), (q[0] + n.Y, q[1] + n.Z), (q[0] - n.Y, q[1] - n.Z), (p[0] - n.Y, p[1] - n.Z)], x0, x1)
        if q is not top:
            a += x_rod(x0, x1, q, r)
    a = soften(a, 1.5)
    peg = top_plane() * bd.Box(P.PEG, P.PEG, P.PROP_HUB[2] - 1, align=MIN)
    return a + peg


def top_plane():
    """End of the arm: z along the arm, x to the robot's right."""
    b, t = ((P.at_back(b), z) for b, z in (P.ARM_BEND, P.ARM_TOP))
    d = bd.Vector(0, t[0] - b[0], t[1] - b[1]).normalized()
    return bd.Plane(origin=(P.ARM_X, *t), x_dir=(1, 0, 0), z_dir=d)


def arm_axis(deg=0.0):
    """Direction of the long leg with the servo turned by deg."""
    return tuple(top_plane().z_dir.rotate(bd.Axis.X, deg))


def prop(span=P.PROP_SPAN):
    """Two-blade propeller cap, blades pitched opposite ways and tapering to the tips."""
    hx, hy, hz = P.PROP_HUB
    p = bd.Box(hx, hy, hz, align=MIN)
    r, t = span / 2, P.PROP_TIP / 2
    for s in (-1, 1):
        blade = bd.make_face(bd.Polyline((s * hx / 4, -P.PROP_ROOT / 2), (s * r, -t), (s * r, t), (s * hx / 4, P.PROP_ROOT / 2), close=True))
        p += bd.Pos(0, 0, hz / 2) * bd.Rot(s * P.PROP_PITCH, 0, 0) * bd.Pos(0, 0, -P.PROP_T / 2) * bd.extrude(blade, amount=P.PROP_T, dir=(0, 0, 1))
    p -= bd.Pos(0, 0, -1) * bd.Box(P.PEG + P.HOLD_CLEAR, P.PEG + P.HOLD_CLEAR, hz, align=MIN)
    return top_plane() * p


# ------------------------------------------------------------------------------------------------------- wheels
def wheel(side):
    """One-piece TPU wheel with tread and lightening holes, D-bore on the 3 mm shaft."""
    r, d = P.WHEEL_D / 2, P.SHAFT_D
    sk = bd.Circle(r) - bd.PolarLocations(r, P.TEETH) * bd.Rectangle(P.TOOTH_D, P.TOOTH_GAP)
    sk -= bd.PolarLocations(P.WHEEL_HOLE_PCR, P.WHEEL_HOLES) * bd.Circle(P.WHEEL_HOLE_R)
    bore = bd.Circle(d / 2 + P.SHAFT_FIT) & bd.Pos(0, -P.SHAFT_FLAT) * bd.Rectangle(2 * d, d)
    solid = bd.extrude(bd.Plane.YZ * (sk - bore), amount=P.WHEEL_W)
    return bd.Pos(side * P.WHEEL_X - P.WHEEL_W / 2, P.WHEEL_Y, P.AXLE_Z) * solid


# Parts that lie flat in the deck frame are handed to the spec in that frame, so they print flat.
TILTED = ("lid", "eye_r", "eye_l", "pupil_r", "pupil_l", "wedge", "wedge67", "plate", "blade")
TILT = {n: -P.DECK_DEG for n in TILTED}


def local(name):
    """The part in its own print frame; the spec turns it back by TILT about X."""
    return bd.Rot(-TILT.get(name, 0.0), 0, 0) * PARTS[name]()


PARTS = {
    "tub": tub, "lid": lid, "wedge": wedge, "wedge67": lambda: wedge(False), "plate": plate, "blade": blade,
    "prop67": lambda: prop(P.PROP67_SPAN), "arm": arm, "prop": prop,
    "eye_r": lambda: eye(1), "eye_l": lambda: eye(-1), "pupil_r": lambda: pupil(1), "pupil_l": lambda: pupil(-1),
    "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1),
}
