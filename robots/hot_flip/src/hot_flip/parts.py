"""Hot Flip's own parts: tub, inner lid, faceted shell, bent flipper panel with its slotted leg."""
import math

import build123d as bd

from robot.cad.parts_lib import both, extrude_z, one, plan_profile, rect, rod_x, rod_z, side_profile, span
from robot.cad.rounding import at_mid, chains, closed_mesh, combined, ease_many, fillet_at, fills, inside_edges, soften_plan
from robot.cad.servo_lifter import FAR, EPS, INSERT_L, INSERT_R, M2_CLEAR, OVER, hanging_post

from . import params as P

C = P.CORE
SIDE = bd.Vector(P.MID_HW, P.LIP_Y, P.LIP_Z), bd.Vector(P.MID_HW, P.TOP_Y, P.TOP_Z), bd.Vector(P.HALF_W, P.SIDE_Y, 0)
ROOF = bd.Vector(P.MID_HW, P.TOP_Y, P.TOP_Z), bd.Vector(P.MID_HW, P.REAR_Y, P.TOP_Z), bd.Vector(P.HALF_W, P.REAR_Y, P.WAIST_Z)
TAIL = bd.Vector(-P.HALF_W, P.FOOT_Y, 0), bd.Vector(P.HALF_W, P.FOOT_Y, 0), bd.Vector(P.HALF_W, P.REAR_Y, P.WAIST_Z)


def normal(points):
    """Unit normal of the plane through three points, away from the middle of the robot."""
    a, b, c = points
    n = (b - a).cross(c - a).normalized()
    return n if n.dot(a - bd.Vector(0, 0, P.WAIST_Z / 2)) > 0 else -n


