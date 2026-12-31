"""Every made part of Mini E as a build123d solid in robot coordinates (the wheel in its own axle frame)."""
import build123d as bd

from robot.cad.chassis import Chassis, Clamp, Cradle, Lid, MotorSeat, Post, Press, Rails, Shell, Stop
from robot.cad.clamshell import BASE, BOSS_R, CLEAR_D, CLEAR_D3, LOAD_REACH, ROUND, TAP_R, d_wheel, insert_bore, screw_line, soften_near
from robot.cad.parts_lib import both, extrude_z, front_profile, rect, rod_along, span
from robot.cad.rounding import near, soften

from .params import *  # noqa: F401,F403


class SunkLid(Lid):
    """Lid whose lower edge is bevelled, and its seat rounded there."""

    def plate(self):
        plate = super().plate().solid()
        return plate.chamfer(ROUND, None, plate.edges().group_by(bd.Axis.Z)[0])

    def recess(self, top):
        seat = super().recess(top).solid()
        return seat.fillet(SEAT_R, seat.edges().group_by(bd.Axis.Z)[0])


def _seat():
    """Motor in a cradle: a long cheek on each side, three saddles, a post between the solder tabs."""
    back, face = DRIVE.x + MOT.tail, DRIVE.face_x
    saddles = tuple((x, x + SADDLE) for x in (back - RIB, (back + face - SADDLE) / 2, face - SADDLE))
    up = MOT.height / 2 + CRADLE_UP
    return MotorSeat("motor", MOT, DRIVE.x, AXLE_Y, 0, saddles, RIB, FIT, stop=Stop.behind(MOT, RIB, CRADLE_UP, 0), slot_gap=SHAFT_PLAY,
                     grip=up, walls=(back - RIB, face))


def _switch_posts():
    """Two posts carry the ends of the switch and grip them; its tags hang free between them."""
    (x0, y0, _), (x1, y1, _), up = SWITCH_BOX.lo, SWITCH_BOX.hi, LID_Z - SWITCH_BOX.lo[2]
    ends = tuple(Stop(s, (y1 - y0) / 2 + FIT + RIB, RIB, up, FIT) for s in (-1, 1))
    return Cradle("switch", SWITCH_BOX, ((x0 - FIT, x0 + RIB), (x1 - RIB, x1 + FIT)), RIB, up, FIT, stops=ends)


def _chassis():
    packs = {"battery": BATTERY_BOX, "receiver": ESC_BOX}
    front = tuple((x - BOSS_R, x + BOSS_R, FRONT_Y - SCREW_DEPTH, FRONT_Y) for x in (-SCREW_X, SCREW_X))
    return Chassis(
        Shell(room_plan(0), WALL, Z0, FLOOR_Z, Z1, tuple(Post(x, y, BOSS_R, square=True) for x, y in LID_SCREWS), front,
              corner_r=CORNER_R, notch_r=0),
        SunkLid(room_plan(WALL), LID_Z, Z1, LID_PLAY),
        motors=(_seat(),),
        bays=(*(Rails(n, b, FENCE_T, FENCE_UP, 2 * FIT, lap=FENCE_LAP) for n, b in packs.items()), _switch_posts()),
        presses=tuple(Press(n, b, PRESS_T, PRESS_L, FIT) for n, b in packs.items()),
        clamp=Clamp(0, CLAMP_HALF, over=SHAFT_PLAY))


CHASSIS = _chassis()
SCREW_LOADS = [p for x, y in LID_SCREWS for p in screw_line((x, y, Z1), (0, 0, -1))]
FRONT_LOADS = [p for x in (-SCREW_X, SCREW_X) for p in screw_line((x, FRONT_Y - WALL, SCREW_Z), (0, -1, 0))]


def _outline():
    """Plan of the box: straight sides and front, bowed rear."""
    a, b, c, d = (HALF_W, FRONT_Y), (HALF_W, SIDE_REAR_Y), (-HALF_W, SIDE_REAR_Y), (-HALF_W, FRONT_Y)
    face = bd.make_face([bd.Line(a, b), bd.ThreePointArc(b, (0, REAR_Y), c), bd.Line(c, d), bd.Line(d, a)])
    return bd.Sketch() + bd.fillet(face.vertices().filter_by(lambda v: v.Y < 0), CORNER_REAR)


def _bevel():
    """What the long bevels take off both sides of the top."""
    tri = [(HALF_W + 1, Z1 + 1), (HALF_W - EDGE_X - EDGE_X / EDGE_Z, Z1 + 1), (HALF_W + 1, Z1 - EDGE_Z - EDGE_Z / EDGE_X)]
    return both(front_profile(tri, REAR_Y - 1, FACE_Y + 1))


def _outside():
    """The box with its bevels and the two wheel wells, open above and below. The wall outside a wheel stops where the bevel
    would thin it to a knife edge."""
    y0, y1 = AXLE_Y - WELL_HY, AXLE_Y + WELL_HY
    well = rect(WELL_X0, WELL_X1, y0, y1)
    well = extrude_z(bd.fillet(well.vertices(), CORNER_R), Z0 - 1, Z1 + 1)
    low = span(WELL_X1 - 1, HALF_W + 1, y0, y1, Z1 - (EDGE_X - OUT_WALL + KEEP_T) * EDGE_Z / EDGE_X, Z1 + 1)
    return extrude_z(_outline(), Z0, Z1) - [both(well), both(low), _bevel()]


