"""Solids of every made part. Side parts are drawn on the right (+x) and mirrored; rotor parts are drawn about the weapon axis."""

from math import cos, pi, radians, sin

import build123d as b

from robot.cad.chassis import Chassis, Lid, MotorSeat, Plan, Post, Rails, Shell

from . import params as P
from .screws import bolt_circle, ear_spots
from .shapes import box, cut, flip, fuse, inside_corners, one, rod, soften, xy, yz, TURN

X, Z = (1, 0, 0), (0, 0, 1)
FAR = 60.0
IN_X, IN_Y0 = P.SIDE_X - P.WALL, P.REAR_Y0 + P.WALL
SIDES = (1, -1)


def _mirror_outline(right):
    return list(right) + [(-x, y) for x, y in reversed(right)]


def _span(a, c):
    return (a, c) if a < c else (c, a)


# ---------------------------------------------------------------- plates
def _plate(z0):
    step, front, pod = P.SLOT_X, P.CORNER_Y1, P.PLATE_POD_X
    slot = P.STEP_X
    right = [(slot, P.CENTRE_Y1 - P.FIT), (slot, front), (step, front), (step, P.PLATE_POD_Y1), (pod, P.PLATE_POD_Y1), (pod, P.PLATE_Y1),
             (P.WING_X, P.PLATE_Y1), (P.WING_X, P.WING_Y[0]), (P.SIDE_X, P.WING_Y[0]), (P.SIDE_X, P.REAR_Y0)]
    return xy(_mirror_outline(right), z0, z0 + P.PLATE_T, P.PLATE_R)


def deck():
    (_, y, _), (x0, x1, w) = P.SWITCH_AT, P.SWITCH_SLOT
    lever = box((x0, x1), (y - w / 2, y + w / 2), (0, FAR))
    return cut(_plate(P.FRAME_Z1), lever.fillet(P.CORNER_R, lever.edges().filter_by(b.Axis.Z)), rod(P.LEAD_HOLE_R, (*P.LEAD_HOLE_AT, 0), Z, FAR))


def floor():
    return _plate(P.FLOOR_Z0)


# ---------------------------------------------------------------- frame
PLAN = Plan(((P.SIDE_X, P.REAR_Y0, 0), (P.SIDE_X, P.CORNER_Y1, 0), (P.STEP_X, P.CORNER_Y1, 0), (P.STEP_X, P.CENTRE_Y1, 0)))
_PADS = tuple((x, x + P.STOP_W) for x in (P.TAIL_STOP + P.STOP_W, IN_X - 2 * P.STOP_W))
_BATTERY = P.BATT.at(*P.BATT_AT[:2], P.FRAME_Z0 + P.EASE)


def _hung(pack, at):
    return pack.at(*at[:2], at[2] - pack.size[2] / 2)


CHASSIS = Chassis(
    # no floor: the bolted carbon plate closes the frame from below
    Shell(PLAN, P.WALL, P.FRAME_Z0, P.FLOOR_Z0, P.FRAME_Z1, corner_r=0.0, notch_r=0.0,
          posts=(Post(*P.REAR_POST, P.POST_R), *(Post(s * P.SIDE_POST[0], P.SIDE_POST[1], P.SIDE_POST_R, square=True) for s in SIDES))),
    Lid(PLAN, P.FRAME_Z1, P.DECK_Z),
    motors=(MotorSeat("drive", P.MOT, P.MOTOR_X, P.REAR_Y, P.AXLE_Z, _PADS, P.RIB, P.CORNER_GAP, P.CORNER_GAP, slot_gap=P.PLAY,
                      grip=-P.MOTOR_UNDER, under=P.MOTOR_UNDER, way=0.0, tab_half=P.TAG_Y - P.EASE),),
    # the pack goes in from below, under the tabs that hold it down
    bays=(Rails("battery", _BATTERY, P.RIB, P.FRAME_Z1 - P.FLOOR_Z0, P.CORNER_GAP, lap=P.STOP_W, lifts=False),),
    loose=(("receiver", _hung(P.RX, P.RX_AT)), ("weapon ESC", _hung(P.ESC, P.ESC_AT))),
)


