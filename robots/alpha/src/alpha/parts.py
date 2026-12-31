"""Alpha's own parts: tub with green side walls, lid, lifting frame with its bar, front plate."""
from functools import lru_cache

import build123d as bd

from robot.cad.parts_lib import both, catalog_size, extrude_z, hull_yz, one, rect, rod_along, rod_x, rod_z, side_profile, span
from robot.cad.rounding import closed_mesh, ease_many, soften_plan
from robot.cad.servo_lifter import EPS, FAR, INSERT_R, M2_CLEAR, OVER, TOUCH, collar

from . import params as P

C = P.CORE


# ------------------------------------------------------------------------------------------------ tub
def outline(inset=0.0):
    x, inner, step = P.HALF_W - inset, P.SKIRT_X - inset, P.SKIRT[-1][0] - inset
    return [(x, P.REAR_Y + inset), (x, step), (inner, step), (inner, P.NOSE_Y - inset)]


def skirt():
    """Side skirt under its own top edge, open to the electronics bay below."""
    (y0, _), *_, (y1, _) = P.SKIRT
    side = side_profile([(y0, 0), *P.SKIRT, (y1, 0)], P.SKIRT_X, P.HALF_W)
    return side - span(0, P.HALF_W - C.wall, y0 - OVER, y1 - P.SKIRT_NOSE, 0, P.SKIRT_OPEN)


def sky():
    """Room of lid and plate in the middle, and room over the skirts' own top edge at the sides."""
    seam, end, front = P.PLATE_TOP[0] + (P.PLATE_TOP[1] - P.PLATE_GAP - P.LID_Z) / P.TAN, P.SKIRT[-1][0], P.NOSE_Y + OVER
    drop, nose = ([(y, P.plate_under(y) - P.PLATE_GAP) for y in (y0, front)] for y0 in (seam, end))
    middle = side_profile([(P.LID_FRONT, FAR), (P.LID_FRONT, P.LID_Z), *drop, (front, FAR)], -P.SKIRT_X, P.SKIRT_X)
    side = side_profile([(P.SKIRT[0][0], FAR), *P.SKIRT, *nose, (front, FAR)], P.SKIRT_X, FAR)
    return both(side), middle


def tower():
    """Ear beside the arm that holds one hinge pin, and the block it stands on."""
    (y, z), (x0, x1), (back, ahead, up) = P.HINGE, P.TOWER_X, P.FOOT
    foot = P.LID_Z + up
    ear = hull_yz([(y, z, P.EAR_R), *((y + dy, h, P.EAR_R) for dy in (back, ahead) for h in (foot, foot - P.EAR_R))], x0, x1)
    rear = P.REAR_Y + EPS
    more = 1.7 * P.TOWER_STEP          # flat ground beside the ear for its round root
    ear += collar(x0, x1, y + back - P.EAR_R, y + ahead + P.EAR_R, P.LID_Z)
    return ear, span(x0 - more, C.well_x1, rear, y + ahead + P.EAR_R + P.TOWER_STEP, 0, P.LID_Z)


def link_clips():
    """Two forks in the gap between the lids that grip the red plug pair, the robot's power switch."""
    (x0, x1), top = P.CLIP_X, P.LINK_Z
    seat = top - P.LINK[2]
    slot = span(P.LINK_X0 + P.CLIP_PRESS, P.LINK_X0 + P.LINK[1] - P.CLIP_PRESS, -FAR, FAR, seat, FAR)
    clips = [span(x0, x1, *ys, 0, seat + P.CLIP_GRIP) - slot for ys in P.CLIP_Y]
    motor, servo = P.BAFFLE
    return [*clips, span(motor[0] - EPS, *motor[1:], 0, seat), span(*servo, 0, C.servo_top)]


def bosses():
    """The right side's two lid bosses with the webs that tie them to the walls."""
    (x, y), _, (xr, yr), _ = C.screws
    w, top = P.BOSS_WEB, P.LID_Z
    out = C.boss(x, y) + span(x, P.HALF_W - EPS, y - w, y + w, 0, top) + span(x - w, x + w, C.well_r + EPS, y, 0, top)
    return out + C.boss(xr, yr) + span(xr - w, xr + w, P.REAR_Y + EPS, yr, 0, top)


