"""Every made part, in world coordinates (robot at rest); rotor parts in the weapon's own frame (origin on its axis)."""
import math

import build123d as bd

from robot.cad.parts_lib import rod_x as cyl_x, span as cbox

from . import params as P
from .screws import SIDES, drill, tie_spots


# ---- helpers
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


def notches(solid, turn=P.CORNER_TURN):
    """Inside corners sharper than `turn` degrees."""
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
        if n1.get_angle(n2) > turn and solid.is_inside(p + (n1 - n2).normalized() * P.EPS, P.EPS / 10):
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
    o += cbox(P.TUB_X - P.TUB_WALL, P.PLATE_X, P.BAR_FRONT_Y - P.BAR_T, P.BAR_FRONT_Y, P.FLOOR_Z, P.TUB_TOP)
    (wx0, wx1), (wz0, wz1) = P.BAR_WINDOW
    o -= bd.Pos((wx0 + wx1) / 2, 0, (wz0 + wz1) / 2) * bd.Rot(90, 0, 0) * bd.extrude(bd.RectangleRounded(wx1 - wx0, wz1 - wz0, 2 * P.CORNER_R), P.FAR, both=True)
    lean = [(P.guard_x(z) - (P.GUARD_T + P.GUARD_GAP) / P.guard_normal()[0], z) for z in (0, P.TUB_TOP + 5)]
    cutter = bd.extrude(bd.make_face(bd.Plane.XZ * bd.Polyline((lean[0][0], 0), (P.FAR, 0), (P.FAR, lean[1][1]), lean[1], close=True)), P.FAR, both=True)
    return o - cutter


def ribs():
    """Low locators round battery and boards, joined to the floor."""
    out, z0, z1 = [], P.FLOOR_Z, P.IN_Z + P.PAD + P.RIB
    for c, ends, flanks in ((P.BAT, (1, -1), (-1, 1)), (P.RX, (1,), (1,)), (P.WESC, (), (1, -1))):
        (x, y), (l, w, _) = c["at"], c["size"]
        hx, hy, t = l / 2 + P.FIT, w / 2 + P.FIT, P.RIB_T
        for s in ends:
            out.append(cbox(x + s * hx, x + s * (hx + t), y - w * P.RIB_AT, y + w * P.RIB_AT, z0, z1))
        for u in flanks:                             # -1 left, 1 right end of the long side
            s = -1 if c is P.BAT else 1
            out.append(cbox(x + u * l * P.RIB_AT - P.RIB_LEN / 2, x + u * l * P.RIB_AT + P.RIB_LEN / 2, y + s * hy, y + s * (hy + t), z0, z1))
    return out


def switch_stand():
    """A pedestal with two cheeks under the middle of the switch; its leads hang free at both ends."""
    (x, y), (_, w, h), (l, t) = P.SWITCH_AT, P.SWITCH_SIZE, P.SWITCH_STAND
    seat, half = P.PLATE_Z - P.SWITCH_LEVER - h - P.SWITCH_BED, w / 2 + P.SWITCH_FIT
    return (cbox(x - l / 2, x + l / 2, y - half - t, y + half + t, P.FLOOR_Z, seat + h / 2 + P.SWITCH_BED)
            - cbox(x - l, x + l, y - half, y + half, seat, P.FAR))


