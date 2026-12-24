"""[tub2] Deck lightening pockets (cut from below, SKIN left): the diagonal ribs from the centre through the column centres bound the two
X pockets and two side pockets (R = wall at every rib corner); rear boxes sit between the stop walls. Right-hand pockets are mirrored."""
from math import hypot, sqrt
from build123d import Align, BuildSketch, Circle, Cylinder, Locations, Mode, Pos, Polygon, Rectangle, fillet
from .tub2_params import (INS_AXIS, POCKET_X, SIDE_X, CENTRE_Y, DIAG_K, RIB_OFF, FRONT_RIB, STOP_GAP, POCKET_SKIN, CENTRE_Y0, REAR_R, SKIN,
                          CH_WALL, CH_IN_X, COL_R, DECK, PAD_Z0, OVER, WALL_IN_FRONT, WALL_IN_REAR, STOP_BACK_Y, STOP_FRONT_Y, SA_X0, BOSS_AT_REAR, LAYOUT)
from .tub2_util import box_xy, concave_filler, fit_radius, prism, mirrored


def _cut(sk, below=SKIN):
    return prism(sk, DECK - below, DECK + SKIN)


def _rounded(pts, tips, small=()):
    """Polygon through pts with R = wall at the vertices listed in `tips`, sharp elsewhere. A corner whose rib or wall edges are too
    short for the full wall radius (a thicker wall squeezes the pocket) takes the largest round that fits."""
    near = lambda x, y: min(range(len(pts)), key=lambda i: abs(pts[i][0] - x) + abs(pts[i][1] - y))
    small = {near(x, y) for x, y in small}                    # corners rounded R = skin instead of the wall
    tips = [near(x, y) for x, y in tips]
    with BuildSketch() as sk:
        Polygon(*pts, align=None)
        for i in tips:
            r = fit_radius(pts, i, SKIN if i in small else CH_WALL, [j for j in tips if j != i])
            fillet([v for v in sk.vertices() if abs(v.X - pts[i][0]) + abs(v.Y - pts[i][1]) < SKIN / 10], r)
    return sk


def _front_ribbed(up, x, top):
    """The up pocket as the reference draws it: it runs on to the front wall, the wall-radius rounds on the rib diagonals (cut A) and the
    R = skin rounds of the two front corners (cut B) are separate sketch fillets whose arcs cross (their tangent lengths overlap on the
    short side edge), and the FRONT_RIB stays over the corners: the cutter ends at y = top."""
    front = [up[2], up[3]]
    cutter = _cut(_rounded(up, [up[0], up[1], up[-1]]), 0) & _cut(_rounded(up, front, front), 0)
    return cutter & box_xy(-x - 1, x + 1, top - 100, top, DECK - 1, DECK + SKIN + 1)


def _rear_ribbed(lo, x, k, face):
    """The rear X pocket with its corners as the reference draws them: R = skin at the two stop-wall corners, then R = wall tangent to the rib edge
    and ending where the skin round starts (its full tangent length does not fit the short side edge). None where even the skin round does not fit."""
    corner_y, end_y = lo[1][1], face + SKIN                  # rib edge meets the side; the skin round starts
    if corner_y - end_y < OVER:
        return None
    n = hypot(1, k)
    h = (corner_y - end_y) / n                               # the end point lies this far under the rib edge
    if h >= CH_WALL:
        return None
    s = sqrt(CH_WALL ** 2 - (CH_WALL - h) ** 2)              # and the round starts this far back along it
    ux, uy = 1 / n, -k / n                                   # along the rib edge, outward; (uy, -ux) points into the pocket
    qx, qy = x - h * uy, end_y + h * ux                      # foot of the end point on the rib edge
    tx, ty = qx - s * ux, qy - s * uy
    with BuildSketch() as nib:
        Polygon((tx, ty), (x, corner_y), (x, end_y), align=None)
        with Locations((tx + CH_WALL * uy, ty - CH_WALL * ux)):
            Circle(CH_WALL, mode=Mode.SUBTRACT)
    bottom = [(x, face), (-x, face)]
    return _cut(_rounded(lo, [lo[0], *bottom], bottom), 0) - mirrored(_cut(nib, 0))


