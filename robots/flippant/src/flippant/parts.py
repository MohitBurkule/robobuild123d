"""Flippant's own parts: tub with printed lip, lid, front panel, bar with hoops."""
import build123d as bd

from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Plan, Post, ServoSeat, Shell, Stop
from robot.cad.parts_lib import BlindBore, both, catalog_size, extrude_z, hull_yz, one, rect, rod_x, rod_z, side_profile, span
from robot.cad.rounding import at_mid, closed_mesh, combined, ease_many, soften_plan
from robot.cad.servo_lifter import EPS, FAR, INSERT_R, M2_CLEAR, OVER, TOUCH, side_collar

from robot.servo_lifter_spec import SWITCH_ID

from . import params as P

C = P.CORE


# ------------------------------------------------------------------------------------------------ chassis
def _tray(name, pack, at, up):
    """Two bars that carry the foam under a box, and stops on its four sides, two on each long one."""
    body, half, play = pack.at(*at, C.deck + C.pad), P.STOP_L / 2, C.snug
    off, bar = (body.size[1] / 2 + play) / 2, (body.size[0] / 2 + play) / 2
    stops = [Stop(end, half, C.rib, up, play, s * off) for end in (1, -1) for s in (1, -1)] + [Stop(end, half, C.rib, up, play, axis=1) for end in (1, -1)]
    return Cradle(name, body, tuple((at[0] + s * bar - P.BAR_T / 2, at[0] + s * bar + P.BAR_T / 2) for s in (1, -1)), gap=play, under=TOUCH, stops=tuple(stops))


def _motor():
    (xs, t), m = P.SADDLES, P.MOTOR
    return MotorSeat("motor", m, C.motor_x, 0.0, C.axle_z, tuple((x, x + t) for x in xs), C.wall, C.snug, TOUCH, Stop.behind(m, C.wall, P.CHEEK_UP, C.fit),
                     slot_gap=P.SLOT_GAP, grip=m.height / 2 + P.CHEEK_UP, under=C.snug, way=0.0)


def _rails():
    """Beside the wheel wells the side walls are solid: under the hinge ears and under the panel's screws."""
    x1 = P.HALF_W
    right = (x1 - P.EAR_T, x1, C.well_r + EPS, P.RAIL_Y + EPS), (x1 - P.RAIL_W, x1, P.RAIL_Y, P.BODY_Y)
    return right + tuple((-b, -a, y0, y1) for a, b, y0, y1 in right)


CHASSIS = Chassis(
    Shell(P.PLAN, C.wall, C.belly, C.deck, P.LID_Z, tuple(Post(x, y, C.boss_r) for x, y in C.screws), _rails(), corner_r=0, notch_r=0),
    Lid(Plan.rect(P.HALF_W, P.REAR_Y, P.LID_FRONT), P.LID_Z, P.LID_TOP),
    motors=(_motor(),),
    bays=(_tray("battery", P.BATTERY, C.battery, P.PACK_UP), _tray("board", P.BOARD, C.esc, P.BOARD_UP),
          ServoSeat("servo", P.SERVO, C.servo_at, (C.wall, C.wall), C.servo_size[1], C.snug, TOUCH, C.wall)),
)


# ------------------------------------------------------------------------------------------------ tub
def under(v):
    """Side view (y, z) of everything below lid and panel, v out of their top faces."""
    top = P.LID_TOP + v
    y, z = P.on_panel(0, v)
    return [(-FAR, -FAR), (-FAR, top), (y - (top - z) / P.TAN, top), P.on_panel(FAR, v), (FAR, -FAR)]


def sky():
    """Room over lid and panel. Beside the panel the side walls stand proud of it; the lid lies on them."""
    x = P.HALF_W - C.wall
    full, y = P.HALF_W + OVER, P.HINGE[0]
    under_panel, front_panel, proud = (span(-hw, hw, y0, y1, 0, FAR) - side_profile(under(v), -hw, hw)
                                       for hw, y0, y1, v in ((full, y, P.PROUD_Y, -P.PANEL_T - TOUCH), (x, y, FAR, -P.PANEL_T - TOUCH), (full, y, FAR, P.WALL_UP)))
    front = P.HINGE[0] - EPS
    return [under_panel, front_panel, proud, span(-FAR, FAR, -FAR, P.HINGE[0] + EPS, P.LID_Z, FAR), span(-x, x, front, FAR, P.LID_Z, FAR)]


def ear():
    """The side wall grows into the ear of the hinge pin."""
    (y, z), x1 = P.HINGE, P.HALF_W
    feet = [(y + s * P.EAR_FOOT, h, OVER) for s in (1, -1) for h in (P.LID_Z + P.EAR_ROOT, P.LID_Z - P.EAR_DOWN)]
    x0, rear, front = x1 - P.EAR_T, y - P.EAR_FOOT - OVER, y + P.EAR_FOOT + OVER
    ear = hull_yz([(y, z, P.EAR_R), *feet], x0, x1) + side_collar(rear, P.LID_Z, -1, x0, x1)
    return ear + side_collar(front, P.under_panel(front), 1, x0, x1, slope=P.TAN)


