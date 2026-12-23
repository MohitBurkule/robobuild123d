"""One-piece printed tub: round nose with the bell well, electronics bay, two open foot wells and the bowed guards."""
import build123d as bd

from . import params as P
from . import lid as L
from .shapes import both, box, cyl_x, cyl_z, poly, prism_x, prism_z, single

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


def _guard():
    """Right guard: bowed wall cut to the photo's six-sided side profile."""
    ys = [y for y, _ in P.GUARD_X]
    outer = bd.ThreePointArc(*[(P.guard_face_x(y), y) for y in ys])
    inner = bd.ThreePointArc(*[(P.guard_face_x(y) - P.GUARD_T, y) for y in reversed(ys)])
    wall = bd.make_face(outer + inner + bd.Line(outer @ 1, inner @ 0) + bd.Line(inner @ 1, outer @ 0))
    return bd.extrude(wall, TOP) & prism_x(P.GUARD_SIDE, 0, TOP)


def _well_rear_wall():
    """Wall that closes the right well behind the feet, guard corner to tub corner, top falling to the lid."""
    x1 = P.guard_face_x(P.CORNER_Y) - P.GUARD_T / 2
    x0 = P.REAR_X - P.WALL / 2
    y0, y1 = P.REAR_Y, P.CORNER_Y
    plan = prism_z([(x0, y0), (x1, y1), (x1, y1 + P.WALL), (x0, y0 + P.WALL)], P.BELLY_Z, TOP)
    lo, hi = P.lid_top(P.REAR_Y) - P.LID_T - P.CLR, P.GUARD_SIDE[1][1]
    front = bd.Plane(origin=(0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    slope = bd.extrude(front * poly([(0, 0), (x1 + 1, 0), (x1 + 1, -hi), (x0, -lo), (0, -lo)]), -TOP * 2)
    return plan & slope


def _guard_bosses():
    s = None
    for z in (P.CAM_Z, P.GUIDE_Z):
        b = cyl_x(P.BOSS_R, P.CAM_Y, z, P.BOSS_X, P.guard_face_x(P.CAM_Y) - P.GUARD_T / 2)
        s = b if s is None else s + b
    return s


def _motor_slot():
    """Gearbox slot through the right wall, open at the top so the whole drive drops in."""
    half, z0, _ = P.motor_box()
    gear_len = 9.0
    step = P.GEAR_FACE_X - gear_len - P.CLR / 2   # the round can sits in a round groove; its corners stop the gearbox
    gear = box(step, P.GEAR_FACE_X + 1, P.CAM_Y - half, P.CAM_Y + half, z0, TOP)
    can = cyl_x(half, P.CAM_Y, P.CAM_Z, P.MOTOR_BLOCK_X - 1, step)
    can &= box(P.MOTOR_BLOCK_X - 1, step, P.CAM_Y - half, P.CAM_Y + half, z0, TOP)
    return gear + can + box(P.MOTOR_BLOCK_X - 1, step, P.CAM_Y - half, P.CAM_Y + half, P.CAM_Z, TOP)


def _motor_block():
    """Thickened wall round the right gearbox: sill below, cheeks each side, open at the top under the lid."""
    half, z0, _ = P.motor_box()
    return box(P.MOTOR_BLOCK_X, P.REAR_X, P.CAM_Y - half - P.WALL, P.CAM_Y + half + P.WALL, z0 - P.MOTOR_SILL, TOP)


def _lid_posts():
    s = None
    for x, y in L.screw_sites():
        z1 = P.lid_top(y)
        p = cyl_z(P.LID_POST_R, x, y, z1 - P.LID_T - P.LID_POST_H, z1)
        s = p if s is None else s + p
    return s


def _nose():
    return cyl_z(P.NOSE_R, 0, 0, P.BELLY_Z, P.NOSE_TOP)


def _nose_cuts():
    base = P.NOSE_TOP - P.NOSE_T
    b = P.BEARING
    s = cyl_z(P.WELL_R, 0, 0, 0, base) + cyl_z(b["od"] / 2, 0, 0, 0, base + b["w"]) + cyl_z(b["bore"], 0, 0, 0, TOP)
    for x, y in P.mount_holes():
        s += cyl_z(1.1, x, y, 0, TOP)
    lead = bd.Rot(0, 0, P.motor_port_deg()) * box(P.WELL_R - 1.5, P.NOSE_R + 6, -2.5, 2.5, base - 5.0, base)
    return s + lead


def _servo_mount():
    """Two pads behind the servo ears on the left wall."""
    face = P.SERVO_X - P.SERVO_EAR[2] + P.SERVO_EAR[1] / 2
    wall = -P.REAR_X + P.WALL / 2
    inner = face - P.SERVO_EAR[1]
    s = None
    for sy in (1, -1):
        y = P.SERVO_Y + sy * P.SERVO_EAR_PITCH / 2
        y0, y1 = sorted((y - sy * 2.0, y + sy * 2.5))
        p = box(wall, inner, y0, y1, P.FLOOR_IN - 0.5, P.SERVO_Z + 6.0)
        s = p if s is None else s + p
    return s


def _fence(at, size):
    """Low rib frame on the floor that keys a board or the pack in place."""
    x, y, _ = at
    hx, hy = size[0] / 2 + P.CLR, size[1] / 2 + P.CLR
    z0, z1, t = P.BELLY_Z + P.FLOOR_T / 2, P.FLOOR_IN + P.FENCE_H, P.FENCE_T
    return (box(x - hx - t, x + hx + t, y - hy - t, y + hy + t, z0, z1) - box(x - hx, x + hx, y - hy, y + hy, P.FLOOR_IN, z1))


def tub():
    clip = _under_lid()
    outer = bd.extrude(_body_plan(), TOP) & clip & box(-TOP, TOP, P.REAR_Y, 0, P.BELLY_Z, TOP)
    cavity = bd.extrude(_body_plan(P.WALL), TOP) & box(-TOP, TOP, P.REAR_Y, P.LID_Y0, P.FLOOR_IN, TOP)
    cavity += bd.extrude(_body_plan(P.WALL), P.NOSE_TOP - P.WALL) & box(-TOP, TOP, P.LID_Y0, 0, P.FLOOR_IN, TOP)
    s = outer - cavity + _nose()
    s += (_lid_posts() & bd.extrude(_body_plan(), TOP)) & clip
    s += both(_motor_block() & clip)
    s -= both(_motor_slot())
    s += both(_guard() + _well_rear_wall() + _guard_bosses())
    s += _servo_mount()
    room = bd.extrude(_body_plan(P.WALL / 2), TOP)
    for at, size in ((P.BATTERY_AT, P.BATTERY_SIZE), (P.ESC_AT, P.ESC_SIZE), (P.RX_AT, P.RX_SIZE)):
        s += _fence(at, size) & room
    s -= _nose_cuts()
    pilot = 1.25
    x_out = P.guard_face_x(P.CAM_Y) + 1
    for z in (P.CAM_Z, P.GUIDE_Z):
        s -= both(cyl_x(pilot, P.CAM_Y, z, P.BOSS_X - 1, x_out))
    for x, y in L.screw_sites():
        z = P.lid_top(y)
        s -= L.on_lid(x, y, bd.Pos(0, 0, -5.0) * bd.Cylinder(0.8, 10.0))
    return s - _arm_slots()


def _arm_slots():
    """Left side: horn bore through the wall and the notch the arm's neck swings through at the back."""
    y, z = P.ARM_PIVOT
    x0, x1 = P.ARM_X
    horn = cyl_x(3.6, y, z, -P.REAR_X - 1, -P.REAR_X + P.WALL + 1)
    notch = box(x0 - P.RUN, x1 + 0.9, 2 * P.REAR_Y, P.rear_wall_y(x0) + 2 * P.WALL, z - 14.0, TOP)
    return horn + notch
