"""Solids of every made part. Side parts are drawn on the right (+x) and mirrored; rotor parts are drawn about the weapon axis."""

from math import cos, pi, radians, sin

import build123d as b

from . import params as P
from .screws import bolt_circle, ear_spots
from .shapes import box, cut, flip, fuse, inside_corners, one, rod, soften, xy, yz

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
    right = [(slot, P.CENTRE_Y1), (slot, front), (step, front), (step, P.PLATE_POD_Y1), (pod, P.PLATE_POD_Y1), (pod, P.PLATE_Y1),
             (P.WING_X, P.PLATE_Y1), (P.WING_X, P.WING_Y[0]), (P.SIDE_X, P.WING_Y[0]), (P.SIDE_X, P.REAR_Y0)]
    return xy(_mirror_outline(right), z0, z0 + P.PLATE_T, P.PLATE_R / 2)


def deck():
    (x, y, _), (l, w) = P.SWITCH_AT, P.SWITCH_SLOT
    lever = box(x - l / 2, x + l / 2, y - w / 2, y + w / 2, 0, FAR)
    return cut(_plate(P.FRAME_Z1), lever.fillet(w / 4, lever.edges().filter_by(b.Axis.Z)), rod(P.LEAD_HOLE_R, (*P.LEAD_HOLE_AT, 0), Z, FAR))


def floor():
    return _plate(P.FLOOR_Z0)


# ---------------------------------------------------------------- frame
def _walls():
    w = P.WALL
    out = [(P.STEP_X, P.CENTRE_Y1), (P.STEP_X, P.CORNER_Y1), (P.SIDE_X, P.CORNER_Y1), (P.SIDE_X, P.REAR_Y0)]
    room = [(P.STEP_X + w, P.CENTRE_Y1 - w), (P.STEP_X + w, P.CORNER_Y1 - w), (IN_X, P.CORNER_Y1 - w), (IN_X, IN_Y0)]
    return cut(xy(_mirror_outline(out), P.FRAME_Z0, P.FRAME_Z1), xy(_mirror_outline(room), 0, FAR))


def _motor_seat(s):
    """Two rails under the gearmotor and the rib in front of it; the slot in the wall is open to the deck."""
    lo, hi = P.FRAME_Z0, P.AXLE_Z - P.MOTOR_HH - P.EASE
    nose = [box(*_span(s * x, s * (x + P.STOP_W)), IN_Y0, P.MOTOR_RIB_Y[1], lo, hi) for x in (P.TAIL_STOP + P.STOP_W, IN_X - P.STOP_W)]
    return nose + [box(*_span(s * (P.TAIL_STOP + P.RIB), s * IN_X), *P.MOTOR_RIB_Y, lo, P.FRAME_Z1)]


def _tail_stops():
    """End stops behind both gearmotors, each beside the solder tags."""
    t, lo, hi = P.TAIL_STOP, P.FRAME_Z0, P.FRAME_Z1
    tag = P.TERMINAL_DY - P.TERMINAL_GAP
    return [box(t - P.RIB, t, IN_Y0, P.REAR_Y - tag, lo, hi), box(-t, -t + P.RIB, P.REAR_Y + P.MOTOR_HW / 2 + tag, P.MOTOR_RIB_Y[1], lo, hi),
            box(-t - P.WALL * 2, -t + P.RIB, *P.MOTOR_RIB_Y, lo, hi)]


def _battery_bay():
    """Side ribs and two bars that hold the pack down against the floor plate."""
    (x, _, z), h, top = P.BATT_AT, P.HOLD_W / 2, P.FRAME_Z1
    x0, x1 = x - P.BATT_L / 2 - P.EASE, x + P.BATT_L / 2 + P.EASE
    out = []
    for y in P.BATT_BARS:
        out += [box(x0 - P.RIB, x1 + P.RIB, y - h, y + h, z + P.BATT_H / 2 + P.EASE, top), box(x0 - P.RIB, x0, y - h, y + h, P.FRAME_Z0, top),
                box(x1, x1 + P.RIB, y - h, y + h, P.FRAME_Z0, top)]
    return out


def _board_bay(at, length, width, height, s):
    """Hold-down fin over a board and stops at its ends, clear of the solder pads."""
    (x, y, z), h, bar = at, P.STOP_W / 2, P.BATT_AT[0] + s * (P.BATT_L / 2 + P.EASE)
    out = [box(*_span(bar, x + s * width / 4), y - h, y + h, z + height / 2 + P.EASE, P.FRAME_Z1), box(*_span(bar, bar + s * P.RIB), P.BATT_BARS[0], P.BATT_BARS[1], z + height / 2 + 1, P.FRAME_Z1)]
    ends = ((P.MOTOR_RIB_Y[1], y - length / 2 - P.EASE), (y + length / 2 + P.EASE, P.CORNER_Y1 - P.WALL))
    return out + [box(x - h, x + h, *e, P.FRAME_Z0, z + height / 2) for e in ends]


