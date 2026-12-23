"""Nightwish manufactured parts. All are built in robot coordinates except the arm and horns (pivot frame) and the
wheel parts (axle frame)."""
import math

import build123d as bd
from scipy.spatial import ConvexHull

from .params import *  # noqa: F401,F403


# ---- helpers
def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def zcyl(x, y, r, z0, z1):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def xcyl(y, z, r, x0, x1):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def poly(*pts):
    """Polygon face with its normal toward +z whatever the winding, so faces fuse and extrude the right way."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    return bd.Polygon(*(pts if area > 0 else pts[::-1]), align=None)


def side_prism(pts, x0, x1):
    """(y, z) polygon extruded along x."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * poly(*pts), amount=x1 - x0, dir=(1, 0, 0))


def plan(sketch, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(sketch, amount=z1 - z0, dir=(0, 0, 1))


def both(part):
    """The part and its mirror image across the centre plane."""
    return part + bd.mirror(part, bd.Plane.YZ)


def _concave(part, e, faces):
    """True for an edge whose two faces meet in an inside corner (measured by probing the solid beside it)."""
    if len(faces) != 2:
        return False
    c = e @ 0.5
    n = [f.normal_at(c) for f in faces]
    d = (n[0] - n[1]) * PROBE
    return d.length > PROBE / 2 and part.is_inside(c + d) and part.is_inside(c - d)


REFUSED = []  # inside corners the kernel would not round, for inspection


def soften(part, r=SOFT_R, pick=lambda e: True):
    """Fillet the picked inside corners at r; a corner the kernel refuses is halved off and tried alone."""
    def key(e):
        return tuple(e @ 0.5)

    def run(solid, keys):
        now = [e for e in solid.edges() if any(math.dist(key(e), k) < PROBE for k in keys)]
        if not now:
            return solid
        try:
            out = solid.fillet(r, now)
            if out.is_valid and len(out.solids()) == 1:
                return out
        except Exception:  # noqa: BLE001 - kernel refusal: split the set
            pass
        if len(keys) == 1:
            REFUSED.append(keys[0])
            return solid
        return run(run(solid, keys[:len(keys) // 2]), keys[len(keys) // 2:])
    solid = part.solid()
    beside = {}
    for f in solid.faces():
        for e in f.edges():
            beside.setdefault(e, []).append(f)
    return run(solid, [key(e) for e in solid.edges() if pick(e) and _concave(solid, e, beside[e])])


def upright(e):
    return e.geom_type == bd.GeomType.LINE and abs((e % 0).Z) > UPRIGHT


def at_z(z):
    return lambda e: abs(e.bounding_box().min.Z - z) < PROBE and abs(e.bounding_box().max.Z - z) < PROBE


def rounded(sketch, r):
    return bd.fillet(sketch.vertices(), r)


def bore(z0, z1, r=INSERT_BORE / 2):
    """Blind insert bore along z with a round bottom (a flat one is a notch at the root of the thread)."""
    hole = zcyl(0, 0, r, z0, z1).solid()
    return hole.fillet(SOFT_R, [e for e in hole.edges() if at_z(z0)(e)])


def relief(x, y, sx, sy, z0, z1=TUB_TOP + EPS):
    """Rounded corner of a pocket that holds a square part: the round is cut into the walls, not into the pocket.
    (x, y) is the corner, (sx, sy) points from the pocket into the walls."""
    inset = SOFT_R * math.sqrt(0.5)
    return zcyl(x - sx * inset, y - sy * inset, SOFT_R + PRESS, z0, z1)


def hull(points):
    """Convex solid through the points: one face per hull plane."""
    planes = {}
    h = ConvexHull(points)
    for tri, eq in zip(h.simplices, h.equations):
        planes.setdefault(tuple(eq.round(6)), set()).update(tri)
    faces = []
    for eq, ids in planes.items():
        n = bd.Vector(*eq[:-1])
        c = sum((bd.Vector(*points[i]) for i in ids), bd.Vector()) / len(ids)
        frame = bd.Plane(origin=c, z_dir=n)
        local = {i: frame.to_local_coords(bd.Vector(*points[i])) for i in ids}
        loop = sorted(ids, key=lambda i: math.atan2(local[i].Y, local[i].X))
        faces.append(bd.Face(bd.Wire.make_polygon([points[i] for i in loop], close=True)))
    return bd.Solid(bd.Shell(faces))


# ---- tub
def _outline(inset=0.0):
    f, r, i = HALF_W - inset, REAR_HALF_W - inset, inset
    return poly((-r, REAR_Y + i), (r, REAR_Y + i), (r, ARCH_Y + i), (f, ARCH_Y + i), (f, FRONT_Y - i),
                      (-f, FRONT_Y - i), (-f, ARCH_Y + i), (-r, ARCH_Y + i))


def _plate_under():
    """(y, z) of the plate's underside from the top edge to the wedge nose, extended past both ends."""
    a, b = math.radians(RAMP_DEG), math.radians(UPPER_DEG)
    t = PLATE_T
    # offset both faces by t and intersect them
    n1, n2 = (math.sin(b), math.cos(b)), (math.sin(a), math.cos(a))
    c1 = n1[0] * PLATE_CREASE[0] + n1[1] * PLATE_CREASE[1] - t
    c2 = n2[0] * PLATE_CREASE[0] + n2[1] * PLATE_CREASE[1] - t
    det = n1[0] * n2[1] - n1[1] * n2[0]
    crease = ((c1 * n2[1] - c2 * n1[1]) / det, (n1[0] * c2 - n2[0] * c1) / det)
    top = (FRONT_Y, TUB_TOP)
    nose = (WEDGE_NOSE, (c2 - n2[0] * WEDGE_NOSE) / n2[1])
    return top, crease, nose


def _wedge(x0, x1):
    top, crease, nose = _plate_under()
    return side_prism([(FRONT_Y - EPS, BELLY), (FRONT_Y - EPS, top[1]), top, crease, nose, (nose[0], BELLY)], x0, x1)


def ramp_frame(x, s, lift=0.0):
    """Frame on the ramp's outer face, z along the face normal."""
    y, z = ramp_point(s, lift)
    return bd.Pos(x, y, z) * bd.Rot(-RAMP_DEG, 0, 0)


def _flare():
    """Right wedge's inner side widening toward the body, blended into the sloped front wall. Drawn at the floor and
    extruded along the edge where the two faces meet, so the blend follows the slope."""
    def inner(y):
        return FORK_IN - FORK_FLARE * (WEDGE_NOSE - y) / (WEDGE_NOSE - FRONT_Y)
    foot, top = (inner(FRONT_FOOT), FRONT_FOOT), (inner(FRONT_Y), FRONT_Y)
    aside, behind = foot[0] - 2 * SOFT_R, FRONT_Y - EPS
    face = poly((aside, behind), (aside, foot[1]), foot, (FORK_IN, WEDGE_NOSE), (FORK_IN + EPS, WEDGE_NOSE),
                (FORK_IN + EPS, behind))
    face = bd.fillet([v for v in face.vertices() if math.dist((v.X, v.Y), foot) < PROBE], SOFT_R)
    along = bd.Vector(top[0] - foot[0], top[1] - foot[1], TUB_TOP - BELLY)
    solid = bd.Pos(0, 0, BELLY) * bd.extrude(face, amount=along.length, dir=along.normalized())
    return solid & _wedge(aside - EPS, FORK_IN + EPS)


def _fork():
    """Right wedge: open-topped tray closed by the aluminium plate, solid at the nose round the two inserts."""
    shell = _wedge(FORK_IN, FORK_OUT)
    y1 = ramp_point(PLATE_SCREWS[0], -PLATE_T - INSERT_L / 2)[0] - BOSS_R  # solid nose round both screws
    tray = bd.Rectangle(PLATE_W - 2 * WALL, y1 - FRONT_Y)
    tray = plan(bd.Pos(PLATE_X, (y1 + FRONT_Y) / 2) * rounded(tray, CORNER_R), FLOOR, LID_TOP)
    shell += _flare()
    part = shell - tray
    for s in PLATE_SCREWS:
        part -= ramp_frame(PLATE_X, s, -PLATE_T) * bore(-INSERT_L - BORE_EXTRA, EPS)
    return part


def _skirt():
    """Right flank's lean: nothing at SKIRT_TOP, SKIRT at the floor, running out to nothing at the arch and the nose."""
    inner, x = HALF_W - EPS, HALF_W
    y0, y1 = ARCH_Y + CORNER_R, ARCH_Y + CORNER_R + SKIRT_RUN

    def back(y):
        return [(inner, y, BELLY), (inner, y, SKIRT_TOP)]

    def full(y):
        return back(y) + [(x + SKIRT, y, BELLY), (x, y, SKIRT_TOP)]
    rear = hull(back(y0) + [(x, y0, BELLY), (x, y0, SKIRT_TOP)] + full(y1))
    nose = hull(full(FRONT_Y) + [(inner, WEDGE_NOSE, BELLY), (x, WEDGE_NOSE, BELLY)])
    return rear + hull(full(y1) + full(FRONT_Y)) + (nose & _wedge(inner - EPS, x + SKIRT + EPS))


def motor_envelope(s, grow):
    """Gearbox + round can, `grow` larger on every side, side s."""
    x = s * MOTOR_X
    g0, g1 = x + s * (MOTOR_FACE - GEARBOX_L), x + s * MOTOR_FACE
    gb = box(g0 - s * grow, g1 + s * grow / 2, MOTOR_Y0 - grow, MOTOR_Y1 + grow, AXLE_Z - MOTOR_H / 2 - grow,
             AXLE_Z + MOTOR_H / 2 + grow)
    c0, c1 = sorted((x - s * (MOTOR_TAIL + TERMINALS), g0))
    can = xcyl(WHEEL_Y, AXLE_Z, MOTOR_W / 2 + grow, c0, c1) & box(
        c0, c1, MOTOR_Y0 - 1, MOTOR_Y1 + 1, AXLE_Z - MOTOR_H / 2 - grow, AXLE_Z + MOTOR_H / 2 + grow)
    return gb + can


def _motor_bay():
    """Right motor saddle: ribs from the rear wall to the cross wall, dropped over by the motor from above."""
    y0, y1 = REAR_Y + WALL / 2, MOTOR_Y1 + FIT + RIB
    x_can = MOTOR_X - MOTOR_TAIL + CAN_RIB
    x_step = MOTOR_X + MOTOR_FACE - GEARBOX_L - FIT - RIB
    ribs = box(x_can, x_can + RIB, y0, y1, BELLY, AXLE_Z)
    ribs += box(x_step, x_step + RIB, y0, WHEEL_Y, BELLY, AXLE_Z) + box(x_step, x_step + RIB, WHEEL_Y, y1, BELLY, AXLE_Z + MOTOR_H / 2)
    ribs += box(REAR_HALF_W - WALL - FACE_RIB, REAR_HALF_W - WALL / 2, y0, y1, BELLY, AXLE_Z)
    ribs += box(x_can, REAR_HALF_W - WALL / 2, MOTOR_Y1 + FIT, y1, BELLY, AXLE_Z + MOTOR_H / 2)
    up = motor_envelope(1, FIT)
    ribs -= up
    # straight drop-in path above the axle
    ribs -= box(MOTOR_X - MOTOR_TAIL - TERMINALS, MOTOR_X + MOTOR_FACE + FIT / 2, MOTOR_Y0 - FIT, MOTOR_Y1 + FIT, AXLE_Z, TUB_TOP)
    return ribs


def pocket_corners():
    """(x, y, sx, sy, floor z) of every inside corner that a square bought part sits in."""
    def ring(x0, x1, y0, y1, z):
        return [(x, y, sx, sy, z) for x, sx in ((x0, -1), (x1, 1)) for y, sy in ((y0, -1), (y1, 1))]
    sy0, sy1, ear = SERVO_Y - SERVO_W / 2 - FIT, FRONT_Y - WALL, EAR_T / 2 + FIT
    servo = [c for c in ring(SERVO_X - SERVO_D / 2 - FIT, WELL_X0, sy0, sy1, SERVO_Z - SERVO_L / 2) if c[2] < 0]
    ears = ring(SERVO_X + EAR_Z - ear, SERVO_X + EAR_Z + ear, sy0, sy1, FLOOR)
    h = BAT_L / 2 + FIT
    battery = ring(-h, h, BAT_Y - BAT_T / 2 - FIT, BAT_Y + BAT_T / 2 + FIT, FLOOR)
    board = [c for c in ring(ESC_X - ESC_T / 2 - FIT, ESC_X + ESC_T / 2 + FIT, ESC_Y - ESC_L / 2 - FIT,
                             ESC_Y + ESC_L / 2 + FIT, FLOOR) if c[2] > 0]
    g = FIT / 2
    switch = ring(SW_X - SW_W / 2 - g, SW_X + SW_W / 2 + g, SW_Y - SW_L / 2 - g, SW_Y + SW_L / 2 + g,
                  SW_Z - SW_H / 2 - g)
    face = MOTOR_X + MOTOR_FACE + g
    step = MOTOR_X + MOTOR_FACE - GEARBOX_L - FIT
    motors = [(s * x, y, s * sx, sy, FLOOR) for s in (1, -1) for x, sx in ((face, 1), (step, -1))
              for y, sy in ((MOTOR_Y0 - FIT, -1), (MOTOR_Y1 + FIT, 1)) if sx > 0 or sy > 0]
    return servo + ears + battery + board + switch + motors


def tub():
    shape = _outline()
    shape = bd.fillet([v for v in shape.vertices() if v.Y < FRONT_Y - 1], CORNER_R)  # the wedges carry the front corners
    body = plan(shape, BELLY, TUB_TOP)
    body -= plan(rounded(_outline(WALL), CORNER_R), FLOOR, TUB_TOP + EPS)
    body += both(_fork() + _skirt() + _motor_bay())
    body += side_prism([(FRONT_Y - EPS, BELLY), (FRONT_FOOT, BELLY), (FRONT_Y, TUB_TOP), (FRONT_Y - EPS, TUB_TOP)],
                       -FORK_IN, FORK_IN)  # sloped front between the forks

    # servo pocket: a wall behind, a wall on the left; the front wall and the arm well close the other two sides
    sy0, sy1 = SERVO_Y - SERVO_W / 2 - FIT, FRONT_Y - WALL
    sx0, sx1 = SERVO_X - SERVO_D / 2 - FIT, SERVO_FACE
    ear0, ear1 = SERVO_X + EAR_Z - EAR_T / 2 - FIT, SERVO_X + EAR_Z + EAR_T / 2 + FIT
    body += box(sx0 - RIB - 2 * SOFT_R, WELL_X1 + RIB, sy0 - RIB, sy0, BELLY, TUB_TOP)
    body += box(sx0 - RIB, sx0, sy0 - RIB, sy1 + EPS, BELLY, TUB_TOP)
    seat = SERVO_Z - SERVO_L / 2
    body += box(sx0, ear0, sy0 - EPS, sy0 + RIB, BELLY, seat) + box(sx0, ear0, sy1 - RIB, sy1 + EPS, BELLY, seat)
    body += box(sx0, sx0 + RIB, sy0 - EPS, sy1 + EPS, BELLY, seat)
    # arm well: right wall full height, left wall stands beside the ears and carries the servo's thrust
    body += box(WELL_X1, WELL_X1 + RIB, sy0 - RIB, sy1 + EPS, BELLY, TUB_TOP)
    body += box(ear1, WELL_X0, sy0 - EPS, sy1 + EPS, BELLY, seat)
    body -= box(WELL_X0, WELL_X1, sy0, FRONT_FOOT + EPS, PIVOT_Z - WELL_DROP, TUB_TOP + EPS)

    # battery: side stops and a low rear rail; the servo wall is its front stop
    by0 = BAT_Y - BAT_T / 2 - FIT
    stop = box(BAT_L / 2 + FIT, BAT_L / 2 + FIT + RIB, by0 - RIB, sy0 - EPS, BELLY, BAT_Z)
    rail = box(BAT_L / 2 - RAIL, BAT_L / 2 + FIT + RIB, by0 - RIB, by0, BELLY, BAT_Z)
    body += both(stop + rail)

    # ESC on edge against the arm well's right wall: end stop and an outer lip
    ex1, ey0 = ESC_X + ESC_T / 2 + FIT, ESC_Y - ESC_L / 2 - FIT
    body += box(ex1, ex1 + RIB, ESC_Y - RAIL, ESC_Y + RAIL, BELLY, ESC_Z)
    body += box(ex1, HALF_W - WALL / 2, ESC_Y - RIB / 2, ESC_Y + RIB / 2, BELLY, ESC_Z)
    for y in (ey0 - RIB, ESC_Y + ESC_L / 2 + FIT):  # end stops on the board's outer edge, clear of the leads
        body += box(ESC_X + ESC_LIP, ex1 + RIB, y, y + RIB, BELLY, ESC_Z + ESC_H / 4)
        body += box(ex1, ex1 + RIB, min(y, ESC_Y), max(y + RIB, ESC_Y), BELLY, ESC_Z)

    # switch tray: a U-shaped sleeve on a pillar, the lid closes it
    z0 = SW_Z - SW_H / 2 - FIT / 2
    x0, x1 = SW_X - SW_W / 2 - FIT / 2, SW_X + SW_W / 2 + FIT / 2
    y0, y1 = SW_Y - SW_L / 2 - FIT / 2, SW_Y + SW_L / 2 + FIT / 2
    body += box(x0 - RIB, x1 + RIB, y0 - RIB, sy1 + EPS, BELLY, TUB_TOP) - box(x0, x1, y0, y1, z0, TUB_TOP + EPS) \
        - box(SW_X - SW_LEVER_W / 2, x1 + RIB + EPS, y0 + SW_LIP, y1 - SW_LIP, FLOOR, z0 + EPS)

    # lid columns with heat-set inserts, solid down to the bed
    for x, y in LID_SCREWS:
        front = y > ARCH_Y
        y0, y1 = (y - BOSS_R, FRONT_Y - WALL / 2) if front else (REAR_Y + WALL / 2, MOTOR_Y0 - FIT)
        body += both(box(x - BOSS_R, (HALF_W if front else REAR_HALF_W) - WALL / 2, y0, y1, BELLY, TUB_TOP))
        body -= both(bd.Pos(x, y, TUB_TOP) * bore(-INSERT_L - BORE_EXTRA, EPS))

    # servo lead channel, and room for the lid's screw bosses
    body -= box(sx0 - RIB - EPS, sx0 + RIB + EPS, SERVO_Y - LEAD_W / 2, SERVO_Y + LEAD_W / 2, FLOOR, TUB_TOP + EPS)
    # and on under the servo and the arm well to the board
    body -= box(sx0 - RIB - EPS, WELL_X1 + RIB + EPS, SERVO_Y - LEAD_W / 2, SERVO_Y + LEAD_W / 2, FLOOR, FLOOR + LEAD_W)
    for x, y in lid_bosses():
        body -= zcyl(x, y, BOSS_R + BOSS_ROOM, LID_TOP - INSERT_L - RUN, TUB_TOP + EPS)

    # shaft slots, open at the top so motor and shaft lift out together, then the motors' own envelopes
    slot = MOTOR_BOSS_D / 2 + FIT
    for s in (1, -1):
        x0, x1 = sorted((s * (REAR_HALF_W - WALL - 1), s * (REAR_HALF_W + EPS)))
        body -= xcyl(WHEEL_Y, AXLE_Z, slot, x0, x1) + box(x0, x1, WHEEL_Y - slot, WHEEL_Y + slot, AXLE_Z, TUB_TOP + EPS)
        x0, x1 = sorted((s * (MOTOR_X - MOTOR_TAIL - TERMINALS), s * (MOTOR_X + MOTOR_FACE + FIT / 2)))
        body -= motor_envelope(s, FIT) + box(x0, x1, MOTOR_Y0 - FIT, MOTOR_Y1 + FIT, AXLE_Z, TUB_TOP + EPS)
    corners = pocket_corners()
    body = soften(body, SOFT_R, lambda e: upright(e) and all(
        math.hypot(e.center().X - x, e.center().Y - y) > FIT for x, y, *_ in corners))
    for c in corners:
        body -= relief(*c)
    return body


# ---- lid, cowl, plates
def lid_bosses():
    return [(s * x, y) for x, y in WING_SCREWS for s in (1, -1)] + list(COWL_SCREWS)


def _lead_channel(z1):
    x1 = SERVO_X - SERVO_D / 2 - FIT
    slot = box(x1 - LEAD_GAP, x1 + EPS, SERVO_Y - LEAD_W / 2, SERVO_Y + LEAD_W / 2, 0, z1).solid()
    return slot.fillet(SOFT_R, [e for e in slot.edges() if upright(e) and e.center().X < x1])


def lid():
    part = plan(rounded(_outline(), CORNER_R), TUB_TOP, LID_TOP)
    bosses = lid_bosses()
    for x, y in bosses:
        part += zcyl(x, y, BOSS_R, LID_TOP - INSERT_L - EPS, TUB_TOP + EPS)

    def pad(x, y, size, z):
        return box(x - size[0] / 2, x + size[0] / 2, y - size[1] / 2, y + size[1] / 2, z + SNUG, TUB_TOP + EPS)
    part += both(pad(MOTOR_X + MOTOR_FACE - GEARBOX_L / 2, WHEEL_Y, PAD_MOTOR, AXLE_Z + MOTOR_H / 2))
    for x, y in COWL_SCREWS:  # these two bosses run on down to hold the battery
        part += zcyl(x, y, BOSS_R, BAT_Z + BAT_H / 2 + SNUG, TUB_TOP + EPS)
    part += pad(ESC_X, ESC_Y + PAD_ESC_Y, PAD_ESC, ESC_Z + ESC_H / 2)
    # openings: servo top under the cowl, arm well
    part -= box(COWL_X0 + LEAD_GAP + COWL_T, WELL_X1, COWL_Y0 + COWL_T, FRONT_Y - WALL, 0, LID_TOP + EPS)
    part -= box(WELL_X0, WELL_X1, COWL_Y0 + COWL_T, FRONT_Y + EPS, 0, LID_TOP + EPS)
    part -= _lead_channel(LID_TOP + EPS)
    x0, y0, y1 = COWL_X0 + LEAD_GAP + COWL_T, COWL_Y0 + COWL_T, FRONT_Y - WALL
    corners = [(x0, y0, -1, -1), (x0, y1, -1, 1)]  # the servo's square corners pass through here
    part = soften(part, SOFT_R, lambda e: all(math.hypot(e.center().X - x, e.center().Y - y) > FIT for x, y, *_ in corners))
    for c in corners:
        part -= relief(*c, 0, LID_TOP + EPS)
    # switch: lever slot, widened at the ON end so a fingertip or tweezers reach the slider
    x0, x1 = SW_X - SW_LEVER_W / 2, SW_X + SW_W / 2 + SW_REACH
    for w, y0, y1 in ((SW_LEVER_W, SW_Y - SW_THROW / 2, SW_Y + SW_THROW / 2),
                      (x1 - x0, SW_Y + SW_THROW / 4, SW_Y + SW_L / 2 + SW_REACH)):
        hole = bd.Pos(x0 + w / 2, (y0 + y1) / 2) * rounded(bd.Rectangle(w, y1 - y0), SW_SLOT_R)
        part -= plan(hole, 0, LID_TOP + EPS)
    for x, y in bosses:
        part -= zcyl(x, y, INSERT_BORE / 2, 0, LID_TOP + EPS)
    for x, y in LID_SCREWS:
        part -= both(zcyl(x, y, SCREW_HOLE / 2, 0, LID_TOP + EPS))
    return part


def cowl():
    """Five-sided cover over the servo's upper end; its roof holds the servo down."""
    def rect(x0, x1, y0, y1):
        return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rectangle(x1 - x0, y1 - y0)
    (xa, ya), (xb, _) = COWL_SCREWS
    foot = rect(COWL_X0, COWL_X1, COWL_Y0, COWL_Y1) + rect(xa - BOSS_R, xb + BOSS_R, ya - BOSS_R, COWL_Y0 + EPS)
    part = box(COWL_X0, COWL_X1, COWL_Y0, COWL_Y1, LID_TOP, COWL_TOP) + plan(foot, LID_TOP, LID_TOP + COWL_T)
    part = soften(part)
    part -= box(COWL_X0 + LEAD_GAP + COWL_T, COWL_X1 - COWL_T, COWL_Y0 + COWL_T, FRONT_Y - WALL, 0, COWL_TOP - COWL_T)
    part -= _lead_channel(COWL_TOP - COWL_T)
    ear1 = SERVO_X + EAR_Z + EAR_T / 2 + FIT
    for y, sy in ((COWL_Y0 + COWL_T, -1), (FRONT_Y - WALL, 1)):
        part -= relief(COWL_X0 + LEAD_GAP + COWL_T, y, -1, sy, 0, COWL_TOP - COWL_T)
    part -= box(ear1 - EPS, COWL_X1 + EPS, COWL_Y0 + COWL_T, FRONT_Y - WALL, 0, SERVO_Z + SERVO_L / 2 + FIT)
    for x, y in COWL_SCREWS:
        part -= zcyl(x, y, SCREW_HOLE / 2, 0, LID_TOP + COWL_T + EPS)
    return part


def _bent_strip():
    """Plate profile in (y, z): two flanges of PLATE_T joined by a bend."""
    a, b = math.radians(RAMP_DEG), math.radians(UPPER_DEG)
    outer = [PLATE_TOP, PLATE_CREASE, PLATE_TIP]
    _, crease, _ = _plate_under()
    n1, n2 = (math.sin(b), math.cos(b)), (math.sin(a), math.cos(a))
    under = [(PLATE_TIP[0] - PLATE_T * n2[0], PLATE_TIP[1] - PLATE_T * n2[1]), crease,
             (PLATE_TOP[0] - PLATE_T * n1[0], PLATE_TOP[1] - PLATE_T * n1[1])]
    face = poly(*outer, *under)

    def near(p, r, f):
        v = min(f.vertices(), key=lambda q: math.hypot(q.X - p[0], q.Y - p[1]))
        return bd.fillet([v], r)
    face = near(PLATE_CREASE, PLATE_BEND_R, face)
    return near(crease, PLATE_BEND_R + PLATE_T, face)


def fork_plate(side):
    part = bd.Pos(FORK_IN, 0, 0) * bd.extrude(bd.Plane.YZ * _bent_strip(), amount=PLATE_W, dir=(1, 0, 0))
    for s in PLATE_SCREWS:
        part -= ramp_frame(PLATE_X, s) * bd.Cylinder(SCREW_HOLE / 2, 6 * PLATE_T)
    return part if side > 0 else bd.mirror(part, bd.Plane.YZ)


# ---- arm and horns (pivot frame: origin on the servo axis, x = 0 at the arm's mid plane)
def _rel(p):
    return pivot_rel(*p)


def _horn_frame():
    """Frame at the horns' base: x = robot x, y = along the horns, z = plate normal."""
    y, z = _rel(HORN_BASE)
    return bd.Pos(0, y, z) * bd.Rot(HORN_LEAN, 0, 0)


def arm():
    def circle(c, r):
        return bd.Pos(*_rel(c)) * bd.Circle(r)

    big = 2 * OUTER_R
    ic = _rel(INNER_C)
    disc = circle(OUTER_C, OUTER_R)
    # keep the crescent ahead of the hub and above the tip cut
    t = math.radians(TIP_DEG)
    tip = poly(ic, (ic[0] + big * math.cos(t), ic[1] + big * math.sin(t)),
                     (ic[0] + big, ic[1] - big), (ic[0] - big, ic[1] - big))
    crest = _rel((HORN_BASE[0], OUTER_C[1] + math.sqrt(OUTER_R ** 2 - (HORN_BASE[0] - OUTER_C[0]) ** 2)))
    rear, front = _rel(ARM_REAR), _rel((INNER_C[0] - math.sqrt(INNER_R ** 2 - (INNER_START_Z - INNER_C[1]) ** 2),
                                        INNER_START_Z))
    root = poly((-HUB_R, 0), rear, crest, (front[0] + CREST_RUN, crest[1]), front, ROOT_FRONT, (HUB_R, 0))
    profile = (disc - tip) + root + bd.Circle(HUB_R) - circle(INNER_C, INNER_R)
    profile = profile.faces().sort_by(bd.SortBy.AREA)[-1]
    part = bd.Pos(-ARM_T / 2, 0, 0) * bd.extrude(bd.Plane.YZ * profile, amount=ARM_T, dir=(1, 0, 0))
    for y, z, r in ARM_HOLES:
        part -= xcyl(*_rel((y, z)), r, -ARM_T, ARM_T)
    part -= xcyl(0, 0, SPLINE_D / 2, -ARM_T, -ARM_T / 2 + SPLINE_DEPTH) + xcyl(0, 0, SCREW_HOLE / 2, -ARM_T, ARM_T)
    # slot for the horns' tab and its cross screw
    part -= _horn_frame() * bd.Pos(0, 1 - HORN_TAB / 2, 0) * bd.Box(HORN_W + FIT, HORN_TAB + 2, HORN_T + FIT)
    return part


def horns():
    """Devil-horn V, cut flat from one sheet of print, with a tab into the arm's crest."""
    h, tip = HORN_SPREAD / 2, HORN_TIP / 2
    v = poly((-HORN_W / 2 - 1, HORN_SEAT), (HORN_W / 2 + 1, HORN_SEAT), (h + tip, HORN_L), (h - tip, HORN_L),
             (0, HORN_SEAT + HORN_W), (tip - h, HORN_L), (-h - tip, HORN_L))
    tab = HORN_TAB - FIT
    face = v + bd.Pos(0, (HORN_SEAT + 1 - tab) / 2) * bd.Rectangle(HORN_W, HORN_SEAT + 1 + tab)
    return _horn_frame() * bd.Pos(0, 0, -HORN_T / 2) * bd.extrude(face, amount=HORN_T)


# ---- wings
def _wing_face():
    """Right wing outline: smooth outer edge, scalloped trailing edge between the claw tips."""
    (ri, ro), claws = WING_ROOT, WING_CLAWS
    edges = [bd.Line(ri, ro), bd.Spline(ro, *WING_EDGE, claws[0])]
    for a, b in zip(claws, claws[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        edges.append(bd.ThreePointArc(a, ((a[0] + b[0]) / 2 + WING_SCALLOP * dy / n,
                                          (a[1] + b[1]) / 2 - WING_SCALLOP * dx / n), b))
    edges.append(bd.Line(claws[-1], ri))
    face = bd.make_face(bd.Curve() + edges)
    tips = [v for v in face.vertices() if any(math.dist((v.X, v.Y), c) < PROBE for c in claws)]
    return bd.fillet(tips, CLAW_R)


def wing(side):
    face = _wing_face()
    part = plan(face, WING_Z, WING_Z + WING_T)
    for x, y in WING_SCREWS:
        part += zcyl(x, y, WING_BOSS_R, LID_TOP, WING_Z + EPS)
    part = soften(part, SOFT_R, at_z(WING_Z))
    for x, y in WING_SCREWS:
        part -= zcyl(x, y, SCREW_HOLE / 2, 0, WING_Z + WING_T + EPS)
    return part if side > 0 else bd.mirror(part, bd.Plane.YZ)


# ---- wheels (axle frame: +x outboard)
def hub():
    part = xcyl(0, 0, RIM_D / 2, -WHEEL_W / 2, WHEEL_W / 2)
    part -= xcyl(0, 0, RIM_D / 2 - RIM_T, WHEEL_W / 2 - HUB_DISH, WHEEL_W)
    part += xcyl(0, 0, HUB_BOSS_R, -WHEEL_W / 2, WHEEL_W / 2 - 1.0)
    bore = xcyl(0, 0, SHAFT_D / 2 - PRESS, -WHEEL_W, SHAFT_TIP + MOTOR_X - WHEEL_X + SHAFT_END)
    return part - (bore & box(-WHEEL_W, WHEEL_W, -SHAFT_D, SHAFT_D, -SHAFT_D, SHAFT_FLAT + PRESS))


def tyre():
    ring = xcyl(0, 0, WHEEL_D / 2, -WHEEL_W / 2, WHEEL_W / 2) - xcyl(0, 0, RIM_D / 2 - 2 * PRESS, -WHEEL_W, WHEEL_W)
    pitch = 360 / LUGS
    gap = math.pi * WHEEL_D / LUGS * TREAD_GAP
    for i in range(LUGS):
        x0, x1 = ((-WHEEL_W, TREAD_LAND) if i % 2 else (-TREAD_LAND, WHEEL_W))
        ring -= bd.Rot(i * pitch, 0, 0) * box(x0, x1, -gap / 2, gap / 2, WHEEL_D / 2 - LUG_DEPTH, WHEEL_D)
    return ring


PARTS = {
    "tub": tub, "lid": lid, "cowl": cowl, "arm": arm, "horns": horns, "hub": hub, "tyre": tyre,
    "plate_r": lambda: fork_plate(1), "plate_l": lambda: fork_plate(-1),
    "wing_r": lambda: wing(1), "wing_l": lambda: wing(-1),
}
