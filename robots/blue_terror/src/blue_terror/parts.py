"""Blue Terror parts, one function per made part. Wheels and hubs are drawn about their axle, X from the centre plane."""
import math

import build123d as bd

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_z(r, z0, z1, x=0.0, y=0.0):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def side_profile(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def mirrored(part):
    return bd.mirror(part, bd.Plane.YZ)


def both(part):
    return part + mirrored(part)


def one(shape):
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def inside_corners(solid):
    """Concave edges: the part fills both sides next to the two faces."""
    owners = {}
    for f in solid.faces():
        for e in f.edges():
            owners.setdefault(e, []).append(f)
    out = []
    for e, fs in owners.items():
        if len(fs) != 2:
            continue
        m = e @ 0.5
        n = [f.normal_at(m) for f in fs]
        if (n[0] - n[1]).length > P.FIT:
            d = (n[0] - n[1]).normalized() * P.EPS / 2
            if solid.is_inside(m + d) and solid.is_inside(m - d):
                out.append(e)
    return out


def soften(solid, r=P.SOFT_R, where=None):
    """Round the inside corners, those along Z first; a group the kernel refuses is halved until the odd edge is alone."""
    def attempt(solid, mids):
        edges = [e for e in solid.edges() if any((e @ 0.5 - m).length < P.EPS for m in mids)]
        if not edges:
            return solid
        try:
            new = solid.fillet(r, edges)
            # filling a corner adds material: a result that lost some is broken, valid or not
            if new.is_valid and len(new.solids()) == 1 and new.volume > solid.volume:
                return new.solids()[0]
        except Exception:  # noqa: BLE001 - the kernel refuses crowded corners
            pass
        k = len(mids) // 2
        return attempt(attempt(solid, mids[:k]), mids[k:]) if k else solid

    def chains(edges):
        """Edges that touch end to end, longest chain first."""
        groups = []
        for e in edges:
            ends = {tuple(round(c, 3) for c in e @ t) for t in (0, 1)}
            near = [g for g in groups if g[0] & ends]
            groups = [g for g in groups if not g[0] & ends]
            groups.append((ends.union(*(g[0] for g in near)), [e @ 0.5] + [m for g in near for m in g[1]]))
        return sorted((g[1] for g in groups), key=len, reverse=True)

    def upright(e):
        t = e % 0.5
        return abs(t.Z) > 1 - P.EPS
    for pick in (upright, lambda e: not upright(e)):
        for mids in chains([e for e in inside_corners(solid) if pick(e) and (where is None or where(e @ 0.5))]):
            solid = attempt(solid, mids)
    return solid


# ------------------------------------------------------------------------------------------------ scoop frame
def slope(s, n=0.0):
    """(y, z) at distance `s` down the scoop's outer face, `n` out of it."""
    return tuple(a + s * d + n * o for a, d, o in zip(P.SCOOP_TOP, P.S_DIR, P.S_OUT))


def on_slope(part):
    """Set a part drawn as (x across, y up the slope, z outward) on the scoop's outer face, origin at its top edge."""
    return bd.Plane(origin=(0, *P.SCOOP_TOP), x_dir=(-1, 0, 0), z_dir=(0, *P.S_OUT)) * part


def scoop_screws():
    return [s * P.S_LEN for s in P.SCOOP_S]


# ------------------------------------------------------------------------------------------------ tub
def lid_screws():
    x, r, f = P.LID_X, P.LID_YR, P.LID_YF
    return {"rr": (x, r), "rl": (-x, r), "rm": (0.0, r), "fr": (x, f), "fl": (-x, f)}


def under_scoop(x0, x1, y0, top):
    """Printed block from `y0` forward to the underside of the scoop, between the belly and `top`, its thin end blunt."""
    t, z0 = -P.SCOOP_T - P.EPS, P.BELLY_Z

    def face_y(z):
        return slope((P.SCOOP_TOP[1] + t * P.S_OUT[1] - z) / -P.S_DIR[1], t)[0]
    return side_profile([(y0, z0), (face_y(z0 + P.BLUNT), z0), (face_y(z0 + P.BLUNT), z0 + P.BLUNT), (face_y(top), top), (y0, top)], x0, x1)


def lug():
    """Right lug that carries the scoop, with a toe that runs outwards behind the sheet to its corner."""
    main = under_scoop(P.LUG_X0, P.LUG_X1, P.BOX_Y1 - P.NOSE_R, P.RIM_Z)
    y0 = P.AXLE_F + P.WHEEL_R + 2 * P.RUN
    toe = under_scoop(P.LUG_X1 - P.ROOT, P.TOE_X, y0, P.TOE_Z)
    return main + toe


def motor_pocket(y, top):
    """Room for the right motor of a row, down to the floor and open upwards; `motor_seats` stand in it."""
    h, s, x0 = P.BAY_HALF, P.SHAFT_ROOM, P.BOX_HW - 2 * P.WALL
    room = span(P.POST_HW, P.MOTOR_X + P.MOTOR_FACE + P.SNUG, y - h, y + h, P.DECK_Z, top)
    return room + rod_x(s, x0, P.BOX_HW + 1, y, P.AXLE_Z) + span(x0, P.BOX_HW + 1, y - s, y + s, P.AXLE_Z, top)


def motor_seats(y):
    """Two ribs that carry the right motor."""
    a, b = (span(x - P.RIB / 2, x + P.RIB / 2, y - P.SEAT_HW, y + P.SEAT_HW, P.DECK_Z - P.ROOT, P.MOTOR_BOTTOM) for x in P.SEAT_XS)
    return a + b


def shell():
    """Outer walls with the rear motor bay and the scoop lugs, inside corners rounded."""
    hw, wall, z0 = P.BOX_HW, P.WALL, P.BELLY_Z
    front, deck = P.BOX_Y1, P.DECK_Z

    def low_front(solid, z):
        return [e for e in solid.edges().filter_by(bd.Axis.X) if (e @ 0.5).Y > 0 and (e @ 0.5).Z < z + P.EPS]
    box = span(-hw, hw, P.BOX_Y0, front, z0, P.RIM_Z)
    box = box.fillet(P.NOSE_R, low_front(box, z0))
    room = span(-hw + wall, hw - wall, P.BOX_Y0 + wall, front - wall, deck, P.FAR)
    room = room.fillet(P.NOSE_R - wall, low_front(room, deck))
    body = box + span(-hw, hw, P.BAY_Y0, P.BOX_Y0 + P.ROOT, z0, P.CAP_Z) + both(lug())
    body = soften(one(body))
    body = body - room - span(-P.LUG_X0, P.LUG_X0, front - 2 * wall, P.FAR, P.FRONT_TOP, P.FAR)
    return one(body)


def blocks():
    """Everything solid that stands on the floor: screw posts, axle blocks, cradle walls, pack shelf, switch seat, board stops."""
    d, b, w, side = P.DECK_Z - P.ROOT, P.INSERT_BOSS, P.RIB, P.BOX_HW - P.ROOT
    back, near = P.BOX_Y0 + P.ROOT, P.AXLE_F - P.BLOCK_HW
    out = [both(span(P.BLOCK_X0, side, near, P.BOX_Y1 - P.ROOT, d, P.AXLE_Z + P.BLOCK_HW)),
           both(span(P.BLOCK_X0, side, P.LID_YF - b, P.BOX_Y1 - P.ROOT, d, P.RIM_Z)),
           both(span(P.LID_X - b, side, back, P.LID_YR + b, d, P.RIM_Z)),
           span(-P.POST_HW, P.POST_HW, back, P.LID_YR + b, d, P.RIM_Z),
           span(-P.POST_HW, P.POST_HW, -P.POST_HL, P.POST_HL, d, P.POST_Z)]
    h = P.BAY_HALF
    out += [both(span(P.GEAR_X0, side, s * h, s * (h + w), d, P.RIM_Z)) for s in (1, -1)]
    y0 = P.BAT_Y - P.BAT_W / 2 - P.SNUG
    for x in (P.BAT_X - P.BAT_L / 4, P.BAT_X + P.BAT_L / 4):
        out += [span(x - w / 2, x + w / 2, y0 + 2 * P.SOFT_R + P.SNUG, P.BOX_Y1 - P.NOSE_R - 2 * P.SOFT_R, d, P.BAT_SHELF), span(x - P.STOP_L / 2, x + P.STOP_L / 2, y0 - w, y0, d, P.BAT_Z)]
    end = P.BAT_L / 2 + P.SNUG
    out.append(both(span(end, P.BLOCK_X0 + P.ROOT, near, near + P.STOP_L, d, P.AXLE_Z)))
    sl, sw = P.SW_FLANGE_L / 2 + P.SW_MARGIN, P.SW_BLOCK_W / 2
    out.append(span(P.SW_X - sl, P.SW_X + sl, P.SW_Y - sw, P.SW_Y + sw, d, P.SW_SEAT))
    ex, ey, c = P.ESC_L / 2 + P.SNUG, P.ESC_W / 2 + P.SNUG, P.ESC_STOP / 2
    for s in (1, -1):
        out += [span(P.ESC_X - c, P.ESC_X + c, P.ESC_Y + s * ey, P.ESC_Y + s * (ey + w), d, P.ESC_Z),
                span(P.ESC_X + s * ex, P.ESC_X + s * (ex + w), P.ESC_Y - c, P.ESC_Y + c, d, P.ESC_Z)]
    return out


def tub():
    """Blue printed box: outer walls, scoop lugs, rear motor bay up to the axle line, cradles, posts and pack shelf."""
    body = shell()
    for b in blocks():
        body += b
    for y, top in ((0.0, P.FAR), (P.AXLE_R, P.CAP_Z + 1)):
        body -= both(motor_pocket(y, top))
        body += both(motor_seats(y))
    # wire ways from the rear motors into the box, both sides of the post
    body -= both(span(P.POST_HW, P.CAN_X0, P.BOX_Y0 - 1, P.BOX_Y0 + 2 * P.WALL, P.DECK_Z, P.CAP_Z - 2 * P.WALL))
    (l, w) = P.SW_SLOT
    body -= span(P.SW_X - l / 2, P.SW_X + l / 2, P.SW_Y - w / 2, P.SW_Y + w / 2, 0, P.FAR)
    body = soften(one(body), where=lambda m: m.Z > P.DECK_Z - P.EPS and m.Y < P.BOX_Y1)
    return one(body - tub_holes() - both(hollow()) - post_hollows())


def hollow():
    """Room inside the right lug and screw block, open at the belly: saves weight where the print would only hold infill."""
    w, z0 = P.WALL, P.BELLY_Z
    n = -(P.SCOOP_T + P.INSERT_L + P.INSERT_ROOM + w)           # stays clear of the insert bores

    def face_y(z):
        return slope((P.SCOOP_TOP[1] + n * P.S_OUT[1] - z) / -P.S_DIR[1], n)[0]
    y0, top = P.LID_YF - P.INSERT_BOSS + w, P.HOLLOW_TOP
    core = side_profile([(y0, z0 - 2 * w), (face_y(z0 - 2 * w), z0 - 2 * w), (face_y(top), top), (y0, top)], P.BLOCK_X0 + w, P.BOX_HW - w).solids()[0]
    return core.fillet(P.SOFT_R, core.edges())


def post_hollows():
    """Rooms in the two motor posts, open at the belly, up to a wall below the insert bores."""
    x, y, z0 = P.POST_HW - P.WALL, P.POST_HL - P.WALL, P.BELLY_Z - 2 * P.WALL
    out = None
    for at, top in ((0.0, P.POST_Z), (P.AXLE_R, P.CAP_Z)):
        room = span(-x, x, at - y, at + y, z0, top - P.INSERT_L - P.INSERT_ROOM - P.WALL).solids()[0]
        room = room.fillet(P.SOFT_R, room.edges())
        out = room if out is None else out + room
    return out


def bore(z0, z1):
    """Insert bore about Z with a rounded bottom."""
    b = rod_z(P.INSERT_R, z0, z1).solids()[0]
    return b.fillet(P.SOFT_R, [b.edges().filter_by(bd.GeomType.CIRCLE).sort_by(bd.Axis.Z)[0]])


def tub_holes():
    """Bores of the inserts and of the two axle screws."""
    r, deep = P.INSERT_R, P.INSERT_L + P.INSERT_ROOM
    tops = [(x, y, P.RIM_Z) for x, y in lid_screws().values()] + clamp_inserts()
    cuts = [bd.Pos(x, y, 0) * bore(z - deep, z + 1) for x, y, z in tops]
    cuts += [rod_z(r, 0, P.SW_SEAT + 1, P.SW_X + s * P.SW_HOLE, P.SW_Y) for s in (1, -1)]
    cuts += [both(on_slope(bd.Pos(P.SCREW_X, -s, 0) * bore(-P.SCOOP_T - deep, 1))) for s in scoop_screws()]
    cuts.append(both(rod_x(P.AXLE_TAP, P.BLOCK_X0 - 1, P.BOX_HW + 1, P.AXLE_F, P.AXLE_Z)))
    holes = cuts[0]
    for c in cuts[1:]:
        holes += c
    return holes


def clamp_inserts():
    """(x, y, top z) of the four inserts that hold the motor clamp and the rear cap."""
    a = P.POST_SCREW
    return [(0.0, a, P.POST_Z), (0.0, -a, P.POST_Z), (0.0, P.AXLE_R + a, P.CAP_Z), (0.0, P.AXLE_R - a, P.CAP_Z)]


def stop_nose(y, top):
    """Block under the clamp or cap that hangs down behind the can of the right motor."""
    x = P.CAN_X0 - P.SNUG / 2
    return span(x - P.RIB, x, y - P.SEAT_HW, y + P.SEAT_HW, P.POST_Z - P.STOP_DROP, top)


def off_can(m):
    """The corner between a stop nose and the roof stays square on the side of the can, which nearly touches both."""
    return abs(abs(m.X) - P.CAN_X0 + P.SNUG / 2) > P.EPS


def clamp():
    """Bridge over the two middle motors, two screws in the post between them; its ends reach up to the lid."""
    z0, z1 = P.POST_Z, P.POST_Z + P.CLAMP_T
    x, w = P.MOTOR_X + P.MOTOR_FACE - 1, P.CLAMP_W / 2
    body = span(-x, x, -w, w, z0, z1) + both(span(x - P.CLAMP_END, x, -w, w, z0, P.RIM_Z - P.MOTOR_GAP) + stop_nose(0, z1))
    body = soften(one(body), where=off_can)
    for px, y, _ in clamp_inserts()[:2]:
        body -= rod_z(P.M2_CLEAR / 2, 0, P.FAR, px, y)
    return one(body)


def cap():
    """Roof of the rear motor bay: round over the motor cans, an ear over each gearbox, two sunk screws in the middle."""
    hw, y, z = P.BOX_HW, P.AXLE_R, P.AXLE_Z
    y1 = P.BOX_Y0 - P.CAP_GAP
    ear = span(P.EAR_X0, hw, P.BAY_Y0, y1, z, P.EAR_TOP)
    ear = ear.fillet(P.EAR_R, [e for e in ear.edges() if (e @ 0.5).Z > z + 1 and (e @ 0.5).Y < y1 - P.EPS and abs((e @ 0.5).X - hw) > P.EPS])
    roof = rod_x(P.ARCH_R, 1 - hw, hw - 1, y, z) & span(-hw, hw, P.BAY_Y0, y1, z, P.CAP_TOP)
    h, x1 = P.BAY_HALF, P.MOTOR_X + P.MOTOR_FACE + P.SNUG
    room = span(P.POST_HW, x1 + P.CAP_AIR[0], y - h - P.CAP_AIR[1], P.BOX_Y0, z - 1, P.POST_Z) + rod_x(P.SHAFT_ROOM, P.GEAR_X0, hw + 1, y, z)
    body = one(roof + both(ear) - both(room) + both(stop_nose(y, P.POST_Z + P.ROOT)))
    body = soften(body, where=off_can)
    for px, py, _ in clamp_inserts()[2:]:
        body -= rod_z(P.M2_CLEAR / 2, 0, P.FAR, px, py)
    return one(body)


# ------------------------------------------------------------------------------------------------ sheet parts
def lid():
    """Clear plate over the whole box."""
    p = span(-P.BOX_HW, P.BOX_HW, P.BOX_Y0, P.BOX_Y1, P.RIM_Z, P.LID_TOP)
    p = p.fillet(P.LID_R, p.edges().filter_by(bd.Axis.Z))
    for x, y in lid_screws().values():
        p -= rod_z(P.M2_CLEAR / 2, 0, P.FAR, x, y)
    return one(p)


def scoop():
    """One clear sheet: sloping face, a side flap folded back at each end."""
    t, ri, ro = P.SCOOP_T, P.SCOOP_T, 2 * P.SCOOP_T
    a = math.radians(90 - P.FLAP_SPLAY)
    sa, ca = math.sin(a), math.cos(a)
    x0 = P.SCOOP_HW - ro                                        # the flat face ends here
    face = span(-x0, x0, -P.S_LEN, 0, -t, 0)
    for s in scoop_screws():
        face -= both(rod_z(P.M2_CLEAR / 2, -ro, ro, P.SCREW_X, -s))
    far = 2 * ro
    wedge = bd.make_face(bd.Polyline((0, 0), (0, far), (far * math.sin(a / 2), far * math.cos(a / 2)), (far * sa, far * ca), close=True))
    axis = bd.Plane(origin=(x0, 0, -ro), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    bend = axis * bd.extrude((bd.Circle(ro) - bd.Circle(ri)) & wedge, P.S_LEN)
    end = (x0 + ro * sa, -ro + ro * ca)                         # (across, out) where the flat flap starts

    def floor_v(u):
        """Distance up the slope at which the flap's outer face meets the scoop's ride height, `u` along the flap."""
        n = end[1] - u * sa
        return (P.SCOOP_TIP[1] - P.SCOOP_TOP[1] - n * P.S_OUT[1]) / -P.S_DIR[1]
    u1, (heel, lift), (knee, rise) = P.FLAP_BACK, P.FLAP_HEEL, P.FLAP_KNEE
    pts = [(0, -P.S_LEN), (u1 * heel, floor_v(u1 * heel) + lift), (u1, floor_v(u1) + P.FLAP_LIFT), (u1 * knee, floor_v(u1) + rise),
           (u1 * P.FLAP_NECK, -P.FLAP_TOP), (0, 0)]
    outline = bd.make_face(bd.Polyline(*pts, close=True))
    outline = bd.fillet([v for v in outline.vertices() if v.X > u1 / 2], P.FLAP_R)
    plane = bd.Plane(origin=(end[0], 0, end[1]), x_dir=(ca, 0, -sa), z_dir=(sa, 0, ca))
    flap = plane * bd.extrude(outline, -t)
    sheet = on_slope(one(face + both(bend + flap)))
    return one(sheet - span(-P.FAR, P.FAR, 0, P.FAR, -P.FAR, P.SCOOP_RIDE))         # trimmed level with the floor


# ------------------------------------------------------------------------------------------------ wheels
def pegs(r, x0, x1):
    """Three round and six flat pegs in a ring."""
    n, w = P.PEG_N, P.PEG_W / 2
    ring = [bd.Rot(360 * k / n, 0, 0) * (rod_x(P.PEG_RND, x0, x1, 0, r) if k % P.PEG_EVERY == 0
                                         else span(x0, x1, -P.PEG_T / 2, P.PEG_T / 2, r - w, r + w)) for k in range(n)]
    return ring[0] + ring[1:]


def cone_x(r0, r1, x0, x1):
    return bd.Pos((x0 + x1) / 2, 0, 0) * bd.Rot(0, 90, 0) * bd.Cone(r0, r1, x1 - x0)


def hub(driven):
    """Black printed hub: flat outer face with an open middle, drum under the tyre, boss and pegs towards the box."""
    x0, x1, neck = P.WHEEL_X0, P.WHEEL_X1, P.BORE_R + P.TUBE_T
    body = rod_x(P.HUB_R, x0, x1) - rod_x(P.HUB_R - P.HUB_T, x0 - 1, x1 - P.PLATE_T)
    body += rod_x(neck, P.NECK_X, x1) + cone_x(P.BOSS_R, neck, P.NECK_X - P.NECK_RISE, P.NECK_X)
    body += rod_x(P.BOSS_R, P.HUB_X0, P.NECK_X) + pegs(P.PEG_R, P.HUB_X0 + P.RUN, x1)
    body = soften(one(body), P.SOFT_R / 2)
    open_middle = rod_x(P.BORE_R, P.SEAT_X, x1 + P.SEAT_R).solids()[0]
    body -= open_middle.fillet(P.SEAT_R, [open_middle.edges().filter_by(bd.GeomType.CIRCLE).sort_by(bd.Axis.X)[0]])
    if driven:
        r = P.SHAFT_R
        return one(body - (rod_x(r, 0, P.FAR) & span(0, P.FAR, -P.FLAT_Z, r, -r, r)))
    body += cone_x(P.RING_R, P.BOSS_R, P.BOX_HW + P.RING_GAP, P.HUB_X0 + P.EPS)
    return one(body - rod_x((P.AXLE_D + P.AXLE_BORE) / 2, 0, P.FAR))


def tyre():
    """Rubber tyre with square cross ribs."""
    r1 = P.WHEEL_R - P.RIB_H
    band = bd.Circle(r1)
    pitch = 2 * math.pi * r1 / P.RIBS
    rib = bd.Pos(r1, 0) * bd.Rectangle(2 * P.RIB_H, pitch / 2)
    band += [bd.Rot(0, 0, 360 * k / P.RIBS) * rib for k in range(P.RIBS)]
    band -= bd.Circle(P.HUB_R)
    return one(bd.extrude(bd.Plane.YZ * band, P.WHEEL_X1 - P.WHEEL_X0).moved(bd.Location((P.WHEEL_X0, 0, 0))))


# ------------------------------------------------------------------------------------------------ small parts
def pad():
    """Soft block between the pack and the lid."""
    z0, z1 = P.BAT_Z + P.BAT_H / 2 + P.EPS, P.RIM_Z
    return bd.Pos(P.BAT_X, P.BAT_Y, (z0 + z1) / 2) * bd.Box(*P.PAD, z1 - z0)


def on_lid(sketch, z, t):
    return bd.Pos(*P.LABEL_AT, z) * bd.Rot(0, 0, P.LABEL_TURN) * bd.extrude(sketch, t)


def label():
    return one(on_lid(bd.Rectangle(*P.LABEL_SIZE), P.LID_TOP, P.LABEL_T))


def marker(letter):
    """The letter with its inside corners rounded by the pen's nib."""
    def inside(v):
        dot = bd.Pos(*v) * bd.Circle(P.EPS)
        return sum(f.area for f in (dot & letter).faces()) > dot.area / 2 + P.EPS * dot.area
    corners = [v for v in letter.vertices() if inside(v)]
    return letter.fillet_2d(P.NIB_R, corners) if corners else letter


def ink():
    """The hand-written name on the tape, read from in front of the robot: ten separate letters."""
    lines = [bd.Pos(0, s * P.LINE_GAP / 2) * bd.Text(w, P.LETTER_H) for s, w in zip((1, -1), P.WORDS)]
    letters = bd.Sketch() + [marker(f) for line in lines for f in line.faces()]
    return on_lid(bd.Rot(0, 0, 180) * letters, P.LID_TOP + P.LABEL_T, P.LETTER_T)


RIGHT = {"hub_drive": lambda: hub(True), "hub_free": lambda: hub(False), "tyre": tyre}
PARTS = {"tub": tub, "clamp": clamp, "cap": cap, "lid": lid, "scoop": scoop, "pad": pad, "label": label, "ink": ink}
PARTS |= {f"{n}_r": f for n, f in RIGHT.items()}
PARTS |= {f"{n}_l": (lambda f=f: one(mirrored(f()))) for n, f in RIGHT.items()}
