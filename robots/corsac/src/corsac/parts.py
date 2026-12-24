"""Corsac manufactured parts, built in the body frame (deck level, see params) at rest."""
import math
from functools import partial

import build123d as bd

from robot.cad.parts_lib import BlindBore, both, Fence, mirrored as flip, OVERRUN, span as box, SwitchSeat
from robot.cad import rounding
from robot.cad.rounding import somewhere

from . import params as P, print_face

soften = partial(rounding.soften, refind=True)

BIG = P.BIG
MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
DOWN, UP, FWD = (0, 0, -1), (0, 0, 1), (0, 1, 0)
HINGE = (P.HINGE_Y, P.HINGE_Z)
AXLE = (P.WHEEL_Y, P.WHEEL_Z)


# ------------------------------------------------------------------------------------------------------- helpers
def ccw(points):
    """The outline running counter-clockwise, so that every extrusion comes out right side out."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, [*points[1:], points[0]]))
    return points if area > 0 else points[::-1]


def prism(yz, x0, x1):
    """Solid between x0 and x1 with the given (y, z) outline."""
    face = bd.make_face(bd.Polyline(*[(0, y, z) for y, z in ccw(yz)], close=True))
    return bd.Pos(min(x0, x1), 0, 0) * bd.extrude(face, amount=abs(x1 - x0), dir=(1, 0, 0))


def slab(xy, z0, z1):
    """Solid between z0 and z1 with the given plan."""
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*ccw(xy), close=True)), amount=z1 - z0)


def rod(at, direction, r, length, back=0.0):
    """Cylinder starting `back` before `at` and running `length` along `direction`."""
    d = bd.Vector(*direction).normalized()
    return bd.Plane(origin=bd.Vector(*at) - d * back, z_dir=d) * bd.Cylinder(r, length + back, align=MIN)


def x_rod(x0, x1, yz, r):
    return rod((min(x0, x1), *yz), (1, 0, 0), r, abs(x1 - x0))


def spike(root, tip, r0, r1):
    """Cone from a point inside the body to a blunt tip."""
    a, b = bd.Vector(*root), bd.Vector(*tip)
    return bd.Plane(origin=a, z_dir=b - a) * bd.Cone(r0, r1, (b - a).length, align=MIN)


def tile(at, w, h):
    """Rectangle w wide (X) and h high (Z) standing at a point, for lofts that run forward."""
    return bd.Plane(origin=at, x_dir=(1, 0, 0), z_dir=FWD) * bd.Rectangle(w, h)


def blind(at, direction, depth=P.INSERT_L + P.SCREW_ROOM):
    """Insert bore, its blind end rounded so that it is no notch."""
    return BlindBore(P.BORE_D / 2, depth, P.BORE_FIL).at(at, direction)


# ------------------------------------------------------------------------------------------------------------ tub
def full_plan(inset, y0):
    """Flared front body seen from above, moved in by `inset`, back to y0; it steps in ahead of the wheels."""
    slope = (P.HIP_X - P.NOSE_X) / (P.NOSE_Y - P.HIP_Y)
    side = inset * math.hypot(1, slope)
    x = P.HIP_X - side
    r = [(P.NOSE_X - side + slope * inset, P.NOSE_Y - inset), (x, P.HIP_Y), (x, P.STEP_Y + inset),
         (P.BRACKET_X1 - inset, P.STEP_Y + inset), (P.BRACKET_X1 - inset, y0)]
    return r + [(-x, y) for x, y in reversed(r)]


def belly():
    """Outline of the floor from the side: shallow under the battery, deep under the motors."""
    step = (P.BELLY_FRONT_Z - P.BELLY_REAR_Z) * P.RAMP
    y = P.DIVIDE_Y + P.WALL
    return [(P.NOSE_Y, P.BELLY_FRONT_Z), (y + step, P.BELLY_FRONT_Z), (y, P.BELLY_REAR_Z), (P.TAIL_Y, P.BELLY_REAR_Z)]


def bend_y():
    return P.BREAK_Y - (P.SLOPE_T - P.LID_T) / P.NOSE_SLOPE


def above_trough():
    """Everything above the underside of the lid's sloping trough."""
    return prism([(-BIG, P.LID_Z), (bend_y(), P.LID_Z), (BIG, P.deck_z(BIG) - P.SLOPE_T), (BIG, BIG), (-BIG, BIG)], -P.TROUGH_X, P.TROUGH_X)