def lip():
    """Printed lip ahead of the panel, with a solid root."""
    tip = (P.LIP_Y, P.LIP_Z)
    back = P.LIP_BACK - P.TOE_L
    under_panel = P.on_panel(P.PANEL_L + P.FIT, -P.PANEL_T - TOUCH)
    top = P.on_panel(P.PANEL_L + P.FIT)
    rear = (back, C.belly), (back + (under_panel[1] - C.belly) * P.TAN / 2, under_panel[1] + (P.LIP_BACK - back) * P.TAN / 2)
    return side_profile([rear[0], rear[1], under_panel, top, (tip[0], tip[1] + P.LIP_T), tip, (P.LIP_Y - P.LIP_FLAT, P.LIP_Z), (P.LIP_BACK, C.belly)], -P.HALF_W, P.HALF_W)


def skirt():
    """Clear strip stuck under the lip; it closes the gap to the floor."""
    x, y, t = P.SKIRT
    z = P.LIP_Z - TOUCH
    return one(span(-x, x, P.LIP_Y - P.LIP_FLAT + OVER, y, z - t, z))


def outside():
    """Floor, wheel guards and the side walls, which stand up to the panel."""
    x1, r = P.HALF_W, C.well_r
    body = span(-x1, x1, P.REAR_Y, P.BODY_Y, C.belly, P.LID_Z) + both(span(x1 - C.wall, x1, P.REAR_Y, P.BODY_Y, C.belly, P.LID_TOP + OVER))
    return body - both(span(C.well_x1, x1 - C.wall, -r, r, 0, FAR))


def post_corners():
    """What rounding takes off the free corner of the two front screw posts."""
    r, (x, y) = P.POST_R, (c - C.boss_r for c in C.screws[0])
    return both(span(x - TOUCH, x + r, y - TOUCH, y + r, C.deck, P.LID_Z + OVER) - rod_z(r, 0, FAR, x + r, y + r))


def shaped(body):
    """The slope of the panel, the ears and the lip, with round inside corners."""
    body = C.level_rounded(one(body - post_corners()))
    for solids, cut in ((sky(), True), ([both(ear()), lip()], False)):
        for solid in (part for shape in solids for part in shape.solids()):
            body = combined(body, solid, cut=cut)
    return C.rounded(body, at_mid(lambda p: abs(p.X) > P.HALF_W - P.EAR_T and P.PROUD_Y - OVER < p.Y < P.BODY_Y and p.Z > C.deck + C.blend))


def tub():
    x1 = P.HALF_W
    bores = rod_x(P.PIN_D / 2 - P.PRESS, x1 - P.EAR_T - OVER, x1 + OVER, *P.HINGE)
    for s in P.PANEL_SCREWS:
        bores += BlindBore(INSERT_R, C.screw_l - P.PANEL_T + EPS, EPS).at((P.SCREW_X, *P.on_panel(s, -P.PANEL_T)), (0, -P.SIN, -P.COS))
    return CHASSIS.tub(cuts=[*both(bores).solids(), *(C.bore(*at) for at in C.screws)], block=outside(), finish=shaped)


# ------------------------------------------------------------------------------------------------ lid and panel
def ear_notch(face, reach, y_of=lambda y: y):
    """The sketch without the room of the two ears."""
    x = P.HALF_W - P.EAR_T - P.EAR_GAP
    y0, y1 = (y_of(P.HINGE[0] + s * (P.EAR_FOOT + OVER + reach)) for s in (-1, 1))
    for s in (1, -1):
        face -= rect(s * x, s * FAR, y0, y1)
    return face


def lid_openings():
    """Seen from above: what the plate leaves out for the wheels, the ears, the lever and the windows."""
    out, y = bd.Sketch(), C.well_r
    whole = rect(-FAR, FAR, -FAR, FAR)
    for s in (1, -1):             # no narrow tongue between wheel and ear
        out += rect(s * (C.well_x1 - P.FIT), s * FAR, -FAR, y) + rect(s * (P.HALF_W - P.EAR_T - P.EAR_GAP), s * FAR, y - OVER, P.HINGE[0])
    return out + (whole - ear_notch(whole, P.EAR_ROOT)) + [rect(*P.SLOT_X, P.SLOT_Y[0], FAR), *(rect(*hole) for hole in P.WINDOWS)]