def tub():
    bores = [insert_bore((x, y, LID_Z), (0, 0, -1)) for x, y in LID_SCREWS]
    bores += [insert_bore((x, FRONT_Y, SCREW_Z), (0, -1, 0), SCREW_DEPTH - BORE_WALL, TAP_R) for x in (-SCREW_X, SCREW_X)]
    return CHASSIS.tub(cuts=bores, block=_outside(), finish=lambda t: soften(t, ROUND, near(SCREW_LOADS + FRONT_LOADS, LOAD_REACH)))


def lid():
    seat, (x0, x1, y0, y1), (x, y) = CHASSIS.motors[0], SWITCH_SLOT, SWITCH_AT
    half = seat.slot_half - LID_PLAY
    root = both(span(DRIVE.face_x - LID_PLAY - TONGUE_T, WELL_X0 - FIT, AXLE_Y - half, AXLE_Y + half, LID_Z, Z1))    # of the slot tongues
    cuts = [span(x + x0, x + x1, y + y0, y + y1, LID_Z - 1, Z1 + 1)]
    cuts += [rod_along((*at, LID_Z - 1), (0, 0, 1), CLEAR_D / 2, LID_T + 2) for at in LID_SCREWS]
    return CHASSIS.lid([root], cuts, finish=lambda b: soften_near(b, SCREW_LOADS))


def _beyond(at, normal, size=300.0):
    """The half space in front of the plane through `at`."""
    return bd.Plane(origin=at, z_dir=normal) * bd.Box(size, size, size, align=BASE)


def _skirt():
    """Skirt and the two corners folded back from it: their outer skin, minus the same skin moved in by the sheet thickness."""
    k, g, f = bd.Vector(HALF_W, FACE_Y, BEND_Z), bd.Vector(TIP_X, *TIP), bd.Vector(*EAR)
    down = (bd.Vector(0, *TIP) - bd.Vector(0, FACE_Y, BEND_Z)).normalized()
    up = bd.Vector(1, 0, 0).cross(down)                        # outward normals: of the skirt ...
    ear = (g - k).cross(f - k).normalized()                    # ... and of the right corner
    ear = ear if ear.X > 0 else ear * -1
    root = k + down * BEND_RUN

    room = span(-SHEET_ROOM, SHEET_ROOM, 0, SHEET_ROOM, -SHEET_ROOM, Z1)
    folds = [(g - k).normalized(), bd.Vector(k.X - g.X, g.Y - k.Y, g.Z - k.Z).normalized()]

    def along(edge, fold):
        return edge.tangent_at(0.5).cross(fold).length < SAME_LINE

    def behind(depth):
        body = room - _beyond(k - up * depth, up)
        body = (body - both(_beyond(k - ear * depth, ear))).solid()
        creases = [e for e in body.edges() if any(along(e, f) for f in folds)]
        return body.fillet(BEND_R + PLATE_T - depth, creases)

    sheet = behind(0) - behind(PLATE_T)
    sheet -= _beyond(root, down * -1) + _beyond(g, down)       # upper end and floor edge
    for a, b, inside in ((f, g, k), (k, f, g)):                # the two free edges of a corner
        out = ear.cross(b - a).normalized()
        sheet -= both(_beyond(a, out if out.dot(inside - a) < 0 else out * -1))
    return sheet


def _bumper():
    """Upright band with the bend below it, straight across the front."""
    down = (bd.Vector(0, *TIP) - bd.Vector(0, FACE_Y, BEND_Z)).normalized()
    end = bd.Vector(0, FACE_Y, BEND_Z) + down * (2 * BEND_RUN)
    line = bd.Plane.YZ * bd.FilletPolyline((FACE_Y, Z1), (FACE_Y, BEND_Z), (end.Y, end.Z), radius=BEND_R)
    faces = [bd.make_face(bd.offset(line, PLATE_T, side=s)) for s in (bd.Side.LEFT, bd.Side.RIGHT)]
    band = bd.Pos(-HALF_W, 0, 0) * bd.extrude(min(faces, key=lambda q: q.center().Y), 2 * HALF_W, dir=(1, 0, 0))
    return band - both(span(HALF_W - RELIEF, HALF_W + 1, FRONT_Y - 9, end.Y + 9, 2 * Z0, BEND_Z + BEND_R + PLATE_T))


def front_plate():
    plate = _bumper() + _skirt() - _bevel()
    for x in (-SCREW_X, SCREW_X):
        plate -= rod_along((x, FRONT_Y - 1, SCREW_Z), (0, 1, 0), CLEAR_D3 / 2, PLATE_T + 2)
    return plate


def name():
    """The robot's name, letters cut from black film on the bumper, read from the front."""
    text = bd.Text(NAME, NAME_H, font_style=bd.FontStyle.BOLD)
    text = bd.Sketch() + [bd.fillet(letter.vertices(), PEN_R) for letter in text.faces()]
    text = bd.Pos(*(-text.bounding_box().center())) * text
    return bd.extrude(bd.Plane(origin=(0, FACE_Y, NAME_Z), x_dir=(-1, 0, 0), z_dir=(0, 1, 0)) * text, FILM_T)


PARTS = {"name": name, "tub": tub, "lid": lid, "front_plate": front_plate, "wheel": lambda: d_wheel(DRIVE, WHEEL_X, WHEEL_R, WHEEL_W)}