def ahead_of(y, z):
    """Everything ahead of the plane that stands square on the sloping deck at (y, z)."""
    dy = BIG * P.NOSE_SLOPE
    return prism([(y - dy, z - BIG), (y + dy, z + BIG), (2 * BIG, z + BIG), (2 * BIG, z - BIG)], -BIG, BIG)


def above_wall():
    """Room above the tub's walls: the lid, and the notch in the front wall for its trough."""
    x = P.TROUGH_X + P.FIL
    return box(-BIG, BIG, -BIG, BIG, P.LID_Z, BIG) + box(-x, x, P.NOSE_Y - 2 * P.WALL, BIG, P.deck_z(P.NOSE_Y) - P.SLOPE_T, BIG)


def block():
    """Outside shape of the front bay, solid."""
    low = belly()
    shell = slab(full_plan(0, P.DIVIDE_Y), P.BELLY_REAR_Z, P.LID_Z)
    shell &= prism([*low[:3], (P.DIVIDE_Y, P.BELLY_REAR_Z), (P.DIVIDE_Y, P.LID_Z), (P.NOSE_Y, P.LID_Z)], -BIG, BIG)
    return shell - both(box(P.BRACKET_X1, BIG, -BIG, BIG, -BIG, P.BELLY_FRONT_Z))        # hips stay flat below


def screw_bosses():
    """Lid screw columns that fill the hips."""
    ((_, y),) = P.LID_SCREWS
    return both(box(P.BRACKET_X1 - P.WALL, P.HIP_X, P.STEP_Y, y + P.R_BOSS, -BIG, BIG)) & block()


def chamber():
    """Front bay for battery, ESC and switch, with its floor and walls."""
    low, t = belly(), P.FLOOR_T
    room = slab(full_plan(P.WALL, P.DIVIDE_Y + P.WALL), P.BELLY_REAR_Z, P.LID_Z + 1)
    room &= prism([(BIG, P.FLOOR_FRONT_Z), (low[1][0] + t / 2, P.FLOOR_FRONT_Z), (low[2][0] + t / 2, P.FLOOR_REAR_Z), (-BIG, P.FLOOR_REAR_Z), (-BIG, BIG), (BIG, BIG)], -BIG, BIG)
    flange = both(box(P.CAP_X0 - P.FIL, BIG, P.DIVIDE_Y - 1, P.STEP_Y, P.LID_Z - P.FLANGE_T, BIG))
    return block() - room - flange - above_wall()


def rear():
    """Floor, motor brackets, servo bay, idler post and the rear beam behind the wheels."""
    z0, fl = P.BELLY_REAR_Z, P.FLOOR_REAR_Z
    slot = P.BEAM_X0
    f = box(-P.BRACKET_X1, P.BRACKET_X1, P.LEG_Y, P.DIVIDE_Y + P.WALL, z0, fl)
    f += both(box(slot, P.BRACKET_X1, P.BEAM_Y0, P.LEG_Y + 1, z0, fl))
    f += box(-P.TAIL_HALF, P.TAIL_HALF, P.TAIL_Y, P.LEG_Y + 1, z0, fl)
    f += both(box(slot, P.GUARD_X1 - P.GUARD_T, P.BEAM_Y0, P.BEAM_Y1, z0, P.BEAM_Z))
    # shaft brackets between gearbox and wheel, one wall with the chamber
    f += both(box(P.BRACKET_X0, P.BRACKET_X1, P.MOTOR_BACK_Y - P.WALL, P.DIVIDE_Y + P.WALL, z0, P.CRADLE_Z))
    f += both(box(P.CAP_X0, P.BRACKET_X1, P.MOTOR_BACK_Y - P.GAP - P.HOLD - P.WALL, P.MOTOR_BACK_Y - P.GAP - P.HOLD, z0, P.CRADLE_Z))
    return f


def guard_blocks():
    """Solid lug outboard of the hip that carries the guard's front screw."""
    y, z = P.GUARD_SCREWS[1]
    r = P.R_BOSS
    return both(box(P.HIP_X - P.WALL - 2 * P.FUSE, P.GUARD_X1 - P.GUARD_T, P.STEP_Y, P.HIP_Y, P.BELLY_FRONT_Z, z + 2 * r))


