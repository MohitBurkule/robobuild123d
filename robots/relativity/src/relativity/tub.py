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
    x_flat = x1 - P.GUARD_T - 2 * PLAN_ROUND     # level with the guard's top over the corner web
    lo, hi = P.lid_top(P.REAR_Y) - P.LID_T, P.GUARD_SIDE[1][1] + P.SKIN
    front = bd.Plane(origin=(0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    flat = bd.extrude(front * poly([(0, 0), (x1, 0), (x1, -hi), (x_flat, -hi), (P.REAR_X, -lo), (0, -lo)]), -TOP * 2)
    hinge = bd.Pos(0, P.REAR_Y, lo)
    return hinge * bd.Rot(P.lid_slope(P.REAR_Y + P.WALL), 0, 0) * hinge.inverse() * flat & box(-TOP, TOP, P.REAR_Y - 1, 0, 0, P.GUARD_SIDE[1][1])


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
    """Gearbox slot through the right wall and drive rib, open at the top so the whole drive drops in."""
    half, z0, _ = P.motor_box()
    slot = box(P.REAR_X - 2 * P.WALL, P.GEAR_FACE_X + 1, P.CAM_Y - half, P.CAM_Y + half, z0, TOP)
    return bd.fillet(slot.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[0], P.SLOT_R)


def _nose():
    return cyl_z(P.NOSE_R, 0, 0, P.BELLY_Z, P.NOSE_TOP)


def _nose_cuts():
    base = P.NOSE_TOP - P.NOSE_T
    b = P.BEARING
    well = cyl_z(P.WELL_R, 0, 0, 0, base)
    s = bd.fillet(well.edges().group_by(bd.Axis.Z)[-1], ROUND) + cyl_z(b["od"] / 2, 0, 0, 0, TOP)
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
    inside = bd.extrude(_body_plan(P.WALL / 2), TOP)
    skin = inside - bd.extrude(_body_plan(P.WALL), TOP)
    s = None
    for y in P.servo_screw_y():
        out = math.copysign(1.0, y - P.SERVO_Y)
        y0, y1 = sorted((y - out * P.WALL, y + out * (P.WALL + 0.5)))
        if out < 0:
            y0 = P.REAR_Y + P.WALL / 2      # the rear pad runs into the rear wall
        pad = box(wall, P.servo_pad_x(), y0, y1, P.FLOOR_IN - P.FLOOR_T / 2, P.SERVO_Z + rise)
        ends = max(y0 - P.WALL, P.REAR_Y), y1 + P.WALL
        floor = box(-P.REAR_X, P.servo_pad_x() + P.WALL, *ends, P.BELLY_Z, P.FLOOR_IN)
        if out < 0:
            floor += box(-P.REAR_X, P.servo_pad_x() + P.WALL, P.REAR_Y, P.REAR_Y + P.WALL, P.BELLY_Z, P.SERVO_Z + rise + P.WALL)
        wall_part = skin & box(-TOP, wall + 2 * P.WALL, *ends, P.BELLY_Z, P.SERVO_Z + rise + 2 * P.WALL)
        p = soften(wall_part + pad + floor) & inside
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
    room -= box(-TOP, TOP, P.LID_Y0, 0, 0, 2 * TOP)
    jamb = [e for e in room.edges().filter_by(bd.Axis.Z) if abs(e.center().Y - P.LID_Y0) < P.PRESS]
    return bd.fillet(jamb, ROUND) + _nose_room(posts)


def _nose_room(posts):
    """Closed end of the bay under the nose roof, ahead of the lid; it runs back into the open bay."""
    plan = _room_plan(posts) & (bd.Pos(0, P.LID_Y0) * bd.Rectangle(4 * P.FLANK_X, 4 * P.WALL + 2 * abs(P.LID_Y0)))
    low = bd.Pos(0, 0, P.FLOOR_IN) * bd.extrude(plan, P.NOSE_TOP - P.WALL - P.FLOOR_IN)
    return bd.fillet(low.edges().filter_by(bd.Plane.XY), ROUND)


def _shell():
    """Bay box under the lid line with the nose, hollowed from above."""
    clip = _under_lid()
    outer = bd.extrude(_body_plan(), TOP) & clip & box(-TOP, TOP, P.REAR_Y, 0, P.BELLY_Z, TOP)
    return outer + _nose() - _cavity()


def _belly_plan():
    """Footprint of the right side at belly height, corner webs included."""
    plan = _body_plan() + _guard_plan() + _rear_wall_plan() + _drive_rib_plan()
    return bd.offset(bd.offset(plan, ROUND), -ROUND)


def _guard_coves():
    """Belly slab with the guard's foot under it, the corner between them rounded all the way round the foot."""
    foot = bd.fillet(_guard_plan().vertices(), P.SKIN)
    z0 = P.GUARD_SIDE[0][1]
    slab = box(0, 2 * P.FLANK_X, 2 * P.REAR_Y, 0, P.BELLY_Z, P.FLOOR_IN)
    piece = slab + bd.Pos(0, 0, z0) * bd.extrude(foot, P.FLOOR_IN - z0)
    root = [e for e in piece.edges().filter_by(bd.Plane.XY) if abs(e.center().Z - P.BELLY_Z) < P.PRESS
            and foot.distance_to(e @ 0.5 - (0, 0, P.BELLY_Z)) < P.PRESS]
    return bd.fillet(root, ROUND) & bd.extrude(_belly_plan(), TOP) & prism_x(P.GUARD_SIDE, 0, TOP)


def _cove_bar(length, turn):
    """Rounded filler for an inside corner that opens by `turn` degrees beyond a right angle: a wall at y = 0 facing +y
    over a ledge that falls away from it. Runs along x from 0."""
    t = math.radians(turn)
    zc = ROUND * (1 / math.cos(t) - math.tan(t))
    ty, tz = ROUND * (1 - math.sin(t)), zc - ROUND * math.cos(t)
    block = prism_x([(-P.SKIN, -P.CLR), (-P.SKIN, zc), (0, zc), (ty, tz), (ty, tz - P.CLR)], 0, length)
    return block - cyl_x(ROUND, ROUND, zc, -1, length + 1)


def _lid_corner_cove():
    """Round where the guard rises from the bay wall beside the lid: along its front edge, round the corner, and back
    along its inner face."""
    y, z = P.GUARD_Y0, P.lid_top(P.GUARD_Y0) - P.LID_T
    x = P.guard_face_x(y) - P.GUARD_T
    ahead, behind = (P.lid_slope(y + side * P.WALL) for side in (1, -1))
    yaw = math.degrees(math.atan2(P.guard_face_x(y) - P.guard_face_x(y - P.WALL), P.WALL))
    corner = bd.Pos(x, y, z)
    front = corner * bd.Pos(-ROUND, 0, 0) * _cove_bar(P.GUARD_T + 2 * ROUND, -ahead)

    def side(slope, y0, y1):
        bar = bd.Rot(0, 0, 90 - yaw) * bd.Pos(y0, 0, 0) * _cove_bar(y1 - y0, 0)
        return corner * bd.Rot(slope, 0, 0) * bar
    back = side(behind, -2 * P.WALL, ROUND) & box(0, TOP, P.REAR_Y, y, 0, TOP)     # over the web behind the wall too
    at_corner = front & side(ahead, 0, 2 * ROUND)
    past = front & box(x, TOP, y - P.WALL, y + P.WALL, 0, TOP)
    return (back + at_corner + past) & bd.extrude(_belly_plan(), TOP)


def _drive_rib_plan():
    """Upright rib on the outside of the bay wall: gearbox cradle on top, thread of the guide screw below."""
    half, _, _ = P.motor_box()
    x0 = P.REAR_X - P.WALL / 2
    rib = bd.Pos((x0 + P.GUIDE_SEAT_X) / 2, P.CAM_Y) * bd.Rectangle(P.GUIDE_SEAT_X - x0, 2 * (half + P.WALL))
    return rib - _body_plan(P.WALL / 2)


def _drive_rib():
    return bd.Pos(0, 0, P.BELLY_Z) * bd.extrude(_drive_rib_plan(), TOP) & _under_lid()


def _corner_webs():
    """Rounds in the upright corners where guard, flank and well walls meet."""
    webs = _belly_plan() - (_body_plan() + _guard_plan() + _rear_wall_plan() + _drive_rib_plan())
    sliver = 0.02    # mm2: offset noise along flush walls
    s = None
    for f in [f for f in webs.faces() if f.area > sliver]:
        web = bd.Pos(0, 0, P.BELLY_Z) * bd.extrude(f, TOP)
        at = f.center()
        if at.Y < P.CAM_Y - 3 * P.BOSS_R:
            web &= _rear_wall_line()
        else:
            web &= _under_lid()
        s = web if s is None else s + web
    return s


def tub():
    s = _shell()
    s += both(_lid_corner_cove())
    s += both(_drive_rib())
    s += both(_guard_with_bosses() + _well_rear_wall())
    s += both(_corner_webs() + _guard_coves())
    s += _servo_mount()
    s += _floor_ribs()
    s -= _nose_cuts() + _arm_slots()
    return s - both(_motor_slot()) - _screw_bores() - cyl_z(P.LOCK_D / 2, *P.lock_hole(), 0, P.FLOOR_IN + 1)


def _floor_ribs():
    """Rib frames for the pack and boards on a patch of floor."""
    room = bd.Pos(0, 0, P.BELLY_Z) * bd.extrude(_room_plan(L.screw_sites()), TOP)
    s = None
    gap = P.ESC_SIZE[0] / 2 - 2 * P.FENCE_T     # the front rib stays clear of the nose ring
    for at, size in ((P.BATTERY_AT, P.BATTERY_SIZE), (P.ESC_AT, P.ESC_SIZE), (P.RX_AT, P.RX_SIZE)):
        x, y, _ = at
        margin = P.FENCE_CLR + P.FENCE_T
        hx, hy = size[0] / 2 + margin, size[1] / 2 + margin
        slab = box(x - hx, x + hx, y - hy, y + hy, P.BELLY_Z, P.FLOOR_IN)
        piece = soften(slab + _fence(at, size) - box(-gap, gap, -P.NOSE_R - 3 * ROUND, 0, P.FLOOR_IN, TOP), radii=(P.CLR,)) & room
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
