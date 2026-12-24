"""Every made part, in world coordinates (robot at rest); rotor parts in the weapon's own frame (origin on its axis)."""
import math

import build123d as bd

from . import params as P
from .screws import SIDES, drill, table, tie_spots


# ---- helpers
def cbox(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def cyl_x(r, x0, x1, y=0.0, z=0.0):
    x0, x1 = sorted((x0, x1))
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def cyl_z(r, x, y, z0, z1):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def side_plate(outline, x0, x1):
    """(y, z) outline extruded along x between x0 and x1."""
    x0, x1 = sorted((x0, x1))
    face = outline if isinstance(outline, bd.Face) else bd.make_face(bd.Plane.YZ * bd.Polyline(*outline, close=True))
    return bd.Pos(x0, 0, 0) * bd.extrude(face, x1 - x0, dir=(1, 0, 0))


def for_side(s, solid):
    return solid if s > 0 else bd.mirror(solid, about=bd.Plane.YZ)


def both(solid):
    return solid + for_side(-1, solid)


def host(ins):
    """Every insert sits in an end of the tub's front wall."""
    return "tub"


def notches(solid):
    """Inside corners sharper than CORNER_TURN."""
    faces = {}
    for f in solid.faces():
        for e in f.edges():
            faces.setdefault(e, []).append(f)
    out = []
    for e, pair in faces.items():
        if len(pair) != 2:
            continue
        p = e.position_at(0.5)
        n1, n2 = (f.normal_at(p) for f in pair)
        if n1.get_angle(n2) >= P.CORNER_TURN and solid.is_inside(p + (n1 - n2).normalized() * P.EPS, P.EPS / 10):
            out.append(e)
    return out


LEFT = []          # corners the kernel would not round, for debugging


def soften(part, r=P.CORNER_R):
    """Round every inside corner in one kernel call; edges the kernel refuses together are found by halving and tried again smaller."""
    solid = part.solids()[0]

    def rounded(group):
        try:
            new = solid.fillet(r, group)
        except Exception:  # noqa: BLE001 - the kernel refuses some sets of corners
            return None
        good = new.is_valid and len(new.solids()) == 1 and 0 < new.volume - solid.volume < solid.volume / 5
        return new.solids()[0] if good else None

    best, taken, queue = solid, [], [notches(solid)]
    while queue:
        group = queue.pop(0)
        new = rounded(taken + group) if group else None
        if new is not None:
            best, taken = new, taken + group
        elif len(group) > 1:
            half = len(group) // 2
            queue[:0] = [group[:half], group[half:]]
        elif group:
            LEFT.append((r, tuple(round(c, 1) for c in group[0].position_at(0.5))))
    return best if r < P.CORNER_R else soften(best, r * P.CORNER_RETRY)


# ---- tub
def rail_profile():
    """Front wall in side view: rail on top, 45 deg under it so it prints without support."""
    y1, y0, z = P.TUB_FRONT, P.RAIL_Y0, P.TUB_TOP
    yw = y1 - P.TUB_WALL
    return [(y1, P.FLOOR_Z), (y1, z), (y0, z), (y0, z - P.RAIL_T), (yw, z - P.RAIL_T - (yw - y0)), (yw, P.FLOOR_Z)]


def lug_block(y, out, x1):
    """Two screw lugs one above the other on the outrigger's web, sloped below."""
    ya, yb = y, y + out * P.LUG_L
    low = [(ya - out, P.FLOOR_Z), (yb, P.FLOOR_Z), (yb, P.LUG_Z[0] + P.LUG_H / 2), (ya - out, P.LUG_Z[0] + P.LUG_H / 2)]
    z = P.LUG_Z[1] - P.LUG_H / 2
    top = [(ya - out, z - P.LUG_L - 1), (yb, z), (yb, P.LUG_Z[1] + P.LUG_H / 2), (ya - out, P.LUG_Z[1] + P.LUG_H / 2)]
    return side_plate(low, P.LUG_X0, x1) + side_plate(top, P.LUG_X0, x1)


def outriggers():
    """Right side: the two webs that carry the guard, ends cut to the guard's lean."""
    x1 = P.GUARD_BOT[1][0] + 1
    o = cbox(P.TUB_X - 1, x1, P.BAR_FRONT_Y - P.BAR_T, P.BAR_FRONT_Y, P.FLOOR_Z, P.TUB_TOP - P.BAR_T) + lug_block(P.BAR_FRONT_Y, 1, x1)
    o += cbox(P.TUB_X - 1, x1, P.BAR_REAR_Y, P.BAR_REAR_Y + P.BAR_T, P.FLOOR_Z, P.TUB_TOP - P.BAR_T) + lug_block(P.BAR_REAR_Y, -1, x1)
    lean = [(P.guard_x(z) - (P.GUARD_T + P.GUARD_GAP) / P.guard_normal()[0], z) for z in (0, P.TUB_TOP + 5)]
    cutter = bd.extrude(bd.make_face(bd.Plane.XZ * bd.Polyline((lean[0][0], 0), (P.FAR, 0), (P.FAR, lean[1][1]), lean[1], close=True)), P.FAR, both=True)
    return o - cutter


def ribs():
    """Low locators round battery and boards, joined to the floor."""
    out, z0, z1 = [], P.FLOOR_Z, P.IN_Z + P.PAD + P.RIB
    for c, ends, flanks in ((P.BAT, (1, -1), (-1, 1)), (P.RX, (1,), (1,)), (P.WESC, (), (1,))):
        (x, y), (l, w, _) = c["at"], c["size"]
        hx, hy, t = l / 2 + P.FIT, w / 2 + P.FIT, P.RIB_T
        for s in ends:
            out.append(cbox(x + s * hx, x + s * (hx + t), y - w / 3, y + w / 3, z0, z1))
        for s in flanks:
            for u in (-1, 1):
                out.append(cbox(x + u * l / 3 - 3, x + u * l / 3 + 3, y + s * hy, y + s * (hy + t), z0, z1))
    return out


def switch_stand():
    """Two posts with a step each: the switch lies across them just under the plate."""
    (x, y), (l, w, h) = P.SWITCH_AT, P.SWITCH_SIZE
    top = P.PLATE_Z - P.SWITCH_LEVER
    seat, t = top - h - P.GAP, P.RIB_T
    s = None
    for u in (-1, 1):
        post = cbox(x + u * (l / 2 - 1.6), x + u * (l / 2 + P.FIT + t), y - w / 2 - P.FIT - t, y + w / 2 + P.FIT + t, P.FLOOR_Z, P.TUB_TOP - 0.5)
        post -= cbox(x, x + u * (l / 2 + P.FIT), y - w / 2 - P.FIT, y + w / 2 + P.FIT, seat, P.FAR)
        s = post if s is None else s + post
    return s


def tub():
    x, z1 = P.TUB_X, P.TUB_TOP
    b = cbox(-x, x, P.TUB_REAR, P.TUB_SIDE_Y1, P.FLOOR_Z, z1) - cbox(-P.IN_X, P.IN_X, P.TUB_REAR + P.TUB_WALL, P.FAR, P.IN_Z, P.FAR)
    xa = P.ARM_IN - P.GAP
    b += cbox(-xa, xa, 0, P.TUB_FRONT, P.FLOOR_Z, P.IN_Z) + side_plate(rail_profile(), -xa, xa)
    for y, z in P.ARM_WALL_SCREWS:
        w = P.WALL_BOSS / 2
        b += both(side_plate([(y - w, z - w), (y - w, z + w), (P.TUB_FRONT, z + w), (P.TUB_FRONT, z - 3 * w)] if z > P.WMOTOR_HALF * 2 else
                             [(y - w, P.FLOOR_Z), (y - w, z + w), (P.TUB_FRONT, z + w), (P.TUB_FRONT, P.FLOOR_Z)], xa - P.WALL_BOSS_L, xa))
    b += both(outriggers())
    for px, py in P.PLATE_SCREWS:
        b += both(cyl_z(P.POST_R, px, py, P.FLOOR_Z, z1))
    for r in ribs():
        b += r
    b += switch_stand()
    b = soften(b)
    for px, py in P.PLATE_SCREWS:
        for s in (1, -1):
            b -= cyl_z(P.POST_BORE_R, s * px, py, 0, z1 - P.POST_GRIP)
    (wx0, wx1), (wz0, wz1) = P.LEAD_WINDOW
    b -= bd.Pos((wx0 + wx1) / 2, P.TUB_FRONT, (wz0 + wz1) / 2) * bd.Rot(90, 0, 0) * bd.extrude(bd.RectangleRounded(wx1 - wx0, wz1 - wz0, P.CORNER_R + 0.2), 6, both=True)
    for s in (1, -1):
        b -= cyl_x(P.MOTOR_BUSH_R, s * (P.IN_X - 1), s * (P.TUB_X + 1), P.WHEEL_Y, P.WHEEL_R)
    return drill(b, "tub", [f["thread"] for f in table().values() if f["into"] == "insert"])


# ---- plate
def plate():
    p = cbox(-P.PLATE_X, P.PLATE_X, *P.PLATE_Y, P.PLATE_Z, P.PLATE_TOP)
    x, y = P.SWITCH_AT
    p -= bd.Pos(x, y, 0) * bd.extrude(bd.RectangleRounded(*P.SWITCH_HOLE, P.CORNER_R), P.FAR)
    return drill(p, "plate")


# ---- guard
def skirt(d):
    """Solid inside the guard's outer face, moved in by d."""
    faces = []
    for pts, z in ((P.GUARD_BOT, P.GUARD_Z[0]), (P.GUARD_TOP, P.GUARD_Z[1])):
        ring = [(x, y) for x, y in pts] + [(-x, y) for x, y in reversed(pts)]
        f = bd.make_face(bd.Polyline(*ring, close=True))
        faces.append((bd.offset(f, -d, kind=bd.Kind.INTERSECTION) if d else f).faces()[0].moved(bd.Location((0, 0, z))))
    grow = 0.0 if not d else 0.02
    s = bd.Solid.make_loft([f.outer_wire() for f in faces], True)
    if grow:                                     # reach past both ends so the cut leaves no skin
        for f in faces:
            up = 1 if f.center().Z > P.GUARD_Z[0] + 1 else -1
            s = s.fuse(bd.Solid.extrude(f, bd.Vector(0, 0, up)))
    return s


def guard():
    g = bd.Part() + skirt(0) - bd.Part([skirt(P.GUARD_T)])
    g -= cbox(-P.GUARD_LIP_X, P.GUARD_LIP_X, 0, P.FAR, -1, P.FAR)
    return drill(soften(g), "guard")


# ---- arms
def arm(s, pid):
    a = side_plate(P.ARM_OUTLINE, P.ARM_IN, P.TUB_X)
    e = [q for q in a.edges().filter_by(bd.Axis.X) if q.center().Y > P.ARM_Y0 + 1 and q.center().Z > P.FLOOR_Z + 1]
    a = bd.fillet(e, 2.0)
    a += cbox(*P.TONGUE_X, P.TONGUE_Y0, P.ARM_Y0 + 3, *P.TONGUE_Z)
    a -= cbox(0, P.ARM_IN, P.ARM_Y0, P.FAR, 0, P.FAR)
    z0, z1 = P.ARM_LUG_Z
    a += cbox(P.TUB_X - 1, P.ARM_LUG_X, P.ARM_LUG_Y0, P.GUARD_FRONT_Y - P.GUARD_T - P.GUARD_GAP, z0, z1)
    if s > 0:
        a += cyl_x(P.MOTOR_PAD_R, P.ARM_IN - P.MOTOR_PAD_T, P.TUB_X, P.AXIS_Y, P.AXIS_Z)
    a = soften(a)
    if s < 0:
        a -= cyl_x(P.BEARING["od"] / 2, 0, P.FAR, P.AXIS_Y, P.AXIS_Z)
    return drill(for_side(s, a), pid)


def spike(s, pid):
    x1 = P.ARM_IN - P.GAP
    return drill(for_side(s, side_plate(P.SPIKE, x1 - P.SPIKE_T, x1)), pid)


# ---- wheels
def ring_x(r1, r0, x0, x1):
    return cyl_x(r1, x0, x1) - cyl_x(r0, x0 - 1, x1 + 1)


def at_wheel(solid):
    return bd.Pos(0, P.WHEEL_Y, P.WHEEL_R) * solid


def windows(n, r, deg, fillet):
    """n sector-shaped windows with rounded corners, in the YZ plane."""
    r0, r1 = r
    on = lambda q, a: (q * math.cos(P.rad(a)), q * math.sin(P.rad(a)))
    out = []
    for k in range(n):
        m = 360 * k / n
        a0, a1 = m - deg / 2, m + deg / 2
        cut = bd.make_face(bd.Line(on(r0, a0), on(r1, a0)) + bd.ThreePointArc(on(r1, a0), on(r1, m), on(r1, a1))
                           + bd.Line(on(r1, a1), on(r0, a1)) + bd.ThreePointArc(on(r0, a1), on(r0, m), on(r0, a0)))
        out.append(bd.Plane.YZ * bd.fillet(cut.vertices(), fillet))
    return out


def hub():
    r = P.WHEEL_R - P.RIB_H - P.TYRE_T
    h = ring_x(r, r - P.HUB_RIM_T, P.WHEEL_X0, P.WHEEL_X1)
    h += cyl_x(r - P.HUB_RIM_T / 2, P.HUB_WEB_X0, P.HUB_WEB_X0 + P.HUB_WEB_T) + cyl_x(P.HUB_BOSS_R, *P.HUB_BOSS_X)
    h = soften(h)
    for w in windows(P.HUB_WINDOWS, P.HUB_WINDOW_R, P.HUB_WINDOW_DEG, 1.3):
        h -= bd.extrude(w, P.FAR, dir=(1, 0, 0))
    r = P.SHAFT_R + P.GAP / 2
    bore = cyl_x(r, 0, P.FAR) - cbox(0, P.FAR, -5, 5, P.SHAFT_FLAT + P.GAP / 2, 5)
    return at_wheel(h - bore)


def tyre():
    r1 = P.WHEEL_R - P.RIB_H
    t = bd.Part() + cyl_x(r1, P.WHEEL_X0, P.WHEEL_X1)
    step = 360 / P.RIB_N
    pts = []
    for k in range(P.RIB_N):
        for f, r in ((0, r1), (0.3, P.WHEEL_R), (0.6, P.WHEEL_R)):
            a = P.rad((k + f) * step)
            pts.append((r * math.cos(a), r * math.sin(a)))
    t = side_plate(pts, P.WHEEL_X0, P.WHEEL_X1) - cyl_x(r1 - P.TYRE_T, 0, P.FAR)
    return at_wheel(t)


# ---- rotor, drawn on its own axis
def local(solid):
    return bd.Pos(0, -P.AXIS_Y, -P.AXIS_Z) * solid


def on_axis(solid):
    return bd.Pos(0, P.AXIS_Y, P.AXIS_Z) * solid


def ring_face():
    pts = [(r * math.cos(P.rad(a + P.RING_POSE)), r * math.sin(P.rad(a + P.RING_POSE))) for a, r in P.RING_OUTLINE]
    tip, rest = pts[0], pts[1:]
    wire = bd.Spline(tip, *rest, tip)
    f = bd.make_face(bd.Plane.YZ * wire)
    for w in windows(P.RING_WINDOWS, P.RING_WINDOW_R, P.RING_WINDOW_DEG, P.RING_WINDOW_FILLET):
        f -= w
    return f.faces()[0]


def ring(x, pid):
    r = bd.Pos(x[0], 0, 0) * bd.extrude(ring_face(), x[1] - x[0], dir=(1, 0, 0))
    return local(drill(on_axis(r), pid))


def drum():
    x0, x1 = P.DRUM_X
    d = ring_x(P.DRUM_R, P.DRUM_R - P.DRUM_WALL, x0, x1) + cyl_x(P.DRUM_R - P.DRUM_WALL / 2, x1 - P.DRUM_WEB, x1)
    for y, z in tie_spots((0, 0)):
        a = math.degrees(math.atan2(z, y))
        d += cyl_x(P.DRUM_TUBE_R, x0, x1, y, z)
        d += bd.Rot(a, 0, 0) * cbox(x0, x1, P.BELL_BC / 2, P.DRUM_R - P.DRUM_WALL / 2, -P.DRUM_RIB / 2, P.DRUM_RIB / 2)
    return local(drill(on_axis(d), "drum"))


def cup():
    c = cyl_x(P.DRUM_R, P.CUP_X1, P.CUP_X0) - cyl_x(P.DRUM_R - P.DRUM_WALL, P.CUP_X1 - 1, P.CUP_X0 - P.CUP_FLOOR)
    return local(drill(on_axis(soften(c)), "cup"))


def axle():
    f0, b = P.FLANGE_X0, P.BEARING_X[1]
    a = cyl_x(P.FLANGE_R, f0, f0 + P.FLANGE_T) + cyl_x(P.AXLE_SHOULDER_R, b + P.GAP, f0) + cyl_x(P.AXLE_R, P.AXLE_END, f0)
    return local(drill(on_axis(a), "axle"))


def bearing():
    b, (x0, x1) = P.BEARING, P.BEARING_X
    s = cyl_x(b["od"] / 2, x0, x1, P.AXIS_Y, P.AXIS_Z) + cyl_x(b["flange_r"], x0 - b["flange_t"], x0 - P.GAP / 2, P.AXIS_Y, P.AXIS_Z)
    s += cyl_x(b["od"] / 2, x0 - P.GAP, x0, P.AXIS_Y, P.AXIS_Z)
    return s - cyl_x(b["bore"] / 2, x0 - 5, x1 + 1, P.AXIS_Y, P.AXIS_Z)


PARTS = {
    "tub": tub, "plate": plate, "guard": guard, "drum": drum, "cup": cup, "axle": axle, "bearing": bearing,
    "ring_r": lambda: ring(P.RING_R_X, "ring_r"), "ring_l": lambda: ring(P.RING_L_X, "ring_l"),
    **{f"arm_{n}": (lambda s=s, n=n: arm(s, f"arm_{n}")) for s, n in SIDES},
    **{f"spike_{n}": (lambda s=s, n=n: spike(s, f"spike_{n}")) for s, n in SIDES},
    "hub_r": hub, "hub_l": lambda: for_side(-1, hub()), "wheel_r": tyre, "wheel_l": lambda: for_side(-1, tyre()),
}
