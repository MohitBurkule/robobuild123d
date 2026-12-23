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


def concave(solid, near, dist, eps=0.02):
    """Straight inside edges of a solid that pass within `dist` of a point."""
    target = bd.Vertex(*near)
    owner = {}
    for f in solid.faces():
        if f.distance_to(target) > dist:
            continue
        for e in f.edges():
            if e.geom_type != bd.GeomType.LINE or e.distance_to(target) > dist:
                continue
            key = tuple(round(c, 3) for c in (*(e @ 0.5), e.length))
            owner.setdefault(key, (e, []))[1].append(f)
    out = []
    for e, faces in owner.values():
        if len(faces) != 2:
            continue
        p = e @ 0.5
        n1, n2 = (f.normal_at(p) for f in faces)
        if abs(n1.dot(n2)) < math.cos(math.radians(15)) and solid.is_inside(p + n1 * eps - n2 * eps / 3):
            out.append(e)
    return out


def blend(part, near, r=P.BLEND, dist=6.0):
    """Fillet the straight inside edges within `dist` of each load point; edges the kernel refuses stay sharp."""
    solid = part.clean().solids()[0]

    def attempt(body, edges):
        try:
            new = body.fillet(r, edges)
        except (ValueError, RuntimeError, AssertionError):
            return None
        return new.solids()[0] if new.is_valid and len(new.solids()) == 1 else None

    def close(body, p):
        return [e for e in concave(body, p, dist) if e.length > r]
    for p in near:
        found = close(solid, p)
        new = attempt(solid, found) if found else None
        if new:
            solid = new
            continue
        for mid in [e @ 0.5 for e in found]:
            again = [e for e in close(solid, p) if (e @ 0.5 - mid).length < r]
            solid = (attempt(solid, again) if again else None) or solid
    return solid


# ------------------------------------------------------------------------------------------------ tub
def body_hull(inset=0.0, z0=P.BELLY_Z, z1=P.LID_Z0):
    """Body outline: a little narrower at the back, rear wall sloping out to the floor."""
    front, rear = P.FRONT_HW - inset, P.REAR_HW - inset

    def rear_y(z):
        return P.REAR_TOP_Y + inset + (P.REAR_LOW_Y - P.REAR_TOP_Y) * (P.LID_Z0 - z) / (P.LID_Z0 - P.BELLY_Z)
    return hull([(s * x, y, z) for s in (1, -1) for z in (z0, z1) for x, y in ((front, P.FRONT_Y - inset), (rear, rear_y(z)))])


def lid_screws():
    return [(s * x, y) for s in (1, -1) for x, y in (P.LID_SCREW_F, P.LID_SCREW_R)]


def post(x0, x1, y0, y1, z1):
    return span(x0, x1, y0, y1, P.DECK_Z - P.EPS, z1)


def drive_bay():
    """Right side: wall that takes the gearbox face, ribs beside the gearbox, stop behind the motor, wheel well."""
    wall = P.MOTOR_FACE_X + P.POCKET
    half = P.MOTOR_W / 2 + P.POCKET
    out = post(wall, P.WELL_X0, P.AXLE_Y - P.WELL_HY - P.WALL, P.AXLE_Y + P.WELL_HY + P.WALL, P.LID_Z0 - P.GAP)
    for s in (1, -1):
        y = P.AXLE_Y + s * half
        out += post(wall - P.COL_R * 2, wall + P.EPS, y, y + s * P.RIB, P.AXLE_Z + P.MOTOR_H / 4)
        well = P.AXLE_Y + s * P.WELL_HY
        out += post(P.WELL_X0 - P.EPS, P.WELL_X1 + P.WALL, well, well + s * P.WALL, P.AXLE_Z)
    out += post(P.WELL_X1, P.WELL_X1 + P.WALL, P.AXLE_Y - P.WELL_HY, P.AXLE_Y + P.WELL_HY, P.AXLE_Z)
    back = P.MOTOR_BACK - P.POCKET
    out += post(back - P.RIB, back, P.AXLE_Y - P.RIB, P.AXLE_Y + P.RIB, P.AXLE_Z)
    out += post(P.MOTOR_BACK + P.RIB, wall - P.RIB, P.AXLE_Y - P.RIB, P.AXLE_Y + P.RIB, P.AXLE_Z - P.MOTOR_H / 2 - P.FIT)
    return out