def tub():
    x, z1 = P.TUB_X, P.TUB_TOP
    b = cbox(-x, x, P.TUB_REAR, P.TUB_SIDE_Y1, P.FLOOR_Z, z1) - cbox(-P.IN_X, P.IN_X, P.TUB_REAR + P.TUB_WALL, P.FAR, P.IN_Z, P.FAR)
    xa = P.ARM_IN - P.GAP
    b += cbox(-xa, xa, 0, P.TUB_FRONT, P.FLOOR_Z, P.IN_Z) + side_plate(rail_profile(), -xa, xa)
    b += both(cbox(xa - P.WALL_BOSS_L, xa, P.TUB_FRONT - P.TUB_WALL, P.BOSS_FRONT, P.FLOOR_Z, z1))
    notch = 0.6 * P.CORNER_R                                      # round cut where the floor steps in for the arm
    b -= both(cyl_z(P.CORNER_R + P.GAP, xa - notch, P.TUB_SIDE_Y1 - notch, 0, P.IN_Z))
    b += both(outriggers())
    for px, py in P.PLATE_SCREWS:
        b += both(cyl_z(P.POST_R, px, py, P.FLOOR_Z, z1))
    for r in ribs():
        b += r
    b += switch_stand()
    b += both(bd.Pos(P.TUB_X + P.MOTOR_PLINTH_T / 2, P.WHEEL_Y, P.WHEEL_R) * bd.Rot(0, 90, 0) * bd.Cone(*P.MOTOR_PLINTH_R, P.MOTOR_PLINTH_T))
    b = soften(b)
    for px, py in P.PLATE_SCREWS:
        for s in (1, -1):
            bore = cyl_z(P.POST_BORE_R, s * px, py, 0, z1 - P.POST_GRIP)
            b -= bd.fillet(bore.edges().group_by(bd.Axis.Z)[-1], P.CORNER_R)
    (wx0, wx1), (wz0, wz1) = P.LEAD_WINDOW
    b -= bd.Pos((wx0 + wx1) / 2, P.TUB_FRONT, (wz0 + wz1) / 2) * bd.Rot(90, 0, 0) * bd.extrude(bd.RectangleRounded(wx1 - wx0, wz1 - wz0, P.CORNER_R + 0.2), 6, both=True)
    for s in (1, -1):
        b -= cyl_x(P.MOTOR_BUSH_R, s * (P.IN_X - 1), s * (P.TUB_X + 1), P.WHEEL_Y, P.WHEEL_R)
    return drill(b, "tub")


# ---- plate
def plate():
    p = cbox(-P.PLATE_X, P.PLATE_X, *P.PLATE_Y, P.PLATE_Z, P.PLATE_TOP)
    x, y = P.SWITCH_AT
    p -= bd.Pos(x, y, 0) * bd.extrude(bd.RectangleRounded(*P.SWITCH_HOLE, P.CORNER_R), P.FAR)
    return drill(p, "plate")


# ---- vinyl
def vinyl(sketch, at, layer=0):
    return bd.Pos(*at, P.PLATE_TOP + P.GAP / 2 + layer * (P.VINYL_T + P.GAP / 2)) * bd.extrude(sketch, P.VINYL_T, dir=(0, 0, 1))


def sigil():
    return vinyl(bd.Circle(P.SIGIL_R), P.SIGIL_AT)


def sigil_rim():
    return vinyl(bd.Circle(P.SIGIL_R) - bd.Circle(P.SIGIL_R - P.SIGIL_RIM), P.SIGIL_AT, 1)


def sigil_star():
    """Pentagram point down to the drum, in a circle."""
    turn = 360 / P.STAR_POINTS
    tips = [bd.Vector(P.STAR_R, 0).rotate(bd.Axis.Z, 90 + k * turn) for k in range(P.STAR_POINTS)]
    star = bd.Circle(P.STAR_R + P.STAR_LINE / 2) - bd.Circle(P.STAR_R - P.STAR_LINE / 2)
    for k, a in enumerate(tips):
        b = tips[(k + 2) % P.STAR_POINTS]
        star += bd.Pos(*(a + b) / 2) * bd.Rot(0, 0, math.degrees(math.atan2(b.Y - a.Y, b.X - a.X))) * bd.Rectangle((b - a).length, P.STAR_LINE)
    return soften(vinyl(star, P.SIGIL_AT, 1), P.STAR_CORNER_R)


def switch_label():
    return vinyl(bd.Rectangle(*P.LABEL_SIZE), P.LABEL_AT)


# ---- guard
def skirt(d):
    """Solid inside the guard's outer face, moved in by d."""
    faces = []
    for k in range(P.GUARD_STEPS + 1):
        up = k / P.GUARD_STEPS
        z = P.GUARD_Z[0] + up * (P.GUARD_Z[1] - P.GUARD_Z[0])
        pts = [[b + up * (t - b) for b, t in zip(*c)] for c in zip(P.GUARD_BOT, P.GUARD_TOP)]
        ring = [(x, y) for x, y in pts] + [(-x, y) for x, y in reversed(pts)]
        f = bd.make_face(bd.Polyline(*ring, close=True))
        faces.append((bd.offset(f, -d, kind=bd.Kind.INTERSECTION) if d else f).faces()[0].moved(bd.Location((0, 0, z))))
    grow = 0.0 if not d else 0.02
    s = bd.Solid.make_loft([f.outer_wire() for f in faces], True)
    if grow:                                     # reach past both ends so the cut leaves no skin
        for f in (faces[0], faces[-1]):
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
    z0, z1 = P.ARM_LUG_Z
    a += cbox(P.TUB_X - 1, P.ARM_LUG_X, P.ARM_LUG_Y0, P.GUARD_FRONT_Y - P.GUARD_T - P.GUARD_GAP, z0, z1)
    if s > 0:
        a += cyl_x(P.MOTOR_PAD_R, P.ARM_IN - P.MOTOR_PAD_T, P.TUB_X, P.AXIS_Y, P.AXIS_Z)
    else:
        r, h = P.BEARING_BOSS
        a += cyl_x(r, P.ARM_IN - h, P.TUB_X, P.AXIS_Y, P.AXIS_Z)
    a = soften(a)
    if s < 0:
        a -= cyl_x(P.BEARING["od"] / 2, 0, P.FAR, P.AXIS_Y, P.AXIS_Z)
    return drill(for_side(s, a), pid)


