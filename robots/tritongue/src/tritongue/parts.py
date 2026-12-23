"""Tritongue parts, one function per made part."""
from math import cos, radians, sin

import build123d as bd

from . import params as P

YZ = bd.Plane.YZ


# ------------------------------------------------------------------------------------------------ helpers
def rod(r, x0, x1, at=(0.0, 0.0)):
    x0, x1 = sorted((x0, x1))
    return bd.Pos((x0 + x1) / 2, *at) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def slab(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def along_x(sketch, x0, x1):
    """(y, z) sketch extruded from x0 to x1."""
    x0, x1 = sorted((x0, x1))
    return bd.extrude(bd.Pos(x0, 0, 0) * (YZ * sketch), x1 - x0, dir=(1, 0, 0))


def poly(*pts):
    return bd.make_face(bd.Polyline(*pts, close=True))


def rect(y0, y1, z0, z1):
    return poly((y0, z0), (y1, z0), (y1, z1), (y0, z1))


def disc(r, at=(0.0, 0.0)):
    return bd.Pos(*at) * bd.Circle(r)


def near(sketch, at, tol=0.05):
    return [v for v in sketch.vertices() if abs(v.X - at[0]) < tol and abs(v.Y - at[1]) < tol]


def one(shape):
    s = shape.solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def left(part):
    return bd.mirror(part, YZ)


def turned(*profile):
    """(x, r) profile turned about the x axis."""
    return bd.revolve(bd.make_face(bd.Polyline(*profile, close=True)), bd.Axis.X)


# ------------------------------------------------------------------------------------------------ side plates
def plate_outline():
    out_pt, in_pt = P.on_drum(P.BOSS_R, P.BOSS_OUT_DEG), P.on_drum(P.BOSS_R, P.BOSS_IN_DEG)
    rear_top, shoulder = (P.REAR_Y, P.top_z(P.REAR_Y)), (P.SHOULDER_Y, P.top_z(P.SHOULDER_Y))
    edges = [bd.Line((P.REAR_Y, P.REAR_Z), P.KINK), bd.ThreePointArc(P.KINK, P.BELLY_MID, P.BELLY_END),
             bd.Line(P.BELLY_END, P.TIP_LOW), bd.Line(P.TIP_LOW, P.TIP), bd.ThreePointArc(P.TIP, P.CLAW_MID, P.BARB),
             bd.Line(P.BARB, P.BARB_FOOT), bd.Line(P.BARB_FOOT, out_pt),
             bd.ThreePointArc(out_pt, P.on_drum(P.BOSS_R, 0), in_pt),
             bd.Line(in_pt, P.NECK), bd.Line(P.NECK, shoulder), bd.Line(shoulder, rear_top),
             bd.Line(rear_top, (P.REAR_Y, P.REAR_Z))]
    face = bd.make_face(edges)
    for at, r in ((shoulder, P.SHOULDER_R), (P.NECK, P.NECK_R), (rear_top, P.REAR_TOP_R),
                  ((P.REAR_Y, P.REAR_Z), P.REAR_LOW_R), (out_pt, P.CLAW_R), (P.BARB_FOOT, P.CLAW_R), (P.BARB, P.BARB_R)):
        face = bd.fillet(near(face, at), r)
    return face


def plate():
    """Right plate, all holes both plates share."""
    x0, x1 = P.PLATE_X0, P.PLATE_X1
    body = along_x(plate_outline(), x0, x1)
    body -= rod(P.BRG_OD / 2, x0 - 1, x1 + 1, (0, P.AXLE_Z))
    for at in P.PLATE_SCREWS:
        body -= rod(P.M2_CLEAR, x0 - 1, x1 + 1, at)
        body -= rod(P.M2_HEAD_R, x1 - P.M2_SINK, x1 + 1, at)
    for at in P.LOCK_HOLES:
        body -= rod(P.LOCK_R, x0 - 1, x1 + 1, at)
    body -= rod(P.GB_BUSH_R, x0 - 1, x1 + 1, (P.WHEEL_Y, P.WHEEL_Z))
    for s in (1, -1):
        at = (P.WHEEL_Y + s * P.FACE_SCREW, P.WHEEL_Z)
        body -= rod(P.M16_CLEAR, x0 - 1, x1 + 1, at)
        body -= rod(P.M16_HEAD_R, x1 - P.M16_SINK, x1 + 1, at)
    return body


def plate_r():
    x0, x1 = P.PLATE_X0, P.PLATE_X1
    w, h = P.SW_WINDOW
    window = bd.Pos(P.SW_Y, P.SW_Z) * bd.RectangleRounded(w, h, P.SOFT_R)
    body = plate() - along_x(window, x0 - 1, x1 + 1)
    for s in (1, -1):
        at = (P.SW_Y + s * P.SW_PITCH, P.SW_Z)
        body -= rod(P.M2_CLEAR, x0 - 1, x1 + 1, at)
        body -= rod(P.M2_HEAD_R, x1 - P.M2_SINK, x1 + 1, at)
    return one(body)


def plate_l():
    x0, x1, at = P.PLATE_X0, P.PLATE_X1, (P.MOTOR_Y, P.MOTOR_Z)
    body = left(plate()) - rod(P.MR85_OD / 2, -x0 + 1, -x0 - P.MR85_W, at)
    return one(body - rod(P.SHAFT5_R + 0.6, -x0, -x1 - 1, at))


# ------------------------------------------------------------------------------------------------ shell
def shell_region(inset):
    """Section of the tube, `inset` in from its outside: roof, rear, belly, and a front that follows the drum."""
    d = P.SHELL_INSET + inset
    rear, up = P.REAR_Y + d, d * 1.053            # 1.053: vertical drop for 1 mm across the sloping roof
    front = -(P.SCOOP_R + inset)
    pts = [(rear, P.belly_z(rear) + d), (0, P.belly_z(0) + d), (0, P.AXLE_Z), (front, P.AXLE_Z), (front, P.top_z(front) - up),
           (rear, P.top_z(rear) - up)]
    face = poly(*pts) - disc(P.SCOOP_R + inset, (0, P.AXLE_Z))
    face = max(face.faces(), key=lambda f: f.area)
    face = bd.fillet(near(face, pts[4]), P.FRONT_TOP_R - inset)
    face = bd.fillet(near(face, pts[5]), P.REAR_TOP_R - inset)
    return bd.fillet(near(face, pts[0]), P.REAR_LOW_R - inset)


def lip():
    """The scoop goes on below the drum to a low front edge."""
    ring = disc(P.SCOOP_R + P.WALL, (0, P.AXLE_Z)) - disc(P.SCOOP_R, (0, P.AXLE_Z))
    ring &= rect(P.KINK[0] - 1, 0, -1, P.KINK[1] + 3)
    z0 = P.AXLE_Z - P.SCOOP_R - P.WALL
    return ring + rect(-P.EPS, P.LIP_Y, z0, z0 + P.WALL)


def battery_ribs():
    """Cradle along x: ribs ahead of and behind the pack, each roof lip holding its top, open between the lips."""
    low, lip0, lip1 = P.REAR_Z, P.BAT_Z1 + P.FIT / 2, P.BAT_Z1 + P.FIT / 2 + P.RIB
    back = P.BAT_Y0 - P.FIT / 2
    front = P.BAT_Y1 + P.FIT / 2
    return (rect(back - P.RIB, back, low, lip1) + rect(back - P.RIB, back + P.LIP_REAR, lip0, lip1)
            + rect(front - P.LIP_FRONT, front + 2, lip0, lip1) + rect(front, front + P.RIB, low, P.AXLE_Z - P.RIB * 12))


def posts():
    """Screw posts, webbed out to the nearest wall so no thin gap is left behind them."""
    r = P.BOSS_POST_R
    s = [disc(r, at) for at in P.PLATE_SCREWS]
    (y0, z0), (y1, z1), (y2, z2) = P.PLATE_SCREWS
    s += [rect(y0 - r, y0 + r + 2, z0, z0 + 2 * r), rect(y0, y0 + 2 * r, z0 - r, z0 + r),
          rect(y1 - r, y1 + r, z1 - 2 * r, z1), rect(y1, y1 + 2 * r, z1 - 2 * r, z1 + r), rect(y2 - r, y2 + r, z2, z2 + 2 * r)]
    return s


def voids(ribs, x0, x1, end):
    """Hollow of the tube between x0 and x1, every corner rounded, its end on the bulkhead (`end`) rounded too."""
    hollow = shell_region(P.WALL)
    for r in ribs:
        hollow -= r
    out = []
    for f in hollow.faces():
        if f.area < P.WALL * 2:
            continue
        for v in f.vertices():
            for r in (P.SOFT_R, P.SOFT_R / 2):
                hit = near(f, (v.X, v.Y), P.EPS / 10)
                try:
                    f = bd.fillet(hit, r).faces()[0] if hit else f
                    break
                except Exception:  # noqa: BLE001 - too short an edge for this radius
                    continue
        solid = along_x(f, x0, x1).solids()[0]
        rim = [e for e in solid.edges() if abs(e.bounding_box().min.X - end) < P.EPS and abs(e.bounding_box().max.X - end) < P.EPS]
        try:
            solid = solid.fillet(P.SOFT_END, rim)
        except Exception as ex:  # noqa: BLE001
            print("void end left square", end, ex)
        out.append(solid)
    return out


def belt_window():
    """Opening in the front wall at the left end; the belt goes in from the open end with the drum."""
    up0, up1, lo0, lo1 = P.belt_tangents()
    air = P.BELT_CS / 2 + P.BELT_AIR

    def at(a, b, y):
        return a[1] + (b[1] - a[1]) * (y - a[0]) / (b[0] - a[0])
    y0, y1 = P.BAT_Y1 - P.WALL, -P.SLEEVE_R
    s = poly((y0, at(lo0, lo1, y0) - air), (y1, at(lo0, lo1, y1) - air), (y1, at(up0, up1, y1) + air), (y0, at(up0, up1, y0) + air))
    s = bd.fillet(s.vertices(), P.SOFT_R)
    return along_x(s, -P.PLATE_X0 - 1, P.BELT_X + air)


def shell():
    x = P.PLATE_X0 - P.EPS
    b0, b1 = P.BULK_X
    body = along_x(shell_region(0.0) + lip(), -x, x)
    hollow = voids([battery_ribs(), *posts()], b1, x + 1, b1) + voids(posts(), -x - 1, b0, b0)
    gap = shell_region(P.WALL) - posts()[2] - posts()[-1]
    gap = (gap & rect(P.REAR_Y, P.BULK_REAR, 0, P.AXLE_Z * 2)).faces()[0]
    hollow.append(along_x(gap, b0 - 2, b1 + 2))
    for h in hollow:
        body -= h
    body -= belt_window()
    for s in (1, -1):
        for at in P.PLATE_SCREWS:
            body -= rod(P.M2_PILOT, s * (x - P.PILOT_L), s * (x + 1), at)
    for y, z in motor_screws():
        body -= rod(P.M2_CLEAR, b0 - 1, b1 + 1, (y, z))
        body -= bd.Pos(b1, y, z) * bd.Rot(0, 90, 0) * bd.Pos(0, 0, -P.M2_CLEAR / 2) * bd.Cone(P.M2_CLEAR, 2 * P.M2_CLEAR, P.M2_CLEAR)
    body -= rod(P.SHAFT5_R + 2, b0 - 1, b1 + 1, (P.MOTOR_Y, P.MOTOR_Z))
    return one(body)


def motor_screws():
    return [(P.MOTOR_Y + P.WM_SCREW_R * cos(radians(a)), P.MOTOR_Z + P.WM_SCREW_R * sin(radians(a))) for a in P.WM_SCREW_DEG]


# ------------------------------------------------------------------------------------------------ drum (frame: its axis)
def drum_core():
    """Printed tube, a belt groove at each end, coned inside so it prints standing up without support."""
    e, r, g = P.CORE_X, P.CORE_R, P.GROOVE_R
    gx0, gx1 = -P.BELT_X - P.GROOVE_W / 2, -P.BELT_X + P.GROOVE_W / 2
    nose = P.BRG_X1 - P.BRG_W
    s0, s1 = P.SLEEVE_X
    slope = r - g

    def end(inner):
        return [(inner, P.CORE_MID_R), (inner, r), (gx0 - slope / 2, r), (gx0, g), (gx1, g), (gx1 + slope / 2, r), (e, r), (e, P.NOSE_R),
                (nose, P.NOSE_R), (nose, P.AXLE_R)]
    right, lft = end(s1), [(-x, y) for x, y in reversed(end(-s0))]
    body = turned(*lft, *right)
    ri, c = P.CORE_MID_R - P.CORE_WALL, e - P.CORE_WALL
    cavity = turned((-c, 0), (-c + ri, ri), (c - ri, ri), (c, 0))
    body = body - cavity
    for k in range(P.SPOKES):
        rib = slab(s0, s1, -P.KEY_W / 2, P.KEY_W / 2, P.CORE_MID_R - 1, P.KEY_R)
        body += bd.Rot(-P.DRUM_DEG - k * 360 / P.SPOKES, 0, 0) * rib
    return one(body - rod(P.AXLE_R + P.EPS, -e - P.PLATE_T, e + P.PLATE_T))


def lobe(cx):
    """One tongue, standing up along +z: a paddle with round corners and round edges."""
    h = P.LOBE_TIP_R
    s = bd.Pos(cx, h / 2) * bd.Rectangle(P.LOBE_W, h)
    s = bd.fillet(near(s, (cx - P.LOBE_W / 2, h)) + near(s, (cx + P.LOBE_W / 2, h)), P.LOBE_CORNER)
    s = bd.extrude(bd.Plane.XZ * s, P.LOBE_T / 2, both=True).solids()[0]
    return s.fillet(P.LOBE_ROUND, [e for e in s.edges() if e.bounding_box().max.Z > P.EPS and e.bounding_box().size.Y < P.EPS])


def weapon():
    """Urethane skin with three tongues, cast in one piece round the core."""
    s0, s1 = P.SLEEVE_X
    body = rod(P.SLEEVE_R, s0 + P.EPS, s1 - P.EPS)
    for k, cx in enumerate(P.LOBE_X):
        body += bd.Rot(-P.DRUM_DEG - k * 360 / P.SPOKES, 0, 0) * lobe(cx)
    body = one(body) - rod(P.CORE_MID_R, s0 - 1, s1 + 1)
    for k in range(P.SPOKES):
        body -= bd.Rot(-P.DRUM_DEG - k * 360 / P.SPOKES, 0, 0) * slab(s0, s1, -P.KEY_W / 2, P.KEY_W / 2, 0, P.KEY_R)
    return one(body)


def axle():
    """M3 x 80 titanium button-head bolt cut to length, head on the right."""
    x = P.BRG_X1
    body = rod(P.AXLE_R, P.AXLE_END, x + P.EPS)
    head = rod(P.HEAD_R, x, x + P.HEAD_K).solids()[0]
    head = head.fillet(P.HEAD_K / 2, [e for e in head.edges() if e.bounding_box().min.X > x + P.HEAD_K - P.EPS])
    hexagon = bd.Pos(x + P.HEAD_K, 0, 0) * bd.Rot(0, 90, 0) * bd.extrude(bd.RegularPolygon(P.HEX_AF / 2, 6, major_radius=False), -P.HEAD_K / 2)
    return one(body + head - hexagon)


def bearing():
    """F683ZZ, 3 x 7 x 3, flange 8.1, flange outside."""
    x1 = P.BRG_X1
    body = rod(P.BRG_OD / 2, x1 - P.BRG_W, x1) + rod(P.BRG_FLANGE / 2, x1 - P.BRG_FLANGE_T, x1)
    return one(body - rod(P.AXLE_R, 0, x1 + 1))


def bearing_l():
    return left(bearing())


def motor_bearing():
    x = -P.PLATE_X0
    return one(rod(P.MR85_OD / 2, x, x - P.MR85_W) - rod(P.SHAFT5_R, 0, -P.PLATE_X1 - 1))


def pulley():
    """Motor pulley pressed on the 5 mm motor shaft."""
    x0, x1, r, g = *P.PULLEY_X, P.PULLEY_R, P.PULLEY_GROOVE_R
    c, w = P.BELT_X, P.GROOVE_W / 2
    body = turned((x0, 0), (x0, r), (c - w - (r - g) / 2, r), (c - w, g), (c + w, g), (c + w + (r - g) / 2, r), (x1, r), (x1, 0))
    return one(body - rod(P.SHAFT5_R, x0 - 1, x1 + 1))


def belt():
    """Stretched O-ring in world coordinates."""
    up0, up1, lo0, lo1 = P.belt_tangents()
    uy, uz = P.MOTOR_Y / P.CENTRES, (P.MOTOR_Z - P.AXLE_Z) / P.CENTRES
    far0 = (-uy * P.BELT_R1, P.AXLE_Z - uz * P.BELT_R1)
    far1 = (P.MOTOR_Y + uy * P.BELT_R2, P.MOTOR_Z + uz * P.BELT_R2)
    path = bd.Wire([bd.Line(up0, up1), bd.ThreePointArc(up1, far1, lo1), bd.Line(lo1, lo0), bd.ThreePointArc(lo0, far0, up0)])
    path = bd.Pos(P.BELT_X, 0, 0) * (YZ * path)
    plane = bd.Plane(origin=path.position_at(0), z_dir=path.tangent_at(0))
    return bd.Solid.sweep(bd.Face(bd.Wire(bd.Edge.make_circle(P.BELT_CS / 2, plane))), path)


# ------------------------------------------------------------------------------------------------ wheels (frame: right wheel, its axis)
def tyre():
    return one(rod(P.WHEEL_R, *P.WHEEL_X) - rod(P.RIM_R, 0, P.WHEEL_X[1] + 1))


def hub():
    x0, x1 = P.WHEEL_X
    body = rod(P.RIM_R, x0, x1) - rod(P.RIM_R - P.HUB_RIM_T, x0 - 1, x1 + 1) + rod(P.HUB_R, P.HUB_IN, x1)
    for k in range(P.SPOKES):
        spoke = slab(x0, x1, -P.SPOKE_W / 2, P.SPOKE_W / 2, 0, P.RIM_R - P.HUB_RIM_T / 2)
        body += bd.Rot(k * 360 / P.SPOKES, 0, 0) * spoke
    corners = [e for e in body.edges().filter_by(bd.Axis.X) if P.HUB_R - 1 < (e.center().Y ** 2 + e.center().Z ** 2) ** 0.5 < P.RIM_R - P.EPS]
    body = one(body).fillet(P.SOFT_R, [e for e in corners if e.length > P.EPS])
    flat = slab(0, x1 + 1, -P.SHAFT_R - 1, P.SHAFT_R + 1, P.FLAT, P.SHAFT_R + 1)
    return one(body - (rod(P.SHAFT_R, 0, x1 + 1) - flat))


PARTS = {f.__name__: f for f in (plate_r, plate_l, shell, drum_core, weapon, axle, bearing, bearing_l, motor_bearing, pulley, belt, tyre, hub)}
PARTS["tyre_l"] = lambda: left(tyre())
PARTS["hub_l"] = lambda: left(hub())
