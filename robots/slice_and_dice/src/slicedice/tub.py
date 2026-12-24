"""The printed tub with its two struts and the tongue under the weapon, and the top plate."""
import math

import build123d as bd

from . import params as P
from .shapes import box, ease, mirror_x, prism_x, rod_x, rod_z, round_notches

FAR = 200.0


def slab(sketch, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(sketch, z1 - z0)


def poly(*pts):
    return bd.make_face(bd.Polyline(*pts, close=True))


def both(sketch):
    return sketch + bd.mirror(sketch, bd.Plane.YZ)


def plan(d, front, inset=0.0):
    """Plate outline up to y = front: parallel sides beside the wheels, then straight in to the nose."""
    x, y0, slope = P.HALF_W - inset, P.REAR_Y + inset, math.hypot(1, d.side_slope)
    nose = d.side_x(front) - inset * slope
    turn = P.SHOULDER_Y + inset * (1 - slope) / d.side_slope
    right = [(x, y0), (x, turn), (nose, front)]
    return poly(*right, *[(-a, b) for a, b in reversed(right)])


def side_cut(d, inset=0.0):
    """Everything outside the right side wall, which leans out from the edge of the underside."""
    ang = math.degrees(math.atan2(1, d.floor_slope))
    run = lambda z: (z - P.CLEAR) * P.LEAN - inset * math.hypot(1, P.LEAN)       # noqa: E731
    prof = [(run(-P.PLATE_TOP), -P.PLATE_TOP), (run(FAR), FAR), (FAR, FAR), (FAR, -P.PLATE_TOP)]
    frame = bd.Plane(origin=(d.floor_x, d.floor_y, 0), x_dir=bd.Vector(1, 0, 0).rotate(bd.Axis.Z, ang - 90),
                     z_dir=bd.Vector(0, -1, 0).rotate(bd.Axis.Z, ang - 90))
    return bd.extrude(frame * poly(*prof), FAR, both=True)


def shell(d, z0, z1, inset=0.0):
    """The tub's outside (or, inset by a wall, its inside)."""
    run = lambda z: d.front_y - inset + (P.TUB_TOP - z) * P.FRONT_LEAN           # noqa: E731
    s = slab(plan(d, d.front_y + P.BAT_H, inset), z0, z1)
    cut = side_cut(d, inset)
    keep = prism_x([(-FAR, z0), (run(z0), z0), (run(z1), z1), (-FAR, z1)], -FAR, FAR)
    return (s - cut - mirror_x(cut)) & keep


def bosses(d):
    pts = (P.REAR_SCREW, d.side_screw, P.FRONT_SCREW)
    return [(s * x, y) for x, y in pts for s in (1, -1)]


def fillers(d):
    """Plan of the material that joins the right-hand bosses to the walls beside them."""
    r = P.BOSS_R
    (rx, ry), (sx, sy), (fx, fy) = P.REAR_SCREW, d.side_screw, P.FRONT_SCREW
    rows = [(rx - r, P.HALF_W, P.REAR_Y, ry + r), (sx, P.HALF_W, sy - r, sy + r), (fx - r, fx + r, fy, d.front_y + 2 * P.POST)]
    s = [bd.Pos((a + b) / 2, (c + e) / 2) * bd.Rectangle(b - a, e - c) for a, b, c, e in rows]
    return bd.Sketch() + s + [bd.Pos(x, y) * bd.Circle(r) for x, y in bosses(d) if x > 0]


def struts(d):
    """The band that runs from the floor along both sides to the tongue under the bar."""
    k = math.hypot(1, d.floor_slope)
    y0, y1 = d.front_y + (P.TUB_TOP - P.FLOOR_TOP) * P.FRONT_LEAN - P.WALL / 2, d.axis_y     # from the front wall's middle
    right = poly((d.floor_line(y0), y0), (d.floor_line(y1), y1), (d.floor_line(y1) - P.STRUT_W * k, y1),
                 (d.floor_line(y0) - P.STRUT_W * k, y0))
    hole = bd.Pos(*d.axis) * bd.Circle(P.TONGUE_HOLE_R)
    ahead = bd.Pos(0, d.tongue_y + P.HALF_W) * bd.Rectangle(4 * P.HALF_W, 2 * P.HALF_W)       # aws64 ends in an open fork
    disc = bd.Pos(*d.axis) * bd.Circle(d.tongue_r) - ahead
    s = round_notches((both(right) + disc) & bd.Pos(0, d.axis_y) * bd.Rectangle(4 * P.HALF_W, 2 * (d.axis_y - y0)), P.BLEND)
    return slab(s - hole, P.CLEAR, P.CLEAR + P.STRUT_T) + slab(disc - hole, P.SKID_Z, P.CLEAR + P.STRUT_T)


def cradle(d):
    """Right half of the inside: motor bed, stop between motor and battery, battery and board supports."""
    z, x_in = P.FLOOR_TOP - P.SNUG, P.MOTOR_X - P.MOTOR_FACE_X - P.SNUG
    m0, m1 = P.WHEEL_Y - P.MOTOR_W / 2 - P.SNUG, P.WHEEL_Y + P.MOTOR_W / 2 + P.SNUG
    quarter = P.MOTOR_FACE_X / 2
    bat_x, bat_y1 = P.BAT_L / 2 + P.SNUG, P.BAT_Y + P.BAT_W / 2 + P.SNUG
    out = [box(x, x + P.RIB, m0 - P.RIB, m1 + P.RIB, z, d.pad_top) for x in (P.MOTOR_X - quarter, P.MOTOR_X + quarter)]
    out += [box(P.MOTOR_X - quarter, P.MOTOR_X + quarter + P.RIB, a, a + P.RIB, z, d.axle_z) for a in (m0 - P.RIB, m1)]
    out += [box(bat_x, x_in, m0, P.WHEEL_Y - P.POST, z, d.axle_z)]
    out += [box(bat_x - 2 * P.POST, bat_x, bat_y1, bat_y1 + P.RIB, z, P.BAT_Z + P.BAT_H / 2)]
    out += [box(P.BAT_L / 4, P.BAT_L / 4 + P.RIB, P.REAR_Y + P.WALL + P.BLEND + P.SNUG, bat_y1, z, P.BAT_Z)]
    return out


def board_pads():
    y0, y1 = P.RX_Y - P.RX_W / 2, P.RX_Y + P.RX_W / 2
    return [box(x, x + P.RIB, y0, y1, P.FLOOR_TOP - P.SNUG, P.RX_Z) for x in (P.RX_X - P.RX_L / 4, P.RX_X + P.RX_L / 4)]


def at_switch(d, shape):
    x, y, turn = d.switch
    return bd.Pos(x, y, 0) * bd.Rot(0, 0, turn) * shape


def switch_post(d):
    return at_switch(d, box(-P.RIB, P.RIB, -P.SW_W / 2, P.SW_W / 2, P.FLOOR_TOP - P.SNUG, P.TUB_TOP - P.SW_H - P.SNUG / 2))


def shaft_slot(d):
    """U slot in the side wall: the gearmotor drops in from above with its shaft on."""
    x0, x1, r = P.HALF_W - 2 * P.WALL, P.HALF_W + P.WALL, P.SHAFT_HOLE_R
    return rod_x(r, x0, x1, P.WHEEL_Y, d.axle_z) + box(x0, x1, P.WHEEL_Y - r, P.WHEEL_Y + r, d.axle_z, P.PLATE_TOP)


def rounded(room):
    """The cutter for the inside, with every corner of the bay rounded except round the open top."""
    low = [e for e in room.edges() if e.position_at(0.5).Z < P.PLATE_TOP - P.SNUG]
    for r in (P.BLEND, 0.95, 0.88, 0.8):
        try:
            return room.fillet(r, low)
        except Exception:  # noqa: BLE001 - OCC refuses some radii where three blends meet
            continue
    return ease(room, (P.BLEND,))


LEAD_X, LEAD_Z, LEAD_R = -12.0, 16.4, 2.0     # hole in the front wall for the three weapon motor leads (seen in both photos)


def tub(d):
    room = shell(d, P.FLOOR_TOP, P.PLATE_TOP, P.WALL)
    room = room - slab(both(fillers(d)), 0, 2 * P.PLATE_TOP)
    room = rounded(max(room.solids(), key=lambda s: s.volume))
    body = shell(d, P.CLEAR, P.TUB_TOP) - room + struts(d)
    half = cradle(d)
    bed = shell(d, P.CLEAR, P.FLOOR_TOP) + half + [mirror_x(b) for b in half] + board_pads() + [switch_post(d)]
    body = body + ease(bed, (0.95 * P.BLEND, P.BLEND / 2), pick=lambda e: not (e.position_at(0.5).Z > P.FLOOR_TOP + P.SNUG))       # the ribs' feet are rounded on the bare floor, then joined
    cut = shaft_slot(d)
    lead = bd.Pos(LEAD_X, d.front_y, LEAD_Z) * bd.Rot(90, 0, 0) * bd.Cylinder(LEAD_R, 4 * P.POST)
    return body - cut - mirror_x(cut) - lead


# ------------------------------------------------------------------------------------------------ plate
ARM_RAMP = 2.0


def nose(d):
    """Plan of the plate: the outline, its rounded end under the motor and the window in front of the tub."""
    s = plan(d, d.nose_y)
    if d.cap:
        s = s + bd.Pos(*d.axis) * bd.Circle(CAP_IN_R - P.SNUG)
    (bx, by), (fx, fy) = d.window
    win = poly((bx, by), (fx, fy), (-fx, fy), (-bx, by))
    return s - bd.fillet(win.vertices(), P.BLEND)


INK_W, INK_LAP, HORN_R = 1.1, 0.1, 0.5       # black ring round each eye, side overlap that fuses two colours, blunt horn tips


def eye_plan(d, i):
    """(white crescent, black ring with the pupil) of eye i."""
    at, disc = bd.Pos(*d.eyes[i]), bd.Circle(d.eye_r)
    white = at * disc - bd.Pos(*d.pupils[i]) * bd.Circle(d.pupil_r)
    white = max(white.faces(), key=lambda f: f.area)
    white = bd.fillet(white.vertices(), HORN_R) if white.vertices() and not white.inner_wires() else white
    return white, at * bd.Circle(d.eye_r + INK_W) - white


def eye(d, i, ink):
    """One colour of an eye, printed through the full plate; each colour laps a little into its neighbour."""
    white, black = eye_plan(d, i)
    s = black if ink else bd.offset(white, INK_LAP)
    return slab(bd.Sketch() + s, P.TUB_TOP, P.PLATE_TOP)


POST_L = 2.6


def hold_downs(d):
    """Posts under the plate that keep the battery and both gearmotors down."""
    low = {P.BAT_L / 4: (P.BAT_Y, P.BAT_Z + P.BAT_H), P.MOTOR_X: (P.WHEEL_Y, d.axle_z + P.MOTOR_H / 2)}
    return [box(s * x - P.RIB, s * x + P.RIB, y - POST_L / 2, y + POST_L / 2, z + P.SNUG / 2, P.TUB_TOP + P.PLATE_T / 2)
            for x, (y, z) in low.items() for s in (1, -1)]


def switch_mount(d):
    """(frame that boxes the switch under the plate, its slot with a tab at each end that holds the body down)"""
    hole = bd.Rectangle(P.SW_L + 2 * P.SNUG, P.SW_W + 2 * P.SNUG)
    grow = 2 * (P.SNUG + P.RIB)
    frame = bd.Rectangle(P.SW_L + grow, P.SW_W + grow) - hole
    slot = hole - bd.Rectangle(2 * P.SW_L, P.SW_TAB_W) + bd.Rectangle(P.SW_L - 2 * P.SW_TAB_L, P.SW_W)
    z0 = P.TUB_TOP - P.SW_FRAME_H
    return (at_switch(d, slab(frame, z0, P.TUB_TOP + P.PLATE_T / 2)), at_switch(d, slab(hole, z0, P.TUB_TOP) + slab(slot, z0, 2 * P.PLATE_TOP)))


def top_plate(d):
    flat = nose(d)
    p = slab(flat, P.TUB_TOP, P.PLATE_TOP)
    y0 = d.window[0][1]                      # in front of the tub the plate thickens over a short ramp
    p = p + (slab(flat, P.ARM_Z, P.PLATE_TOP) & prism_x([(y0, P.PLATE_TOP), (y0, P.TUB_TOP), (y0 + ARM_RAMP, P.ARM_Z), (FAR, P.ARM_Z),
                                                      (FAR, P.PLATE_TOP)], -FAR, FAR))
    frame, slot = switch_mount(d)
    p = ease(p + frame + hold_downs(d), (0.95 * P.BLEND, P.BLEND / 2), pick=lambda e: not (e.position_at(0.5).Z < P.TUB_TOP - P.SNUG or e.position_at(0.5).Y > y0))
    holes = [bd.Pos(*c) * bd.Circle(d.eye_r + INK_W - INK_LAP) for c in d.eyes]
    return p - slot - slab(bd.Sketch() + holes, P.TUB_TOP, 2 * P.PLATE_TOP) - rod_z(2 * P.WM_SHAFT_R, 0, 2 * P.PLATE_TOP, *d.axis)


# ------------------------------------------------------------------------------------------------ blue motor cap (aws72)
CAP_R, CAP_T = 11.4, 1.2
CAP_IN_R = P.WM_R + P.RUN + 0.1


def motor_cap(d):
    """Blue cap clamped on the nose by the four motor screws; its skirt guards the bell."""
    z1 = P.PLATE_TOP + CAP_T
    ahead = bd.Pos(0, d.nose_y + P.SNUG + FAR / 2) * bd.Rectangle(FAR, FAR)
    front = bd.Pos(*d.axis) * bd.Circle(CAP_R)
    back, corner = d.nose_y + P.SNUG, d.side_x(d.nose_y) - P.SNUG      # its flange widens back to the plate's two edges
    top = bd.make_hull(front.edges() + bd.Line((-corner, back), (corner, back)).edges())
    skirt = (front - bd.Pos(*d.axis) * bd.Circle(CAP_IN_R)) & ahead
    c = slab(top, P.PLATE_TOP, z1) + slab(skirt, P.BELL_Z + P.RUN + P.SNUG, z1)
    return c - rod_z(2 * P.WM_SHAFT_R, 0, 2 * P.PLATE_TOP, *d.axis)