def _tail_stops():
    """Two end stops behind each gearmotor, either side of the solder tags."""
    t, lo, hi = P.TAIL_STOP, P.FRAME_Z0, P.FRAME_Z1
    return [box(_span(s * (t - P.RIB), s * t), ys, (lo, hi)) for s in SIDES for ys in ((IN_Y0, P.REAR_Y - P.TAG_Y), (P.REAR_Y + P.TAG_Y, P.MOTOR_RIB_Y[0]))]


def _battery_bay():
    """Beam behind the pack, joined to its rear posts, and tabs that hold it down on the floor plate."""
    ys, front, x1, lo, top = P.MOTOR_RIB_Y, P.CENTRE_Y1 - P.WALL, P.BATT_X1, P.FRAME_Z0, P.FRAME_Z1
    (bx0, bx1, under), back, tab = P.BEAM, _BATTERY.lo[1] - P.CORNER_GAP, _BATTERY.hi[2] + P.CORNER_GAP
    out = [box((-IN_X, bx0), ys, (lo, top)), box((bx0, bx1), ys, (under, top)), box((P.TAIL_STOP - P.RIB, bx1), ys, (lo, top))]
    out += [box(xs, (ys[1], back), (lo, top)) for xs in ((-IN_X, P.TAB_L - IN_X), (x1 - P.TAB_L, x1 + P.RIB))]
    out += [box((x1 - P.TAB_L, x1), (a, a + P.STOP_W), (tab, top)) for a in (back, front - P.STOP_W)]
    return out + [box((-IN_X, P.TAB_L - IN_X), (front - P.STOP_W, front), (tab, top))]


def _switch_pocket():
    """Open frame round the switch with a bed between its solder pins; the deck closes it."""
    (x, y, z), hl, hi = P.SWITCH_AT, P.SWITCH_L / 2 + P.FIT, P.FRAME_Z1
    bed, inner = z - P.SWITCH_H / 2 - P.FIT, P.SWITCH_W / 2 + P.CORNER_GAP + P.EASE
    ring = box((x - hl - P.END_T, x + hl + P.END_T), (y - inner - P.RIB, y + inner + P.RIB), (bed - P.RIB, hi))
    out = [cut(ring, box((x - hl, x + hl), (y - inner, y + inner), (0, FAR))), box((x - P.BED_W / 2, x + P.BED_W / 2), (y - inner - P.RIB, y + inner + P.RIB), (bed - P.RIB, bed))]
    return out + [box((x - P.STOP_W / 2, x + P.STOP_W / 2), (y + inner, P.MOTOR_RIB_Y[0]), (bed - P.RIB, hi))]


def frame():
    return CHASSIS.tub(_tail_stops() + _battery_bay() + _switch_pocket(), finish=lambda body: soften(one(body)))


# ---------------------------------------------------------------- pods: upright, buttress and fork barrel in one print
def _buttress():
    """Wedge from the upright down to the barrel; every face is flat and it shares its bottom and end with foot and barrel."""
    x0, x1, (y0, y1), z0 = P.GAP_X + P.UP_T / 2, P.FOOT_X1, P.BUTTRESS_Y, P.FRAME_Z0
    drop = P.BUTTRESS_FALL * (y1 - y0)
    wire = lambda x, top: b.Wire.make_polygon([b.Vector(x, y, z) for y, z in ((y0, z0), (y0, top), (y1, top - drop), (y1, z0))], close=True)
    wedge = b.Solid.make_loft([wire(x, top) for x, top in zip((x0, x1), P.BUTTRESS_Z)], ruled=True)
    roof = wedge.faces().sort_by(b.Axis.Z)[-1]
    return wedge.fillet(P.BUTTRESS_R, [e for e in roof.edges() if abs(e.tangent_at(0).X) > abs(e.tangent_at(0).Y)])


def _barrel():
    a = lambda r, x0, x1: rod(r, (x0, P.FRONT_Y, P.AXLE_Z), X, x1 - x0)
    neck = b.Solid.make_box(P.DOME_X1 - P.FLANGE_X0, 2 * P.NECK_FLAT, 2 * P.NECK_R).moved(b.Location((P.FLANGE_X0, P.FRONT_Y - P.NECK_FLAT, P.AXLE_Z - P.NECK_R)))
    return [a(P.BARREL_R, P.FLANGE_X0, P.FOOT_X1), one(a(P.NECK_R, P.FLANGE_X0, P.DOME_X1).intersect(neck)), a(P.BARREL_R, P.CLIP_X1 + P.FIT, P.DOME_X1)]


