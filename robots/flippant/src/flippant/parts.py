"""Flippant's own parts: tub with printed lip, lid, front panel, bar with hoops."""
import build123d as bd

from robot.cad.parts_lib import BlindBore, both, extrude_z, hull_yz, one, rect, rod_x, rod_z, side_profile, span
from robot.cad.rounding import at_mid, closed_mesh, ease_many, soften_plan
from robot.cad.servo_lifter import EPS, FAR, INSERT_R, M2_CLEAR, OVER, TOUCH

from . import params as P

C = P.CORE


# ------------------------------------------------------------------------------------------------ tub
def outline(inset=0.0):
    x = P.HALF_W - inset
    return [(x, P.REAR_Y + inset), (x, P.LIP_BACK - inset)]


def under(v):
    """Side view (y, z) of everything below lid and panel, v out of their top faces."""
    top = P.LID_TOP + v
    y, z = P.on_panel(0, v)
    return [(-FAR, -FAR), (-FAR, top), (y - (top - z) / P.TAN, top), P.on_panel(FAR, v), (FAR, -FAR)]


def roof():
    """The middle ends under lid and panel, the side walls stand proud of them."""
    x = P.HALF_W - C.wall
    return (side_profile(under(-P.PANEL_T - TOUCH), -x, x) & span(-x, x, -FAR, FAR, 0, P.LID_Z)) + both(side_profile(under(P.WALL_UP), x, P.HALF_W))


def ear():
    """The side wall grows into the ear of the hinge pin."""
    (y, z), x1 = P.HINGE, P.HALF_W
    feet = [(y + s * P.EAR_FOOT, P.LID_Z - P.EAR_R, OVER) for s in (1, -1)]
    return hull_yz([(y, z, P.EAR_R), *feet], x1 - P.EAR_T, x1)


def bosses():
    (x, y), _, (xr, yr), _ = C.screws
    w, top = P.BOSS_WEB, P.LID_Z
    out = C.boss(x, y) + span(x, P.HALF_W - EPS, y - w, y + w, 0, top) + span(x - w, x + w, C.well_r + EPS, y, 0, top)
    return out + C.boss(xr, yr) + span(xr - w, xr + w, P.REAR_Y + EPS, yr, 0, top)


def lip():
    """Printed lip ahead of the panel, with a solid root."""
    tip = (P.LIP_Y, P.LIP_Z)
    back = P.LIP_BACK - P.TOE_L
    under_panel = P.on_panel(P.PANEL_L + P.FIT, -P.PANEL_T - TOUCH)
    top = P.on_panel(P.PANEL_L + P.FIT)
    rear = (back, C.belly), (back + (under_panel[1] - C.belly) * P.TAN / 2, under_panel[1] + (P.LIP_BACK - back) * P.TAN / 2)
    return side_profile([rear[0], rear[1], under_panel, top, tip, (P.LIP_Y - C.belly, P.LIP_Z), (P.LIP_BACK, C.belly)], -P.HALF_W, P.HALF_W)


def tub():
    x1 = P.HALF_W
    right = bosses() + span(x1 - C.wall, x1, P.REAR_Y, P.LIP_BACK, 0, P.LID_TOP + OVER)
    right += span(x1 - P.RAIL_W, x1, P.RAIL_Y, P.LIP_BACK, 0, P.LID_Z)
    bores = rod_x(P.PIN_D / 2 - P.PRESS, x1 - P.EAR_T - OVER, x1 + OVER, *P.HINGE)
    for s in P.PANEL_SCREWS:
        bores += BlindBore(INSERT_R, C.screw_l - P.PANEL_T + EPS, EPS).at((P.SCREW_X, *P.on_panel(s, -P.PANEL_T)), (0, -P.SIN, -P.COS))
    return C.tub(outline, extra=[both(right)], within=roof(), below=[both(ear()), lip()], cuts=[both(bores)])


# ------------------------------------------------------------------------------------------------ lid and panel
def ear_notch(face, reach, y_of=lambda y: y):
    """The sketch without the room of the two ears."""
    x = P.HALF_W - P.EAR_T - P.EAR_GAP
    y0, y1 = (y_of(P.HINGE[0] + s * (P.EAR_FOOT + reach)) for s in (-1, 1))
    for s in (1, -1):
        face -= rect(s * x, s * FAR, y0, y1)
    return face


