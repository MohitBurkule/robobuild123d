"""UnorthodoX parts, one function per made part, in world coordinates at rest (wheels and hubs: axle frame)."""
import math

import build123d as bd
import numpy as np
from scipy.spatial import ConvexHull

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits, given in any order."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, abs(z1 - z0))


def along_x(face, x0, x1):
    """Extrude a (y, z) face along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * face, x1 - x0)


def polygon(*points):
    return bd.make_face(bd.Polyline(*points, close=True))


def both(part):
    """The part and its mirror image left / right."""
    return part + bd.mirror(part, bd.Plane.YZ)


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def hull(points):
    """Convex solid through the given corners, with whole planar faces."""
    pts = np.asarray(points, float)
    h = ConvexHull(pts)
    planes = {}
    for simplex, eq in zip(h.simplices, h.equations):
        planes.setdefault(tuple(np.round(eq, 5)), set()).update(simplex)
    faces = []
    for eq, idx in planes.items():
        n, ring = np.array(eq[:3]), pts[sorted(idx)]
        mid = ring.mean(axis=0)
        u = (ring[0] - mid) / np.linalg.norm(ring[0] - mid)
        ang = np.arctan2((ring - mid) @ np.cross(n, u), (ring - mid) @ u)
        faces.append(bd.Face(bd.Wire.make_polygon([tuple(p) for p in ring[np.argsort(ang)]])))
    return bd.Solid(bd.Shell(faces))


# ------------------------------------------------------------------------------------------------ tub
def body_hull(inset=0.0, z0=P.BELLY_Z, z1=P.LID_Z0):
    """Body outline: a little narrower at the back, rear wall sloping out to the floor."""
    front, rear = P.FRONT_HW - inset, P.REAR_HW - inset

    def rear_y(z):
        return P.REAR_TOP_Y + inset + (P.REAR_LOW_Y - P.REAR_TOP_Y) * (P.LID_Z0 - z) / (P.LID_Z0 - P.BELLY_Z)
    return hull([(s * x, y, z) for s in (1, -1) for z in (z0, z1) for x, y in ((front, P.FRONT_Y - inset), (rear, rear_y(z)))])


def cavity():
    """Inside of the tub with rounded corners, open at the top."""
    solid = body_hull(P.WALL, P.DECK_Z, P.LID_Z0 + P.RUN)
    top = solid.edges().group_by(bd.Axis.Z)[-1]
    return solid.fillet(P.BLEND, [e for e in solid.edges() if e not in top])


def lid_screws():
    return [(s * x, y) for s in (1, -1) for x, y in (P.LID_SCREW_F, P.LID_SCREW_R)]


def lid_column(x, y, front):
    """Screw column that flares into the walls, so no sharp inside corner lies near the thread; hangs from the wall on a 45 degree foot."""
    reach, z0 = P.LID_SCREW_L + P.RUN, P.LID_Z0 - P.LID_SCREW_L - P.RUN
    if front:
        wall = [(P.FRONT_HW, y - P.COL_FLARE), (P.FRONT_HW, P.FRONT_Y), (x - P.COL_FLARE / 2, P.FRONT_Y)]
    else:
        wall = [(x - P.COL_FLARE, P.REAR_TOP_Y), (x + P.COL_FLARE, P.REAR_TOP_Y)]
    ring = (bd.Pos(x, y) * bd.Circle(P.COL_R)).edges()
    plan = bd.make_hull(ring + bd.Polyline(*wall, close=len(wall) > 2).edges())
    col = bd.Pos(0, 0, z0 - reach) * bd.extrude(plan, P.LID_Z0 - z0 + reach)
    # underside slopes back to the wall
    d = (1, 1) if front else (0, -1)
    n = bd.Vector(-d[0], -d[1], -1).normalized()
    foot = bd.Plane(origin=(x - d[0] * P.COL_R, y - d[1] * P.COL_R, z0), z_dir=n)
    return bd.split(col, foot, keep=bd.Keep.BOTTOM)


def post(x0, x1, y0, y1, z1):
    return span(x0, x1, y0, y1, P.DECK_Z - P.EPS, z1)


def drive_bay():
    """Right side: wall that takes the gearbox face, ribs beside the gearbox, stop behind the motor, wheel well."""
    wall = P.MOTOR_FACE_X + P.SEAT
    half = P.MOTOR_W / 2 + P.POCKET
    out = post(wall, P.WELL_X0, P.AXLE_Y - P.WELL_HY - P.WALL, P.AXLE_Y + P.WELL_HY + P.WALL, P.LID_Z0 - P.GAP)
    for s in (1, -1):
        y = P.AXLE_Y + s * half
        out += post(wall - P.COL_R * 2, wall + P.EPS, y, y + s * P.RIB, P.AXLE_Z + P.MOTOR_H / 4)
        well = P.AXLE_Y + s * P.WELL_HY
        out += post(P.WELL_X0 - P.EPS, P.WELL_X1 + P.WALL, well, well + s * P.WALL, P.AXLE_Z)
    out += post(P.WELL_X1, P.WELL_X1 + P.WALL, P.AXLE_Y - P.WELL_HY, P.AXLE_Y + P.WELL_HY, P.AXLE_Z)
    for s in (1, -1):     # rails that locate the loose spacer between the motors
        y = P.AXLE_Y + s * (P.SPACER_W / 2 + P.FIT)
        out += post(P.RIB, P.RIB * 3, y, y + s * P.WALL, P.AXLE_Z - P.RUN)
    out += post(P.MOTOR_BACK + P.RIB, wall - P.RIB, P.AXLE_Y - P.RIB, P.AXLE_Y + P.RIB, P.AXLE_Z - P.MOTOR_H / 2 - P.FIT)
    return out


def servo_seat():
    """Rear wall with a lip over the case, ledges under it, stop at the gear end."""
    x0, x1 = P.REAR_WALL
    y = P.SERVO_Y0 - P.FIT
    out = post(x0, x1, y - P.RIB, y, P.SERVO_TOP + P.FIT + P.LIP)
    out += span(x0, x1, y - P.EPS, P.SERVO_Y0 + P.LIP_REACH, P.SERVO_TOP + P.FIT, P.SERVO_TOP + P.FIT + P.LIP)
    out += post(x0, x1, y - P.EPS, P.SERVO_Y0 + P.RIB, P.SERVO_Z0)
    out -= span(x0 + P.COL_R, x1 - P.COL_R, y - 2 * P.RIB, y + P.EPS / 5, P.SERVO_Z0 + P.RUN, P.SERVO_TOP - 2 * P.RIB)
    edge = P.SERVO_FACE_X - P.FIT
    out += post(edge - P.RIB, edge, P.ESC_Y - P.BAT_H / 2, P.ESC_Y + P.BAT_H / 2, P.ARM_LOW_Z - P.RUN)
    out += post(edge - P.EPS, edge + P.RIB, P.ESC_Y - P.BAT_H / 2, P.ESC_Y + P.BAT_H / 2, P.SERVO_Z0)
    ledge = P.SERVO_BASE_X - P.RIB / 2
    return out + post(ledge - P.RIB, ledge, P.ESC_Y - P.RIB, P.ESC_Y + P.BAT_H / 2, P.SERVO_Z0)


def tray(x, y, length, width, z0, z1):
    """Four corner posts that carry a board or pack at z0 and stop it sideways up to z1."""
    out = None
    for sx in (1, -1):
        for sy in (1, -1):
            cx, cy = x + sx * length / 2, y + sy * width / 2
            out = post(cx - sx * P.RUN, cx + sx * P.POCKET, cy - sy * P.RIB, cy + sy * P.POCKET, z0) + out if out else \
                post(cx - sx * P.RUN, cx + sx * P.POCKET, cy - sy * P.RIB, cy + sy * P.POCKET, z0)
            out += post(cx + sx * P.FIT, cx + sx * (P.FIT + P.RIB), cy - sy * P.RIB * 2, cy + sy * (P.FIT + P.WALL), z1)
            out += post(cx - sx * P.RIB * 2, cx + sx * (P.FIT + P.EPS), cy + sy * P.FIT, cy + sy * (P.FIT + P.WALL), z1)
    return out


def switch_posts():
    """Two posts under the switch's ears; the lid covers its screws."""
    x, y = P.SWITCH_XY
    out = None
    for s in (1, -1):
        end = y + s * (P.SW_L / 2 + P.FIT)
        p = post(x - P.SW_W / 2, P.FRONT_HW - P.WALL, y + s * (P.SW_BODY_L / 2 + P.POCKET), end, P.SW_SEAT)
        p -= span(0, P.FRONT_HW, y - P.SW_L, y + P.SW_L, 0, P.SW_SEAT - P.SWITCH_SCREW_L - P.RUN)
        out = out + p if out else p
    return out