def servo_bay():
    """(ribs, cut, pads) : the servo drops in from above, its ears between two pairs of ribs."""
    g, w = P.POCKET, P.WALL
    ear0, ear1 = P.EAR_IN - P.POCKET_X, P.EAR_OUT + P.POCKET_X
    y0, y1 = P.SERVO_Y - P.SERVO_L / 2 - g, P.SERVO_Y + P.SERVO_L / 2 + g
    e0, e1 = P.SERVO_Y - P.EAR_L / 2 - g, P.SERVO_Y + P.EAR_L / 2 + g
    z0 = P.BELLY_REAR_Z
    ribs = box(-P.TAIL_HALF, P.TAIL_HALF, P.TAIL_Y, y0, z0, P.TAIL_Z)
    ribs += both(box(P.STOP_X, P.STOP_X + P.STOP_T, P.WHEEL_Y - P.STOP_HALF, P.WHEEL_Y + P.STOP_HALF, z0, P.STOP_Z))        # behind each motor
    for a, b in ((y1, e1 + w),):
        ribs += box(ear0 - w, ear1 + w, a, b, z0, P.EAR_RIB_Z)
    cut = box(ear0, ear1, e0, e1, P.FLOOR_REAR_Z, BIG) + box(-P.STOP_X, P.STOP_X, y0, y1, P.FLOOR_REAR_Z, BIG)
    pads = bd.Part() + [box(-P.SERVO_FACE, 0, y - P.SEAT_HALF, y + P.SEAT_HALF, z0, P.FLOOR_REAR_Z + P.SERVO_LIFT) for y in P.SEAT_Y]
    return ribs, cut, pads


def pin_post():
    """Open-topped seat beside the left leg: the hinge pin clicks in from above together with the arm."""
    r, (y, z) = P.HUB_R, HINGE
    post = box(P.POST_X0, P.POST_X1, y - r, y + r, P.BELLY_REAR_Z, P.POST_Z)
    slot = x_rod(P.POST_X0 - 1, P.POST_X1 + 1, HINGE, P.PIN_D / 2 + P.HOLD)
    return post, slot + box(P.POST_X0 - 1, P.POST_X1 + 1, y - P.PIN_NECK / 2, y + P.PIN_NECK / 2, z, BIG)


def paws():
    """Domed paw on the flared side, four claws, and the single tooth on the front wall."""
    a, b = P.PAW_REAR, P.PAW_FRONT
    p = bd.Pos(*a) * bd.Sphere(P.PAW_REAR_R) + bd.Pos(*b) * bd.Sphere(P.PAW_FRONT_R) + spike(a, b, P.PAW_REAR_R, P.PAW_FRONT_R)
    for root, tip in zip(P.CLAW_ROOT, P.CLAWS):
        p += spike(root, tip, P.CLAW_R, P.CLAW_TIP_R)
    x, y, z = P.SPIKE
    root = tile(((P.SPIKE_X0 + P.SPIKE_X1) / 2, P.NOSE_Y - P.WALL, P.BELLY_FRONT_Z + P.SPIKE_H / 2), P.SPIKE_X1 - P.SPIKE_X0, P.SPIKE_H)
    end = tile((x, y, z), 2 * P.CLAW_TIP_R, 2 * P.CLAW_TIP_R)
    p += bd.loft([root, end])
    p -= slab(full_plan(P.WALL / 2, P.DIVIDE_Y), -BIG, BIG)        # stay out of the bay ...
    p -= slab(full_plan(-P.POST_GAP, P.DIVIDE_Y), -BIG, BIG) & above_wall()      # ... and off the lid
    p -= box(0, BIG, -BIG, P.HIP_Y + P.GAP, -BIG, BIG)              # ... and off the guard
    ground = prism([(-BIG, P.floor_z(-BIG, P.PAW_LIFT)), (BIG, P.floor_z(BIG, P.PAW_LIFT)), (BIG, -2 * BIG), (-BIG, -2 * BIG)], -BIG, BIG)
    return both(p - ground)


def tray(x, y, sx, sy, h, z0):
    """Low rib frame on the floor round a flat component."""
    return Fence(P.FENCE_GAP, P.FENCE_T, P.FUSE).at(x, y, z0, sx, sy, h)