def pod(side):
    x0, x1, (y, z) = P.GAP_X, P.GAP_X + P.UP_T, P.WPN[1:]
    upright = yz(P.UPRIGHT, x0, x1, P.UPRIGHT_R)
    foot = box((x0, P.FOOT_X1), P.FOOT_Y, (P.FRAME_Z0, P.FRAME_Z1))
    body = soften(fuse(upright, rod(P.KNOB_R, (x0, *P.KNOB), X, x1 - x0), foot, _buttress(), *_barrel()))
    holes = [rod(P.PIN_R, (0, *P.PIN_AT), X, FAR)]
    if side > 0:
        holes.append(rod(P.HUB_WINDOW_R, (0, y, z), X, FAR))
    else:
        holes += [rod(P.BEARING_R, (0, y, z), X, x0 + P.BEARING_T), rod(P.SHAFT_R + P.SHAFT_CLEAR, (0, y, z), X, FAR),
                  rod(P.BEARING_FL_R, (0, y, z), X, x0 + P.BEARING_FL_T)]
    return flip(cut(body, *holes), side)


# ---------------------------------------------------------------- side guards
def guard():
    (wy, wz, wl, wh), (px, _) = P.WINDOW, P.WING_POSTS[0]
    plate = yz(P.GUARD_LINE, P.GUARD_X0, P.GUARD_X1, P.GUARD_R)
    posts = []
    for x, y in P.WING_POSTS:
        r = P.GUARD_POST_R
        posts += [rod(r, (x, y, P.FRAME_Z0), Z, P.FRAME_Z1 - P.FRAME_Z0), box((x, P.GUARD_X0 + P.EASE), (y - r, y + r), (P.FRAME_Z0, P.FRAME_Z1))]
    body = soften(fuse(plate, *posts))
    window = box((0, FAR), (wy - wl / 2, wy + wl / 2), (wz - wh / 2, wz + wh / 2))
    return cut(body, window.fillet(P.CORNER_R, window.edges().filter_by(b.Axis.X)))


# ---------------------------------------------------------------- fork clip and fork
def clip():
    """Orange block turning on the barrel neck. Its mouth is narrower than the neck and only passes the two flats, with the fork straight up."""
    x0, x1 = P.CLIP_X0, P.CLIP_X1
    neck = P.NECK_R + P.FIT / 2
    hook = yz(P.HOOK, x0 + P.RIB / 2, x1 - P.RIB / 2, P.PLAY)
    body = soften(fuse(yz(P.CLIP, x0, x1, P.CLIP_R / 2), hook))
    mouth, bevel = P.NECK_FLAT + P.EASE, P.CORNER_R
    jaw = [rod(neck, (0, P.FRONT_Y, P.AXLE_Z), X, FAR), box((0, FAR), (0, P.FRONT_Y), (P.AXLE_Z - mouth, P.AXLE_Z + mouth))]
    jaw += [b.Solid.make_cone(neck + bevel, neck, bevel, b.Plane(origin=(x, P.FRONT_Y, P.AXLE_Z), z_dir=(d, 0, 0))) for x, d in ((x0, 1), (x1, -1))]
    h = (P.FORK_T + P.EASE) / 2
    y0 = P.FORK[0][0] - P.EASE
    slot = box((P.FORK_X - h, P.FORK_X + h), (y0, FAR), (0, P.FORK[2][1] + P.PLAY))
    return cut(body, *jaw, slot, *_nut_traps())


def _nut_traps():
    from .screws import NUT_SUNK
    hexa = lambda p, axis: b.Solid.extrude(_hexagon(p, axis), b.Vector(*axis) * (2 * NUT_SUNK))
    (y0, z0), (y1, z1) = P.FORK_BOLTS
    return [hexa((P.CLIP_X0 + NUT_SUNK, y0, z0), (-1, 0, 0)), hexa((P.CLIP_X1 - NUT_SUNK, y1, z1), X)]