def _switch_pocket():
    (x, y, z), t, lo, hi = P.SWITCH_AT, P.RIB, P.SWITCH_AT[2], P.FRAME_Z1
    front, back = y + P.SWITCH_W / 2 + P.EASE, y - P.SWITCH_W / 2 - P.EASE
    hl = P.SWITCH_L / 2
    return [box(x - hl, x + hl, front, front + t, lo, hi), box(x - hl, x + hl, back - t, back, lo, hi),
            box(x - P.STOP_W / 2, x + P.STOP_W / 2, front, P.BATT_BARS[0], P.BATT_AT[2] + P.BATT_H / 2 + P.EASE, hi),
            box(x - P.STOP_W / 2, x + P.STOP_W / 2, P.REAR_POST[1], back, lo, hi)]


def frame():
    posts = [rod(P.POST_R, (*P.REAR_POST, P.FRAME_Z0), Z, P.FRAME_Z1 - P.FRAME_Z0), box(-P.POST_R, P.POST_R, P.REAR_Y0, P.REAR_POST[1], P.FRAME_Z0, P.FRAME_Z1)]
    for s in SIDES:
        x, y = P.SIDE_POST
        posts += [box(*_span(s * (x - P.POST_R), s * IN_X), P.MOTOR_RIB_Y[0], y + P.POST_R, P.FRAME_Z0, P.FRAME_Z1)]
    ribs = [q for s in SIDES for q in _motor_seat(s)] + _tail_stops() + _battery_bay() + _switch_pocket()
    ribs += _board_bay(P.RX_AT, P.RX_L, P.RX_W, P.RX_H, 1) + _board_bay(P.ESC_AT, P.ESC_L, P.ESC_W, P.ESC_H, -1)
    body = fuse(_walls(), *posts, *ribs)
    slots = []
    for s in SIDES:
        slots += [box(*_span(s * (IN_X - 1), s * FAR), P.REAR_Y - P.BOSS_SLOT_HW, P.REAR_Y + P.BOSS_SLOT_HW, P.AXLE_Z, FAR),
                  rod(P.BOSS_SLOT_HW, (s * (IN_X - 1), P.REAR_Y, P.AXLE_Z), (s, 0, 0), FAR)]
    return soften(one(cut(body, *slots)))


# ---------------------------------------------------------------- pods: upright, buttress and fork barrel in one print
def _buttress():
    """Wedge from the upright down to the barrel; every face is flat and it shares its bottom and end with foot and barrel."""
    x0, x1, (y0, y1), z0 = P.GAP_X + P.UP_T / 2, P.FOOT_X1, P.BUTTRESS_Y, P.FRAME_Z0
    drop = P.BUTTRESS_FALL * (y1 - y0)
    wire = lambda x, top: b.Wire.make_polygon([b.Vector(x, y, z) for y, z in ((y0, z0), (y0, top), (y1, top - drop), (y1, z0))], close=True)
    return b.Solid.make_loft([wire(x, top) for x, top in zip((x0, x1), P.BUTTRESS_Z)], ruled=True)


def _barrel():
    a = lambda r, x0, x1: rod(r, (x0, P.FRONT_Y, P.AXLE_Z), X, x1 - x0)
    dome = a(P.BARREL_R, P.CLIP_X1 + P.FIT, P.DOME_X1)
    return [a(P.BARREL_R, P.FLANGE_X0, P.FOOT_X1), a(P.NECK_R, P.FLANGE_X0, P.DOME_X1), dome]


def pod(side):
    x0, x1, (y, z) = P.GAP_X, P.GAP_X + P.UP_T, P.WPN[1:]
    upright = yz(P.UPRIGHT, x0, x1, P.UPRIGHT_R)
    foot = box(x0, P.FOOT_X1, *P.FOOT_Y, P.FRAME_Z0, P.FRAME_Z1)
    body = soften(fuse(upright, foot, _buttress(), *_barrel()))
    holes = [rod(P.PIN_R, (0, *P.PIN_AT), X, FAR)]
    if side > 0:
        holes.append(rod(P.HUB_WINDOW_R, (0, y, z), X, FAR))
    else:
        holes += [rod(P.BEARING_R, (0, y, z), X, x0 + P.BEARING_FL_T + P.BEARING_T), rod(P.SHAFT_R + P.SHAFT_CLEAR, (0, y, z), X, FAR),
                  rod(P.BEARING_FL_R, (0, y, z), X, x0 + P.BEARING_FL_T)]
    return flip(cut(body, *holes), side)