def switch_seat():
    """Raised pad under the switch and the belly window that shows its slider."""
    seat = SwitchSeat(P.SW_L, P.SW_W, P.SW_SLOT, P.SW_RELIEF, P.SW_LIFT, P.FUSE)
    return seat.at(P.SW_X, P.SW_Y, P.FLOOR_FRONT_Z, P.FLOOR_FRONT_Z - P.FLOOR_T - OVERRUN)


def loaded(p):
    """Every corner of the tub is a candidate for rounding."""
    return True


def tub():
    ribs, servo_cut, pads = servo_bay()
    post, pin_slot = pin_post()
    t = chamber() + screw_bosses() + rear() + guard_blocks() + ribs + post
    t -= servo_cut
    t -= box(-P.PASS_X, P.PASS_X, P.DIVIDE_Y - 1, P.DIVIDE_Y + P.WALL + 1, P.PASS_Z, BIG)       # wires and servo pass the divider
    t = soften(t, P.FIL, somewhere(loaded))
    t += pads
    t += paws()
    t -= pin_slot
    # shaft slots, open at the top
    s = P.SHAFT_D / 2 + P.SHAFT_CLEAR
    t -= both(x_rod(P.BRACKET_X0 - 1, P.BRACKET_X1 + 1, AXLE, s) + box(P.BRACKET_X0 - 1, P.BRACKET_X1 + 1, P.WHEEL_Y - s, P.WHEEL_Y + s, P.WHEEL_Z, BIG))
    for x, y in P.LID_SCREWS:
        t -= both(blind((x, y, P.LID_Z), DOWN))
    t -= blind((*P.TAIL_SCREW, P.TAIL_Z), DOWN)
    for y, z in P.GUARD_SCREWS:
        t -= both(blind((P.GUARD_X1 - P.GUARD_T, y, z), (-1, 0, 0)))
    pad, window = switch_seat()
    t += tray(P.BAT_X, P.BAT_Y, P.BAT_L, P.BAT_W, 3.0, P.FLOOR_FRONT_Z) + tray(P.ESC_X, P.ESC_Y, P.ESC_L, P.ESC_W, 2.0, P.FLOOR_FRONT_Z)
    return t + tray(P.SW_X, P.SW_Y, P.SW_L, P.SW_W, 3.0, P.FLOOR_FRONT_Z) + pad - window


# ------------------------------------------------------------------------------------------------ lid and motor caps
def lid():
    """Black deck: covers the front bay, and its tongue runs back over the servo."""
    plan, y, x = full_plan(P.POST_GAP, P.DIVIDE_Y), P.NOSE_Y - P.POST_GAP, P.TROUGH_X
    p = slab(plan, P.LID_Z, P.DECK_Z) - box(-x, x, bend_y(), BIG, -BIG, BIG)
    trough = slab(plan, -BIG, P.DECK_Z) & above_trough() & box(-x, x, bend_y() - P.FUSE, BIG, -BIG, BIG)
    inner = prism([(P.BREAK_Y, P.DECK_Z), (BIG, P.deck_z(BIG)), (BIG, BIG), (P.BREAK_Y, BIG)], P.LID_T - x, x - P.LID_T)
    p += trough - inner - ahead_of(y, P.deck_z(y))       # square front edge
    low = [P.swing(P.face_pt(0, s, P.FACE_T + P.HOLD), P.rest_angle())[1:] for s in (-BIG, BIG)]
    p -= prism([*low, (BIG, 2 * BIG), (-BIG, 2 * BIG)], -BIG, BIG)       # the face lies this low in AWS 72
    p -= both(box(P.CAP_X0 - P.CAP_GAP, BIG, -BIG, P.LID_REAR_Y, -BIG, BIG))
    top, t = P.HINGE_Z + P.SERVO_W / 2 + P.HOLD, P.LID_T
    end, foot, h = P.SERVO_Y - P.SERVO_L / 2 - P.FOOT_GAP, P.TAIL_Z, P.TONGUE_HALF
    drop = P.LID_Z - top                                # the tongue steps down onto the servo at 45 degrees
    y1 = P.DIVIDE_Y + drop
    over = [(y1 + 1, P.DECK_Z), (y1, P.DECK_Z), (y1 - drop, top + t), (end - t, top + t), (end - t, foot + t), (P.TAIL_Y, foot + t), (P.TAIL_Y, foot),
            (end, foot), (end, top), (y1 - drop, top), (y1, P.LID_Z), (y1 + 1, P.LID_Z)]
    p += prism(over, -h, h)
    p = soften(p, P.FIL, somewhere(loaded))
    p -= box(P.EAR_IN - P.GAP, BIG, -BIG, end + P.FOOT_GAP, -BIG, BIG)       # the servo's rear ear stands here
    roof = P.BAT_Z + P.HOLD
    for x in P.HOLD_X:          # ribs down onto the battery
        p += box(x - P.HOLD_W / 2, x + P.HOLD_W / 2, P.BAT_Y - P.BAT_W / 3, P.BAT_Y + P.BAT_W / 3, roof, P.LID_Z + P.FUSE)
    for x, y in P.LID_SCREWS:
        p -= both(rod((x, y, -BIG), UP, P.CLEAR_D / 2, 2 * BIG))
    return p - rod((*P.TAIL_SCREW, -BIG), UP, P.CLEAR_D / 2, 2 * BIG)