def motor_wall():
    """Wall behind the right motor: hides it from the open gaps between the lids and the rear wall."""
    x0, x1, top = P.MOTOR_WALL
    y = -catalog_size(C.motor_id)[1] / 2 - P.FIT
    return span(x0, x1, y - C.rib, y, 0, top)


def backing(x0, x1, y0):
    """Rib or solid behind the plate from y0 forward, its back square to the plate."""
    z = P.plate_under(y0)
    return side_profile([(y0 - P.TAN * z, 0), (y0 + P.TAN * z, 2 * z), (FAR, 2 * z), (FAR, 0)], x0, x1)


def notch():
    """Round notch in the middle of the rear wall."""
    r, z = P.REAR_NOTCH
    y0, y1 = P.REAR_Y - OVER, P.REAR_Y + C.wall + OVER
    return one(bd.extrude(bd.Plane.XZ.offset(-y1) * bd.Pos(0, z) * bd.Circle(r), y1 - y0) + span(-r, r, y0, y1, z, FAR))


@lru_cache(1)
def whole_tub():
    x, y0 = P.NOSE_RIB
    ear, block = tower()
    _, under_plate = sky()
    toe = backing(-P.SKIRT_X, P.SKIRT_X, P.NOSE_Y - P.TOE_L) - under_plate
    right, slopes = block + bosses() + motor_wall(), ear + skirt() + backing(x, x + C.wall, y0) - under_plate
    left, side, y = P.LANE_WALL
    lane = span(-left, side, y, y + C.wall, 0, P.plate_under(y + C.wall) - P.PLATE_GAP)
    pins = rod_x(P.PIN_D / 2 - P.PRESS, P.TOWER_X[0] - OVER, P.HALF_W + OVER, *P.HINGE)
    return C.tub(outline, extra=[both(right), lane, *link_clips()], above=sky(),
                 below=[both(slopes) & C.room(outline), toe & C.room(outline)], cuts=[both(pins), notch()])


def skin(root=0.0):
    """Room of the outer layer of the right side wall, printed in green; `root` is its lap into the wall."""
    return span(P.HALF_W - P.SKIN_T - root, FAR, -FAR, FAR, -FAR, FAR)


def tub():
    return one(whole_tub() - both(skin()))


def side_r():
    return one(whole_tub() & skin(2 * TOUCH))


# ------------------------------------------------------------------------------------------------ lid
def gap(s, more=0.0, front=None):
    """Half of the open gap beside the right (s = 1) or left lid, where plug pair, leads and bar lie open; `more` widens it, `front` is its front end."""
    (x0, y0), (x1, y1), end = P.GAP[s]
    x0, x1, y0, end = x0 + more, x1 + more, y0 - more * 0.4, front or end
    face = bd.make_face(bd.Polyline((0, -FAR), (x0, -FAR), (x0, y0), (x1, y1), (x1, end), (0, end), close=True))
    return face if s > 0 else bd.mirror(face, bd.Plane.YZ)


def lid_plan(s):
    """Plan of the right (s = 1) or left lid."""
    inner, (tx, ty) = C.well_x1 - P.FIT, P.TONGUE
    slot = P.SLOT[1] if s > 0 else P.SLOT[0]
    (xr, yr), (xc, yc) = P.LID_REAR
    pts = [(slot, yr), (xr, yr), (xc, yc), (inner, yc), (inner, C.well_r), (P.HALF_W, C.well_r), (P.HALF_W, P.LID_FRONT), (P.TAB[1], P.LID_FRONT), (P.TAB[1], P.TAB[2]),
           (P.TAB[0], P.TAB[2]), (P.TAB[0], P.LID_FRONT), (tx, P.LID_FRONT), (tx, ty), (slot, ty)]
    face = bd.make_face(bd.Polyline(*pts, close=True)) - rect(P.TOWER_X[0] - P.EAR_ROOT + P.EAR_GAP, FAR, -FAR, P.HINGE[0] + P.NOTCH)
    return soften_plan((face if s > 0 else bd.mirror(face, bd.Plane.YZ)) - gap(s), P.BLEND)


