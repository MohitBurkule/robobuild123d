"""One-piece printed tub: round nose with the bell well, electronics bay, two open foot wells and the bowed guards."""
import math

import build123d as bd

from . import params as P
from . import lid as L
from .shapes import both, box, cyl_x, cyl_z, poly, prism_x, prism_z, soften

TOP = 2 * P.CAM_Z   # above everything: tall cutters stop here


def _body_plan(inset=0.0):
    """Bay and rear box in plan, nose end hidden inside the nose cylinder."""
    pts = [(P.NOSE_R - 0.4, 0), (P.SHOULDER_X, P.LID_Y0), (P.FLANK_X, P.GUARD_Y0), (P.FLANK_X, P.GUARD_Y0 - P.WALL),
           (P.WELL_X0, P.GUARD_Y0 - P.WALL), (P.REAR_X, P.CREASE_Y), (P.REAR_X, P.REAR_Y)]
    face = poly(pts + [(-x, y) for x, y in reversed(pts)])
    return bd.offset(face, -inset, kind=bd.Kind.INTERSECTION) if inset else face


def _under_lid():
    """Everything below the lid's underside, and below the nose top ahead of it."""
    st = sorted(P.LID_Z)
    line = [(y, P.lid_top(y) - P.LID_T) for y in st]
    return prism_x([(P.REAR_Y, 0)] + line + [(P.LID_Y0 + 0.01, P.NOSE_TOP), (P.NOSE_R, P.NOSE_TOP), (P.NOSE_R, 0)], -TOP, TOP)


def _guard_plan():
    ys = [y for y, _ in P.GUARD_X]
    outer = bd.ThreePointArc(*[(P.guard_face_x(y), y) for y in ys])
    inner = bd.ThreePointArc(*[(P.guard_face_x(y) - P.GUARD_T, y) for y in reversed(ys)])
    return bd.make_face(outer + inner + bd.Line(outer @ 1, inner @ 0) + bd.Line(inner @ 1, outer @ 0))


def _guard_with_bosses():
    """Right guard: bowed wall cut to the photo's six-sided side profile, with the axle and guide bosses inside."""
    wall = bd.extrude(_guard_plan(), TOP) & prism_x(P.GUARD_SIDE, 0, TOP)
    return soften(wall + _guard_bosses())


def _rear_wall_plan():
    x1 = P.guard_face_x(P.CORNER_Y) - P.GUARD_T / 2
    x0 = P.REAR_X
    y0, y1 = P.REAR_Y, P.CORNER_Y
    return poly([(x0, y0), (x1, y1), (x1, y1 + P.WALL), (x0, y0 + P.WALL)])