def fender():
    """Right fender: flared skirt over the scoop's bottom corner plus the long strip that runs out to the rear corner."""
    (fx, fy), (rx, ry), (nx, ny, nz) = P.FENDER_LOW_F, P.FENDER_LOW_R, P.FENDER_NOTCH
    top = P.LID_Z0

    def wall_x(y, inset=0.0):
        t = (P.FRONT_Y - y) / (P.FRONT_Y - P.REAR_TOP_Y)
        return P.FRONT_HW + (P.REAR_HW - P.FRONT_HW) * t - inset

    def skirt(d):
        """The flared block, its outer face moved in by d."""
        front = P.FRONT_Y - d
        z0 = P.WEB_Z0 + P.EPS - 2 * d
        return hull([(wall_x(front, 1), front, z0), (wall_x(front, 1), front, top - d), (wall_x(front) - d, front, top - d),
                     (wall_x(ny, 1), ny + d, z0), (wall_x(ny, 1), ny + d, top - d), (wall_x(ny) - d, ny + d, top - d),
                     (nx - d, ny + d, nz), (rx - d, ry + d, z0), (fx - d, fy - d, z0)])
    out = skirt(0) - skirt(P.WALL)
    strip = hull([(wall_x(ny, 1), ny, top), (wall_x(ny), ny, top), (nx, ny, nz), (wall_x(ny, 1), ny, nz - (nx - wall_x(ny, 1))),
                  (P.REAR_HW + P.EPS / 10, P.REAR_TOP_Y + P.WALL, top), (P.REAR_HW - 1, P.REAR_TOP_Y + P.WALL, top),
                  (P.REAR_HW - 1, P.REAR_TOP_Y + P.WALL, top - P.WALL)])
    return (out + strip) - body_hull(P.WALL / 2, 0, top + P.EPS)