def cap(side):
    """White block bonded on the gearbox; its flange lies between the divider and the lid, which holds it down."""
    x0, x1 = P.CAP_X0, P.CAP_X1
    z0, z1 = P.MOTOR_TOP + P.HOLD, P.LID_Z
    p = box(x0, x1, P.CAP_REAR_Y, P.LID_REAR_Y - P.CAP_GAP, z0, P.CAP_Z)
    p -= box(-BIG, BIG, P.DIVIDE_Y - P.CAP_GAP, BIG, -BIG, z1 - P.FLANGE_T)
    p += box(x0, x1, P.DIVIDE_Y, P.LID_REAR_Y + P.FLANGE_IN, z1 - P.FLANGE_T, z1)
    p = soften(p, P.FIL, somewhere(loaded))
    return p if side > 0 else flip(p)


# ------------------------------------------------------------------------------------------------------------- arm
def rail_z(y):
    return P.RAIL_Z + (y - P.RAIL_Y) * P.RAIL_SLOPE


def arm():
    """Two legs from the hinge up to the ridge, two rails forward to the face, and the notched plate between them."""
    x0, x1, t = P.ARM_X0, P.ARM_X1, P.RAIL_T
    back = P.FACE_Z0 - P.FACE_T / math.cos(P.FT)        # back plane of the face at y = 0
    slope = math.tan(P.FT)
    hit = lambda z: (back - z) / slope                  # noqa: E731 - y where the back plane is at height z
    top_y = (back - rail_z(0)) / (slope + P.RAIL_SLOPE)
    low, horn = P.RAIL_FOOT_Z, rail_z(top_y) + P.RAIL_HORN
    horn_y = hit(horn)
    ry, rz = P.RIDGE
    rail = prism([(ry, rz), (P.RAIL_Y, P.RAIL_Z), (horn_y - 2 * P.RAIL_HORN, rail_z(horn_y - 2 * P.RAIL_HORN)), (horn_y, horn), (hit(low + P.TIP_T), low + P.TIP_T), (hit(low + P.TIP_T), low), (hit(low) - 2 * t, low), (P.RAIL_FRONT_Y - t, rail_z(P.RAIL_FRONT_Y - t) - t),
                  (P.RAIL_Y, P.RAIL_Z - t), (ry, rz - t)], x0, x1)
    leg = prism([P.RIDGE, *P.LEG, (P.RAIL_Y, P.RAIL_Z)], x0, x1) + x_rod(x0, x1, HINGE, P.HUB_R)
    a = both(rail + leg)
    f = P.RAIL_FRONT_Y
    half = P.ARM_X0 + 1
    plan = [(half, f), (half, P.WING_Y), (0, P.VEE_Y), (-half, P.WING_Y), (-half, f)]
    sheet = prism([(-BIG, rail_z(-BIG)), (BIG, rail_z(BIG)), (BIG, rail_z(BIG) - P.PLATE_T), (-BIG, rail_z(-BIG) - P.PLATE_T)], -BIG, BIG)
    a += slab(plan, -BIG, BIG) & sheet
    a = soften(a, P.FIL, somewhere(loaded))
    a += x_rod(P.HUB_X, x0 + 1, HINGE, P.HUB_R)                                        # horn boss on the servo spline
    a -= x_rod(-x0 + 1, -P.PIN_ROOT, HINGE, P.PIN_D / 2 - P.SHAFT_FIT)
    for x, s in P.FACE_SCREWS:
        a -= both(blind(P.face_pt(x, s, P.FACE_T), P.FACE_IN))
    return a - rod(P.ROD_AT, rod_dir(), P.ROD_D / 2 - P.SHAFT_FIT, P.ROD_IN, back=P.ROD_IN)


