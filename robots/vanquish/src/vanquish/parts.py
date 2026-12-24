"""Vanquish parts, one function per made part. Halves and lids are drawn outboard = +X and mirrored for the left side.
Rotor parts are drawn about the weapon axis, everything else in world coordinates."""
import functools
import math

import build123d as bd
from scipy.spatial import ConvexHull

from . import params as P


TINY = 0.05


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def side(points, x0, x1):
    """(y, z) outline extruded along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def plan(points, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def skin(*sections):
    """Flat-faced solid through (x, (y, z) outline) sections: the convex hull of each neighbouring pair."""
    body = None
    for (xa, a), (xb, b) in zip(sections, sections[1:]):
        pts = [(xa, *q) for q in a] + [(xb, *q) for q in b]
        shape = ConvexHull(pts)
        faces = []
        for tri, n in zip(shape.simplices, shape.equations):
            c = [bd.Vector(*pts[k]) for k in tri]
            if (c[1] - c[0]).cross(c[2] - c[0]).dot(bd.Vector(*n[:3])) < 0:
                c.reverse()
            faces.append(bd.Face(bd.Wire.make_polygon(c)))
        block = bd.Solid(bd.Shell(faces))
        body = block if body is None else body + block
    return body


def pit(r, depth, at, axis):
    """Blind bore from `at` along `axis`, `depth` of full diameter with a shallow domed end."""
    cap = P.PIT_CAP * r
    dome = (r * r + cap * cap) / (2 * cap)
    tip = P.FIT                             # tiny flat: a true apex tears the mesh
    sink = cap - dome + math.sqrt(dome ** 2 - tip ** 2)
    pin = bd.make_face(bd.Line((0, -P.EPS), (r, -P.EPS)) + bd.Line((r, -P.EPS), (r, depth))
                       + bd.RadiusArc((r, depth), (tip, depth + sink), -dome) + bd.Line((tip, depth + sink), (0, depth + sink))
                       + bd.Line((0, depth + sink), (0, -P.EPS)))
    return bd.Plane(origin=at, z_dir=axis) * bd.Rot(90, 0, 0) * bd.revolve(pin, bd.Axis.Y)


def one(shape):
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def notches(body):
    """Concave edges that turn sharper than NOTCH_TURN."""
    pairs = {}
    for f in body.faces():
        for e in f.edges():
            pairs.setdefault(e, []).append(f)
    out = []
    for e, fs in pairs.items():
        if len(fs) != 2:
            continue
        p = e.position_at(0.5)
        n1, n2 = (f.normal_at(p) for f in fs)
        if n1.get_angle(n2) < P.NOTCH_TURN:
            continue
        u = n1.cross(e.tangent_at(0.5))
        if not fs[0].is_inside(p + u * TINY, TINY / 10):
            u = u * -1
        if u.dot(n2) > TINY:
            out.append(e)
    return out


def rounded(body, edges, r):
    """The body with these edges filleted, or None where the kernel refuses."""
    try:
        new = body.fillet(r, edges)
    except Exception:  # noqa: BLE001
        return None
    return new if new.is_valid and new.is_manifold and len(new.solids()) == 1 else None


def carved(body, tools):
    """body minus the cutters, or None where the kernel's answer does not add up."""
    pieces = sorted(body.cut(*tools).solids(), key=lambda s: s.volume)
    if not pieces or not (pieces[-1].is_valid and pieces[-1].is_manifold):
        return None
    crumbs = sum(s.volume for s in pieces[:-1])      # splinters left between two grooves
    gone = body.volume - pieces[-1].volume - crumbs
    return pieces[-1] if 0 < gone < sum(t.volume for t in tools) and crumbs < 1 else None


