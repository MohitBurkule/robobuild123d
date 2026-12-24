"""Alpha's own parts: tub with green side walls, lid, lifting frame with its bar, front plate."""
from functools import lru_cache

import build123d as bd

from robot.cad.parts_lib import both, extrude_z, hull_yz, one, rect, rod_along, rod_x, rod_z, side_profile, span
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


def bosses():
    """The right side's two lid bosses with the webs that tie them to the walls."""
    (x, y), _, (xr, yr), _ = C.screws
    w, top = P.BOSS_WEB, P.LID_Z
    out = C.boss(x, y) + span(x, P.HALF_W - EPS, y - w, y + w, 0, top) + span(x - w, x + w, C.well_r + EPS, y, 0, top)
    return out + C.boss(xr, yr) + span(xr - w, xr + w, P.REAR_Y + EPS, yr, 0, top)


def backing(x0, x1, y0):
    """Rib or solid behind the plate from y0 forward, its back square to the plate."""
    z = P.plate_under(y0)
    return side_profile([(y0 - P.TAN * z, 0), (y0 + P.TAN * z, 2 * z), (FAR, 2 * z), (FAR, 0)], x0, x1)


@lru_cache(1)
def whole_tub():
    x, y0 = P.NOSE_RIB
    ear, block = tower()
    _, under_plate = sky()
    toe = backing(-P.SKIRT_X, P.SKIRT_X, P.NOSE_Y - P.TOE_L) - under_plate
    right, slopes = block + bosses(), ear + skirt() + backing(x, x + C.wall, y0) - under_plate
    left, side, y = P.LANE_WALL
    lane = span(-left, side, y, y + C.wall, 0, P.plate_under(y + C.wall) - P.PLATE_GAP)
    pins = rod_x(P.PIN_D / 2 - P.PRESS, P.TOWER_X[0] - OVER, P.HALF_W + OVER, *P.HINGE)
    return C.tub(outline, extra=[both(right), lane], above=sky(),
                 below=[both(slopes) & C.room(outline), toe & C.room(outline)], cuts=[both(pins)])


def skin(root=0.0):
    """Room of the outer layer of the right side wall, printed in green; `root` is its lap into the wall."""
    return span(P.HALF_W - P.SKIN_T - root, FAR, -FAR, FAR, -FAR, FAR)


def tub():
    return one(whole_tub() - both(skin()))


def side_r():
    return one(whole_tub() & skin(2 * TOUCH))


# ------------------------------------------------------------------------------------------------ lid
def lid_plan():
    f = P.FIT
    inner, (tx, ty) = C.well_x1 - f, P.TONGUE
    left, right, rear, wide = P.SLOT
    face = bd.make_face(bd.Polyline(*C.mirrored_plan([(P.HALF_W, P.REAR_Y), (P.HALF_W, P.POD_REAR), (inner, P.POD_REAR), (inner, C.well_r), (P.HALF_W, C.well_r), (P.HALF_W, P.LID_FRONT),
                                                      (tx, P.LID_FRONT), (tx, ty)]), close=True))
    face -= rect(-left, right, wide, FAR) + rect(-right, right, rear, wide + OVER)
    face += [rect(s * P.TAB[0], s * P.TAB[1], P.LID_FRONT - OVER, P.TAB[2]) for s in (1, -1)]
    y = P.HINGE[0] + P.NOTCH
    for s in (1, -1):
        face -= rect(s * (P.TOWER_X[0] - P.EAR_ROOT + P.EAR_GAP), s * (P.TOWER_X[1] + P.EAR_ROOT), y, P.REAR_Y + P.REAR_STRIP)
    return soften_plan(face, P.BLEND)


def lid():
    body = extrude_z(lid_plan(), P.LID_Z, P.LID_TOP)
    for rib in C.holders(P.LID_Z + EPS):
        body += rib
    (y0, z0), slot = P.SHIELD, P.SLOT[1]
    body += span(slot, slot + C.rib, y0, P.TONGUE[1], z0, P.LID_Z + EPS)
    x, y = P.SWITCH
    for s in (1, -1):
        body += rod_z(P.SW_POST, P.LID_TOP - P.SW_POST_L, P.LID_Z + EPS, x + s * P.SW_HOLE, y)
    body = C.lid_rounded(body, P.LID_TOP)
    window = bd.Pos(x, y, 0) * bd.Box(*P.SW_WINDOW, FAR)
    body -= bd.fillet(window.edges().filter_by(bd.Axis.Z), P.BLEND)
    for s in (1, -1):
        body -= rod_z(P.TAP_R, 0, FAR, x + s * P.SW_HOLE, y)
    for sx, sy in C.screws:
        body -= rod_z(M2_CLEAR / 2, 0, FAR, sx, sy)
    return one(body)


# ------------------------------------------------------------------------------------------------ lifter
def arm():
    """Right side arm: bar over the lid, and the end that lies under the plate."""
    (y, z), (x0, x1) = P.HINGE, P.ARM_X
    low, bend = P.LID_TOP + P.ARM_LIFT, P.LID_FRONT - P.ARM_BEND
    top, tip = P.on_plate(0, -TOUCH), P.on_plate(P.BLOCK_L, -TOUCH)
    root, end = P.on_plate(P.BLOCK_ROOT, -P.BLOCK_T), P.on_plate(P.BLOCK_L, -P.BLOCK_T)
    beam = hull_yz([(y, z, P.EAR_R), (bend, low + P.ARM_R, P.ARM_R)], x0, x1)
    return beam + side_profile([(bend, low), (root[0], low), end, tip, top, (bend, low + 2 * P.ARM_R)], x0, P.BLOCK_X)


def frame():
    """Two arms from the hinge to the plate, joined on the hinge line by the cross bar with the two lugs."""
    (y, z), x0, c = P.HINGE, P.ARM_X[0], P.CROSS
    lug_x = P.BAR_X[1] + P.LUG_GAP
    lug = hull_yz([(*P.BOLT, P.LUG_R), (y, z, P.LUG_R)], lug_x, lug_x + P.LUG_T)
    body = both(arm() + lug) + span(-x0 - EPS, x0 + EPS, y - c, y + c, z - c, z + c)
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


def plate():
    long = (P.LIP_Y - P.PLATE_TOP[0]) / P.COS
    hw, cut = P.PLATE_HW, P.PLATE_CORNER
    face = bd.make_face(bd.Polyline(*C.mirrored_plan([(hw, long), (hw, cut), (hw - cut, 0)]), close=True))
    x, s = P.PLATE_SCREW
    face -= [bd.Pos(sx * x, s) * bd.Circle(M2_CLEAR / 2) for sx in (1, -1)]
    return one(on_face(face, 0, P.PLATE_T))


def eye_r():
    """One green eye of the dragon."""
    return one(on_face(bd.make_face(bd.Spline(*P.EYE, periodic=True)), P.PLATE_T, P.STICKER_T))


PARTS = {f.__name__: f for f in (tub, side_r, lid, frame, bar, horn, pin_r, plate, eye_r)}
PARTS |= {f"{name}_l": (lambda make=make: one(bd.mirror(make(), bd.Plane.YZ))) for name, make in (("side", side_r), ("pin", pin_r), ("eye", eye_r))}
PARTS |= C.wheel_parts()