def spike(s, pid):
    x1 = P.ARM_IN - P.GAP
    blade = side_plate(P.SPIKE, x1 - P.SPIKE_T, x1)
    return drill(for_side(s, bd.fillet(notches(blade, 0), P.SPIKE_R)), pid)


# ---- wheels
def ring_x(r1, r0, x0, x1):
    return cyl_x(r1, x0, x1) - cyl_x(r0, x0 - 1, x1 + 1)


def at_wheel(solid):
    return bd.Pos(0, P.WHEEL_Y, P.WHEEL_R) * solid


def windows(spans, r, fillet):
    """Sector-shaped windows with rounded corners in the YZ plane, one per (middle, width) in degrees."""
    r0, r1 = r
    on = lambda q, a: (q * math.cos(P.rad(a)), q * math.sin(P.rad(a)))
    out = []
    for m, deg in spans:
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
    for w in windows([(k * 360 / P.HUB_WINDOWS, P.HUB_WINDOW_DEG) for k in range(P.HUB_WINDOWS)], P.HUB_WINDOW_R, P.HUB_WINDOW_FILLET):
        h -= bd.extrude(w, P.FAR, dir=(1, 0, 0))
    r = P.SHAFT_R + P.GAP / 2
    bore = cyl_x(r, 0, P.FAR) - cbox(0, P.FAR, -r, r, P.SHAFT_FLAT + P.GAP / 2, r)
    return at_wheel(h - bore)


def tyre():
    r1 = P.WHEEL_R - P.RIB_H
    t = bd.Part() + cyl_x(r1, P.WHEEL_X0, P.WHEEL_X1)
    step = 360 / P.RIB_N
    pts = []
    for k in range(P.RIB_N):
        for f, r in ((0, r1), *((f, P.WHEEL_R) for f in P.RIB_FLAT)):
            a = P.rad((k + f) * step)
            pts.append((r * math.cos(a), r * math.sin(a)))
    t = side_plate(pts, P.WHEEL_X0, P.WHEEL_X1) - cyl_x(r1 - P.TYRE_T, 0, P.FAR)
    return at_wheel(t)


# ---- rotor, drawn on its own axis
def local(solid):
    return bd.Pos(0, -P.AXIS_Y, -P.AXIS_Z) * solid


def on_axis(solid):
    return bd.Pos(0, P.AXIS_Y, P.AXIS_Z) * solid


def smooth(outline):
    """Curve through polar (angle, r) points as arcs, one per step: the kernel's volume and mass centre of a face bounded by the spline
    itself were off by 1 %."""
    pts = [(r * math.cos(P.rad(a + P.RING_POSE)), r * math.sin(P.rad(a + P.RING_POSE))) for a, r in outline]
    whole = bd.Spline(*pts)
    at = [0, *(whole.param_at_point(p) for p in pts[1:-1]), 1]
    return [bd.ThreePointArc(*(whole.position_at(u) for u in (a, (a + b) / 2, b))) for a, b in zip(at, at[1:])]


def ring_outline(inset=0.0):
    curves = (smooth([(a, r - inset) for a, r in line]) for line in (P.RING_FRONT, P.RING_BACK))
    return bd.make_face([bd.Plane.YZ * w for c in curves for w in c])


def ring_face():
    f = ring_outline()
    for w in windows(P.RING_WINDOWS, P.RING_WINDOW_R, P.RING_WINDOW_FILLET):
        f -= w
    return (f - bd.Plane.YZ * bd.Circle(P.AXLE_CORE_R + P.GAP)).faces()[0]