def tub_body():
    """Tub before its inside corners are rounded and its screw pilots are cut."""
    shell = body_hull() - cavity()
    out = shell + both(fender())
    # the front is low between the arms, where the photo looks down on the battery
    out -= span(P.SLOT_X0, P.SLOT_X1, P.FRONT_Y - P.WALL - P.EPS, P.FRONT_Y + P.EPS, P.WINDOW_Z, P.LID_Z0 + P.EPS)
    out += both(drive_bay()) + servo_seat() + switch_posts()
    out += tray(P.BAT_X, P.BAT_Y, P.BAT_L, P.BAT_W, P.BAT_Z - P.BAT_H / 2, P.BAT_Z)
    out += tray(P.ESC_X, P.ESC_Y, P.ESC_L, P.ESC_W, P.ESC_Z - P.ESC_H / 2, P.ESC_Z)
    inside = body_hull(P.WALL / 2, P.DECK_Z - P.EPS, P.LID_Z0)
    cols = both(lid_column(*P.LID_SCREW_F, front=True) + lid_column(*P.LID_SCREW_R, front=False))
    for x, y in P.FOOT_SCREWS:
        cols += rod_z(P.COL_R, P.DECK_Z - P.EPS, P.FOOT_Z0, x, y)
    out += cols & inside
    # wheel openings and shaft slots
    out -= both(span(P.WELL_X0, P.WELL_X1, P.AXLE_Y - P.WELL_HY, P.AXLE_Y + P.WELL_HY, 0, P.DECK_Z))
    slot = span(P.MOTOR_FACE_X, P.WELL_X0 + P.EPS, P.AXLE_Y - P.SHAFT_SLOT / 2, P.AXLE_Y + P.SHAFT_SLOT / 2, P.AXLE_Z, P.LID_Z0)
    out -= both(slot + rod_x(P.SHAFT_SLOT / 2, P.MOTOR_FACE_X, P.WELL_X0 + P.EPS, P.AXLE_Y, P.AXLE_Z))
    return one(out)