def soften(body, loads, tight=(), nudge=1.0, overrun=0.0):
    """Round the inside corners that lie in a load path (near a screw or a mating part in `loads`). Where a fillet would touch a
    `tight` neighbour, such as the square corner of the pack, the corner gets a relief groove of the same radius instead."""
    r = P.NOTCH_R
    group, grooves = [], []
    for e in notches(body):
        if e.length < P.EPS or all(e.distance_to(s) > P.LOAD_REACH for s in loads):
            continue
        near = any(e.distance_to(s) < r * (math.sqrt(2) - 1) for s in tight)
        (grooves if near and e.geom_type == bd.GeomType.LINE else group).append(e)
    best, taken, queue = body, [], [group]
    while queue:
        edges = queue.pop(0)
        if DEBUG: print(len(edges),[tuple(round(v,1) for v in e.center()) for e in edges][:40],flush=True)
        new = rounded(body, taken + edges, r) if edges else None
        if new is not None:
            best, taken = new, taken + edges
        elif len(edges) > 1:
            queue[:0] = [edges[:len(edges) // 2], edges[len(edges) // 2:]]
        elif edges and edges[0].geom_type == bd.GeomType.LINE:
            grooves.append(edges[0])
        elif edges:
            REFUSED.append(edges[0])
    queue = [relief(body, grooves, P.GROOVE_R * nudge, overrun)]
    while queue:
        tools = queue.pop(0)
        new = carved(best, tools) if tools else None
        if new is not None:
            best = new
        elif len(tools) > 1:
            queue[:0] = [tools[:len(tools) // 2], tools[len(tools) // 2:]]
        elif tools:
            REFUSED.append(tools[0])
    return one(best)


def relief(body, edges, r, overrun):
    """Cutters for grooves along sharp corners, sunk RELIEF deep into both walls: a straight bar per run and a ball at
    each end. The balls are a hair bigger than the bars, so no two cutters share a surface."""
    deep = r - P.RELIEF
    runs, balls = [], []
    faces = body.faces()
    for e in edges:
        t = e.tangent_at(0)
        out, half_angle = corner(e, [f for f in faces if any(e.is_same(x) for x in f.edges())])
        aside = out * min(deep / math.sin(half_angle), P.BITE * r)
        ends = []
        for s, tip in ((1, e.position_at(0)), (-1, e.position_at(1))):
            beyond = tip - t * s * P.FIT
            if body.is_inside(beyond + out * P.EPS):            # runs into a wall
                shift = deep
            elif body.is_inside(beyond - out * P.FIT):         # the walls go on, the corner does not
                shift = -deep * overrun
            else:                                              # both walls end here: cut right through
                ends.append(tip + aside - t * s * 2 * P.FIT)
                continue
            ends.append(tip + aside + t * s * shift)
            balls.append(ends[-1])
        if (ends[1] - ends[0]).dot(t) > P.FIT:
            runs.append(ends)
    runs = joined(runs)
    apart = []
    for c in balls:
        if all((c - o).length > P.FIT for o in apart) and not any(midway(c, *run) for run in runs):
            apart.append(c)
    return [bd.Solid.make_cylinder(r, (b - a).length, bd.Plane(origin=a, z_dir=b - a)) for a, b in runs] + \
        [ball(r * (1 + P.BALL_MORE * (1 + k % 3 / 2)), c) for k, c in enumerate(apart)]


def ball(r, at):
    """Ball with two tiny flats for poles, since a true pole left on a part tears its mesh. They point along a space diagonal,
    which stays in free air in every corner between square walls."""
    h = math.sqrt(r * r - P.POLE_R ** 2)
    pin = bd.make_face(bd.Polyline((P.POLE_R, h), (0, h), (0, -h), (P.POLE_R, -h)) + bd.RadiusArc((P.POLE_R, -h), (P.POLE_R, h), -r))
    return bd.Plane(origin=at, z_dir=(1, 1, 1)) * bd.Rot(90, 0, 0) * bd.revolve(pin, bd.Axis.Y)


def midway(c, a, b):
    """Point c lies on the run from a to b, away from its ends."""
    t = (b - a).normalized()
    s = (c - a).dot(t)
    return P.FIT < s < (b - a).length - P.FIT and (c - a - t * s).length < P.FIT


def joined(runs):
    """Runs on one line that touch become one run."""
    out = []
    for a, b in runs:
        for run in out:
            t = (run[1] - run[0]).normalized()
            lo, hi = sorted(((a - run[0]).dot(t), (b - run[0]).dot(t)))
            off = max(((q - run[0]) - t * (q - run[0]).dot(t)).length for q in (a, b))
            if off < TINY and lo < (run[1] - run[0]).length + P.FIT and hi > -P.FIT:
                a0 = run[0]
                run[1] = a0 + t * max(hi, (run[1] - a0).length)
                run[0] = a0 + t * min(lo, 0.0)
                break
        else:
            out.append([a, b])
    return out


REFUSED = []
DEBUG = False


def corner(edge, faces):
    """Bisector of a straight inside corner, pointing into free air, and half its opening angle."""
    p, t = edge.position_at(0.5), edge.tangent_at(0.5)
    ups = []
    for f in faces:
        u = f.normal_at(p).cross(t).normalized()
        ups.append(u if f.is_inside(p + u * TINY, TINY / 10) else u * -1)
    return (ups[0] + ups[1]).normalized(), math.radians(ups[0].get_angle(ups[1])) / 2


def flip(shape):
    return bd.mirror(shape, bd.Plane.YZ)


# ------------------------------------------------------------------------------------------------ halves
def outline(inset=0.0):
    """Pod plan outside the gusset; `inset` moves every wall inwards."""
    i = inset
    x, y = P.CORNER
    k = i * math.tan(math.radians(22.5))
    return [(P.X0_R + i, P.FRONT_Y - i), (x - k, P.FRONT_Y - i), (P.FORK_FACE - i, y - k), (P.FORK_FACE - i, P.FIN_Y1 + i),
            (P.WHEEL_FACE - i, P.FIN_Y1 + i), (P.WHEEL_FACE - i, P.REAR_Y + i), (P.X0_R + i, P.REAR_Y + i)]


def gusset(z0, z1, inset=0.0):
    """Front wall sweeping forward to the foot of the upright, below the deck."""
    (ty, tz), (ky, kz) = P.UP_TOE, P.UP_KNEE
    lean = (ky - ty) / (kz - tz)
    a = [(ty + lean * (z0 - tz) - inset, z0), (ty + lean * (z1 - tz) - inset, z1), (-P.FRONT_Y, z1), (-P.FRONT_Y, z0)]
    b = [(P.FRONT_Y - inset, z0), (P.FRONT_Y - inset, z1), (-P.FRONT_Y, z1), (-P.FRONT_Y, z0)]
    return skin((P.X0_R, a), (P.GUSSET_X, b))


def rail():
    """Swept rail from the head of the upright down to the front of the deck."""
    (ky, kz), (ny, nz), t = P.UP_KNEE, P.UP_NECK, P.RAIL_T
    mx, mz = P.RAIL_MID
    f = (mx - P.X0_R) / (P.GUSSET_X - P.X0_R)
    my = ky + (P.FRONT_Y - ky) * f
    lean = (ny - ky) / (nz - kz)
    top = P.TOP_Z
    return skin((P.X0_R, [(ky, kz), (ny, nz), (ny - t, nz), (ky - t, kz)]),
                (mx, [(my, kz), (my + lean * (mz - kz), mz), (my + lean * (mz - kz) - t, mz), (my - t, kz)]),
                (P.GUSSET_X, [(P.FRONT_Y, kz), (P.FRONT_Y, top), (P.FRONT_Y - t, top), (P.FRONT_Y - t, kz)]))


def upright(x0, web_out, head_out, ear_r=P.EAR_R):
    inside = P.HEAD_R - P.GAP          # the web ends inside the round head, so the two clearly cross
    pts = [P.UP_TOE, P.UP_KNEE, P.UP_NECK, P.UP_THROAT, (P.AXIS_Y, P.AXIS_Z), (P.AXIS_Y - inside / 2, P.AXIS_Z + inside * math.cos(math.radians(30))),
           P.UP_BACK, P.UP_HEEL, (P.UP_HEEL[0], P.UP_TOE[1])]
    web = side(pts, x0, web_out)
    ear_foot = side([(P.EAR[0], P.EAR[1] + P.EAR_R), (P.EAR[0] + P.HEAD_R, P.EAR[1] + P.EAR_R), P.UP_BACK, (P.EAR[0] - P.EAR_R, P.EAR[1])], x0, web_out)
    ear = rod_x(ear_r, x0, web_out, *P.EAR)
    return web + ear_foot + ear + rod_x(P.HEAD_R, x0, head_out, P.AXIS_Y, P.AXIS_Z)


def lugs():
    body = None
    for x in P.LUG_X:
        a, b = x - P.LUG_T / 2, x + P.LUG_T / 2
        y0 = P.FRONT_Y + P.EPS
        t = side([(y0, P.LUG_Z - P.LUG_R + P.EPS), (P.LUG_Y, P.LUG_Z - P.LUG_R), (P.LUG_Y + P.LUG_R, P.LUG_Z), (P.LUG_Y, P.LUG_Z + P.LUG_R), (y0, P.LUG_Z + 2 * P.LUG_R)], a, b)
        t += rod_x(P.LUG_R, a, b, P.LUG_Y, P.LUG_Z)
        body = t if body is None else body + t
    return body


def fork_boss():
    """Solid nose block: fork inserts from the side, front lid insert from above."""
    x0 = P.SW_X + P.SW_L / 2 + P.GAP + P.WALL        # flush with the end of the switch pocket
    return span(x0, P.FORK_FACE, P.FIN_Y1 + P.WALL - P.EPS, P.FRONT_Y, P.DECK_Z - P.EPS, P.LID_Z0) & plan(outline(P.EPS), P.BELLY_Z, P.LID_Z0)


def lid_points(key):
    return P.LID_FRONT, P.LID_REAR, P.LID_IN[key]


def columns(key):
    """Lid screw bosses: rear ear and inboard; the front one is in the nose block."""
    _, (rx, ry), (ix, iy) = lid_points(key)
    b, c, floor = P.BOSS, P.INSERT_R + P.INSERT_WALL, P.DECK_Z - P.EPS
    rear = rod_z(b, P.BELLY_Z, P.LID_Z0, rx, ry) + span(rx - b, rx + b, ry, P.REAR_Y + P.WALL / 2, P.BELLY_Z, P.LID_Z0)
    rear_face = iy - c       # flat, wires pass behind it
    if key == "r":
        x1 = P.SW_X - P.SW_HOLE + P.M2_TAP / 2 + P.INSERT_WALL          # swallows the switch screw too
        inner = span(P.FLAP_X1, x1, rear_face, iy + b, floor, P.LID_Z0)
        inner += span(P.FLAP_X1, P.SW_X0 + P.EPS, P.SW_Y - P.SW_W / 2 - P.GAP - P.EPS, P.SW_FRONT, floor, P.MOTOR_RIB_Z)       # solid up to the switch pocket
    else:
        inner = span(P.X0_R, ix + c, P.FLAP_Y - P.WALL, P.UP_NECK[0], floor, P.LID_Z0) & gusset(P.BELLY_Z, P.LID_Z0)     # fills up to the front wall
    return rear + inner


def cradle(key):
    """Motor: pads under it, a wall in front, a stop at its back that also ends the battery box; the pod's rear wall is behind it."""
    z = P.AXLE_Z - P.MOTOR_HH - P.FIT
    x1 = P.WHEEL_FACE - P.WALL + P.EPS
    front, rear = P.AXLE_Y + P.MOTOR_HW + P.FIT, P.REAR_Y + P.WALL - P.EPS
    face = P.SW_Y - P.SW_W / 2 - P.GAP if key == "r" else P.RX_Y - P.RX_W / 2 - P.FIT      # the switch pocket or the receiver starts here
    body = span(P.BAT_HX, x1, front, face, P.DECK_Z - P.EPS, P.MOTOR_RIB_Z)
    body += span(P.BAT_HX, P.MOTOR_BACK - P.FIT, rear, face, P.BELLY_Z, P.STOP_TOP)
    for s in (1, -1):
        x = P.SW_X + s * P.PAD_X
        body += span(x - P.WALL, x + P.WALL, rear, front + P.EPS, P.DECK_Z - P.EPS, z)
    return body


def lane_turn(z0, z1, wall=0.0):
    """Where the wire lane runs past the pack and opens into the pod behind the motor."""
    return span(P.BAT_HX - P.WALL, P.LANE_X1 + wall, P.BOX_Y0 + P.WALL - wall, P.REAR_Y + P.WALL, z0, z1)


def box_room(z0, z1):
    """Inside of the battery box and its wire lane."""
    room = span(-2 * P.BAT_HX, P.BAT_HX, P.BAT_Y1 - P.BAT_W - P.FIT, P.BAT_Y1 + P.FIT, z0, z1)
    return room + span(-2 * P.BAT_HX, P.BAT_HX, P.BOX_Y0 + P.WALL, P.BAT_Y, z0, z1)


def lane_ribs(z0, z1):
    """Stubs behind the pack; wires pass over or under them."""
    y1 = P.BAT_Y1 - P.BAT_W - P.FIT
    return [span(s * P.LANE_RIB_X - P.LANE_RIB_T / 2, s * P.LANE_RIB_X + P.LANE_RIB_T / 2, P.BOX_Y0 + P.WALL / 2, y1, z0, z1) for s in (1, -1)]


def box_part(lower, inner):
    """This half's layer of the battery box, reaching right through the other half (at negative x)."""
    z0, z1 = (P.BELLY_Z, P.LAP_Z - P.LAP_GAP / 2) if lower else (P.LAP_Z + P.LAP_GAP / 2, P.ROOF_Z1)
    r0, r1 = (P.DECK_Z, P.LAP_Z + P.EPS) if lower else (P.LAP_Z - P.EPS, P.ROOF_Z0)
    far = P.GAP - P.BAT_HX           # loose sideways: the lap screws clamp the layers flat on each other
    if not lower:
        far -= P.SEAM
    body = span(far, inner, P.BOX_Y0, P.BOX_Y1, z0, z1) - box_room(r0, r1)
    rib_z = (P.DECK_Z - P.EPS, P.DECK_Z + P.LANE_RIB_H) if lower else (P.ROOF_Z0 - P.LANE_RIB_H, P.ROOF_Z0 + P.EPS)
    for rib in lane_ribs(*rib_z):
        body += rib
    f0, f1 = (P.BELLY_Z, P.BELLY_Z + P.FLAP_T) if lower else (P.ROOF_Z0, P.ROOF_Z1)
    if lower:
        body += span(far - P.SEAM, far + P.EPS, P.BOX_Y0, P.BOX_Y0 + P.WALL, z0, z1)
    body += span(P.GAP - P.LAP_GAP - P.FLAP_X1, -P.FLAP_X0, P.BOX_Y1 - P.WALL / 2, P.FLAP_Y, f0, f1)
    for x, y in P.FLAP_SCREWS:
        body -= rod_z(P.M2_CLEAR / 2, f0 - P.EPS, f1 + P.EPS, -x, y)
        if lower:
            body -= bd.Pos(-x, y, f0 + P.CSK_K / 2) * bd.Cone(P.CSK_R, P.CSK_R - P.CSK_K, P.CSK_K)
    return body - rod_x(P.SWEEP_R, -P.X0_L - P.EPS, P.X0_R, P.AXIS_Y, P.AXIS_Z)


def box_gap(lower):
    """Room for the other half's layer, in this half's frame."""
    g = P.LAP_GAP / 2
    z0, z1 = (P.LAP_Z - g, P.TOP_Z + P.EPS) if lower else (0, P.LAP_Z + g)
    f0, f1 = (P.ROOF_Z0 - P.FIT / 3, P.TOP_Z + P.EPS) if lower else (0, P.BELLY_Z + P.FLAP_T + P.FIT / 3)
    y0 = P.BOX_Y0 - P.EPS
    seam = P.SEAM if lower else 0.0
    return span(0, P.BAT_HX + seam, y0, P.BOX_Y1 + P.FIT, z0, z1) + span(0, P.BAT_HX + P.SEAM, y0, P.BOX_Y0 + P.WALL + P.FIT, z0, z1) + \
        span(P.STRIP_X, P.FLAP_X1, P.BOX_Y1 - P.WALL / 2 - P.FIT, P.FLAP_Y + P.FIT, f0, f1)


def web_foot(gap):
    """The left upright runs down through the other half's layer and closes the front of the battery box there."""
    return span(P.X0_L - gap, P.STRIP_X + gap, P.WEB_BACK - gap, P.BOX_Y1 + P.EPS, P.LAP_Z - P.EPS, P.TOP_Z + P.EPS)


def flap_posts(lower):
    """Insert posts the other half's flange screws into, held by the upright and faced by the flange."""
    tall = P.INSERT_L + P.PIT_CAP * P.INSERT_R + P.INSERT_WALL
    seat = P.ROOF_Z0 - P.FIT / 3 if lower else P.BELLY_Z + P.FLAP_T + P.FIT / 3
    z0, z1 = (seat - tall, seat) if lower else (seat, P.MOTOR_RIB_Z)
    y0, y1 = P.BOX_Y1 + P.FIT, P.FLAP_Y
    if lower:
        post = span(P.X0_R + P.EPS, P.FLAP_X1, y0, y1, z0, z1)
        x1, y1, floor, top = P.RX_X - P.RX_L / 2 - P.FIT, P.BOX_Y1 + P.WALL, P.DECK_Z - P.EPS, P.LAP_Z - P.LAP_GAP / 2
        post += span(P.X0_R + P.EPS, x1, P.BOX_Y1 - P.EPS, y1, floor, top) + span(P.BAT_HX, x1, P.RX_Y - P.RX_W / 2 - P.FIT - P.EPS, y1, floor, top)      # backs the box wall
    else:                       # a groove outboard still leaves a full wall round the inserts
        post = span(P.X0_R + P.EPS, P.FLAP_X1 + P.RELIEF, P.FLAP_SCREWS[0][1] - P.INSERT_R - P.INSERT_WALL, y1, z0, z1)
        foot = span(P.X0_R + P.EPS, P.POST_X1, y0, y1 + P.FIT + P.WALL, P.DECK_Z - P.EPS, P.POST_FOOT_Z)
        post += foot - span(P.X0_R, P.FLAP_X1, y0 - P.EPS, y1 + P.FIT, 0, seat)
    for x, y in P.FLAP_SCREWS:
        post -= pit(P.INSERT_R, P.INSERT_L, (x, y, seat), (0, 0, -1 if lower else 1))
    return post


def pod_room():
    """Inside of a pod."""
    return plan(outline(P.WALL), P.DECK_Z, P.TOP_Z) + gusset(P.DECK_Z, P.LID_Z0, P.WALL)


def pod(key):
    """Closed walls and floor of one pod, with the roof strip beside the upright."""
    shell = plan(outline(), P.BELLY_Z, P.LID_Z0) + gusset(P.BELLY_Z, P.LID_Z0)
    shell -= pod_room()
    shell += lane_turn(P.BELLY_Z, P.ROOF_Z1, P.WALL)
    shell += columns(key) + cradle(key) + fork_boss()
    shell += span(P.FORK_FACE - P.EPS, P.FIN_X, P.FIN_Y1, P.FIN_Y0, P.BELLY_Z, P.LID_Z0)
    strip = plan(roof_plan(P.X0_R, P.BOX_Y0 + P.WALL, -P.RAIL_T / 2), P.ROOF_Z0, P.ROOF_Z1)
    if key == "l":
        strip -= plan(lid_front(P.HEAD_L_OUT, 2 * P.ROOF_X1, P.FLAP_Y), P.LID_Z0, P.TOP_Z)
    shell += strip
    if key == "r":
        shell += strip_blend()
    return shell


def strip_blend():
    """Round corner where the edge of the fixed roof meets the swept rail."""
    x, y, r = P.ROOF_X1, rail_back(P.ROOF_X1), P.STRIP_R
    fall = math.atan2(rail_back(P.X0_R) - rail_back(P.GUSSET_X), P.GUSSET_X - P.X0_R)
    reach = r / math.tan((math.pi / 2 - fall) / 2)
    block = plan([(x - P.EPS, y + P.EPS), (x - P.EPS, y - reach), (x, y - reach), (x + r, y - reach), (x + reach * math.cos(fall), y - reach * math.sin(fall)),
                  (x + reach, y + P.EPS / 2)], P.ROOF_Z0, P.ROOF_Z1)
    return block - rod_z(r, P.DECK_Z, P.TOP_Z, x + r, y - reach)


def rail_back(x):
    """Rear face of the swept rail at outboard x."""
    return P.UP_KNEE[0] + (P.FRONT_Y - P.UP_KNEE[0]) * (x - P.X0_R) / (P.GUSSET_X - P.X0_R) - P.RAIL_T


def roof_plan(x0, y0, front_gap):
    """Outline of the fixed roof from the rear up to the rail."""
    x1 = P.ROOF_X1
    return [(x0, y0), (x0, rail_back(x0) - front_gap), (x1, rail_back(x1) - front_gap), (x1, y0)]


def lid_front(x0, x1, y0, g=0.0):
    return [(x0, y0), (x0, rail_back(x0) - g), (x1, rail_back(x1) - g), (x1, y0)]


def contents(key):
    """Bought parts that fill a pocket, as blocks with their fit, for this half's frame."""
    def block(x, y, z, a, b, c, g=P.FIT / 2):
        return span(x - a / 2 - g, x + a / 2 + g, y - b / 2 - g, y + b / 2 + g, z - c / 2 - g, z + c / 2 + g)
    board = block(P.ESC_X, P.ESC_Y, P.ESC_Z, P.ESC_L, P.ESC_H, P.ESC_W) if key == "r" else block(P.RX_X, P.RX_Y, P.RX_Z, P.RX_L, P.RX_W, P.RX_H)
    return [block(0, P.BAT_Y, P.BAT_Z, P.BAT_L, P.BAT_W, P.BAT_H), board,
            block((P.MOTOR_BACK + P.WHEEL_FACE - P.WALL) / 2, P.AXLE_Y, P.AXLE_Z, P.WHEEL_FACE - P.WALL - P.MOTOR_BACK, 2 * P.MOTOR_HW, 2 * P.MOTOR_HH),
            block(P.SW_X, P.SW_Y, P.SW_SEAT, P.SW_L, P.SW_W, P.SW_FLANGE_T)]


@functools.lru_cache(maxsize=None)
def blank(key):
    """A half before drilling, inside corners still sharp."""
    lower = key == "l"
    x0 = P.X0_L if lower else P.X0_R
    head = P.HEAD_L_OUT if lower else x0 + P.HEAD_R_T
    body = pod(key) + rail() + (lugs() - pod_room()) + upright(P.X0_R, head if key == "r" else P.STRIP_X, head, P.EAR_R_L if lower else P.EAR_R)
    if key == "r":
        body = switch_seat(body) + esc_rack() - rod_x(P.PHASE_R, 0, head + P.EPS, *P.PHASE_HOLE)
    else:
        body += rx_fence()
    body -= box_gap(lower) + box_room(P.DECK_Z, P.ROOF_Z0) + lane_turn(P.DECK_Z, P.ROOF_Z0)
    body += flap_posts(lower)
    if lower:
        body -= span(0, P.HEAD_L_OUT, 2 * P.REAR_Y, P.WEB_BACK, P.TOP_Z, 2 * P.AXIS_Z)
        body += web_foot(0.0)
        body -= span(0, x0, -2 * P.FORK_TIP_Y, 2 * P.FORK_TIP_Y, 0, 2 * P.AXIS_Z)
    box = box_part(lower, P.BAT_HX)
    return one(body + (box if lower else box - flip(web_foot(P.FIT))))


def half(key, nudge=None):
    lower = key == "l"
    head = P.HEAD_L_OUT if lower else P.X0_R + P.HEAD_R_T
    mate = flip(blank("r" if lower else "l"))
    r = P.HEAD_ROOM_R          # screws as wide as their heads
    pins = [rod_z(r, P.LID_Z0 - P.LID_SCREW_L, P.TOP_Z, x, y) for x, y in lid_points(key)]
    pins += [rod_z(r, P.BELLY_Z, P.TOP_Z, s * x, y) for x, y in P.FLAP_SCREWS for s in (1, -1)]
    pins += [rod_x(r, P.FORK_FACE - P.INSERT_L, P.FORK_FACE, y, z) for y, z in P.FORK_SCREWS]
    if not lower:
        pins += [rod_x(r, P.X0_R, head, y, z) for y, z in base_holes()]
        pins += [rod_z(r, P.BELLY_Z, P.SW_SEAT + 2 * P.WALL, P.SW_X + s * P.SW_HOLE, P.SW_Y) for s in (1, -1)]
    cover = lid(key)
    body = soften(blank(key), [mate, cover, fork(), *pins], [mate, cover, fork(), *contents(key)], nudge or P.NUDGE[key], P.OVERRUN[key])
    body -= bore(key, head)
    if not lower:
        for s in (1, -1):
            body -= pit(P.M2_TAP / 2, P.SWITCH_SCREW_L, (P.SW_X + s * P.SW_HOLE, P.SW_Y, P.SW_SEAT), (0, 0, 1))
    # wheel shaft drops in from the top
    x_in, x_out = P.WHEEL_FACE - 2 * P.WALL, P.WHEEL_FACE + P.EPS
    body -= rod_x(P.SLOT_HW, x_in, x_out, P.AXLE_Y, P.AXLE_Z)
    body -= span(x_in, x_out, P.AXLE_Y - P.SLOT_HW, P.AXLE_Y + P.SLOT_HW, P.AXLE_Z, P.TOP_Z + P.EPS)
    for y, z in P.FORK_SCREWS:
        body -= pit(P.INSERT_R, P.INSERT_L, (P.FORK_FACE, y, z), (-1, 0, 0))
    for x, y in lid_points(key):
        body -= pit(P.INSERT_R, P.INSERT_L, (x, y, P.LID_Z0), (0, 0, -1))
    for x in P.LUG_X:
        body -= rod_x(P.LUG_HOLE, x - P.LUG_T, x + P.LUG_T, P.LUG_Y, P.LUG_Z)
    body -= rod_x(P.PIN_R, 0, 2 * P.STRIP_X, *P.EAR)
    return one(body)


def bore(key, head):
    y, z = P.AXIS_Y, P.AXIS_Z
    if key == "r":
        cut = rod_x(P.SHAFT_R, 0, head + P.EPS, y, z)
        for by, bz in base_holes():
            cut += rod_x(P.M2_CLEAR / 2, 0, head + P.EPS, by, bz) + rod_x(P.HEAD_ROOM_R, head - P.BASE_SINK, head + P.EPS, by, bz)
        return cut
    return (rod_x(P.LIP_R, 0, P.HEAD_L_OUT, y, z) + rod_x(P.BEARING_R, P.BEAR_IN, P.HEAD_L_OUT + P.EPS, y, z)
            + rod_x(P.NUT_ROOM_R, P.BEAR_OUT - P.NUT_ROOM_IN, P.HEAD_L_OUT + P.EPS, y, z))


def base_holes():
    """Three of the four motor base screws; the fourth would break out of the front of the head. The motor is rolled so its leads leave downwards."""
    a, b = (d / 2 for d in P.BASE_PCD)
    return [(P.AXIS_Y, P.AXIS_Z + a), (P.AXIS_Y, P.AXIS_Z - a), (P.AXIS_Y - b, P.AXIS_Z)]


def switch_seat(body):
    """Pocket open through the belly: the flange screws up against its roof, the lever hangs inside it."""
    hx, hy, bx = P.SW_L / 2 + P.GAP, P.SW_W / 2 + P.GAP, P.SW_BODY_L / 2 + P.GAP
    x, y, w, roof = P.SW_X, P.SW_Y, P.WALL, P.SW_SEAT + 2 * P.WALL
    body += span(x - hx - w, x + hx + w, y - hy - w, y + hy + w, P.BELLY_Z, roof)
    body -= span(x - hx, x + hx, y - hy, y + hy, 0, P.SW_SEAT) + span(x - bx, x + bx, y - hy, y + hy, 0, roof + P.EPS)
    return body


def esc_rack():
    """The weapon ESC stands on edge between the switch pocket and this rib, with a low stop at each end."""
    x0, x1 = P.ESC_X - P.ESC_L / 2 - P.FIT, P.ESC_X + P.ESC_L / 2 + P.FIT
    y0, y1 = P.SW_FRONT - P.EPS, P.ESC_Y + P.ESC_H / 2 + P.FIT
    rack = span(x0 + 2 * P.WALL, x1 - 2 * P.WALL, y1, y1 + P.WALL, P.DECK_Z - P.EPS, P.ESC_RIB_Z)
    for a, b in ((P.POST_X1 - P.EPS, x0), (x1, P.WHEEL_FACE + P.EPS)):
        rack += span(a, b, y0, y1 + P.WALL, P.DECK_Z - P.EPS, P.DECK_Z + P.STOP_RISE)
    return rack


def rx_fence():
    """Low stops at both ends and in front of the receiver; the motor wall is behind it."""
    hx, hy = P.RX_L / 2 + P.FIT, P.RX_W / 2 + P.FIT
    z0, z1, short, long = P.DECK_Z - P.EPS, P.DECK_Z + P.STOP_RISE, P.RX_W / 6, P.RX_L / 6
    return (span(P.BAT_HX, P.RX_X - hx, P.RX_Y - short, P.RX_Y + short, z0, z1) + span(P.RX_X + hx, P.WHEEL_FACE + P.EPS, P.FIN_Y1 + P.WALL - P.EPS, P.RX_Y + short, z0, z1)
            + span(P.RX_X - long, P.RX_X + long, P.RX_Y + hy, P.FRONT_Y - P.WALL / 2, z0, z1))


def lid_ribs(key):
    """Two ribs under the lid that hold the board of this pod down."""
    if key == "r":
        x, y, dx, dy, top = P.ESC_X, P.ESC_Y, P.ESC_L / 4, P.ESC_H / 2, P.ESC_Z + P.ESC_W / 2
    else:
        dx, dy = P.RX_L / 4, P.RX_W / 6
        x, y, top = P.RX_X, P.RX_Y - dy, P.RX_Z + P.RX_H / 2
    t = P.WALL
    return [span(x + s * dx - t, x + s * dx + t, y - dy, y + dy, top + P.FIT, P.LID_Z0 + P.EPS) for s in (1, -1)]


def lid(key):
    x, y = P.CORNER
    a, b = P.ROOF_X1 + P.FIT, P.GUSSET_X + P.FIT
    bx, by = P.LANE_X1 + P.WALL + P.FIT, P.REAR_Y + P.WALL + P.FIT      # clears the roof of the wire lane
    r, slack = P.STRIP_R, P.STRIP_R / 3
    turn = [(bx + slack - r + r * math.cos(t), by + slack - r + r * math.sin(t)) for t in (k * math.pi / 8 for k in range(5))]
    pts = [(bx + slack, P.REAR_Y), *turn, (a, by + slack), *lid_front(a, b, P.REAR_Y, P.NOTCH_R)[1:3], (b, P.FRONT_Y), (x, P.FRONT_Y), (P.FORK_FACE, y), (P.FIN_X, P.FIN_Y0),
           (P.FIN_X, P.FIN_Y1), (P.WHEEL_FACE, P.FIN_Y1), (P.WHEEL_FACE, P.REAR_Y)]
    body = plan(pts, P.LID_Z0, P.TOP_Z)
    if key == "l":      # reaches over the inboard screw, ahead of the other half's roof flange
        inboard = P.HEAD_L_OUT + P.FIT
        body += plan(lid_front(inboard, a + P.EPS, P.FLAP_Y + P.FIT, P.NOTCH_R), P.LID_Z0, P.TOP_Z)
    rx, ry = P.LID_REAR
    body += rod_z(P.BOSS, P.LID_Z0, P.TOP_Z, rx, ry) + span(rx - P.BOSS, rx + P.BOSS, ry, P.REAR_Y + P.EPS, P.LID_Z0, P.TOP_Z)
    for rib in lid_ribs(key):
        body += rib
    body = one(body)
    body = soften(body, [blank(key)], [blank(key), *contents(key)])
    for sx, sy in lid_points(key):
        body -= rod_z(P.M2_CLEAR / 2, 0, P.TOP_Z + P.EPS, sx, sy)
    return one(body)


# ------------------------------------------------------------------------------------------------ weapon
def blade():
    """Steel plate: long hooked arm, heavy short lobe with the second hook, bored to press over the motor bell."""
    v = [[bd.Vector(y, z) for y, z in pts] for pts in (P.EDGE[1:], P.BELLY, P.HEEL + P.NAPE[1:], P.TIP)]
    edges = [bd.Line(bd.Vector(*P.EDGE[0]), v[0][0])] + [bd.Spline(*pts) for pts in v]
    face = bd.make_face(edges)
    body = bd.Pos(P.BLADE_X0, 0, 0) * bd.extrude(bd.Plane.YZ * face, P.BLADE_T)
    body = body.solids()[0].fillet(P.BLEND, [e for e in notches(body) if e.length < 2 * P.BLADE_T])
    return one(body - rod_x(P.BELL_R, P.BLADE_X0 - 1, P.BLADE_X1 + 1))


def prop_shaft():
    """The motor's shaft in one piece: 2 mm through the stator, shoulder on the bell face, hollow M5 thread outside."""
    x = -P.BODY_HALF
    body = rod_x(P.CORE_R, P.BODY_HALF, x) + rod_x(P.SHOULDER_R, x, x - P.SHOULDER_T) + rod_x(P.SHAFT_R, x - P.SHOULDER_T, -P.SHAFT_OUT)
    return one(body - rod_x(P.CORE_R, -P.BEAR_OUT, -P.SHAFT_OUT - P.EPS))


def bearing():
    y, z = P.AXIS_Y, P.AXIS_Z
    return one(rod_x(P.BEARING_R, -P.BEAR_IN, -P.BEAR_OUT, y, z) - rod_x(P.SHAFT_R, 0, -P.SHAFT_OUT, y, z))


def nut():
    hexa = bd.RegularPolygon(P.NUT_AF / math.sqrt(3), 6)
    return one(bd.Pos(-P.BEAR_OUT, 0, 0) * bd.Rot(0, -90, 0) * bd.extrude(hexa, P.NUT_H) - rod_x(P.SHAFT_R, 0, -P.SHAFT_OUT))


# ------------------------------------------------------------------------------------------------ forks and wheels
def fork():
    body = side(P.FORK_LINE, P.FORK_X - P.FORK_T / 2, P.FORK_X + P.FORK_T / 2)
    crook = [e for e in body.edges().filter_by(bd.Axis.X) if any(math.hypot(e.center().Y - y, e.center().Z - z) < P.FIT for y, z in (P.FORK_LINE[1], P.FORK_LINE[2], P.FORK_LINE[6], P.FORK_LINE[11]))]
    body = body.solids()[0].fillet(P.BLEND, crook)
    for y, z in P.FORK_SCREWS:
        body -= rod_x(P.M2_CLEAR / 2, P.FORK_FACE - 1, P.FORK_FACE + 2 * P.FORK_T, y, z)
    return one(body)


def hub():
    """White wheel core, bowl open outboard, D bore. Axle frame, outboard = +X."""
    h = P.WHEEL_W / 2
    body = rod_x(P.HUB_R, -h, h) - rod_x(P.BOWL_R, -h + P.HUB_WEB, h + P.EPS)
    r = P.DSHAFT_R - 0.02
    return one(body - (rod_x(r, -h - 1, h + 1) & span(-h - 1, h + 1, -r, r, -r, P.FLAT_Z - 0.02)))


def tyre():
    h = P.WHEEL_W / 2
    body = rod_x(P.WHEEL_R, -h, h)
    body = body.solids()[0].fillet(P.BLEND, body.edges().filter_by(bd.GeomType.CIRCLE))
    return one(body - rod_x(P.HUB_R, -h - 1, h + 1))


def mirrored(fn, *a):
    return lambda: flip(fn(*a)).solids()[0]


PARTS = {
    "half_r": lambda: half("r"), "half_l": mirrored(half, "l"), "lid_r": lambda: lid("r"), "lid_l": mirrored(lid, "l"),
    "blade": blade, "prop_shaft": prop_shaft, "bearing": bearing, "nut": nut,
    "fork_r": fork, "fork_l": mirrored(fork), "hub_r": hub, "hub_l": mirrored(hub), "tyre": tyre,
}
