"""Every made part of Mini E as a build123d solid in robot coordinates (the wheel in its own axle frame)."""
import build123d as bd

from robot.cad.clamshell import BASE, CLEAR_D3, Clamshell, d_wheel, poly
from robot.cad.parts_lib import both, front_profile, rect, rod_along, span

from .params import *  # noqa: F401,F403


def _outline():
    """Plan of the box: straight sides and front, bowed rear."""
    a, b, c, d = (HALF_W, FRONT_Y), (HALF_W, SIDE_REAR_Y), (-HALF_W, SIDE_REAR_Y), (-HALF_W, FRONT_Y)
    face = bd.make_face([bd.Line(a, b), bd.ThreePointArc(b, (0, REAR_Y), c), bd.Line(c, d), bd.Line(d, a)])
    return (bd.Sketch() + bd.fillet(face.vertices().filter_by(lambda v: v.Y < 0), CORNER_REAR)).faces()[0]


def _wells(grow=0.0):
    r = rect(WELL_X0 - grow, WELL_X1 + (HALF_W if grow else 0), AXLE_Y - WELL_HY - grow, AXLE_Y + WELL_HY + grow)
    return r + bd.mirror(r, bd.Plane.YZ)


def shell():
    outline = _outline()
    bay = (bd.offset(outline, -WALL) & rect(-BAY_X, BAY_X, REAR_Y, FRONT_Y)) - _wells(WALL)
    bay = bay.faces()[0]
    return Clamshell(outer=outline, bay=bd.Sketch() + bd.fillet(bay.vertices(), CORNER_R), z0=Z0, z1=Z1, motors=MOTORS,
                     battery=BATTERY, esc=ESC, switch=SWITCH, lid_screws=LID_SCREWS,
                     front_screws=[(-SCREW_X, SCREW_Z), (SCREW_X, SCREW_Z)], front_y=FRONT_Y,
                     front_tapped=True, front_depth=SCREW_DEPTH)


def _bevel():
    """What the long bevels take off both sides of the top."""
    tri = [(HALF_W + 1, Z1 + 1), (HALF_W - EDGE_X - EDGE_X / EDGE_Z, Z1 + 1), (HALF_W + 1, Z1 - EDGE_Z - EDGE_Z / EDGE_X)]
    return both(front_profile(tri, REAR_Y - 1, FACE_Y + 1))


def _window_top():
    """The wall outside a wheel stops where the bevel would thin it to a knife edge."""
    z = Z1 - (EDGE_X - OUT_WALL + KEEP_T) * EDGE_Z / EDGE_X
    return both(span(WELL_X1 - 1, HALF_W + 1, AXLE_Y - WELL_HY, AXLE_Y + WELL_HY, z, Z1 + 1))


def tub():
    well = bd.extrude(bd.Pos(0, 0, Z0 - 1) * bd.Sketch() + bd.fillet(_wells().vertices(), CORNER_R), Z1 - Z0 + 2, dir=(0, 0, 1))
    return shell().tub(cut=[bd.Pos(0, 0, Z0 - 1) * well, _bevel(), _window_top()])


def lid():
    return shell().lid()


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


PARTS = {"name": name, "tub": tub, "lid": lid, "front_plate": front_plate, "wheel": lambda: d_wheel(MOTORS[0], WHEEL_X, WHEEL_R, WHEEL_W)}