def lid():
    (x, y), sides = P.SWITCH, (1, -1)
    ribs = C.holders(P.LID_Z + EPS, pack_y=P.PACK_RIB_Y)
    posts = [rod_z(P.SW_POST, P.LID_TOP - P.SW_POST_L, P.LID_Z + EPS, x + s * P.SW_HOLE, y) for s in sides]
    window = bd.Pos(x, y, 0) * bd.Box(*P.SW_WINDOW, FAR)
    holes = [bd.fillet(window.edges().filter_by(bd.Axis.Z), P.BLEND), *(rod_z(P.TAP_R, 0, FAR, x + s * P.SW_HOLE, y) for s in sides)]

    def trimmed(body):
        flat = soften_plan(CHASSIS.lid_plate.plan.sketch() - lid_openings(), P.BLEND)
        plate = body & extrude_z(flat, P.LID_Z, FAR)
        return C.lid_rounded(one(plate + ribs + posts), P.LID_TOP)
    return CHASSIS.lid(cuts=[*holes, *(rod_z(M2_CLEAR / 2, 0, FAR, sx, sy) for sx, sy in C.screws)], finish=trimmed)


def window():
    """Clear sheet on the lid: the works stay in view and covered. It leaves out the switch, the smiley and the lever's slot."""
    face = bd.Sketch() + [rect(*part) for part in P.GLASS]
    (x, y), (long, wide, _), gap = P.SWITCH, catalog_size(SWITCH_ID), 2 * P.GLASS_GAP
    face = soften_plan(face - bd.Pos(x, y) * bd.Rectangle(long + gap, wide + gap), P.BLEND)
    for sx, sy in C.screws[:2]:
        face -= bd.Pos(sx, sy) * bd.Circle(M2_CLEAR / 2)
    return one(extrude_z(face, P.LID_TOP, P.LID_TOP + P.GLASS_T))


def on_face(sketch, lift, thick):
    """A sketch (x, distance down the slope) laid at `lift` over the panel's top face and extruded."""
    plane = bd.Plane(origin=(0, *P.on_panel(0, lift)), x_dir=(1, 0, 0), z_dir=(0, P.SIN, P.COS))
    return plane * bd.extrude(sketch, thick)


def panel():
    x1 = P.HALF_W - C.wall - P.FIT
    face = bd.Pos(0, P.PANEL_L / 2) * bd.Rectangle(2 * x1, P.PANEL_L)
    face = bd.fillet(face.vertices().group_by(bd.Axis.Y)[-1], P.PANEL_R)          # clear of the rounded corners beside the lip
    face = ear_notch(face, P.EAR_ROOT + P.PANEL_T * P.SIN, lambda y: (y - P.PANEL_Y) / P.COS) - rect(*P.SLOT_X, -OVER, (P.SLOT_Y[1] - P.PANEL_Y) / P.COS)
    face = soften_plan(face, P.BLEND)
    for s in P.PANEL_SCREWS:
        face -= [bd.Pos(sx * P.SCREW_X, s) * bd.Circle(M2_CLEAR / 2) for sx in (1, -1)]
    body = on_face(face, -P.PANEL_T, P.PANEL_T)
    end = [(P.PANEL_L, -P.PANEL_T), (P.PANEL_L - P.BEVEL, -P.PANEL_T), (P.PANEL_L, P.BEVEL - P.PANEL_T)]
    body -= side_profile([P.on_panel(*q) for q in end], -FAR, FAR)
    for s in (1, -1):          # the lower edges are bevelled, clear of the rounded corners of the tub
        edge = bd.Polyline((s * x1, -P.PANEL_T), (s * (x1 - P.BEVEL), -P.PANEL_T), (s * x1, P.BEVEL - P.PANEL_T), close=True)
        plane = bd.Plane(origin=(0, *P.on_panel(-FAR / 2)), x_dir=(-1, 0, 0), z_dir=(0, P.COS, -P.SIN))
        body -= plane * bd.extrude(bd.make_face(edge), FAR)
    return one(body & span(-FAR, FAR, P.PANEL_Y, FAR, 0, FAR))


# ------------------------------------------------------------------------------------------------ weapon
def hoop_plane(x0, x1):
    """Upright plane of a hoop: from the rod at x0 to its tip over the panel at x1, and the length between them."""
    run = bd.Vector(x1 - x0, P.TIP_Y - P.HINGE[0], 0)
    return bd.Plane(origin=(x0, P.HINGE[0], 0), x_dir=run, z_dir=run.cross(bd.Vector(0, 0, 1))), run.length


def band(line, plane):
    """A bent strip round `line`, drawn in the plane."""
    face = bd.make_face(bd.offset(line, P.HOOP_T / 2, side=bd.Side.BOTH, closed=True).edges())
    return plane * bd.extrude(face, P.HOOP_W / 2, both=True)