def servo_seat():
    """Rear wall with a lip over the case, ledges under it, stop at the gear end."""
    x0, x1 = P.REAR_WALL
    y = P.SERVO_Y0 - P.FIT
    out = post(x0, x1, y - P.RIB, y, P.SERVO_TOP + P.FIT + P.LIP)
    out += span(x0, x1, y - P.EPS, P.SERVO_Y0 + P.LIP_REACH, P.SERVO_TOP + P.FIT, P.SERVO_TOP + P.FIT + P.LIP)
    out += post(x0, x1, y - P.EPS, P.SERVO_Y0 + P.RIB, P.SERVO_Z0)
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
        out = out + p if out else p
    return out


def fender():
    """Right fender: flared skirt over the scoop's bottom corner plus the long strip that runs out to the rear corner."""
    (fx, fy), (rx, ry), (nx, ny, nz) = P.FENDER_LOW_F, P.FENDER_LOW_R, P.FENDER_NOTCH
    z0, top = P.WEB_Z0 + P.EPS, P.LID_Z0

    def wall_x(y, inset=0.0):
        t = (P.FRONT_Y - y) / (P.FRONT_Y - P.REAR_TOP_Y)
        return P.FRONT_HW + (P.REAR_HW - P.FRONT_HW) * t - inset

    def skirt(d):
        """The flared block, its outer face moved in by d."""
        front = P.FRONT_Y - d
        return hull([(wall_x(front, 1) - 0, front, z0 - d), (wall_x(front, 1), front, top - d / 2), (wall_x(front) - d, front, top - d / 2),
                     (wall_x(ny, 1), ny + d, z0 - d), (wall_x(ny, 1), ny + d, top - d / 2), (wall_x(ny) - d, ny + d, top - d / 2),
                     (nx - d, ny + d, nz), (rx - d, ry + d, z0 - d), (fx - d, fy - d, z0 - d)])
    out = skirt(0) - skirt(P.WALL)
    strip = hull([(wall_x(ny, 1), ny, top), (wall_x(ny), ny, top), (nx, ny, nz), (wall_x(ny, 1), ny, nz - (nx - wall_x(ny, 1))),
                  (P.REAR_HW + P.EPS / 10, P.REAR_TOP_Y + P.WALL, top), (P.REAR_HW - 1, P.REAR_TOP_Y + P.WALL, top),
                  (P.REAR_HW - 1, P.REAR_TOP_Y + P.WALL, top - P.WALL)])
    return out + strip


