"""Hot Flip's own parts: tub, inner lid, faceted shell, hinged front panel with its slotted leg."""
import math

import build123d as bd

from robot.cad.parts_lib import both, extrude_z, one, plan_profile, rect, rod_x, rod_z, side_profile, span
from robot.cad.rounding import closed_mesh, combined, ease_many, soften_plan
from robot.cad.servo_lifter import COLLAR, EPS, FAR, INSERT_L, INSERT_R, M2_CLEAR, OVER

from . import params as P

C = P.CORE
SIDE = bd.Vector(P.HALF_W, P.LIP_Y, P.LIP_Z), bd.Vector(P.TOP_HW, P.TOP_Y, P.TOP_Z), bd.Vector(P.HALF_W, *P.SIDE_BACK)
CORNER = bd.Vector(P.HALF_W, P.SIDE_BACK[0], 0), bd.Vector(P.REAR_HW, P.REAR_Y, 0), bd.Vector(P.HALF_W, P.SIDE_BACK[0], P.LID_Z)


def beyond(points, inset=0.0):
    """Everything outside of the plane through three points, moved `inset` towards the middle of the robot."""
    a, b, c = points
    n = (b - a).cross(c - a).normalized()
    n = n if n.X > 0 else -n
    return bd.Plane(origin=a - n * inset, z_dir=n) * bd.Box(2 * FAR, 2 * FAR, FAR, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def facet_normal():
    a, b, c = SIDE
    n = (b - a).cross(c - a).normalized()
    return n if n.X > 0 else -n


def off_sides(inset=0.0):
    """Room outside of the leaning facets and the rear corners."""
    return [part for points in (SIDE, CORNER) for part in both(beyond(points, inset)).solids()]


def over_slope(v):
    """Room over the plane v out of the rails' face."""
    (y0, z0), (y1, z1) = P.on_slope(-FAR, v), P.on_slope(FAR, v)
    return side_profile([(y0, z0), (y1, z1), (y1 + FAR, z1), (y1 + FAR, z0)], -FAR, FAR)


def gem(inset, z0, front):
    """The faceted solid, its faces moved in by `inset`, from z0 up; `front` is the offset of the slope."""
    x = P.HALF_W - inset
    body = span(-x, x, P.REAR_Y + inset, FAR, z0, P.TOP_Z - inset) - over_slope(front)
    for room in off_sides(inset):
        body -= room
    return one(body)


# ------------------------------------------------------------------------------------------------ tub
def outline(inset=0.0):
    x = P.HALF_W - inset
    return [(P.REAR_HW - inset, P.REAR_Y + inset), (x, P.SIDE_BACK[0] - inset / 2), (x, P.TOE_Y - inset)]


def bosses():
    """Blocks round the right side's two screws, flush with the wheel wall, the pack's stop and the side walls: few, long foot corners."""
    (_, y), _, (xr, yr), _ = C.screws
    r = C.boss_r
    front = C.post(C.well_x0, P.HALF_W - EPS, C.well_r + EPS, y + r)
    front = bd.fillet(front.edges().filter_by(bd.Axis.Z).sort_by(lambda e: (e @ 0.5).X - (e @ 0.5).Y)[0], P.BLEND)
    rear = C.post(C.battery_size[1] / 2 + C.snug, P.HALF_W, P.REAR_Y + EPS, yr + r)
    return (front + rear) & plan_profile(C.mirrored_plan(outline(EPS)), 0, FAR)


def facet_wall():
    """Wall behind the leaning facet where it cuts into the tub's upright side."""
    n = facet_normal()
    thick = n.X * P.RAIL_W - P.UNDER_V * (n.Y * P.SIN + n.Z * P.COS)         # out to the rail's lower inner edge
    side = beyond(SIDE, thick) - beyond(SIDE)
    keep = span(P.HALF_W - P.LID_Z, P.HALF_W, C.well_r, P.TOE_Y, C.deck - OVER, P.LID_Z)
    return one(side & keep & C.room(outline)) - over_slope(P.UNDER_V)


def rail():
    """Lower end of the rail beside the panel, down to the lip."""
    room = plan_profile([(0, C.well_r), (P.HALF_W, C.well_r), (P.HALF_W, P.RAIL_Y), (0, P.RAIL_Y)], C.belly, P.LID_Z)
    return one((rails() & room) - beyond(SIDE) - over_slope(0))


def near_screw(p):
    """Corners that a screw's clamping force loads."""
    return any(math.hypot(p.X - x, p.Y - y) < P.LOADED for x, y in C.screws)


def tub():
    return C.tub(outline, extra=[both(bosses())], above=[over_slope(P.UNDER_V), span(-FAR, FAR, P.TOE_Y - C.wall - EPS, FAR, P.TOE_Z, FAR), *off_sides()], below=[both(facet_wall()), both(rail())], corners=near_screw)


# ------------------------------------------------------------------------------------------------ lid
def lid():
    face = bd.make_face(bd.Polyline(*C.mirrored_plan([(P.REAR_HW, P.REAR_Y), (P.HALF_W, P.SIDE_BACK[0]), (P.HALF_W, P.LID_FRONT)]), close=True))
    for s in (1, -1):
        face -= rect(s * (C.well_x1 - P.FIT), s * FAR, -C.well_r, C.well_r)
    face -= rect(*P.SLOT_X, P.SLOT_Y, FAR) + rect(*P.WIRE_WAY)
    body = extrude_z(soften_plan(face, P.BLEND), P.LID_Z, P.LID_TOP)
    for rib in C.holders(P.LID_Z + EPS):
        body += rib
    body = C.lid_rounded(body + (C.board_tray() & span(-FAR, FAR, -FAR, FAR, P.LID_TOP - EPS, FAR)), P.LID_TOP)
    for x, y in C.screws:
        body -= rod_z(M2_CLEAR / 2, 0, FAR, x, y)
    for room in off_sides():
        body -= room
    return one(body)


# ------------------------------------------------------------------------------------------------ shell
def panel_hw(s, gap=0.0):
    """Half width of the panel's room at s down the slope."""
    return P.TOP_HW + (P.HALF_W - P.TOP_HW) * s / P.SLOPE_L - P.RAIL_W - gap


def on_face(sketch, v, thick):
    """A sketch (x, distance down the slope) laid v out of the rails' face and extruded outwards."""
    plane = bd.Plane(origin=(0, *P.on_slope(0, v)), x_dir=(1, 0, 0), z_dir=(0, P.SIN, P.COS))
    return plane * bd.extrude(sketch, thick)


def panel_plan(s0, s1, gap):
    """Trapezoid of the panel; sketch Y runs down the slope."""
    return bd.make_face(bd.Polyline(*C.mirrored_plan([(panel_hw(s0, gap), s0), (panel_hw(s1, gap), s1)]), close=True))


def rails():
    """Everything right of the panel's room, from under the panel upwards."""
    return on_face(bd.make_face(bd.Polyline((panel_hw(0), 0), (panel_hw(P.SLOPE_L), P.SLOPE_L), (FAR, P.SLOPE_L), (FAR, 0), close=True)), P.UNDER_V, FAR)


def above_bay(x, z):
    """Room over a plane through (x, z) that is square to the facet, so the hinge cheek meets it without a narrow corner."""
    n = facet_normal()
    return bd.Plane(origin=(x, 0, z), x_dir=(0, 1, 0), z_dir=(-n.Z, 0, n.X)) * bd.Box(2 * FAR, 2 * FAR, FAR, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def hollows():
    """The shell's inside as overlapping convex rooms with rounded edges; what they leave between them are the ridge under the top's
    front edge, the hinge cheeks and the pillars round the inserts."""
    (y, z), (x0, reach), front = P.HINGE, P.CHEEK, P.PILLAR_Y
    xr, yr = C.screws[2]
    inside, under_ridge = gem(P.SHELL_T, 0, FAR / 2), gem(P.SHELL_T, 0, -P.RIDGE)
    back, lap, low = y - reach, y - 2 * reach, z - P.CHEEK_DROP
    rooms = [inside & span(-FAR, FAR, yr + P.BLOCK, back, 0, FAR),
             inside & span(P.BLOCK - xr, xr - P.BLOCK, -FAR, back, 0, FAR),
             under_ridge & span(-x0, x0, lap, FAR, 0, FAR)]
    bay = (inside & span(x0 - reach, FAR, lap, front, 0, FAR)) - above_bay(x0, low) - over_slope(P.UNDER_V - P.SHELL_T)
    return [bd.fillet(one(room).edges(), P.BLEND) for room in (*rooms, bay, bd.mirror(bay, bd.Plane.YZ))]


def blunt(v):
    """Room ahead of the shell's front end: beside the panel (v = 0) or under it."""
    y = P.slope_y(P.LID_TOP + P.BLUNT, v)
    if v == 0:
        return span(panel_hw((y - P.TOP_Y) / P.COS), FAR, y, FAR, 0, FAR)
    room = one(span(-FAR, FAR, y, FAR, 0, FAR) & on_face(panel_plan(0, P.SLOPE_L + FAR, 0), -FAR, 2 * FAR))
    ends = room.faces().sort_by(bd.Axis.Y)[0].edges().sort_by(bd.Axis.X)
    return bd.fillet([ends[0], ends[-1]], P.BLEND)


def shell():
    """Faceted cap: top, sides, rear, rails beside the panel, pillars and posts for the switch's screws."""
    body = gem(0, P.LID_TOP, 0)
    for room in hollows():
        body = combined(body, room, cut=True)
    bed = on_face(panel_plan(P.PANEL_TOP - P.PANEL_GAP, P.SLOPE_L + FAR, 0), P.UNDER_V, FAR)
    bed = bd.fillet(bd.ShapeList(e for e in bed.faces().sort_by(bd.Axis((0, 0, 0), (0, P.SIN, P.COS)))[0].edges() if abs((e @ 0.5).X) > OVER), P.BLEND)
    for room in (bed, both(blunt(0)), blunt(P.UNDER_V)):
        for part in room.solids():
            body = combined(body, part, cut=True)
    x, y = P.SWITCH
    for s in (1, -1):
        body = combined(body, post(x + s * P.SW_HOLE, y))
    return body


def post(x, y):
    """Post that hangs from the top, with the flats of a rounded foot."""
    foot = P.TOP_Z - P.SHELL_T
    out = rod_z(P.SW_POST, P.TOP_Z - P.SW_POST_L, foot + EPS, x, y)
    for (wide, high), (less, low) in zip(COLLAR, COLLAR[1:]):
        out += bd.Pos(x, y, foot - low) * bd.Cone(P.SW_POST + less, P.SW_POST + wide, low - high, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return one(out)


def finished_shell():
    body = shell()
    (hy, hz), (x, y) = P.HINGE, P.SWITCH
    window = bd.Pos(x, y, P.TOP_Z) * bd.Box(*P.SW_WINDOW, 4 * P.SW_POST_L)
    holes = [bd.fillet(window.edges().filter_by(bd.Axis.Z), P.BLEND)]
    holes += [rod_z(P.TAP_R, 0, FAR, x + s * P.SW_HOLE, y) for s in (1, -1)]
    holes += [rod_z(INSERT_R, 0, P.LID_TOP + INSERT_L + 2 * OVER, *at) for at in C.screws]
    holes += both(rod_x(P.PIN_D / 2 - P.PRESS, 0, FAR, hy, hz)).solids()
    for hole in holes:
        body = combined(body, hole, cut=True)
    return one(body)


# ------------------------------------------------------------------------------------------------ panel
def panel():
    """The front panel with its hinge knuckle and the slotted leg that the servo swings."""
    y, z = P.HINGE
    body = one(on_face(panel_plan(P.HINGE_S, P.SLOPE_L, P.PANEL_GAP), P.PANEL_V - P.PANEL_T, P.PANEL_T))
    body += rod_x(P.KNUCKLE_R, -P.KNUCKLE_X, P.KNUCKLE_X, y, z) + C.lever(*P.LEVER_X, root=P.LEVER_ROOT)
    body = body - over_slope(P.PANEL_V) - span(-FAR, FAR, -FAR, FAR, -FAR, P.LIP_Z) - span(-FAR, FAR, P.slope_y(P.LIP_Z + P.NOSE, P.PANEL_V), FAR, -FAR, FAR)
    body = ease_many(one(body), (P.BLEND, C.blend_min), checks=(closed_mesh(),))
    return one(body - both(rod_x(P.PIN_D / 2 + P.PLAY, P.KNUCKLE_X - P.SEAT_L, FAR, y, z)))


def horn():
    return C.horn(P.LEVER_X[1])


def pin_r():
    """Dowel that ends flush in the facet, as in the photo."""
    return one(rod_x(P.PIN_D / 2, P.KNUCKLE_X - P.SEAT_L + EPS, P.HALF_W, *P.HINGE) & gem(0, 0, FAR / 2))


PARTS = {f.__name__: f for f in (tub, lid, panel, horn, pin_r)}
PARTS["shell"] = finished_shell
PARTS["pin_l"] = lambda: one(bd.mirror(pin_r(), bd.Plane.YZ))
PARTS |= C.wheel_parts()