def tub():
    """Printed tub: floor, walls, drive bays, servo seat, trays, screw columns, fenders."""
    out = tub_body()
    sx, sy = P.SWITCH_XY
    for x, y in lid_screws():
        out -= rod_z(P.M2_TAP / 2, P.LID_Z0 - P.LID_SCREW_L, P.LID_Z0 + P.EPS, x, y)
    for x, y in P.FOOT_SCREWS:
        out -= rod_z(P.M2_TAP / 2, P.FOOT_Z0 - P.BRACKET_SCREW_L, P.FOOT_Z0 + P.EPS, x, y)
    for s in (1, -1):
        out -= rod_z(P.M2_TAP / 2, P.SW_SEAT - P.SWITCH_SCREW_L, P.SW_SEAT + P.EPS, sx, sy + s * P.SW_HOLE)
    return one(out)


# ------------------------------------------------------------------------------------------------ lid
def soften(solid, edges, r=P.BLEND):
    """Fillet a list of edges."""
    return solid.solids()[0].fillet(r, edges).solids()[0]


def lid():
    """U-shaped top plate round servo, arms and horn, with ribs that hold the gearboxes down."""
    out = body_hull(0, P.LID_Z0 - P.EPS, P.TOP_Z) & span(-P.FRONT_HW, P.FRONT_HW, P.REAR_LOW_Y, P.FRONT_Y, P.LID_Z0, P.TOP_Z)
    r = P.BLEND
    opening = span(P.SLOT_X0, P.SLOT_X1, P.SLOT_Y0, P.FRONT_Y + P.RIB, P.LID_Z0 - P.EPS, P.TOP_Z + P.EPS)
    out -= soften(opening, opening.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[0])
    corners = out.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[-1]
    out = soften(out, corners, 2 * r)
    x1 = P.MOTOR_FACE_X - P.RIB
    ribs = []
    for s, x0 in ((1, P.SLOT_X1), (-1, -P.SLOT_X0)):
        for y in (P.AXLE_Y - P.MOTOR_W / 4, P.AXLE_Y + P.MOTOR_W / 4):
            ribs.append(span(s * (x0 + P.BLEND + P.FIT), s * x1, y - P.WALL / 2, y + P.WALL / 2, P.MOTOR_TOP + P.FIT, P.LID_Z0 + P.EPS))
    for rib in ribs:
        out += rib
    out = one(out)
    roots = [e for e in out.edges() if abs(e.center().Z - P.LID_Z0) < P.FIT / 2 and x1 >= abs(e.center().X) and e.length < P.MOTOR_W
             and abs(e.center().Y - P.AXLE_Y) < P.MOTOR_W / 2 and abs(e.center().X) > min(P.SLOT_X1, -P.SLOT_X0) + P.FIT]
    out = soften(out, roots)
    for x, y in lid_screws():
        out -= rod_z(P.M2_CLEAR / 2, P.LID_Z0 - P.EPS, P.TOP_Z + P.EPS, x, y)
    x, y = P.SWITCH_XY
    return one(out - bd.Pos(x, y, P.TOP_Z) * bd.extrude(bd.RectangleRounded(*P.SWITCH_SLOT, P.RUN), 2 * P.LID_T, both=True))