def tub():
    """Printed tub: floor, walls, drive bays, servo seat, trays, screw columns, fenders."""
    shell = body_hull() - body_hull(P.WALL, P.DECK_Z, P.LID_Z0 + P.EPS)
    out = shell + both(fender())
    # the front is low between the arms, where the photo looks down on the battery
    out -= span(P.SLOT_X0, P.SLOT_X1, P.FRONT_Y - P.WALL - P.EPS, P.FRONT_Y + P.EPS, P.WINDOW_Z, P.LID_Z0 + P.EPS)
    out += both(drive_bay()) + servo_seat() + switch_posts()
    out += tray(P.BAT_X, P.BAT_Y, P.BAT_L, P.BAT_W, P.BAT_Z - P.BAT_H / 2, P.BAT_Z)
    out += tray(P.ESC_X, P.ESC_Y, P.ESC_L, P.ESC_W, P.ESC_Z - P.ESC_H / 2, P.ESC_Z)
    inside = body_hull(P.WALL / 2, P.DECK_Z - P.EPS, P.LID_Z0)
    cols = None
    for x, y in lid_screws():
        rear = y < P.AXLE_Y
        c = rod_z(P.COL_R, P.DECK_Z - P.EPS, P.LID_Z0, x, y)
        c += span(x - P.RUN, x + P.RUN, y, P.REAR_LOW_Y, P.DECK_Z - P.EPS, P.LID_Z0) if rear else \
            span(x, math.copysign(P.FRONT_HW, x), y - P.RUN, y + P.RUN, P.DECK_Z - P.EPS, P.LID_Z0)
        cols = cols + c if cols else c
    for x, y in P.FOOT_SCREWS:
        cols += rod_z(P.COL_R, P.DECK_Z - P.EPS, P.FOOT_Z0, x, y)
    out += cols & inside
    # wheel openings and shaft slots
    out -= both(span(P.WELL_X0, P.WELL_X1, P.AXLE_Y - P.WELL_HY, P.AXLE_Y + P.WELL_HY, 0, P.DECK_Z))
    slot = span(P.MOTOR_FACE_X, P.WELL_X0 + P.EPS, P.AXLE_Y - P.SHAFT_SLOT / 2, P.AXLE_Y + P.SHAFT_SLOT / 2, P.AXLE_Z, P.LID_Z0)
    out -= both(slot + rod_x(P.SHAFT_SLOT / 2, P.MOTOR_FACE_X, P.WELL_X0 + P.EPS, P.AXLE_Y, P.AXLE_Z))
    sx, sy = P.SWITCH_XY
    loads = [(*c, P.LID_Z0 - 2) for c in lid_screws()] + [(x, y, P.FOOT_Z0 - 2) for x, y in P.FOOT_SCREWS]
    loads += [(sx, sy + s * P.SW_HOLE, P.SW_SEAT - 2) for s in (1, -1)]
    out = blend(one(out), loads)
    for x, y in lid_screws():
        out -= rod_z(P.M2_TAP / 2, P.LID_Z0 - P.LID_SCREW_L, P.LID_Z0 + P.EPS, x, y)
    for x, y in P.FOOT_SCREWS:
        out -= rod_z(P.M2_TAP / 2, P.FOOT_Z0 - P.BRACKET_SCREW_L, P.FOOT_Z0 + P.EPS, x, y)
    for s in (1, -1):
        out -= rod_z(P.M2_TAP / 2, P.SW_SEAT - P.SWITCH_SCREW_L, P.SW_SEAT + P.EPS, sx, sy + s * P.SW_HOLE)
    return one(out)


# ------------------------------------------------------------------------------------------------ lid
def lid():
    """U-shaped top plate round servo, arms and horn, with ribs that hold the gearboxes down."""
    out = body_hull(0, P.LID_Z0 - P.EPS, P.TOP_Z) & span(-P.FRONT_HW, P.FRONT_HW, P.REAR_LOW_Y, P.FRONT_Y, P.LID_Z0, P.TOP_Z)
    out -= span(P.SLOT_X0, P.SLOT_X1, P.SLOT_Y0, P.FRONT_Y + P.EPS, P.LID_Z0 - P.EPS, P.TOP_Z + P.EPS)
    out = out.solids()[0].fillet(2.0, out.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[-1])
    x1 = P.MOTOR_FACE_X - P.RIB
    for s, x0 in ((1, P.SLOT_X1), (-1, -P.SLOT_X0)):
        for y in (P.AXLE_Y - P.MOTOR_W / 4, P.AXLE_Y + P.MOTOR_W / 4):
            out += span(s * (x0 + P.FIT), s * x1, y - P.WALL / 2, y + P.WALL / 2, P.MOTOR_TOP + P.FIT, P.LID_Z0 + P.EPS)
    for x, y in lid_screws():
        out -= rod_z(P.M2_CLEAR / 2, P.LID_Z0 - P.EPS, P.TOP_Z + P.EPS, x, y)
    x, y = P.SWITCH_XY
    out -= bd.Pos(x, y, P.TOP_Z) * bd.extrude(bd.RectangleRounded(4.4, 7.4, 1.0), 2 * P.LID_T, both=True)
    return one(out)