def _rear_wall_line():
    """Everything below the rear wall's top edge, which falls from the guard to the lid."""
    x1 = P.guard_face_x(P.CORNER_Y) + 1
    lo, hi = P.lid_top(P.REAR_Y) - P.LID_T, P.GUARD_SIDE[1][1]
    front = bd.Plane(origin=(0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return bd.extrude(front * poly([(0, 0), (x1, 0), (x1, -hi), (P.REAR_X, -lo), (0, -lo)]), -TOP * 2)


def _well_rear_wall():
    """Wall that closes the right well behind the feet, guard corner to tub corner."""
    return bd.Pos(0, 0, P.BELLY_Z) * bd.extrude(_rear_wall_plan(), TOP) & _rear_wall_line()


def _guard_bosses():
    """Inside bosses for the axle and guide screws, and the axle's raised head seat outside."""
    x1 = P.guard_face_x(P.CAM_Y) - P.GUARD_T / 2
    s = cyl_x(P.M3_CSK_R, P.CAM_Y, P.CAM_Z, x1, P.guard_face_x(P.CAM_Y) + P.AXLE_PAD)
    for z in (P.CAM_Z, P.GUIDE_Z):
        s += cyl_x(P.BOSS_R, P.CAM_Y, z, P.BOSS_X, x1)
    return s


def _motor_slot():
    """Gearbox slot through the right wall, open at the top so the whole drive drops in."""
    half, z0, _ = P.motor_box()
    step = P.GEAR_FACE_X - P.GEAR_BOX[0] - P.SLOT_CLR   # the round can sits in a round groove; its corners stop the gearbox
    gear = box(step, P.GEAR_FACE_X + 1, P.CAM_Y - half, P.CAM_Y + half, z0, TOP)
    floor_and_back = gear.faces().sort_by(bd.Axis.Z)[0].edges() + gear.faces().sort_by(bd.Axis.X)[0].edges()
    keep = [e for e in floor_and_back if e.center().X < P.GEAR_FACE_X and e.center().Z < TOP - 1]
    gear = bd.fillet(keep, P.SLOT_R)
    can = cyl_x(half, P.CAM_Y, P.CAM_Z, P.MOTOR_BLOCK_X - 1, step)
    can &= box(P.MOTOR_BLOCK_X - 1, step, P.CAM_Y - half, P.CAM_Y + half, z0, TOP)
    return gear + can + box(P.MOTOR_BLOCK_X - 1, step, P.CAM_Y - half, P.CAM_Y + half, P.CAM_Z, TOP)


def _motor_block():
    """Thickened wall round the right gearbox: sill below, cheeks each side, open at the top under the lid."""
    half, z0, _ = P.motor_box()
    return box(P.MOTOR_BLOCK_X, P.REAR_X, P.CAM_Y - half - P.WALL, P.CAM_Y + half + P.WALL, z0 - P.MOTOR_SILL, TOP)


def _nose():
    return cyl_z(P.NOSE_R, 0, 0, P.BELLY_Z, P.NOSE_TOP)


def _nose_cuts():
    base = P.NOSE_TOP - P.NOSE_T
    b = P.BEARING
    s = cyl_z(P.WELL_R, 0, 0, 0, base) + cyl_z(b["od"] / 2, 0, 0, 0, base + b["w"]) + cyl_z(b["bore"], 0, 0, 0, TOP)
    for x, y in P.mount_holes():
        s += cyl_z(P.M2_CLEAR_R, x, y, 0, TOP)
    half_w, drop = 2.5, 5.0     # slot the three phase leads leave through
    lead = box(P.WELL_R - P.WALL, P.NOSE_R + 3 * P.WALL, -half_w, half_w, base - drop, base - P.SKIN)
    lead = bd.Rot(0, 0, P.motor_port_deg()) * bd.fillet(lead.edges().filter_by(bd.Axis.X), ROUND)
    return s + lead


def _servo_mount():
    """Two pads behind the servo ears on the left wall."""
    wall = -P.REAR_X + P.WALL / 2
    rise = 4.0      # pad above and below the screw
    patch = (-P.REAR_X, -P.REAR_X + P.WALL)
    s = None
    for y in P.servo_screw_y():
        out = math.copysign(1.0, y - P.SERVO_Y)
        y0, y1 = sorted((y - out * P.WALL, y + out * (P.WALL + 0.5)))
        if out < 0:
            y0 = P.REAR_Y + P.WALL / 2      # the rear pad runs into the rear wall
        pad = box(wall, P.servo_pad_x(), y0, y1, P.FLOOR_IN - P.FLOOR_T / 2, P.SERVO_Z + rise)
        ends = max(y0 - P.WALL, P.REAR_Y), y1 + P.WALL
        floor = box(-P.REAR_X, P.servo_pad_x() + P.WALL, *ends, P.BELLY_Z, P.FLOOR_IN)
        p = _wall_piece(pad + floor, *patch, *ends, P.BELLY_Z, P.SERVO_Z + rise + P.WALL)
        s = p if s is None else s + p
    return s


def _fence(at, size):
    """Low rib frame on the floor that keys a board or the pack in place."""
    x, y, _ = at
    hx, hy = size[0] / 2 + P.FENCE_CLR, size[1] / 2 + P.FENCE_CLR
    z0, z1, t = P.BELLY_Z + P.FLOOR_T / 2, P.FLOOR_IN + P.FENCE_H, P.FENCE_T
    return (box(x - hx - t, x + hx + t, y - hy - t, y + hy + t, z0, z1) - box(x - hx, x + hx, y - hy, y + hy, P.FLOOR_IN, z1))


ROUND = 1.1        # inside-corner radius
PLAN_ROUND = 1.6   # upright corners of the bay: larger than the floor fillet that runs round them


def _rounded(face, r=PLAN_ROUND):
    """Plan outline with every corner, inside and outside, rounded."""
    grown = bd.offset(bd.offset(face, r), -2 * r)
    return bd.offset(grown, r)


def _room_plan(posts):
    """Free floor of the bay: the wall line minus the nose ring and the given lid screw posts, corners rounded."""
    face = _body_plan(P.WALL) - bd.Circle(P.NOSE_R)
    for x, y in posts:
        face -= bd.Pos(x, y) * bd.Circle(P.LID_POST_R)
    behind = bd.Pos(0, P.REAR_Y) * bd.Rectangle(4 * P.FLANK_X, -2 * P.REAR_Y)
    return _rounded(max((face & behind).faces(), key=lambda f: f.area))


def _room(posts, top):
    room = bd.Pos(0, 0, P.FLOOR_IN) * bd.extrude(_room_plan(posts), top - P.FLOOR_IN)
    return bd.fillet(room.edges().group_by(bd.Axis.Z)[0], ROUND)


def _cavity():
    """Bay space. The left rear lid post stops above the servo, the others reach the floor."""
    posts = L.screw_sites()
    servo_top = P.SERVO_Z + P.SERVO_SIZE[1] / 2 + P.CLR
    room = _room(posts, TOP) + _room([p for p in posts if p[0] > 0 or p[1] > P.CAM_Y], servo_top)
    step = room.faces().filter_by(bd.Plane.XY).filter_by(lambda f: abs(f.center().Z - servo_top) < P.PRESS)
    if step:
        room = bd.fillet(step.edges(), P.SKIN)
    room -= box(-TOP, TOP, P.LID_Y0, 0, P.NOSE_TOP - P.WALL, 2 * TOP)      # closed roof ahead of the lid
    jamb = [e for e in room.edges().filter_by(bd.Axis.Z) if abs(e.center().Y - P.LID_Y0) < P.PRESS]
    return bd.fillet(jamb, ROUND) if jamb else room


def _shell():
    """Bay box under the lid line with the nose, hollowed from above."""
    clip = _under_lid()
    outer = bd.extrude(_body_plan(), TOP) & clip & box(-TOP, TOP, P.REAR_Y, 0, P.BELLY_Z, TOP)
    return outer + _nose() - _cavity()


def _wall_piece(feature, x0, x1, y0, y1, z0, z1):
    """A feature with the patch of wall it grows from, its root filleted while the shape is still simple."""
    return soften(box(x0, x1, y0, y1, z0, z1) + feature)


def _motor_seat():
    """Right gearbox block on its stretch of (slanting) bay wall."""
    half, _, _ = P.motor_box()
    y0, y1 = P.CAM_Y - 2 * half, P.CAM_Y + 2 * half
    wall = bd.extrude(_body_plan() - _body_plan(P.WALL), P.CAM_Z + half) & box(0, TOP, y0, y1, P.FLOOR_IN, TOP)
    block = _motor_block() & bd.extrude(_body_plan(), TOP)
    return soften(wall + block) & _under_lid()


def _guide_rib_plan():
    """Upright rib on the bay wall that takes the guide screw's thread, up to the gearbox sill."""
    x0 = P.REAR_X - P.WALL / 2
    return bd.Pos((x0 + P.GUIDE_SEAT_X) / 2, P.CAM_Y) * bd.Rectangle(P.GUIDE_SEAT_X - x0, 2 * P.BOSS_R)


def _guide_rib():
    return bd.Pos(0, 0, P.BELLY_Z) * bd.extrude(_guide_rib_plan(), P.motor_box()[1] - P.BELLY_Z)


def _corner_webs():
    """Rounds in the upright corners where guard, flank and well walls meet."""
    plan = _body_plan() + _guard_plan() + _rear_wall_plan() + _guide_rib_plan()
    webs = bd.offset(bd.offset(plan, ROUND), -ROUND) - plan
    sliver = 0.1     # mm2: offset noise along flush walls
    s = None
    for f in [f for f in webs.faces() if f.area > sliver]:
        web = bd.Pos(0, 0, P.BELLY_Z) * bd.extrude(f, TOP)
        at = f.center()
        if at.Y < P.CREASE_Y - P.BOSS_R:
            web &= _rear_wall_line()
        elif at.Y < P.CAM_Y + 2 * P.BOSS_R:
            web &= box(0, TOP, P.REAR_Y, 0, 0, P.motor_box()[1])
        else:
            web &= _under_lid()
        s = web if s is None else s + web
    return s


def tub():
    s = _shell()
    s += both(_motor_seat() + _guide_rib())
    s += both(_guard_with_bosses() + _well_rear_wall())
    s += both(_corner_webs())
    s += _servo_mount()
    s += _floor_ribs()
    s -= _nose_cuts() + _arm_slots()
    return s - both(_motor_slot()) - _screw_bores() - cyl_z(P.LOCK_D / 2, *P.lock_hole(), 0, P.FLOOR_IN + 1)


def _floor_ribs():
    """Rib frames for the pack and boards on a patch of floor."""
    room = bd.Pos(0, 0, P.BELLY_Z) * bd.extrude(_room_plan(L.screw_sites()), TOP)
    s = None
    for at, size in ((P.BATTERY_AT, P.BATTERY_SIZE), (P.ESC_AT, P.ESC_SIZE), (P.RX_AT, P.RX_SIZE)):
        x, y, _ = at
        margin = P.FENCE_CLR + P.FENCE_T
        hx, hy = size[0] / 2 + margin, size[1] / 2 + margin
        slab = box(x - hx, x + hx, y - hy, y + hy, P.BELLY_Z, P.FLOOR_IN)
        piece = soften(slab + _fence(at, size), radii=(P.CLR,)) & room
        s = piece if s is None else s + piece
    return s


def _screw_bores():
    """Tap and clearance bores of every screw that enters the tub."""
    x_out = P.guard_face_x(P.CAM_Y) + 1
    side = cyl_x(P.M3_TAP_R, P.CAM_Y, P.CAM_Z, P.BOSS_X - 1, x_out)
    side += cyl_x(P.M3_CLEAR_R, P.CAM_Y, P.GUIDE_Z, P.BOSS_X - 1, x_out)
    side += cyl_x(P.M3_TAP_R, P.CAM_Y, P.GUIDE_Z, P.REAR_X - 2 * P.WALL, P.GUIDE_SEAT_X + 1)
    head = P.M3_CSK_R
    proud = 0.4    # the cone runs on past the bowed face
    cone = bd.Pos(x_out - 1 + proud - (head + proud) / 2, P.CAM_Y, P.GUIDE_Z) * bd.Rot(0, 90, 0) * bd.Cone(0, head + proud, head + proud)
    s = both(side + cone)
    for x, y in L.screw_sites():
        depth = P.LID_POST_H + P.LID_T - 2 * P.SKIN
        s += L.on_lid(x, y, bd.Pos(0, 0, -depth / 2) * bd.Cylinder(P.M2_TAP_R, depth))
    for y in P.servo_screw_y():
        s += cyl_x(P.M2_TAP_R, y, P.SERVO_Z, -P.REAR_X + P.SKIN, P.servo_pad_x() + 1)
    return s


def _arm_slots():
    """Left side: horn bore through the wall and the notch the arm's neck swings through at the back."""
    y, z = P.ARM_PIVOT
    x0, x1 = P.ARM_X
    horn = cyl_x(3.6, y, z, -P.REAR_X - 1, -P.REAR_X + P.WALL + 1)
    notch = box(x0 - P.RUN, x1 + 0.9, 2 * P.REAR_Y, P.rear_wall_y(x0) + 2 * P.WALL, z - 14.0, TOP)
    return horn + notch