# ---------------------------------------------------------------- side guards
def guard():
    (wy, wz, wl, wh), (px, _) = P.WINDOW, P.WING_POSTS[0]
    plate = yz(P.GUARD_LINE, P.GUARD_X0, P.GUARD_X1, P.GUARD_R)
    posts = []
    for x, y in P.WING_POSTS:
        r = P.GUARD_POST_R
        posts += [rod(r, (x, y, P.FRAME_Z0), Z, P.FRAME_Z1 - P.FRAME_Z0), box(x, P.GUARD_X0 + P.EASE, y - r, y + r, P.FRAME_Z0, P.FRAME_Z1)]
    body = soften(fuse(plate, *posts))
    window = box(0, FAR, wy - wl / 2, wy + wl / 2, wz - wh / 2, wz + wh / 2)
    return cut(body, window.fillet(P.CORNER_R, window.edges().filter_by(b.Axis.X)))


# ---------------------------------------------------------------- fork clip and fork
def clip():
    """Orange block that hooks over the barrel neck from the front; the hook on top latches the folded fork."""
    x0, x1 = P.CLIP_X0, P.CLIP_X1
    neck = P.NECK_R + P.FIT / 2
    hook = yz(P.HOOK, x0 + P.RIB / 2, x1 - P.RIB / 2, P.PLAY)
    body = soften(fuse(yz(P.CLIP, x0, x1, P.CLIP_R / 2), hook))
    jaw = [rod(neck, (0, P.FRONT_Y, P.AXLE_Z), X, FAR), box(0, FAR, 0, P.FRONT_Y, P.AXLE_Z - neck, P.AXLE_Z + neck)]
    h = (P.FORK_T + P.EASE) / 2
    y0 = P.FORK[0][0] - P.EASE
    slot = box(P.FORK_X - h, P.FORK_X + h, y0, FAR, 0, P.FORK[2][1] + P.PLAY)
    return cut(body, *jaw, slot, *_nut_traps())


def _nut_traps():
    from .screws import NUT_SUNK
    hexa = lambda p, axis: b.Solid.extrude(_hexagon(p, axis), b.Vector(*axis) * (2 * NUT_SUNK))
    out = [hexa((P.CLIP_X0 + NUT_SUNK, y, z), (-1, 0, 0)) for y, z in P.FORK_BOLTS]
    return out + [hexa((P.FORK_X, P.CLIP_SCREW_Y, P.CLIP[0][1] + NUT_SUNK), (0, 0, -1))]


def _hexagon(p, axis):
    pl = b.Plane(origin=p, z_dir=axis)
    r = (P.NUT_M2_AF + P.EASE) / 2 / cos(pi / 6)
    return b.Face(b.Wire.make_polygon([pl.from_local_coords((r * cos(k * pi / 3), r * sin(k * pi / 3), 0)) for k in range(6)], close=True))


def fork():
    h = P.FORK_T / 2
    blade = yz(P.FORK, P.FORK_X - h, P.FORK_X + h, P.FORK_R / 2)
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
        return cut(s, rod(P.SHAFT_BORE_R, (0, 0, 0), X, P.MOTOR_X + P.SHAFT_END + P.FIT))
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


def disc():
    pts = [b.Vector(P.DISC_X0, r * cos(radians(a + P.TOOTH_ANGLE)), r * sin(radians(a + P.TOOTH_ANGLE))) for a, r in P.CLAW]
    tip, heel = pts[0], pts[-1]
    edge = b.Wire([b.Edge.make_spline(pts), b.Edge.make_line(heel, tip)])
    s = b.Solid.extrude(b.Face(edge), b.Vector(P.DISC_T, 0, 0))
    return cut(s, rod(P.DISC_BORE, (0, 0, 0), X, FAR), *[rod(1.2, (0, *q), X, FAR) for q in ear_spots()])


def _eared(x0, x1, r):
    """Round plate with three rounded ears for the disc screws."""
    body = rod(r, (x0, 0, 0), X, x1 - x0)
    ears = [rod(P.EAR_R, (x0, y, z), X, x1 - x0) for y, z in ear_spots()]
    return soften(fuse(body, *ears))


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
    """The GR1507's own 5 mm shaft, cut flush with the left upright."""
    x1 = P.BELL_CAP_X + P.EASE * 10
    return rod(P.SHAFT_R, (P.SHAFT_TIP_X, 0, 0), X, x1 - P.SHAFT_TIP_X)


def bearing():
    x0, t = P.GAP_X, P.BEARING_FL_T
    body = fuse(rod(P.BEARING_R, (-x0 - t - P.BEARING_T, 0, 0), X, P.BEARING_T + t), rod(P.BEARING_FL_R, (-x0 - t, 0, 0), X, t))
    return cut(body, rod(P.SHAFT_R, (-FAR / 2, 0, 0), X, FAR))


def spacer():
    x0 = P.GAP_X
    tube = rod(P.ROD_R1, (-x0, *P.KNOB), X, 2 * x0)
    return cut(tube, rod(P.ROD_R0, (-FAR / 2, *P.KNOB), X, FAR))