# ------------------------------------------------------------------------------------------------ servo bracket
def bracket():
    """Clamp over the servo's front edge, wall along its flat end with the journal for the right arm, three screwed feet."""
    x0, x1, top = P.BOX_X0, P.BOX_X1, P.SERVO_TOP + P.FIT + P.LIP
    y0 = P.SERVO_Y1 + P.FIT
    out = span(x0, x1, y0, P.BOX_Y1, P.FOOT_Z0, top)
    out += span(x0, x1, P.SERVO_Y1 - P.LIP_REACH, P.BOX_Y1, P.SERVO_TOP + P.FIT, top)
    out += span(x1 - P.EPS, P.BRACKET_X1, y0, P.BOX_Y1, P.FOOT_Z0, P.PIVOT_Z)
    (left, ay), (right, _), (fx, fy) = P.FOOT_SCREWS
    out += span(left - P.FOOT_HY, right + P.FOOT_HY, y0, ay + P.FOOT_HY, P.FOOT_Z0, P.FOOT_Z0 + P.FOOT_T)
    # side wall: straight along the case, round over the pivot
    zt = P.PIVOT_Z + P.ARM_R
    side = polygon((P.PIVOT_Y, P.SERVO_Z0), (P.BOX_Y1, P.SERVO_Z0), (P.BOX_Y1, P.PIVOT_Z), (P.PIVOT_Y, zt))
    out += rod_x(P.ARM_R, P.BRACKET_X0, P.BRACKET_X1, P.PIVOT_Y, P.PIVOT_Z)
    side += polygon((P.SERVO_Y0, P.SERVO_Z0), (P.PIVOT_Y, P.SERVO_Z0), (P.PIVOT_Y, P.PIVOT_Z), (P.SERVO_Y0, P.PIVOT_Z))
    out += along_x(side, P.BRACKET_X0, P.BRACKET_X1)
    window = polygon((fy + P.FOOT_HY, P.SERVO_Z0 + 2 * P.FOOT_T), (P.SERVO_Y1 - P.FOOT_HY, P.SERVO_Z0 + 2 * P.FOOT_T),
                     (P.SERVO_Y1 - P.FOOT_HY, P.PIVOT_Z - P.FOOT_T), (fy + P.FOOT_HY, P.PIVOT_Z + P.RUN))
    out -= along_x(bd.offset(window, -P.RUN / 2), P.BRACKET_X0 - P.EPS, P.BRACKET_X1 + P.EPS)
    out += span(P.BRACKET_X0, fx + P.FOOT_HY - P.FIT, fy - P.FOOT_HY, fy + P.FOOT_HY, P.FOOT_Z0, P.FOOT_Z0 + P.FOOT_T)
    out -= span(P.BRACKET_X0 - 2 * P.EPS, P.BRACKET_X0, fy - 2 * P.FOOT_HY, fy + 2 * P.FOOT_HY, 0, top)
    root = [e for e in one(out).edges().filter_by(bd.Axis.Y)
            if abs(e.center().X - P.BRACKET_X1) < P.FIT / 2 and abs(e.center().Z - P.FOOT_Z0 - P.FOOT_T) < P.FIT / 2]
    out = soften(one(out), root)
    out += rod_x(P.BOSS_R, P.BRACKET_X1 - P.EPS, P.ARM_R_X0 - P.FIT, P.PIVOT_Y, P.PIVOT_Z)
    ring = [e for e in one(out).edges().filter_by(bd.GeomType.CIRCLE)
            if abs(e.center().X - P.BRACKET_X1) < P.FIT / 2 and abs(e.radius - P.BOSS_R) < P.FIT / 2]
    out = soften(one(out), ring)
    out -= rod_x(P.M2_TAP / 2, 0, P.ARM_R_X1, P.PIVOT_Y, P.PIVOT_Z)
    for x, y in P.FOOT_SCREWS:
        out -= rod_z(P.M2_CLEAR / 2, 0, P.FOOT_Z0 + P.FOOT_T + P.EPS, x, y)
    return one(out)