# ------------------------------------------------------------------------------------------------ servo bracket
def bracket():
    """Clamp over the servo's front edge, wall along its flat end with the journal for the right arm, three screwed feet."""
    x0, x1, top = P.BOX_X0, P.BOX_X1, P.SERVO_TOP + P.FIT + P.LIP
    y0 = P.SERVO_Y1 + P.FIT
    out = span(x0, x1, y0, P.BOX_Y1, P.FOOT_Z0, top)
    out += span(x0, x1, P.SERVO_Y1 - P.LIP_REACH, P.BOX_Y1, P.SERVO_TOP + P.FIT, top)
    out += span(x1 - P.EPS, P.BRACKET_X1, y0, P.BOX_Y1, P.FOOT_Z0, P.PIVOT_Z)
    ax, ay = P.FOOT_SCREWS[1]
    out += span(-ax - P.FOOT_HY, ax + P.FOOT_HY, y0, ay + P.FOOT_HY, P.FOOT_Z0, P.FOOT_Z0 + P.FOOT_T)
    # side wall: straight along the case, round over the pivot
    zt = P.PIVOT_Z + P.ARM_R
    side = polygon((P.PIVOT_Y, P.SERVO_Z0), (P.BOX_Y1, P.SERVO_Z0), (P.BOX_Y1, P.PIVOT_Z), (P.PIVOT_Y, zt))
    side += bd.Pos(P.PIVOT_Y, P.PIVOT_Z) * bd.Circle(P.ARM_R)
    side += polygon((P.SERVO_Y0, P.SERVO_Z0), (P.PIVOT_Y, P.SERVO_Z0), (P.PIVOT_Y, P.PIVOT_Z), (P.SERVO_Y0, P.PIVOT_Z))
    out += along_x(side, P.BRACKET_X0, P.BRACKET_X1)
    fx, fy = P.FOOT_SCREWS[2]
    out += span(P.BRACKET_X0, fx + P.FOOT_HY - P.FIT, fy - P.FOOT_HY, fy + P.FOOT_HY, P.FOOT_Z0, P.FOOT_Z0 + P.FOOT_T)
    out -= span(P.BRACKET_X0 - 2 * P.EPS, P.BRACKET_X0, fy - 2 * P.FOOT_HY, fy + 2 * P.FOOT_HY, 0, top)
    loads = [(x, y, P.FOOT_Z0) for x, y in P.FOOT_SCREWS]
    out = blend(one(out), loads, dist=7.0)
    out += rod_x(P.PIVOT_BOSS_R, P.BRACKET_X1 - P.EPS, P.ARM_R_X1 - P.ARM_LIP - P.FIT, P.PIVOT_Y, P.PIVOT_Z)
    out += rod_x(P.PIVOT_BOSS_R + P.RUN, P.BRACKET_X1 - P.EPS, P.ARM_R_X0 - P.FIT, P.PIVOT_Y, P.PIVOT_Z)
    out -= rod_x(P.M3_TAP / 2, 0, P.ARM_R_X1, P.PIVOT_Y, P.PIVOT_Z)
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


def arm_section(y0, round_end):
    """Side view (y, z) of an arm: top edge falling to the front, foot running down behind the scoop face."""
    z = P.ARM_TOP_Z
    face = polygon((y0, P.ARM_LOW_Z), (y0, z), (P.PIVOT_Y / 2, z), (P.ARM_KNEE_Y, P.PIVOT_Z + P.ARM_R * 0.6),
                   (P.ARM_FRONT_Y, P.PIVOT_Z + P.RUN), (P.ARM_FRONT_Y, P.RIM_Z), (P.RIM_Y + P.RUN, P.ARM_FOOT_Z), (P.ARM_FRONT_Y - 2 * P.RUN, P.ARM_FOOT_Z),
                   (P.ARM_KNEE_Y, P.ARM_LOW_Z))
    return face + bd.Pos(P.PIVOT_Y, P.PIVOT_Z) * bd.Circle(P.ARM_R) if round_end else face


def arms():
    top_y = P.PIVOT_Y
    right = along_x(arm_section(top_y, True), P.ARM_R_X0, P.ARM_R_X1)
    left = along_x(arm_section(P.ARM_L_Y0, False), P.ARM_L_X0, P.ARM_L_X1)
    # front flange each side of the arm, as on the photos
    flange = polygon((P.ARM_FRONT_Y, P.RIM_Z - P.RUN), (P.ARM_FRONT_Y, P.PIVOT_Z + P.RUN), (P.ARM_FRONT_Y - P.RIM_T, P.PIVOT_Z + P.RUN),
                     (P.ARM_FRONT_Y - P.RIM_T, P.RIM_Z - P.RUN))
    w = 2.2
    return right + left + along_x(flange, P.ARM_R_X0 - w, P.ARM_R_X1 + w) + along_x(flange, P.ARM_L_X0 - w, P.ARM_L_X1 + w)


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
    out -= rod_x(P.PIVOT_BOSS_R + P.FIT, P.ARM_R_X0 - P.EPS, P.ARM_R_X1 - P.ARM_LIP, P.PIVOT_Y, P.PIVOT_Z)
    out -= rod_x(P.M3_CLEAR / 2, P.ARM_R_X0, P.ARM_R_X1 + P.EPS, P.PIVOT_Y, P.PIVOT_Z)
    for r in P.HORN_HOLES[1:]:
        y, z = horn_line(r)
        out -= rod_x(P.M3_CLEAR / 2, P.ARM_L_X0 - P.EPS, P.ARM_L_X1 + P.EPS, y, z)
        out -= rod_x(P.M3_HEAD_D / 2 + P.FIT, P.ARM_L_X1 - P.M3_HEAD_K - P.FIT, P.ARM_L_X1 + P.EPS, y, z)
    return out