def x_pockets():
    """Front pocket above the front rib, rear pocket below the rear rib; both pointed on the axis."""
    x, k, top = POCKET_X, DIAG_K, WALL_IN_FRONT - FRONT_RIB
    a_up, a_lo = CENTRE_Y + RIB_OFF, CENTRE_Y - RIB_OFF
    wall = top + FRONT_RIB                       # the reference pocket runs on to the front wall, R = skin at its two front corners, and the rib stands over them
    up = [(0, a_up), (x, a_up + k * x), (x, wall), (-x, wall), (-x, a_up + k * x)]
    face = STOP_FRONT_Y
    lo = [(0, a_lo), (x, a_lo - k * x), (x, face), (SA_X0, face), (SA_X0, face - STOP_GAP), (-SA_X0, face - STOP_GAP), (-SA_X0, face), (-x, face), (-x, a_lo - k * x)]
    if "motor" not in LAYOUT:                   # no stop wall: the pocket's front edge would sit flush with the corner blocks' front faces (a hairline in the deck underside); keep it a gap short, across the whole width
        lo = [(0, a_lo), (x, a_lo - k * x), (x, face - STOP_GAP), (-x, face - STOP_GAP), (-x, a_lo - k * x)]
    tips = lambda p: [p[0], p[1], p[-1]]
    if face >= a_lo - k * x:                    # the stop wall stands forward of the rib's lower edge at the pocket's side (drive axle moved forward): no room for the rear X pocket
        return [_front_ribbed(up, x, top)]
    rear = _rear_ribbed(lo, x, k, face) if "motor" in LAYOUT else None
    return [_front_ribbed(up, x, top), rear or _cut(_rounded(lo, tips(lo)), 0)]


def side_pocket():
    """Triangle between the two rib edges (front rib's lower edge, rear rib's upper edge) out to SIDE_X; tip where they cross."""
    k, x = DIAG_K, SIDE_X
    up_y = lambda u: CENTRE_Y - RIB_OFF + k * u
    lo_y = lambda u: CENTRE_Y + RIB_OFF - k * u
    tip = RIB_OFF / k
    pts = [(tip, up_y(tip)), (x, up_y(x)), (x, lo_y(x))]
    return _cut(_rounded(pts, pts))


def _rear_layout():
    """Right-hand rear boxes: x0 (first box start), w (box width), y0 / y1 (rear / front edge). The two boxes share the width between the
    centre box and the side wall, split by one wall thickness."""
    x0, x1 = COL_R + SKIN, CH_IN_X - SKIN
    return x0, (x1 - x0 - CH_WALL) / 2, WALL_IN_REAR + POCKET_SKIN, STOP_BACK_Y - POCKET_SKIN


def rear_pad():
    """Boss-Extrude10 + Fillet20: the deck is half a skin thicker behind the stop wall, from the web's outer skin out to the side wall. R = skin on
    the pad's free front corner (convex) and in the concave corner where its web side meets the rear wall."""
    x0, w, _, _ = _rear_layout()
    xp, z0, z1 = x0 + w + SKIN, PAD_Z0, DECK + OVER
    with BuildSketch() as sk:
        with Locations((xp, WALL_IN_REAR - OVER)):
            Rectangle(CH_IN_X + OVER - xp, STOP_BACK_Y - WALL_IN_REAR + OVER, align=(Align.MIN, Align.MIN))
        fillet([v for v in sk.vertices() if abs(v.X - xp) < OVER and abs(v.Y - STOP_BACK_Y) < OVER], SKIN)
    return [prism(g, z0, z1) for g in (sk, concave_filler((xp, WALL_IN_REAR), (-1, 1), SKIN))]


def rear_pockets():
    """Rear boxes cut through the deck and its pad (one skin deep below the pad, so they start at the pad underside); the centre box is as wide as the boss."""
    x0, w, y0, y1 = _rear_layout()
    with BuildSketch() as sk:
        for x in (x0, x0 + w + CH_WALL):
            with Locations((x, y0)):
                Rectangle(w, y1 - y0, align=(Align.MIN, Align.MIN))
        fillet(sk.vertices(), REAR_R)
    with BuildSketch() as ck:
        with Locations((0, CENTRE_Y0)):
            Rectangle(2 * COL_R, y1 - CENTRE_Y0, align=(Align.CENTER, Align.MIN))
        fillet(ck.vertices(), REAR_R)
        for bx, by in INS_AXIS:                        # the boss collar (column + one skin) stands in the deck: the pocket wraps round it
            with Locations((bx, by)):
                Circle(COL_R + SKIN, mode=Mode.SUBTRACT)
    return _cut(sk), _cut(ck)


def deck_pockets():
    rear, centre = rear_pockets()
    xp = x_pockets()
    if not BOSS_AT_REAR:                           # the boss stands in front of the gearmotor, under the X pockets: they wrap round its collar
        collars = [Pos(bx, by, DECK - 2 * SKIN) * Cylinder(COL_R + SKIN, 4 * SKIN + CH_WALL, align=(Align.CENTER, Align.CENTER, Align.MIN)) for bx, by in INS_AXIS]
        xp = [p - c for p in xp for c in collars[:1]]
    return xp + [centre] + [mirrored(h) for h in (side_pocket(), rear)]