def ring(x, pid):
    r = bd.Pos(x[0], 0, 0) * bd.extrude(ring_face(), x[1] - x[0], dir=(1, 0, 0))
    return local(drill(on_axis(r), pid))


def paint(x, side):
    """Black paint on one flat side of the ring that spans x: side 1 faces the motor, -1 the left arm. Two patches, tooth and lobe."""
    patches = ring_outline(P.PAINT_RIM) - bd.Plane.YZ * bd.Circle(P.PAINT_R0)
    x0 = (x[1] if side > 0 else x[0]) + side * P.GAP / 2
    return bd.Pos(x0, 0, 0) * bd.extrude(patches, P.PAINT_T, dir=(side, 0, 0))


def drum():
    x0, x1 = P.DRUM_X
    d = ring_x(P.DRUM_R, P.DRUM_R - P.DRUM_WALL, x0, x1) + cyl_x(P.DRUM_R - P.DRUM_WALL / 2, x1 - P.DRUM_WEB, x1) + cyl_x(P.DRUM_CORE_R, x0, x1)
    for y, z in tie_spots((0, 0)):
        a = math.degrees(math.atan2(z, y))
        d += cyl_x(P.DRUM_TUBE_R, x0, x1, y, z)
        d += bd.Rot(a, 0, 0) * cbox(x0, x1, P.BELL_BC / 2, P.DRUM_R - P.DRUM_WALL / 2, -P.DRUM_RIB / 2, P.DRUM_RIB / 2)
    d = soften(d) - cyl_x(P.AXLE_CORE_R + P.GAP, x0 - 1, x1 + 1)
    return local(drill(on_axis(d), "drum"))


def cup():
    c = cyl_x(P.DRUM_R, P.CUP_X1, P.CUP_X0) - cyl_x(P.DRUM_R - P.DRUM_WALL, P.CUP_X1 - 1, P.CUP_X0 - P.CUP_FLOOR)
    c = soften(c) - cyl_x(P.AXLE_CORE_R + P.GAP, P.CUP_X1, P.CUP_X0 + 1)
    return local(drill(on_axis(c), "cup"))


def axle():
    f0, b = P.FLANGE_X0, P.BEARING_X[1]
    a = cyl_x(P.FLANGE_R, f0, f0 + P.FLANGE_T) + cyl_x(P.AXLE_SHOULDER_R, b + P.GAP, f0) + cyl_x(P.AXLE_R, P.AXLE_END, f0)
    a += cyl_x(P.AXLE_CORE_R, f0, P.RING_R_X[1]) + cyl_x(P.MOTOR_SHAFT_R, f0, P.MOTOR_SHAFT_X1)
    return local(drill(on_axis(a), "axle"))


def bearing():
    b, (x0, x1) = P.BEARING, P.BEARING_X
    s = cyl_x(b["od"] / 2, x0, x1, P.AXIS_Y, P.AXIS_Z) + cyl_x(b["flange_r"], x0 - b["flange_t"], x0 - P.GAP / 2, P.AXIS_Y, P.AXIS_Z)
    s += cyl_x(b["od"] / 2, x0 - P.GAP, x0, P.AXIS_Y, P.AXIS_Z)
    return s - cyl_x(b["bore"] / 2, x0 - 5, x1 + 1, P.AXIS_Y, P.AXIS_Z)


PATCHES = {f"paint_{r}{n}": 2 for r in "rl" for n in "rl"}       # parts made of loose patches, with their number
PARTS = {
    "sigil": sigil, "sigil_rim": sigil_rim, "sigil_star": sigil_star, "switch_label": switch_label,
    "tub": tub, "plate": plate, "guard": guard, "drum": drum, "cup": cup, "axle": axle, "bearing": bearing,
    "ring_r": lambda: ring(P.RING_R_X, "ring_r"), "ring_l": lambda: ring(P.RING_L_X, "ring_l"),
    **{f"paint_{r}{'rl'[side < 0]}": (lambda x=x, side=side: paint(x, side)) for r, x in (("r", P.RING_R_X), ("l", P.RING_L_X)) for side in (1, -1)},
    **{f"arm_{n}": (lambda s=s, n=n: arm(s, f"arm_{n}")) for s, n in SIDES},
    **{f"spike_{n}": (lambda s=s, n=n: spike(s, f"spike_{n}")) for s, n in SIDES},
    "hub_r": hub, "hub_l": lambda: for_side(-1, hub()), "wheel_r": tyre, "wheel_l": lambda: for_side(-1, tyre()),
}