def lid():
    f, x1 = P.FIT, P.HALF_W - C.wall - P.FIT
    inner, y = C.well_x1 - f, C.well_r
    face = rect(-x1, x1, P.REAR_Y + C.wall + f, P.LID_FRONT)
    for s in (1, -1):
        face -= rect(s * inner, s * FAR, -FAR, y)
    face = ear_notch(face, P.EAR_GAP) - rect(*P.SLOT_X, P.SLOT_Y[0], FAR)
    body = extrude_z(soften_plan(face, P.BLEND), P.LID_Z, P.LID_TOP)
    for rib in C.holders(P.LID_Z + EPS, pack_y=P.LID_FRONT - 2 * OVER):
        body += rib
    x, y = P.SWITCH
    for s in (1, -1):
        body += rod_z(P.SW_POST, P.LID_TOP - P.SW_POST_L, P.LID_Z + EPS, x + s * P.SW_HOLE, y)
    body = ease_many(one(body), (P.BLEND, C.blend_min), at_mid(lambda p: p.Z < P.LID_TOP - f), checks=(closed_mesh(),))
    window = bd.Pos(x, y, 0) * bd.Box(*P.SW_WINDOW, FAR)
    body -= bd.fillet(window.edges().filter_by(bd.Axis.Z), P.BLEND)
    for s in (1, -1):
        body -= rod_z(P.TAP_R, 0, FAR, x + s * P.SW_HOLE, y)
    for sx, sy in C.screws:
        body -= rod_z(M2_CLEAR / 2, 0, FAR, sx, sy)
    return one(body)


def on_face(sketch, lift, thick):
    """A sketch (x, distance down the slope) laid at `lift` over the panel's top face and extruded."""
    plane = bd.Plane(origin=(0, *P.on_panel(0, lift)), x_dir=(1, 0, 0), z_dir=(0, P.SIN, P.COS))
    return plane * bd.extrude(sketch, thick)


def panel():
    x1 = P.HALF_W - C.wall - P.FIT
    face = bd.Pos(0, P.PANEL_L / 2) * bd.Rectangle(2 * x1, P.PANEL_L)
    face = ear_notch(face, P.EAR_GAP, lambda y: (y - P.PANEL_Y) / P.COS) - rect(*P.SLOT_X, -OVER, (P.SLOT_Y[1] - P.PANEL_Y) / P.COS)
    face = soften_plan(face, P.BLEND)
    for s in P.PANEL_SCREWS:
        face -= [bd.Pos(sx * P.SCREW_X, s) * bd.Circle(M2_CLEAR / 2) for sx in (1, -1)]
    body = on_face(face, -P.PANEL_T, P.PANEL_T)
    return one(body & span(-FAR, FAR, P.PANEL_Y, FAR, 0, FAR))


# ------------------------------------------------------------------------------------------------ weapon
def arch(x, width, arc, r=P.HOOP_R):
    """Curved band over the bar; its plane is turned by HOOP_YAW, its root sits on the hinge line at x."""
    a0, a1 = arc
    t = P.HOOP_T / 2
    band = [bd.CenterArc((0, 0), radius, a1, a0 - a1) for radius in (r - t, r + t)]
    ends = [bd.Line(band[0] @ k, band[1] @ k) for k in (0, 1)]
    face = bd.make_face([*band, *ends])
    solid = bd.Pos(r, 0, 0) * bd.extrude(bd.Plane.XZ * face, width / 2, both=True)
    return bd.Pos(x, P.HINGE[0], P.HINGE[1] + P.HOOP_UP) * bd.Rot(0, 0, 90 + P.HOOP_YAW) * solid


def hoops():
    """The bar on the hinge pins with its hoops and the slotted lever that the servo swings, one print."""
    y, z = P.HINGE
    body = hull_yz([(y, z, P.BAR_R), (y + P.BAR_REACH, z, P.BAR_R)], -P.BAR_HW, P.BAR_HW) + C.lever(*P.LEVER_X, root=P.BAR_R)
    for x, width in P.HOOPS:
        body += arch(x, width, P.HOOP_ARC)
    x, width, a1, a0 = P.FIN
    body += arch(x, width, (a0 + P.HOOP_YAW, a1 + P.HOOP_YAW))
    body = ease_many(one(body), (P.BLEND, C.blend_min))
    return one(body - both(rod_x(P.PIN_D / 2 + P.PLAY, P.BAR_HW - P.SEAT_L, FAR, y, z)))


def horn():
    return C.horn(P.LEVER_X[1])


def pin_r():
    return rod_x(P.PIN_D / 2, P.BAR_HW - P.SEAT_L + EPS, P.HALF_W, *P.HINGE)


# ------------------------------------------------------------------------------------------------ stickers
def strip():
    x, s, long, wide = P.STRIP
    return one(on_face(bd.Pos(x, s) * bd.Rectangle(long, wide), 0, P.STICKER_T))


def label():
    x, s, long, wide = P.LABEL
    return one(on_face(bd.Pos(x, s) * bd.RectangleRounded(long, wide, OVER), 0, P.STICKER_T))


def smiley():
    x, y, r = P.SMILEY
    return rod_z(r, P.LID_TOP, P.LID_TOP + P.STICKER_T, x, y)


PARTS = {f.__name__: f for f in (tub, lid, panel, hoops, horn, pin_r, strip, label, smiley)}
PARTS["pin_l"] = lambda: one(bd.mirror(pin_r(), bd.Plane.YZ))
PARTS |= C.wheel_parts()