def _hexagon(p, axis):
    face = b.RegularPolygon((P.NUT_M2_AF + P.EASE) / 2, 6, major_radius=False)
    return (b.Plane(origin=p, z_dir=axis) * face).faces()[0]


def fork():
    h = P.FORK_T / 2
    blade = soften(yz(P.FORK, P.FORK_X - h, P.FORK_X + h), P.FORK_CORNER_R)
    return cut(blade, yz(P.FORK_SLOT, 0, FAR, P.FORK_SLOT_R))


# ---------------------------------------------------------------- wheels and belts (axis on x)
def _star(grow=0.0):
    x0, w, r = P.WHEEL_X0, P.WHEEL_X1 - P.WHEEL_X0, P.STAR_R - P.LOBE_R
    lobes = [rod(P.LOBE_R, (x0, r * cos(k * pi / 3), r * sin(k * pi / 3)), X, w) for k in range(6)]
    return fuse(rod(P.CORE_R, (x0, 0, 0), X, w), *lobes)


def tyre():
    x0, w = P.WHEEL_X0, P.WHEEL_X1 - P.WHEEL_X0
    ring = rod(P.WHEEL_R, (x0, 0, 0), X, w)
    r = P.WHEEL_R + P.TREAD_R - P.TREAD_DEPTH
    treads = [rod(P.TREAD_R, (0, r * cos(2 * pi * k / P.TREADS), r * sin(2 * pi * k / P.TREADS)), X, FAR) for k in range(P.TREADS)]
    return cut(ring.fillet(P.TYRE_EDGE, ring.edges().filter_by(b.GeomType.CIRCLE)), _star(), *treads)


def star():
    return cut(_star(), rod(P.FLANGE_R - P.EASE, (0, 0, 0), X, FAR))


def pulley(driven):
    """Sleeve with the O-ring groove inboard. Driven: pressed on the motor shaft. Idler: runs on the M3 axle screw."""
    g = P.BELT_CS / 2 + P.GROOVE_GAP
    sleeve = rod(P.FLANGE_R, (P.HUB_X0, 0, 0), X, P.WHEEL_X1 - P.HUB_X0)
    trench = cut(rod(P.CORE_R, (P.GROOVE_X - g, 0, 0), X, 2 * g), rod(P.PULLEY_R, (P.GROOVE_X - 1, 0, 0), X, 2))
    s = cut(sleeve, trench, b.Solid.make_torus(P.PULLEY_R, g, b.Plane(origin=(P.GROOVE_X, 0, 0), z_dir=X)))
    if driven:
        return cut(s, rod(P.SHAFT_BORE_R, (0, 0, 0), X, P.MOTOR_X + P.MOT.tip + P.FIT))
    return cut(s, rod(P.AXLE_BORE_R, (0, 0, 0), X, FAR), rod(P.AXLE_HEAD_R, (P.AXLE_HEAD_X, 0, 0), X, FAR))


def belt():
    r, z, y0, y1 = P.PULLEY_R, P.AXLE_Z, P.REAR_Y, P.FRONT_Y
    v = lambda y, h: b.Vector(P.GROOVE_X, y, h)
    path = b.Wire([b.Edge.make_line(v(y0, z + r), v(y1, z + r)), b.Edge.make_three_point_arc(v(y1, z + r), v(y1 + r, z), v(y1, z - r)),
                   b.Edge.make_line(v(y1, z - r), v(y0, z - r)), b.Edge.make_three_point_arc(v(y0, z - r), v(y0 - r, z), v(y0, z + r))])
    pl = b.Plane(origin=path.position_at(0), z_dir=path.tangent_at(0))
    return b.Solid.sweep(b.Face(b.Wire(b.Edge.make_circle(P.BELT_CS / 2, pl))), path)


# ---------------------------------------------------------------- rotor (world x, about the weapon axis)
def _on_axis(solid):
    return solid.moved(b.Location([-v for v in P.WPN]))


def _claw(shift):
    """Claw face with the body side moved by `shift` (y, z); the tooth keeps its photo shape."""
    pts = []
    for a, r in P.CLAW:
        u = b.Vector(0, cos(radians(a + P.TOOTH_ANGLE)), sin(radians(a + P.TOOTH_ANGLE)))
        pts.append(b.Vector(P.DISC_X0, 0, 0) + u * (r + (shift.dot(u) if r < P.CLAW_BODY_R else 0)))
    return b.Face(b.Wire([b.Edge.make_spline(pts), b.Edge.make_line(pts[-1], pts[0])]))