def beyond(points, inset=0.0):
    """Everything outside of the plane through three points, moved `inset` towards the middle of the robot."""
    n = normal(points)
    return bd.Plane(origin=points[0] - n * inset, z_dir=n) * bd.Box(2 * FAR, 2 * FAR, FAR, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def over_slope(v):
    """Room over the plane v out of the panel's face."""
    (y0, z0), (y1, z1) = P.on_slope(-FAR, v), P.on_slope(FAR, v)
    return side_profile([(y0, z0), (y1, z1), (y1 + FAR, z1), (y1 + FAR, z0)], -FAR, FAR)


def gem(inset, z0, rim):
    """The faceted solid, its faces moved in by `inset`, top and slope by `rim`, from z0 up."""
    x = P.HALF_W - inset
    body = span(-x, x, P.REAR_Y + inset, FAR, z0, P.TOP_Z - rim) - over_slope(-rim) - beyond(TAIL, inset)
    for points in (SIDE, ROOF):
        for room in both(beyond(points, inset)).solids():
            body -= room
    return one(body)


# ------------------------------------------------------------------------------------------------ tub
def outline(inset=0.0):
    """Half plan inside the shell: beside the wheel, along the front facet at the lid's height, then between the rails to the toe."""
    n, (bx, by, bz) = normal(SIDE), SIDE[0]
    reach = n.X * bx + n.Y * by + n.Z * (bz - P.LID_TOP) - P.SHELL_T - P.CLEAR - inset * math.hypot(n.X, n.Y)
    hw, toe, jog = P.TUB_HW - inset, P.TOE_HW - inset, P.JOG_Y - inset
    return [(hw, C.rear_y + inset), (hw, (reach - n.X * hw) / n.Y), ((reach - n.Y * jog) / n.X, jog), (toe, jog), (toe, P.TOE_Y - inset)]


def bosses():
    """Blocks round the right side's two screws, flush with the walls beside them: few, long foot corners."""
    (xf, yf), _, (xr, yr), _ = C.screws
    r, n = C.boss_r, normal(SIDE)
    x, y, run = xf - r, yf + r, P.HALF_W - xf             # the front block ends square to the facet's wall
    front = plan_profile([(x, C.well_r + EPS), (x + run, C.well_r + EPS), (x + run, y + run * n.Y / n.X), (x, y)], 0, P.LID_Z)
    return (front + C.post(xr - r, P.TUB_HW, C.rear_y + EPS, yr + r)) & plan_profile(C.mirrored_plan(outline(EPS)), 0, FAR)


def loaded(p):
    """Corners that a screw's clamping force loads, and those round the toe."""
    return p.Y > P.JOG_Y + C.wall + OVER or any(math.hypot(p.X - x, p.Y - y) < P.LOADED for x, y in C.screws)


def tub():
    return C.tub(outline, extra=[both(bosses())], above=[over_slope(P.UNDER_V), span(-FAR, FAR, P.TOE_Y - C.wall - EPS, FAR, P.TOE_Z, FAR)], corners=loaded)


# ------------------------------------------------------------------------------------------------ lid
def lid():
    face = bd.make_face(bd.Polyline(*C.mirrored_plan(outline()), close=True)) - rect(-FAR, FAR, P.LID_FRONT, FAR)
    face -= rect(*P.SLOT_X, P.SLOT_Y[1], FAR) + rect(P.LEVER_X[0] - OVER, P.SLOT_X[1], P.SLOT_Y[0], FAR)
    for way in P.WIRE_WAYS:
        face -= rect(*way)
    body = extrude_z(soften_plan(face, P.BLEND), P.LID_Z, P.LID_TOP)
    for rib in C.holders(P.LID_Z + EPS):
        body += rib
    body = C.lid_rounded(body + (C.board_tray() & span(-FAR, FAR, -FAR, FAR, P.LID_TOP - EPS, FAR)), P.LID_TOP)
    body = C.rounded(body, at_mid(lambda p: abs(p.Z - P.LID_TOP) < C.fit))
    for x, y in C.screws:
        body -= rod_z(M2_CLEAR / 2, 0, FAR, x, y)
    return one(body)


# ------------------------------------------------------------------------------------------------ shell
def solids_inside():
    """What the shell's hollow leaves: right ledges for the inserts and the solid corner round the right hinge pin."""
    core, bed = gem(EPS, 0, EPS), P.PANEL_HW + P.PANEL_GAP
    (xf, yf), _, (xr, yr), _ = C.screws
    r = P.LEDGE
    return [one(core & span(*box)) for box in ((xf - r, FAR, yf - r, yf + r, P.LID_TOP, P.LEDGE_Z), (xr - r, xr + r, -FAR, yr + r, P.LID_TOP, P.LEDGE_Z),
                                               (bed, FAR, -FAR, P.CHEEK_Y, P.CHEEK_Z, FAR))]


def ledge_corner(p):
    """Corners at the ledges and the hinge corners, where screws and pins pull."""
    return P.LID_TOP - OVER < p.Z < P.LEDGE_Z + OVER or p.Z > P.CHEEK_Z - OVER


def merged(body, tool, cut=False):
    return combined(body, tool, cut, poles_ok=True)


def shell():
    """Faceted cap: sides, roof facets, rear, rails beside the panel, ledges for the inserts and posts for the switch's screws."""
    body, bed = gem(0, P.SKIRT_Z, 0), P.PANEL_HW + P.PANEL_GAP
    room = gem(P.SHELL_T, -FAR, P.RIM)
    body = merged(body, bd.fillet(room.edges().filter_by(lambda e: (e @ 0.5).Z > 0), P.BLEND), cut=True)
    for cut in (one(span(-bed, bed, P.REAR_Y + P.SHELL_T, FAR, 0, FAR) - beyond(TAIL, P.SHELL_T)),
                span(-bed, bed, -FAR, FAR, P.HINGE[1] - P.KNUCKLE_R - 2 * P.UNDER_GAP, FAR),
                span(-FAR, FAR, P.slope_y(P.SKIRT_Z + P.BLUNT), FAR, 0, FAR), span(-FAR, FAR, -FAR, C.rear_y, 0, P.REAR_FOOT)):
        body = merged(body, cut, cut=True)
    for part in solids_inside():
        for solid in both(part).solids():
            body = merged(body, solid)
    for mids in chains(inside_edges(body, at_mid(ledge_corner))):
        rounds = (fillet_at(body, mids, r, checks=(fills, closed_mesh(poles_ok=True))) for r in (P.BLEND, C.blend_min))
        body = next((new for new in rounds if new is not None), body)
    for post in switch_posts():
        body = merged(body, post)
    return body


def on_rear(solid):
    """A solid drawn on the floor at (x, y) = (x, height) with its top outwards, set on the rear wall."""
    return bd.Pos(0, P.REAR_Y, 0) * bd.Rot(90, 0, 0) * solid


def switch_posts():
    x, z = P.SWITCH
    return [on_rear(hanging_post(x + s * P.SW_HOLE, z, -P.SHELL_T, P.SW_POST_L, P.SW_POST)) for s in (1, -1)]


def port(points, at, r):
    """Round hole square through a facet at (y, z)."""
    n, (y, z) = normal(points), at
    x = points[0].X - (n.Y * (y - points[0].Y) + n.Z * (z - points[0].Z)) / n.X
    return bd.Plane(origin=(x, y, z), z_dir=n) * bd.Cylinder(r, 4 * P.SHELL_T)


def finished_shell():
    body = shell()
    x, z = P.SWITCH
    window = bd.Pos(x, z, 0) * bd.Box(*P.SW_WINDOW, 4 * P.SW_POST_L)
    holes = [on_rear(bd.fillet(window.edges().filter_by(bd.Axis.Z), P.BLEND))]
    holes += [on_rear(rod_z(P.TAP_R, -FAR / 10, FAR / 10, x + s * P.SW_HOLE, z)) for s in (1, -1)]
    holes += [rod_z(INSERT_R, 0, P.LEDGE_Z + OVER, *at) for at in C.screws]
    holes += both(rod_x(P.PIN_D / 2 - P.PRESS, 0, FAR, *P.HINGE)).solids()
    for points, (at, r) in zip((SIDE, ROOF), P.PORTS):
        holes += both(port(points, at, r)).solids()
    for hole in holes:
        body = merged(body, hole, cut=True)
    return one(body)


# ------------------------------------------------------------------------------------------------ panel
def panel():
    """The bent flipper: top and slope in one plate, its rear end the hinge knuckle, and the slotted leg that the servo swings."""
    (y, z), t, hw = P.HINGE, P.PANEL_T, P.PANEL_HW
    (yi, zi) = P.slope_y(P.TOP_Z - t, -t), P.TOP_Z - t
    lip, inner = P.slope_y(P.LIP_Z), P.slope_y(P.LIP_Z, -t)
    body = side_profile([(y, P.TOP_Z), (P.TOP_Y, P.TOP_Z), (lip, P.LIP_Z), (inner, P.LIP_Z), (yi, zi), (y, zi)], -hw, hw)
    body = body + rod_x(P.KNUCKLE_R, -hw, hw, y, z) + (C.lever(*P.LEVER_X, root=P.LEVER_ROOT) - span(-FAR, FAR, -FAR, FAR, P.TOP_Z - EPS, FAR) - span(-FAR, FAR, -FAR, y, 0, FAR))
    body = body - span(-FAR, FAR, P.slope_y(P.LIP_Z + P.NOSE), FAR, -FAR, FAR)
    body = ease_many(one(body), (P.BLEND, C.blend_min), checks=(closed_mesh(),))
    return one(body - both(rod_x(P.PIN_D / 2 + P.PLAY, hw - P.SEAT_L, FAR, y, z)))


def horn():
    return C.horn(P.LEVER_X[1])


def pin_r():
    """Dowel that ends flush in the roof facet."""
    return one(rod_x(P.PIN_D / 2, P.PANEL_HW - P.SEAT_L + EPS, P.HALF_W, *P.HINGE) & gem(0, 0, 0))


PARTS = {f.__name__: f for f in (tub, lid, panel, horn, pin_r)}
PARTS["shell"] = finished_shell
PARTS["pin_l"] = lambda: one(bd.mirror(pin_r(), bd.Plane.YZ))
PARTS |= C.wheel_parts()