def lid(s):
    body = extrude_z(lid_plan(s), P.LID_Z, P.LID_TOP)
    under = extrude_z(rect(0, s * FAR, -FAR, FAR) - gap(s), 0, P.LID_Z + EPS)
    for rib in C.holders(P.LID_Z + EPS):
        if s * rib.center().X > 0:
            body += rib & under
    left, right = P.SCREEN_FRONT
    y0, y1, z0 = (P.GAP[1][1][1], right, P.SCREEN_Z[1]) if s > 0 else (P.SCREEN_REAR, left, P.SCREEN_Z[0])
    body += extrude_z((gap(s, P.SCREEN_T, y1) - gap(s, 0, y1)) & rect(0, s * FAR, y0, y1), z0, P.LID_Z + EPS)
    x0, *ys = P.SHELF[s]
    body += extrude_z(gap(s, P.SCREEN_T) & rect(s * x0, s * FAR, *ys), z0, z0 + P.SCREEN_T)
    front, slot = P.GAP[s][2], P.SLOT[1] if s > 0 else P.SLOT[0]
    body += span(*sorted((s * slot, s * (P.GAP[s][1][0] + P.SCREEN_T))), front, front + P.SCREEN_T, z0, P.LID_Z + EPS)
    if s > 0:
        y0, z0 = P.SHIELD
        body += span(slot, slot + C.rib, y0, P.TONGUE[1], z0, P.LID_TOP)
    body = C.lid_rounded(body, P.LID_TOP)
    for sx, sy in C.screws:
        if s * sx > 0:
            body -= rod_z(M2_CLEAR / 2, 0, FAR, sx, sy)
    return one(body)


# ------------------------------------------------------------------------------------------------ lifter
def arm():
    """Right side arm: bar over the lid, and the end that lies under the plate."""
    (y, z), (x0, x1) = P.HINGE, P.ARM_X
    low, bend = P.LID_TOP + P.ARM_LIFT, P.LID_FRONT - P.ARM_BEND
    top, tip = P.on_plate(0, -TOUCH), P.on_plate(P.BLOCK_L, -TOUCH)
    root, end = P.on_plate(P.BLOCK_ROOT, -P.BLOCK_T), P.on_plate(P.BLOCK_L, -P.BLOCK_T)
    beam = hull_yz([(y, z, P.EAR_R), (y, z + P.ARM_UP, P.EAR_R), (bend, low + P.ARM_R, P.ARM_R)], x0, x1)
    return beam + side_profile([(bend, low), (root[0], low), end, tip, top, (bend, low + 2 * P.ARM_R)], x0, P.BLOCK_X)


def frame():
    """Two arms from the hinge to the plate, joined on the hinge line by the cross bar with the two lugs."""
    (y, z), x0, c = P.HINGE, P.ARM_X[0], P.CROSS
    lug_x = P.BAR_X[1] + P.LUG_GAP
    lug = hull_yz([(*P.BOLT, P.LUG_R), (y, z, P.LUG_R)], lug_x, lug_x + P.LUG_T)
    knee = bd.extrude(bd.Plane.XZ.offset(-(y - c)) * bd.make_face(bd.Polyline((P.KNEE_X, z + c), (x0 + EPS, z + P.ARM_UP + P.EAR_R - EPS), (x0 + EPS, z - c), (P.KNEE_X, z - c), close=True)), -2 * c)
    body = both(arm() + lug + knee) + span(-x0 - EPS, x0 + EPS, y - c, y + c, z - c, z + c)
    body = ease_many(one(body), (P.BLEND, C.blend_min), checks=(closed_mesh(),))
    body -= both(rod_x(P.PIN_D / 2 + P.PLAY, x0 - P.SEAT_L, FAR, *P.HINGE))
    body -= rod_x(M2_CLEAR / 2, 0, FAR, *P.BOLT) + rod_x(INSERT_R, -FAR, 0, *P.BOLT)
    x, s = P.PLATE_SCREW
    for sx in (1, -1):
        body -= rod_along((sx * x, *P.on_plate(s, OVER)), (0, -P.SIN, -P.COS), INSERT_R, 2 * P.BLOCK_T)
    return one(body)


