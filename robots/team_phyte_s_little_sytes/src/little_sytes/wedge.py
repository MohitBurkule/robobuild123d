"""The black print: sloped plate, curled front wall with its V top, flat deck and switch seat."""

from math import cos, sin

from build123d import Align, Axis, Box, Cylinder, Location, Plane, Polyline, Pos, extrude, fillet, make_face, mirror

from . import chassis as ch, params as P

FAR = 200.0
BUMP_R = 2.5  # corners of the switch bump, both ends
PLATE = Plane(origin=(0, P.AXLE_TO_LIP, P.LIP_EDGE), x_dir=(0, -cos(P.A), sin(P.A)), z_dir=(-1, 0, 0))


def _side(pts, width=P.WIDTH, at=0.0):
    """Extrude an (s, h) outline drawn on the plate's side view across `width`."""
    return extrude(PLATE.offset(-at) * make_face(Polyline(*pts, close=True)), width / 2, both=True)


def _scoop():
    """Plate and wall as one bent strip, with the photo's fillet in the corner."""
    w0, w1 = P.WALL_S, P.WALL_S + P.WALL_T
    strip = _side([(0, 0), (w0, 0), (w0, P.EAR_H), (w1, P.EAR_H), (w1, -P.PLATE_T), (-P.PLATE_T, -P.PLATE_T)])
    corner = strip.edges().filter_by(Axis.X).sort_by_distance(PLATE.from_local_coords((w0, 0, 0)))[0]
    return fillet(corner, P.SCOOP_R)


def _toe():
    """Thick front of the plate: flat on the floor at the lip, then TOE_T thick until it rests on the guard noses."""
    top = -P.PLATE_T / 2
    return _side([(0, top), (0, -P.TOE_T), (P.TOE_S, -P.TOE_T), (P.TOE_S, top)])


def _v_cut():
    """Everything above the straight lines from the deck's front edge at the middle up to the two ear tips."""
    low = (P.DECK_Z - P.on_plate(P.WALL_S)[1]) / cos(P.A)
    face = Plane(origin=PLATE.from_local_coords((P.WALL_S, 0, 0)), x_dir=(1, 0, 0), z_dir=PLATE.x_dir)
    s = 1 if face.y_dir.Z > 0 else -1
    tri = Polyline((-P.HALF, s * P.EAR_H), (0, s * low), (P.HALF, s * P.EAR_H), (P.HALF, s * FAR), (-P.HALF, s * FAR), close=True)
    return extrude(face * make_face(tri), P.WALL_S - 1, both=True)


def _deck():
    front = P.on_plate(P.WALL_S)[0] + P.WALL_T
    top = (Align.CENTER, Align.MIN, Align.MAX)
    deck = Pos(0, P.DECK_REAR, P.DECK_Z) * Box(P.DECK_W, front - P.DECK_REAR, P.DECK_T, align=top)
    x0, x1 = P.BUMP_X
    deck += Pos((x0 + x1) / 2, P.BUMP_REAR, P.DECK_Z) * Box(x1 - x0, P.DECK_REAR - P.BUMP_REAR + 1, P.DECK_T, align=top)
    corners = deck.edges().filter_by(Axis.Z)
    deck = fillet(corners.group_by(Axis.Y)[0] + corners.group_by(Axis.Y)[1], BUMP_R)
    return deck - _side([(-FAR, -FAR), (P.WALL_S, -FAR), (P.WALL_S, FAR), (-FAR, FAR)])


def _tabs():
    """Flat tabs, level with the floor, so the wedge hooks in by sliding straight back."""
    x1 = P.GUARD_IN - P.FIT
    size = (P.TAB_W, P.TAB_L + P.WALL_T, P.TAB_T)
    tab = Pos(x1 - P.TAB_W / 2, P.TAB_Y0, P.TAB_TOP) * Box(*size, align=(Align.CENTER, Align.MIN, Align.MAX))
    return tab + mirror(tab, Plane.YZ)


FOOT_W, FOOT_L, FOOT_GAP = 16.0, 5.0, 0.15


def skirt_bottom():
    return ch.BAT_TOP + FOOT_GAP


def _skirt():
    """Skirt under the deck's rear edge, with a foot that keeps the battery down when the robot is upside down."""
    z0 = skirt_bottom()
    corner = (Align.CENTER, Align.MIN, Align.MIN)
    wall = Box(2 * P.SKIRT_HALF, P.SKIRT_T, P.DECK_Z - P.DECK_T - z0 + P.FIT, align=corner)
    return Pos(0, P.DECK_REAR, z0) * (wall + Box(FOOT_W, FOOT_L, P.SKIRT_T, align=corner))


SW_BODY, SW_EAR_L = (10.6, 5.8), 20.0
SW_EAR_X, SW_EAR_TOP, SW_EAR_T = 7.5, 2.25, 0.5  # catalogue switch: ear holes, ear top and thickness
SW_BOX_WALL, SW_BOX_L = 2.8, 6.0  # printed collar under the deck that holds the switch and its screws
COLLAR_R = 3.0
SLOT_R, SLOT_FIT = 1.05, 0.35  # rounded corners, so the slot is a little wider than the switch


def switch_at():
    """Catalogue origin of the switch: its ears lie on the deck."""
    return P.SWITCH_X, P.SWITCH_Y, P.DECK_Z + SW_EAR_T - SW_EAR_TOP


def switch_screws():
    """Name -> bearing point of each switch screw (top of the switch ear)."""
    return {n: (P.SWITCH_X + s * SW_EAR_X, P.SWITCH_Y, P.DECK_Z + SW_EAR_T) for n, s in (("sw_r", 1), ("sw_l", -1))}


def _switch_seat(deck):
    """Collar under the deck for the ear screws, and the slot the switch body drops through."""
    at = Pos(P.SWITCH_X, P.SWITCH_Y, P.DECK_Z)
    down = (Align.CENTER, Align.CENTER, Align.MAX)
    f = 2 * SLOT_FIT

    def rounded(x, y, z, r=SLOT_R):
        b = at * Box(x, y, z, align=down)
        return fillet(b.edges().filter_by(Axis.Z), r)
    ly = SW_BODY[1] + f
    deck += rounded(SW_EAR_L, SW_BODY[1] + SW_BOX_WALL, SW_BOX_L, COLLAR_R)

    def root(e):
        c = e.center()
        inside = abs(c.X - P.SWITCH_X) < SW_EAR_L / 2 + P.FIT and abs(c.Y - P.SWITCH_Y) < SW_BODY[1]
        return inside and abs(c.Z - (P.DECK_Z - P.DECK_T)) < P.FIT
    deck = fillet(deck.edges().filter_by(root), P.FILLET)
    return deck - rounded(SW_BODY[0] + f, ly, FAR)


PRINT_POSE = Location((0, P.AXLE_TO_LIP, P.LIP_EDGE), (-P.SLOPE, 0, 0))  # part frame: plate level, thick toe on the bed, support under the rest


def wedge():
    body = _scoop() - _v_cut() + _toe() + _switch_seat(_deck()) + _tabs() + _skirt()
    body -= Pos(0, 0, P.LIP_GAP) * Box(FAR, FAR, FAR, align=(Align.CENTER, Align.CENTER, Align.MAX))
    return body