def arch(x0, x1, rise):
    """Hoop that stands on the rod and comes down on the panel in front of the bar."""
    plane, long = hoop_plane(x0, x1)
    tip = P.on_panel((P.TIP_Y - P.PANEL_Y) / P.COS)[1]
    line = bd.SagittaArc((0, P.HINGE[1]), (long, tip), rise)
    return band(line, plane) + plane * foot(line)


def foot(line):
    """The hoop's root widens in two flats towards its lug."""
    def ring(reach, more):
        t = reach / line.length
        return bd.Plane(origin=line @ t, x_dir=(0, 0, 1), z_dir=line % t) * bd.Rectangle(P.HOOP_W + 2 * more, P.HOOP_T + 2 * more)
    low, mid, high = (ring(*k) for k in P.FOOT)
    return bd.loft([low, mid]) + bd.loft([mid, high])


def spike(x0, x1):
    return band(bd.ThreePointArc(*P.SPIKE), hoop_plane(x0, x1)[0])


def bar():
    """The bar stands ahead of the rod, its foot follows lid and panel."""
    y0, y1 = P.BAR_Y
    foot = [(y, P.LID_TOP + P.BAR_GAP - max(0, y - P.PANEL_Y) * P.TAN) for y in (y1, y0)]
    return side_profile([(y0, P.BAR_Z), (y1, P.BAR_Z), *foot], -P.BAR_HW, P.BAR_HW)


def lug(x, wide):
    """The bar's lug round the rod."""
    y, z = P.HINGE
    return hull_yz([(y, z, P.LUG_R), (P.BAR_Y[0] + OVER, P.BAR_Z - OVER, OVER), (P.BAR_Y[0] + OVER, z - P.LUG_R + OVER, OVER)], x - wide / 2, x + wide / 2)


def hoops():
    """The bar with its hoops, the lugs that turn on the rod and the slotted lever that the servo swings, one print."""
    y, z = P.HINGE
    body = bar() + lug(sum(P.LEVER_X) / 2, P.LUG_W) + C.lever(*P.LEVER_X, root=P.LUG_R)
    for x0, *_ in P.HOOPS:
        body += lug(x0, P.LUG_W)
    body = ease_many(one(body), (P.BLEND, C.blend_min), checks=(closed_mesh(),))
    for hoop in P.HOOPS:
        body = combined(body, one(arch(*hoop) - side_profile(under(P.TIP_GAP), -FAR, FAR)))
    body = combined(body, spike(*P.HOOPS[P.SPIKE_ON][:2]))
    return one(body - rod_x(P.PIN_D / 2 + P.PLAY, -FAR, FAR, y, z))


def horn():
    return C.horn(P.LEVER_X[1])


def rod():
    return rod_x(P.PIN_D / 2, -P.HALF_W, P.HALF_W, *P.HINGE)


# ------------------------------------------------------------------------------------------------ stickers
def strip():
    x, s, long, wide = P.STRIP
    return one(on_face(bd.Pos(x, s) * bd.Rectangle(long, wide), 0, P.STICKER_T))


def label():
    """Name label; it is cut out where the lever dips into the panel."""
    x, s, long, wide = P.LABEL
    face = bd.Pos(x, s) * bd.RectangleRounded(long, wide, OVER) - rect(*P.SLOT_X, -FAR, (P.SLOT_Y[1] - P.PANEL_Y) / P.COS)
    return one(on_face(soften_plan(face, P.PEN_R), 0, P.STICKER_T))


def name():
    """The letters, read from the front."""
    x, s, *_ = P.LABEL
    text = bd.Text(P.NAME, P.NAME_H, font_style=bd.FontStyle.BOLD)
    text = bd.Sketch() + [soften_plan(letter, P.PEN_R) for letter in text.faces()]
    text = bd.Pos(*(-text.bounding_box().center())) * text
    return on_face(bd.Pos(x, s) * bd.Rot(0, 0, 180) * text, P.STICKER_T, P.STICKER_T)


def smiley():
    x, y, r = P.SMILEY
    return rod_z(r, P.LID_TOP, P.LID_TOP + P.STICKER_T, x, y)


def face():
    """Eyes and mouth of the smiley."""
    x, y, _ = P.SMILEY
    mouth = bd.offset(bd.CenterArc((0, 0), P.MOUTH_R, *P.MOUTH_ARC), P.MOUTH_T / 2, side=bd.Side.BOTH, closed=True)
    drawn = bd.Sketch() + [bd.Pos(*at) * bd.Ellipse(*P.EYE) for at in P.EYES] + bd.make_face(mouth.edges())
    top = P.LID_TOP + P.STICKER_T
    return bd.extrude(bd.Pos(x, y, top) * bd.Rot(0, 0, P.FACE_TURN) * drawn, P.STICKER_T)


PARTS = {f.__name__: f for f in (tub, lid, window, panel, skirt, hoops, rod, horn, strip, label, name, smiley, face)}
PARTS |= C.wheel_parts()