def rod_dir():
    return tuple(bd.Vector(*P.ROD_TIP) - bd.Vector(*P.ROD_AT))


def hinge_pin():
    return x_rod(P.POST_X1, -P.PIN_ROOT, HINGE, P.PIN_D / 2)


def side_rod():
    """Along its own Z, starting at the inner end."""
    return bd.Cylinder(P.ROD_D / 2, bd.Vector(*rod_dir()).length + P.ROD_IN - P.FUSE, align=MIN)


# ------------------------------------------------------------------------------------------------------------ face
def face(teeth=True):
    """Fox head plate in its own frame: X right, Y down the slope, Z = 0 the front surface."""
    top = P.FACE_TOP
    side = P.SIDE_TEETH if teeth else []
    right = [*top, *side, P.FACE_CHIN]
    outline = right + [(-x, y) for x, y in reversed(right)]
    p = slab(outline, -P.FACE_T, 0)
    if teeth:
        tips = [e for e in p.edges().filter_by(bd.Axis.Z) if abs(e.center().X) > P.SIDE_TIP_X and any(abs(e.center().Y - y) < P.FUSE for _, y in side[1::2])]
        p = bd.fillet(tips, P.POINT_R)
    p = soften(p + (jaw_pad(0.0, P.FACE_CHIN[0]) if teeth else jaw_pad(P.rest_angle(), P.PAD_HALF)), P.FIL, somewhere(loaded))
    if teeth:
        p += jaw()
    for x, s in P.FACE_SCREWS:
        p -= both(rod((x, s, -BIG), UP, P.CLEAR_D / 2, 2 * BIG))
    return p


def face_print(name):
    """One colour of the fox print, lying on the face plate, in the plate's own frame."""
    out = bd.Part()
    for o in print_face.outline(name):
        sheet = bd.Face(_cut_line(o.exterior), [_cut_line(h) for h in o.interiors])
        out += bd.extrude(sheet, amount=print_face.SHEET_T, dir=UP)
    for x, y, r in print_face.heads():
        out -= rod((x, y, -BIG), UP, r, 2 * BIG)
    return out


def _cut_line(ring):
    """Closed wire along a sheet outline, inside corners rounded."""
    at = lambda z: (z.real, z.imag, 0)  # noqa: E731
    marks = print_face.corners(ring)
    edges = [bd.Edge.make_three_point_arc(at(a), at(m), at(b)) for _, a, m, b in marks if a is not None]
    for (p, _, _, out), (q, into, _, _) in zip(marks, marks[1:] + marks[:1]):
        edges.append(bd.Edge.make_line(at(p if out is None else out), at(q if into is None else into)))
    return bd.Wire(edges)


def to_face(p):
    """Body frame point in the face plate's own frame."""
    v = bd.Vector(*p) - bd.Vector(*P.face_pt(0, 0))
    return (v.X, v.dot(bd.Vector(*P.FACE_DOWN)), v.dot(bd.Vector(*P.FACE_OUT)))


def jaw():
    """Row of leaning saw teeth along the chin, flatter than the face so that they end on the floor."""
    out = bd.Part()
    chin, half = P.FACE_CHIN[1], P.FACE_CHIN[0]
    y0 = chin - P.JAW_BACK
    for i, (tx, ty) in enumerate(zip(P.TEETH_TIP_X, P.TEETH_TIP_Y)):
        a, b = P.TEETH_ROOT_X[i]
        root = tile(((a + b) / 2, chin, -P.TOOTH_T / 2), abs(a - b), P.TOOTH_T)
        t = to_face((tx, ty, P.floor_z(ty, P.TOE_LIFT)))
        end = tile((t[0], t[1], t[2] + P.TOE_T / 2), P.TOE_W, P.TOE_T)
        out += bd.loft([root, end])
    return out + box(-half, half, y0, chin + P.JAW_LIP, -P.FACE_T, 0)


