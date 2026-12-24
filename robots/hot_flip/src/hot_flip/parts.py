"""Hot Flip's own parts: tub, inner lid, faceted shell, bent flipper panel with its slotted leg."""
import math

import build123d as bd

from robot.cad.bay import Box3, Face
from robot.cad.chassis import Chassis, Lid, MotorSeat, Plan, Post, Press, Rails, ServoSeat, Shell, Stop
from robot.cad.parts_lib import both, extrude_z, one, rect, rod_x, rod_z, side_profile, span
from robot.cad.rounding import UPRIGHT_R, along, at_mid, chains, closed_mesh, combined, ease_many, fillet_at, fills, inside_edges
from robot.cad.servo_lifter import FAR, EPS, INSERT_L, INSERT_R, M2_CLEAR, OVER, TOUCH, hanging_post

from . import params as P

C = P.CORE
UPRIGHT = UPRIGHT_R * C.blend     # radius of the upright inside corners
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
def facet_x(y):
    """Half width of the tub beside the shell's front facet, at the lid's height."""
    n, a = normal(SIDE), SIDE[0]
    room = P.SHELL_T + P.CLEAR + n.Y * (y - a.Y) + n.Z * (P.LID_TOP - a.Z)
    return a.X - room / n.X


def facet_y(x):
    """Where that facet passes a half width of x."""
    (x0, y0), (x1, y1) = ((facet_x(y), y) for y in (0, P.JOG_Y))
    return y0 + (x - x0) * (y1 - y0) / (x1 - x0)


def outline(front):
    """Plan inside the shell: beside the wheels, along the front facets, then between the rails to `front`."""
    return Plan(((P.TUB_HW, C.rear_y, 0), (P.TUB_HW, facet_y(P.TUB_HW), 0), (facet_x(P.JOG_Y), P.JOG_Y, 0), (P.TOE_HW, P.JOG_Y, UPRIGHT), (P.TOE_HW, front, 0)))


def motor_seat():
    x, back = P.MOTOR_X, Stop.behind(P.MOT, P.WALL, P.LID_Z - C.axle_z, P.FIT)
    ribs = tuple((a - P.SADDLE_IN, a - P.SADDLE_IN + P.SADDLE_T) for a in (x, C.well_x0))
    return MotorSeat("motor", P.MOT, x, 0, C.axle_z, ribs, P.WALL, C.snug, P.MOTOR_SLIP, back, slot_gap=P.SHAFT_ROOM - P.MOT.collar_r,
                     grip=P.MOT.height / 2 + P.CHEEK_UP, under=C.snug, way=0)


def chassis():
    """The bought parts in their places."""
    motor, pack = motor_seat(), P.PACK.at(*C.battery, C.deck + C.pad)
    gearbox = motor.body.with_coord(Face(0, -1), motor.x)
    ends, sides = (n * P.STOP_L / (size + 2 * C.snug) for n, size in zip((1, 2), pack.size))
    servo = ServoSeat("servo", P.LIFT_SERVO, C.servo_at, (P.WALL, P.WALL), P.LIFT_SERVO.body.size[2], C.snug, TOUCH, P.WALL)
    return Chassis(
        Shell(outline(P.TOE_Y), P.WALL, C.belly, C.deck, P.LID_Z, tuple(Post(x, y, P.POST_R[y < 0], square=True, min_gap=P.POST_GAP) for x, y in C.screws), corner_r=UPRIGHT, notch_r=UPRIGHT),
        Lid(outline(P.LID_FRONT), P.LID_Z, P.LID_TOP), (motor,),
        bays=(Rails("battery", pack, C.rib, C.pad + P.STOP_UP, C.snug, (ends, sides)), servo),
        presses=tuple(Press(name, body, C.rib, P.HOLD_L, P.FIT, 0) for name, body in (("battery", pack), ("servo", servo.body)))
        + tuple(Press("motor", half, P.MOTOR_HOLD, C.rib, P.FIT, 0) for half in (gearbox, gearbox.moved((-2 * gearbox.center[0], 0, 0)))))


CHASSIS = chassis()


def loaded(p):
    """Corners that a screw's clamping force loads, and those round the toe."""
    return p.Y > P.JOG_Y + C.wall + OVER or any(math.hypot(p.X - x, p.Y - y) < P.LOADED for x, y in C.screws)


def rounded(body):
    """The front cut back under the panel, then the loaded corners round at every height."""
    for room in (over_slope(P.UNDER_V), span(-FAR, FAR, P.TOE_Y - C.wall - EPS, FAR, P.TOE_Z, FAR)):
        body = combined(body, one(room), cut=True)
    return C.rounded(body, at_mid(loaded))


def rests():
    """Two bars that carry the foam under the pack, one under the middle of the servo."""
    (x, y), (xs, ys, _), (_, long, _) = C.battery, C.servo_at, P.PACK.size
    half = P.PACK.size[0] / 4
    return [span(x - half, x + half, cy - P.BAR_T / 2, cy + P.BAR_T / 2, C.belly, C.deck + C.pad - TOUCH) for cy in (y - long / 4, y + long / 4)] + [
        span(xs - half, xs + half, ys - P.BAR_T / 2, ys + P.BAR_T / 2, C.belly, CHASSIS.boxes()["servo"].lo[2] - TOUCH)]


def tub():
    body = CHASSIS.tub(rests(), [C.shank(x, y, FAR) for x, y in C.screws], finish=rounded)
    seat = [b.grown(TOUCH) for b in CHASSIS.bays[1].blocks(C.deck)]
    return C.rounded(body, along("Z", lambda p: any(b.contains(Box3(tuple(p), tuple(p))) for b in seat)))      # the servo's way out cut them sharp


# ------------------------------------------------------------------------------------------------ lid
def lid():
    openings = rect(*P.SLOT_X, P.SLOT_Y[1], FAR) + rect(P.LEVER_X[0] - OVER, P.SLOT_X[1], P.SLOT_Y[0], FAR)
    for way in P.WIRE_WAYS:
        openings += rect(*way)

    def finish(body):
        body = C.rounded(one(body - extrude_z(openings, 0, FAR)), at_mid(lambda p: p.Z < P.LID_TOP - C.fit))
        return C.rounded(body, at_mid(lambda p: abs(p.Z - P.LID_TOP) < C.fit))
    return CHASSIS.lid([C.board_tray() & span(-FAR, FAR, -FAR, FAR, P.LID_TOP - EPS, FAR)], [rod_z(M2_CLEAR / 2, 0, FAR, x, y) for x, y in C.screws], finish)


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