# ------------------------------------------------------------------------------------------------ scoop
def ramp_z(y):
    """Height of the ramp's top face."""
    y0, z0, y1, z1 = P.LIP_Y, P.RAMP_AT_LIP, P.TIP_Y, P.LIP_Z0 + P.LIP_T
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


def scoop_line():
    """Outer side line: rim, face, concave radius, ramp, tip."""
    rim, foot, tip = bd.Vector(P.RIM_Y, P.RIM_Z), bd.Vector(P.FACE_FOOT[0], ramp_z(P.FACE_FOOT[0])), bd.Vector(P.TIP_Y, ramp_z(P.TIP_Y))
    u, v = (rim - foot).normalized(), (tip - foot).normalized()
    t = P.FACE_R / math.tan(math.acos(u.dot(v)) / 2)
    return rim, foot + u * t, foot + v * t, tip


def scoop_section(inset, low):
    """Closed (y, z) face under the scoop's skin, moved in by `inset`, down to z = low."""
    a, b, c, d = scoop_line()
    back = P.PIVOT_Y
    edges = [bd.Line(a, b), bd.TangentArc(b, c, tangent=b - a), bd.Line(c, d)]
    edges += [bd.Polyline(d, (P.TIP_Y, -P.TIP_Y), (back, -P.TIP_Y), (back, P.RIM_Z), a)]
    face = bd.make_face(edges)
    face = bd.offset(face, -inset, kind=bd.Kind.INTERSECTION) if inset else face
    return face & polygon((back, low), (P.TIP_Y, low), (P.TIP_Y, P.RIM_Z), (back, P.RIM_Z))


def scoop_outline(inset=0.0):
    """Plan taper and flared cheeks as one cutting solid."""
    slope = (P.TIP_HW - P.SCOOP_LOW_HW) / (P.TIP_Y - P.SCOOP_LOW_Y)
    back = P.SCOOP_LOW_HW + slope * (P.PIVOT_Y - P.SCOOP_LOW_Y)
    w = [(P.TIP_HW - inset, P.TIP_Y + P.EPS), (back - inset, P.PIVOT_Y)]
    plan = bd.extrude(polygon(*w, *[(-x, y) for x, y in reversed(w)]), P.TIP_Y)
    cx, cz = P.SCOOP_CHEEK
    v = [(P.RIM_HW - inset, P.RIM_Z + P.EPS), (cx - inset, cz), (P.TIP_HW - inset, cz - P.RIM_T), (P.TIP_HW - inset, 0)]
    front = bd.extrude(bd.Plane.XZ * polygon(*v, *[(-x, z) for x, z in reversed(v)]), 2 * P.TIP_Y, both=True)
    return plan & front


def arm_section(y0):
    """Side view (y, z) of an arm: top edge falling to the front, foot running down behind the scoop face."""
    top, (rib_y0, rib_y1, rib_z) = P.ARM_TOP_Z, P.ARM_RIB
    return polygon((y0, P.ARM_LOW_Z), (y0, top), (P.ARM_L_Y0 + P.RUN, top), (P.ARM_KNEE_Y, P.PIVOT_Z + P.ARM_R * 0.6),
                   (P.ARM_FRONT_Y, P.PIVOT_Z + P.RUN), (P.ARM_FRONT_Y, P.RIM_Z - P.FIT), (P.RIM_Y - P.FIT, P.RIM_Z - P.FIT),
                   (rib_y1, rib_z), (rib_y0, rib_z), (P.ARM_FRONT_Y, P.ARM_FOOT_Z - 2 * P.RUN), (P.ARM_FRONT_Y - 2 * P.RUN, P.ARM_FOOT_Z),
                   (P.ARM_KNEE_Y, P.ARM_LOW_Z))