def disc():
    """One-tooth claw; the body side is moved out until the mass centre sits on the axis."""
    shift = b.Vector(0, 0, 0)
    for _ in range(P.BALANCE_STEPS):
        off = _claw(shift).center()
        shift -= b.Vector(0, off.Y, off.Z)
    s = b.Solid.extrude(_claw(shift), b.Vector(P.DISC_T, 0, 0))
    return cut(s, rod(P.DISC_BORE, (0, 0, 0), X, FAR), *[rod(1.2, (0, *q), X, FAR) for q in ear_spots()])


def _eared(x0, x1, r):
    """Round plate with three rounded ears for the disc screws."""
    body = rod(r, (x0, 0, 0), X, x1 - x0)
    ears = [rod(P.EAR_R, (x0, y, z), X, x1 - x0) for y, z in ear_spots()]
    for y, z in ear_spots():
        u, v = z / P.EAR_PCR * P.EAR_R, -y / P.EAR_PCR * P.EAR_R
        ears.append(yz([(u, v), (y + u, z + v), (y - u, z - v), (-u, -v)], x0, x1))
    return soften(fuse(body, *ears), turn=TURN / 2)


def cup():
    """Printed cup over the bell: bolted to the bell cap, its eared flange carries the disc."""
    x0, x1 = P.CUP_X0, P.DISC_X0
    flange = _eared(x1 - P.CUP_FLANGE, x1, P.CUP_R1 + P.RIB / 2)
    sleeve = rod(P.CUP_R1, (x0, 0, 0), X, x1 - x0)
    holes = [rod(1.2, (-FAR / 2, *q), X, FAR) for q in [*ear_spots(), *bolt_circle((P.CAP_PCR, 4, P.CAP_PHASE), 45.0)]]
    return cut(fuse(sleeve, flange), rod(P.CUP_R0, (P.BELL_CAP_X, 0, 0), X, FAR), rod(P.SHAFT_R + P.EASE, (-FAR / 2, 0, 0), X, FAR), *holes)


def ring():
    x0 = P.DISC_X0 + P.DISC_T
    holes = [rod(1.2, (0, *q), X, FAR) for q in ear_spots()]
    return cut(_eared(x0, x0 + P.RING_T, P.CUP_R1 + P.RIB / 2), rod(P.DISC_BORE, (0, 0, 0), X, FAR), *holes)


def shaft():
    """The GR1507's own 5 mm shaft with its thread; it stands out through the bearing in the left upright."""
    tip, root, (x0, x1) = P.SHAFT_TIP_X, P.THREAD_ROOT_R, (P.SHAFT_TIP_X + P.THREAD_L, P.BELL_CAP_X + P.EASE * 10)
    line = [(0, x1), (P.SHAFT_R, x1)]
    for k in range(round(P.THREAD_L / P.THREAD_P)):
        x = x0 - k * P.THREAD_P
        line += [(P.SHAFT_R, x + P.THREAD_FLANK), (root, x), (P.SHAFT_R, x - P.THREAD_FLANK)]
    line += [(P.SHAFT_R, tip), (0, tip)]
    return b.Solid.revolve(b.Face(b.Wire.make_polygon([b.Vector(x, r, 0) for r, x in line], close=True)), 360, b.Axis.X)


def bearing():
    x0, t = P.GAP_X, P.BEARING_FL_T
    body = fuse(rod(P.BEARING_R, (-x0 - P.BEARING_T, 0, 0), X, P.BEARING_T), rod(P.BEARING_FL_R, (-x0 - t, 0, 0), X, t))
    return cut(body, rod(P.SHAFT_R, (-FAR / 2, 0, 0), X, FAR))


def spacer():
    x0 = P.GAP_X
    tube = rod(P.ROD_R1, (-x0, *P.KNOB), X, 2 * x0)
    return cut(tube, rod(P.ROD_R0, (-FAR / 2, *P.KNOB), X, FAR))