def rib():
    """Backbone under the plate between the rails; it clears the sloping deck in the lowest pose of the arm."""
    start, end = P.RIB_TOP, (P.PAD_Y + P.FACE_T * math.sin(P.FT)) / math.cos(P.FT) + P.FACE_T
    bar = box(-P.RIB_HALF, P.RIB_HALF, start, end, -BIG, -P.FUSE)
    a, b = [to_face(P.swing((0, y, P.deck_z(y) + P.RIB_GAP), -P.rest_angle()))[1:] for y in (P.BREAK_Y, P.NOSE_Y)]
    return bar & prism([a, b, (b[0], BIG), (a[0], BIG)], -BIG, BIG)


def jaw_pad(drop, end):
    """Wedge that fills the space between the plate and the floor ahead of the front wall; `drop` is the arm's angle
    at rest, `end` the half width at the chin."""
    start = (P.PAD_Y + P.FACE_T * math.sin(P.FT)) / math.cos(P.FT)
    room = prism([(start, -P.FACE_T), (start + BIG / P.PAD_RAMP, -P.FACE_T - BIG), (BIG, -P.FUSE), (start, -P.FUSE)], -BIG, BIG)
    cy, h = P.FACE_CHIN[1], P.PAD_HALF
    room &= slab([(-h, 0), (h, 0), (h, P.PAD_FLARE), (end, cy), (-end, cy), (-h, P.PAD_FLARE)], -BIG, 0)
    room += rib()
    a, b = [to_face(P.swing((0, y, P.floor_z(y, P.PAW_LIFT)), -drop))[1:] for y in (-BIG, BIG)]
    return room & prism([a, b, (b[0], BIG), (a[0], BIG)], -BIG, BIG)


# ---------------------------------------------------------------------------------------------------- guards, wheels
def guard(side):
    """Clear side plate, screwed to the beam end and to the hip lug."""
    x1 = P.GUARD_X1
    p = prism(P.GUARD_OUTLINE, x1 - P.GUARD_T, x1)
    for yz in (*P.GUARD_SCREWS, P.GUARD_OPEN):
        p -= x_rod(x1 - P.GUARD_T - 1, x1 + 1, yz, P.CLEAR_D / 2)
    return p if side > 0 else flip(p)


def wheel(side):
    """TPU wheel with ribbed tread, blind D-bore on the 3 mm shaft."""
    r, d, w = P.WHEEL_D / 2, P.SHAFT_D, P.WHEEL_W
    sk = bd.Circle(r) - bd.PolarLocations(r, P.TEETH) * bd.Rectangle(2 * P.TOOTH_D, P.TOOTH_GAP)
    bore = bd.Circle(d / 2 - P.SHAFT_FIT) & bd.Pos(0, -P.SHAFT_FLAT - P.SHAFT_FIT) * bd.Rectangle(2 * d, d)
    solid = bd.extrude(bd.Plane.YZ * sk, amount=w)
    rim = bd.extrude(bd.Plane.YZ * (bd.Circle(r - P.RIM_T) - bd.Circle(P.WHEEL_HUB_R)), amount=P.DISH)
    solid -= bd.Pos(w - P.DISH, 0, 0) * rim
    solid += bd.extrude(bd.Plane.YZ * bd.Circle(P.WHEEL_HUB_R), amount=w + P.WHEEL_BOSS)
    solid -= bd.extrude(bd.Plane.YZ * bore, amount=P.HUB_DEPTH)
    solid = bd.Pos(P.WHEEL_X0, *AXLE) * solid
    return solid if side > 0 else flip(solid)


def local(name):
    """The part in its own frame: the arm and its pin stand as they rest on the floor, the others lie deck level."""
    part = PARTS[name]()
    return bd.Pos(*P.world((0, 0, 0))) * bd.Rot(-P.PITCH_DEG, 0, 0) * part if name in P.WORLD_PARTS else part


PARTS = {
    "tub": tub, "lid": lid, "arm": arm, "hinge_pin": hinge_pin, "side_rod": side_rod,
    "face": face, "face_plain": lambda: face(False),
    **{n: partial(face_print, n) for n in print_face.LAYERS},
    "cap_r": lambda: cap(1), "cap_l": lambda: cap(-1), "guard_r": lambda: guard(1), "guard_l": lambda: guard(-1),
    "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1),
}