def arms():
    right = along_x(arm_section(P.PIVOT_Y), P.ARM_R_X0, P.ARM_R_X1)
    right += rod_x(P.ARM_R, P.ARM_R_X0, P.ARM_R_X1, P.PIVOT_Y, P.PIVOT_Z)
    left = along_x(arm_section(P.ARM_L_Y0), P.ARM_L_X0, P.ARM_L_X1)
    # front flange each side of the arm, as on the photos
    y1, z0, z1 = P.ARM_FRONT_Y + P.FIT, P.RIM_Z - P.RUN, P.PIVOT_Z + P.FIT
    flange = polygon((y1, z0), (y1, z1), (y1 - P.RIM_T, z1), (y1 - P.RIM_T, z0))
    return right + left + along_x(flange, P.ARM_R_X0 - P.FLANGE, P.ARM_R_X1 + P.FLANGE) + along_x(flange, P.ARM_L_X0 - P.FLANGE, P.ARM_L_X1 + P.FLANGE)


def horn_line(r):
    """(y, z) at radius r along the horn at rest."""
    a = math.radians(P.HORN_TILT)
    return P.PIVOT_Y + r * math.cos(a), P.PIVOT_Z + r * math.sin(a)


def scoop_body():
    low = P.WEB_Z0
    solid = along_x(scoop_section(0, 0), -P.TIP_HW, P.TIP_HW)
    skin = solid - along_x(scoop_section(P.SKIN, -P.EPS), -P.TIP_HW, P.TIP_HW)
    skin &= span(-P.TIP_HW, P.TIP_HW, 0, P.TIP_Y, P.LIP_Z0, P.RIM_Z)
    webs = along_x(scoop_section(P.SKIN / 2, low), -P.TIP_HW, P.TIP_HW)
    keep = scoop_outline() - scoop_outline(P.WEB)
    for x in P.SCOOP_RIBS:
        for s in ((1, -1) if x else (1,)):
            keep += span(s * x - P.WEB / 2, s * x + P.WEB / 2, P.SCOOP_LOW_Y, P.TIP_Y, 0, P.RIM_Z / 2)
    # rear edge follows the pivot circle at the top and stands ahead of the fender at the bottom
    clear = along_x(polygon((P.RIM_Y - P.RIM_T, P.RIM_Z), (P.TIP_Y, P.RIM_Z), (P.TIP_Y, 0), (P.SCOOP_LOW_Y, 0)), -P.TIP_HW, P.TIP_HW)
    out = (skin + (webs & keep)) & scoop_outline() & clear
    out += arms()
    out -= rod_x(P.BUSH_R + P.FIT, P.ARM_R_X0 - P.EPS, P.ARM_R_X1 + P.EPS, P.PIVOT_Y, P.PIVOT_Z)
    for r in P.HORN_HOLES[1:]:
        out -= rod_x(P.INSERT_R, P.ARM_L_X0 - P.EPS, P.ARM_L_X1 + P.EPS, *horn_line(r))
    return out


def lip_zone(seam=0.0):
    return span(-P.TIP_HW, P.TIP_HW, P.LIP_Y - seam, P.TIP_Y + P.EPS, 0, P.RIM_Z)


def scoop():
    """Full-width scoop with both arms, one print."""
    return one(scoop_body() - lip_zone())


def scoop_lip():
    """Pale front strip of the ramp, second colour of the same print."""
    return one(scoop_body() & lip_zone(P.SEAM))