def lip_zone(seam=0.0):
    return span(-P.TIP_HW, P.TIP_HW, P.LIP_Y - seam, P.TIP_Y + P.EPS, 0, P.RIM_Z)


def scoop():
    """Full-width scoop with both arms, one print."""
    return one(scoop_body() - lip_zone())


def scoop_lip():
    """Pale front strip of the ramp, second colour of the same print."""
    return one(scoop_body() & lip_zone(P.SEAM))


def horn():
    """Aluminium servo arm: bar with a hub on the spline and a row of tapped holes."""
    y1, z1 = horn_line(P.HORN_HOLES[-1])
    a = math.radians(P.HORN_TILT)
    n = (-math.sin(a), math.cos(a))
    big, tip = P.HORN_R, P.HORN_TIP_R
    bar = polygon((P.PIVOT_Y + n[0] * big, P.PIVOT_Z + n[1] * big), (y1 + n[0] * tip, z1 + n[1] * tip),
                  (y1 - n[0] * tip, z1 - n[1] * tip), (P.PIVOT_Y - n[0] * big, P.PIVOT_Z - n[1] * big))
    bar += bd.Pos(P.PIVOT_Y, P.PIVOT_Z) * bd.Circle(big) + bd.Pos(y1, z1) * bd.Circle(tip)
    out = along_x(bar, P.HORN_X0, P.HORN_X1)
    out += rod_x(P.HORN_HUB_R, P.HORN_X1 - P.EPS, P.SERVO_FACE_X - P.GAP, P.PIVOT_Y, P.PIVOT_Z)
    out -= rod_x(P.SPLINE_R, P.SPLINE_X - P.FIT, P.SERVO_FACE_X, P.PIVOT_Y, P.PIVOT_Z)
    out -= rod_x(P.M3_CLEAR / 2, P.HORN_X0 - P.EPS, P.SPLINE_X, P.PIVOT_Y, P.PIVOT_Z)
    for r in P.HORN_HOLES:
        out -= rod_x(P.M3_TAP / 2, P.HORN_X0 - P.EPS, P.HORN_X1 + P.EPS, *horn_line(r))
    return one(out)


# ------------------------------------------------------------------------------------------------ wheels (axle frame, axle on X)
def hub():
    """Printed hub with a D bore pressed on the shaft."""
    half, r = P.WHEEL_W / 2, P.SHAFT_R + P.BORE_FIT
    body = rod_x(P.HUB_R, -half, half) - (rod_x(P.HUB_R - P.RIB, -half - P.EPS, -half + P.RIB * 2) - rod_x(P.PIVOT_BOSS_R, -half - P.EPS, half))
    bore = rod_x(r, -half - P.EPS, half + P.EPS) & span(-half - P.EPS, half + P.EPS, -r, r, -r, P.FLAT_Z + P.BORE_FIT)
    return one(body - bore)


def tyre():
    half = P.WHEEL_W / 2
    return one(rod_x(P.WHEEL_D / 2, -half, half) - rod_x(P.HUB_R, -half - P.EPS, half + P.EPS))


def mirrored(fn):
    return lambda: one(bd.mirror(fn(), bd.Plane.YZ))


PARTS = {"tub": tub, "lid": lid, "bracket": bracket, "scoop": scoop, "scoop_lip": scoop_lip, "horn": horn,
         "hub_r": mirrored(hub), "hub_l": hub, "tyre": tyre}