def bar():
    """Flat bar: bolted between the lugs, saddled on the cross bar, its slot on the horn's pin."""
    (y, z), (x0, x1), c = P.HINGE, P.BAR_X, P.CROSS + TOUCH
    grips = [hull_yz([(*P.BOLT, P.LUG_R), (y + dy, z + dz, r)], x0, x1) for dy, dz, r in (P.BAR_FRONT, P.BAR_REAR)]
    saddle = span(x0 - OVER, x1 + OVER, y - c, y + c, 0, z + c + P.LUG_ROOT)
    body = one(C.lever(x0, x1, root=P.BAR_ROOT) + grips[0] + grips[1])
    body -= bd.fillet(saddle.edges().filter_by(bd.Axis.X), P.SADDLE_R)
    body = max(body.solids(), key=lambda s: s.volume) - rod_x(M2_CLEAR / 2, x0 - OVER, x1 + OVER, *P.BOLT)
    return one(body)


def horn():
    return C.horn(P.BAR_X[1])


def pin_r():
    return rod_x(P.PIN_D / 2, P.ARM_X[0] - P.SEAT_L + EPS, P.TOWER_X[1], *P.HINGE)


def on_face(sketch, lift, thick):
    """A sketch (x, distance from the top edge) laid on the plate's plane and extruded."""
    plane = bd.Plane(origin=(0, *P.on_plate(0, lift)), x_dir=(1, 0, 0), z_dir=(0, P.SIN, P.COS))
    return plane * bd.extrude(sketch, thick)


def sheet():
    """Side view of the front plate: the straight slope and its lower strip turned up, with a bend as in a press brake."""
    t, r = P.PLATE_T, P.BEND_R
    path = bd.Polyline(P.PLATE_TOP, P.BEND, P.LIP)
    path = bd.fillet(path.vertices().sort_by(bd.Axis.X)[1], r + t)
    return bd.make_face(bd.offset(path, t, side=bd.Side.LEFT))


def plate():
    hw, (across, down) = P.PLATE_HW, P.PLATE_CORNER
    face = bd.extrude(bd.Plane.YZ.offset(-hw) * sheet(), 2 * hw)
    corner = bd.make_face(bd.Polyline((hw - across, 0), (hw, down), (FAR, down), (FAR, -down), (hw - across, -down), close=True))
    body = face - both(on_face(corner, -P.PLATE_T, 3 * P.PLATE_T))
    x, s = P.PLATE_SCREW
    for sx in (1, -1):
        body -= rod_along((sx * x, *P.on_plate(s, 2 * P.PLATE_T)), (0, -P.SIN, -P.COS), M2_CLEAR / 2, 3 * P.PLATE_T)
    return one(body)


def sticker(sketch, layer=0):
    return one(on_face(sketch, P.PLATE_T + layer * P.STICKER_T, P.STICKER_T))


def eye_ring():
    return bd.make_face(bd.Spline(*P.EYE, periodic=True))


def eye_r():
    """Green ring of one dragon eye; the plate shows through as its pupil."""
    return sticker(eye_ring())


def iris_r():
    """Bright inner edge of the ring, a second layer on it."""
    pupil = bd.make_face(bd.Polyline(*P.PUPIL, close=True))
    return sticker(eye_ring() & bd.offset(pupil, P.IRIS_W), layer=1)


def glint_r():
    x, y, side = P.GLINT
    return sticker(bd.Pos(x, y) * bd.RectangleRounded(side, side, side / 4))


def nostril_r():
    *points, width = P.NOSTRIL
    dots = [bd.Pos(*p) * bd.Circle(width / 2) for p in points]
    strokes = [bd.make_hull(a.edges() + b.edges()) for a, b in zip(dots, dots[1:])]
    return sticker(strokes[0] + strokes[1])


MIRRORED = {"side": side_r, "pin": pin_r, "eye": eye_r, "iris": iris_r, "glint": glint_r, "nostril": nostril_r}
PARTS = {f.__name__: f for f in (tub, frame, bar, horn, plate)}
PARTS |= {"lid_r": lambda: lid(1), "lid_l": lambda: lid(-1)}
PARTS |= {f"{name}_r": make for name, make in MIRRORED.items()}
PARTS |= {f"{name}_l": (lambda make=make: one(bd.mirror(make(), bd.Plane.YZ))) for name, make in MIRRORED.items()}
PARTS |= C.wheel_parts()