def bush():
    """Flanged bush: the right arm turns on it, one M2 screw clamps it to the bracket's boss."""
    x0, x1 = P.ARM_R_X0 - P.FIT, P.ARM_R_X1 + P.FIT
    out = rod_x(P.BUSH_R, x0, x1 + P.EPS, P.PIVOT_Y, P.PIVOT_Z) + rod_x(P.BUSH_FLANGE_R, x1, x1 + P.BUSH_FLANGE_T, P.PIVOT_Y, P.PIVOT_Z)
    return one(out - rod_x(P.M2_CLEAR / 2, 0, x1 + P.RIB, P.PIVOT_Y, P.PIVOT_Z))


def spacer():
    """Block that stands between the backs of the two drive motors, under the servo."""
    half = P.MOTOR_BACK - P.SEAT
    out = span(-half, half, P.AXLE_Y - P.SPACER_W / 2, P.AXLE_Y + P.SPACER_W / 2, P.DECK_Z + P.FIT, P.SERVO_Z0 - P.FIT)
    hole = bd.Pos(0, P.AXLE_Y, P.AXLE_Z) * bd.Rot(90, 0, 0) * bd.extrude(bd.RectangleRounded(2 * half - 2 * P.SPACER_W, P.AXLE_Z - P.SPACER_W, P.RUN), P.SPACER_W, both=True)
    return one(out - hole)


def horn():
    """Aluminium servo arm: bar with a hub on the spline and a row of tapped holes."""
    y1, z1 = horn_line(P.HORN_HOLES[-1])
    big, tip = P.HORN_R, P.HORN_TIP_R
    bar = bd.make_hull((bd.Pos(P.PIVOT_Y, P.PIVOT_Z) * bd.Circle(big)).edges() + (bd.Pos(y1, z1) * bd.Circle(tip)).edges())
    out = along_x(bar, P.HORN_X0, P.HORN_X1)
    out += rod_x(P.HORN_HUB_R, P.HORN_X1 - P.EPS, P.SERVO_FACE_X - P.GAP, P.PIVOT_Y, P.PIVOT_Z)
    out -= rod_x(P.SPLINE_R, P.SPLINE_X - P.FIT, P.SERVO_FACE_X, P.PIVOT_Y, P.PIVOT_Z)
    out -= rod_x(P.M25_CLEAR / 2, P.HORN_X0 - P.EPS, P.SPLINE_X, P.PIVOT_Y, P.PIVOT_Z)
    for r in P.HORN_HOLES:
        out -= rod_x(P.M2_CLEAR / 2, P.HORN_X0 - P.EPS, P.HORN_X1 + P.EPS, *horn_line(r))
        out -= rod_x(P.M2_HEAD_D / 2 + P.FIT, P.HORN_X0 - P.EPS, P.HORN_X0 + P.HORN_SEAT, *horn_line(r))
    return one(out)


# ------------------------------------------------------------------------------------------------ wheels (axle frame, axle on X)
def hub():
    """Printed hub with a D bore pressed on the shaft."""
    half, r = P.WHEEL_W / 2, P.SHAFT_R + P.BORE_FIT
    body = rod_x(P.HUB_R, -half, half) - (rod_x(P.HUB_R - P.RUN, -half - P.EPS, half - P.RIB) - rod_x(P.SHAFT_R + P.RIB, -half - P.EPS, half))
    bore = rod_x(r, -half - P.EPS, half + P.EPS) & span(-half - P.EPS, half + P.EPS, -r, r, -r, P.FLAT_Z + P.BORE_FIT)
    return one(body - bore)


def tyre():
    half = P.WHEEL_W / 2
    return one(rod_x(P.WHEEL_D / 2, -half, half) - rod_x(P.HUB_R, -half - P.EPS, half + P.EPS))


def mirrored(fn):
    return lambda: one(bd.mirror(fn(), bd.Plane.YZ))


PARTS = {"tub": tub, "lid": lid, "bracket": bracket, "scoop": scoop, "scoop_lip": scoop_lip, "horn": horn, "bush": bush, "spacer": spacer,
         "hub_r": mirrored(hub), "hub_l": hub, "tyre": tyre}
