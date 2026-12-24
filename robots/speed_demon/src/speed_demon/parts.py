"""Speed Demon's made parts in world coordinates at rest; hubs and tyres in the frame of their own axle."""
import math
from functools import partial

import build123d as bd

from robot.cad import rounding

from . import decals as D
from . import params as P

soften = partial(rounding.soften, refind=True)

MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
UP, DOWN = (0, 0, 1), (0, 0, -1)
SIDES = (1, -1)


# ------------------------------------------------------------------------------------------------------- helpers
def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def prism(yz, x0, x1):
    """Solid between x0 and x1 with the given (y, z) outline."""
    outline = bd.make_face(bd.Polyline(*[(0, y, z) for y, z in yz], close=True))
    return bd.Pos(x0, 0, 0) * bd.extrude(outline, amount=x1 - x0, dir=(1, 0, 0))


def rod(at, direction, r, length, back=0.0):
    d = bd.Vector(*direction)
    return bd.Plane(origin=bd.Vector(*at) - d * back, z_dir=d) * bd.Cylinder(r, length + back, align=MIN)


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return rod((min(x0, x1), y, z), (1, 0, 0), r, abs(x1 - x0))


def flip(part):
    return bd.mirror(part, bd.Plane.YZ)


def both(part):
    return part + flip(part)


def one(part):
    solids = part.solids()
    assert len(solids) == 1, f"expected one solid, got {[round(s.volume, 2) for s in solids]}"
    return solids[0]


def insert_bore(at, direction):
    """Blind bore for a heat-set insert, its end rounded so that it is no notch."""
    bore = bd.Cylinder(P.BORE_D / 2, P.INSERT_L + P.ROOM + 1, align=MIN)
    bore = bd.fillet(bore.edges().sort_by(bd.Axis.Z)[-1], P.FIL)
    return bd.Plane(origin=at, z_dir=direction) * bd.Pos(0, 0, -1) * bore


def csk(at, direction, depth):
    """M2 clearance hole with a flush countersink at `at`."""
    r0, r1, over = P.CSK_SEAT_D / 2, P.M2_CLEAR / 2, P.FUSE
    cone = bd.Plane(origin=at, z_dir=direction) * bd.Pos(0, 0, -over) * bd.Cone(r0 + over, r1, r0 - r1 + over, align=MIN)
    return rod(at, direction, r1, depth, back=1) + cone


# ------------------------------------------------------------------------------------------------- screw positions
FACE_IN = (0.0, *P.N_DIR)


def face_screws(n=0.0):
    """Points n behind the front of the face plate, on the axes of its three screws."""
    y, z = P.face(P.FACE_SCREW_S * P.FACE_L, n)
    return [(x, y, z) for x in (P.FACE_SCREW_X, 0.0, -P.FACE_SCREW_X)]


def guard_screws():
    return [P.MID_SCREW, P.NOSE_SCREW]


def posts():
    return [(s * P.POST_X, P.POST_Y) for s in SIDES]


# ------------------------------------------------------------------------------------------------------------- tub
def shell_outline(d=0.0):
    """(y, z) section of the printed box, shrunk by d: roof, step under the cover's lip, shelf, slope behind the face plate."""
    n = P.FACE_T + d
    lean = d * math.tan(math.radians(P.FACE_DEG / 2))
    top, shelf, k = P.TOP_Z - d, P.SHELF_Z - d, P.S_DIR[0] / -P.S_DIR[1]
    lip = P.LIP_Y - lean
    nose = P.NOSE_Y - d
    zn = P.face(0, n)[1] + (nose - P.face(0, n)[0]) * P.S_DIR[1] / P.S_DIR[0]
    return [(P.BODY_Y0 + d, P.BELLY + d), (nose, P.BELLY + d), (nose, zn), (P.back_y(shelf, n), shelf),
            (lip + (top - shelf) * k, shelf), (lip, top), (P.BODY_Y0 + d, top)]


def slope_z(y):
    """Height of the inner face of the front slope at y."""
    y0, z0 = P.face(0, P.FACE_T + P.WALL)
    return z0 + (y - y0) * P.S_DIR[1] / P.S_DIR[0]


def mid_block():
    """White block between the right wheels: carries the guard's middle screw, open pocket on top."""
    y0, y1 = P.MID_Y - P.MID_W / 2, P.MID_Y + P.MID_W / 2
    b = box(P.BODY_X - P.FUSE, P.BLOCK_X, y0, y1, P.BELLY, P.MID_TOP)
    w, deep = 2 * P.FIL, P.INSERT_L + P.ROOM + P.WALL
    pocket = box(P.BODY_X + P.WALL, P.BLOCK_X - deep, y0 + P.WALL, y1 - P.WALL, P.FLOOR_Z + w, P.TALL)
    return b, pocket


def corner_block():
    """White block ahead of the front wheel, its face on the back of the face plate."""
    return prism([(P.CORNER_Y0, P.BELLY), (P.NOSE_Y, P.BELLY), (P.NOSE_Y, shell_outline()[2][1]),
                  (P.back_y(P.NOSE_TOP), P.NOSE_TOP), (P.CORNER_Y0, P.NOSE_TOP)], P.BODY_X - P.FUSE, P.BLOCK_X)


def screw_land():
    """Bar behind the slope that takes the three face plate inserts."""
    s, r, w = P.FACE_SCREW_S * P.FACE_L, P.R_BOSS, P.FACE_SCREW_X + P.R_BOSS
    deep = P.FACE_T + P.INSERT_L + P.ROOM + P.WALL
    return prism([P.face(s - r, P.FACE_T), P.face(s + r, P.FACE_T), P.face(s + r, deep), P.face(s - r, deep)], -w, w)


def cover_boss(x, y):
    """Boss under the roof at a cover screw, on a 45 degree bracket where no motor is in the way."""
    r, wall = P.R_BOSS, P.IN_X + P.FUSE
    low = P.SHELF_Z - P.WALL
    front = P.LIP_Y - P.ROOF_R if y + r > P.LIP_Y - P.WALL else y + r       # runs into the roof's step
    b = box(x - r, wall, y - r, front, low, P.TOP_Z)
    if any(abs(y - wy) < P.GB_W2 + r for wy in P.WHEEL_Y.values()):
        return b
    side = bd.make_face(bd.Polyline((x - r, y - r, low), (wall, y - r, low), (wall, y - r, low - (wall - x + r)), close=True))
    return b + bd.extrude(side, amount=2 * r, dir=(0, 1, 0))


def battery_stop():
    """Full-height buttress on the left wall at the battery's end, its sides leaning so far out that they form no notch."""
    tip, half = P.CR_X, P.STUB / 2
    foot = half + (P.IN_X - tip) * P.UNNOTCH
    plan = bd.make_face(bd.Polyline((-tip, P.BAY_Y - half), (-tip, P.BAY_Y + half), (-P.IN_X, P.BAY_Y + foot), (-P.IN_X - P.FUSE, P.BAY_Y + foot),
                                    (-P.IN_X - P.FUSE, P.BAY_Y - foot), (-P.IN_X, P.BAY_Y - foot), close=True))
    return bd.Pos(0, 0, P.FLOOR_Z - P.FUSE) * bd.extrude(plan, amount=P.TOP_Z - P.FLOOR_Z + P.FUSE)


def tub():
    half = P.BODY_X
    t = prism(shell_outline(), -half, half)
    t = t.fillet(P.ROOF_R, [e for e in t.edges().filter_by(bd.Axis.X) if abs(e.center().Y - P.LIP_Y) + abs(e.center().Z - P.TOP_Z) < P.FIT])
    step, ceiling = P.LIP_Y - P.WALL, P.SHELF_Z - P.WALL
    t -= prism([(P.BODY_Y0 + P.WALL, P.FLOOR_Z), (P.TOE_IN, P.FLOOR_Z), (P.TOE_IN, slope_z(P.TOE_IN)), (P.back_y(ceiling, P.FACE_T + P.WALL), ceiling),
                (step, ceiling), (step, P.TALL), (P.BODY_Y0 + P.WALL, P.TALL)], -P.IN_X, P.IN_X)
    block, pocket = mid_block()
    t += both(block + corner_block()) + screw_land()
    t -= both(pocket)
    for x, y in P.COVER_SCREWS:
        t += both(cover_boss(x, y))
    t = soften(bd.Part(t.solids()) if not isinstance(t, bd.Part) else t, P.FIL)
    t += battery_stop()
    for x, y in P.COVER_SCREWS:
        t -= both(insert_bore((x, y, P.TOP_Z), DOWN))
    for at in face_screws(P.FACE_T):
        t -= insert_bore(at, FACE_IN)
    for y, z in guard_screws():
        t -= both(insert_bore((P.BLOCK_X, y, z), (-1, 0, 0)))
    for x, y in posts():
        t -= csk((x, y, P.BELLY), UP, P.TALL / 4)
    for y in P.WHEEL_Y.values():
        t -= both(motor_holes(y))
    return one(t)


def motor_holes(y):
    """Shaft bush hole and the two countersunk M1.6 face screws in the right wall."""
    a, b, d = P.IN_X - 1, P.BODY_X + 1, P.M16_CSK_DEPTH
    h = rod_x(P.BUSH_R + 2 * P.FIT, a, b, y, P.AXLE_Z)
    for v in SIDES:
        at = y + v * P.FACE_SCREW
        h += rod_x(P.M16_CLEAR / 2, a, b, at, P.AXLE_Z)
        h += bd.Plane(origin=(P.BODY_X, at, P.AXLE_Z), z_dir=(-1, 0, 0)) * bd.Cone(P.M16_CSK_D / 2, P.M16_CSK_D / 2 - d, d, align=MIN)
    return h


# --------------------------------------------------------------------------------------------------------- sheets
def cover():
    """Clear top sheet with a lip folded down towards the face plate, and the window over the power link."""
    t, a = P.COVER_T, math.radians(P.FACE_DEG)
    ri, ro = t, 2 * t
    y1, z0 = P.LIP_Y - ri * math.tan(a / 2), P.TOP_Z
    flat = box(-P.BODY_X, P.BODY_X, P.BODY_Y0, y1, z0, z0 + t)
    centre = (y1, z0 - ri)
    sweep = prism([centre, (centre[0], centre[1] + P.TALL), (centre[0] + P.TALL * math.sin(a), centre[1] + P.TALL),
                   (centre[0] + P.TALL * math.sin(a), centre[1] + P.TALL * math.cos(a))], -P.BODY_X, P.BODY_X)
    bend = (rod_x(ro, -P.BODY_X, P.BODY_X, *centre) - rod_x(ri, -P.BODY_X, P.BODY_X, *centre)) & sweep
    out, along = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))

    def at(r, s):
        return (centre[0] + r * out[0] + s * along[0], centre[1] + r * out[1] + s * along[1])
    lip = prism([at(ri, 0), at(ro, 0), at(ro, P.LIP_L), at(ri, P.LIP_L)], -P.BODY_X, P.BODY_X)
    c = flat + bend + lip
    c -= box(-P.WINDOW_X, P.WINDOW_X, P.WINDOW_Y, P.TALL, 0, P.TALL)
    c = c.fillet(P.FIL, [e for e in c.edges().filter_by(bd.Axis.Z) if abs(e.center().X) < P.BODY_X - 1])
    for x, y in P.COVER_SCREWS:
        c -= both(rod((x, y, 0), UP, P.M2_CLEAR / 2, P.TALL))
    return one(c)


def cover_film():
    """Green printed film on the flat of the cover, clamped by the cover's six screws."""
    f = box(-P.BODY_X, P.BODY_X, P.BODY_Y0, P.LIP_Y - P.COVER_T, P.BODY_TOP, P.BODY_TOP + P.FILM_T)
    f -= box(-P.WINDOW_X, P.WINDOW_X, P.WINDOW_Y, P.TALL, 0, P.TALL)
    f = f.fillet(P.FIL, [e for e in f.edges().filter_by(bd.Axis.Z) if abs(e.center().X) < P.BODY_X - 1])
    for x, y in P.COVER_SCREWS:
        f -= both(rod((x, y, 0), UP, P.M2_CLEAR / 2, P.TALL))
    return one(f)


def on_slope(sketch, n0, n1):
    """Extrude an (x, s) sketch of the face plate from n0 to n1 behind its front.

    The result lies flat in its own frame (y = -s, z = n); the spec sets it on the slope with FACE_AT and FACE_ROT."""
    return bd.Pos(0, 0, n0) * bd.mirror(bd.extrude(sketch, amount=n1 - n0), bd.Plane.XZ)


FACE_AT = (0.0, *P.FACE_TOP)
FACE_ROT = (math.degrees(math.atan2(-P.N_DIR[0], P.N_DIR[1])), 0.0, 0.0)


def face_sheet(n0, n1):
    """Eight-cornered sheet between n0 and n1 behind the front of the face plate, with its three screw holes."""
    right = [(x, k * P.FACE_L) for k, x in P.FACE_X]
    sketch = bd.make_face(bd.Polyline(*right, *[(-x, s) for x, s in reversed(right)], close=True))
    for x, _, _ in face_screws():
        sketch -= bd.Pos(x, P.FACE_SCREW_S * P.FACE_L) * bd.Circle(P.M2_CLEAR / 2)
    return one(on_slope(sketch, n0, n1))


def guard():
    """Clear right side guard."""
    g = prism(P.GUARD_YZ, P.GUARD_IN, P.GUARD_X)
    for y, z in guard_screws():
        g -= rod_x(P.M2_CLEAR / 2, P.GUARD_IN - 1, P.GUARD_X + 1, y, z)
    return one(g)


# --------------------------------------------------------------------------------------------------------- wheels
def hub():
    """Right hub: closed disc outside, blind D bore from the inside, a hexagon like the axle nut on its face."""
    h = P.WHEEL_W / 2
    b = rod_x(P.HUB_R, -h, h) - rod_x(P.HUB_R - P.RIM_T, -h - 1, h - P.WEB_T) + rod_x(P.BOSS_R, -h, h)
    b = soften(bd.Part(b.solids()), P.FIL)
    nut = bd.extrude(bd.Plane.YZ * bd.RegularPolygon(P.NUT_AF / 2, 6, major_radius=False), P.NUT_H + 1)
    b += bd.Pos(h - 1, 0, 0) * nut
    r = P.SHAFT_R + P.BORE_FIT
    end = P.BORE_X - P.WHEEL_X
    return one(b - (rod_x(r, -h - 1, end) & box(-h - 1, end, -r, r, -r, P.FLAT_Z + P.BORE_FIT)))


def tyre():
    """Three O-rings side by side, bonded into one ribbed tyre."""
    h, r = P.WHEEL_W / 2, P.WHEEL_D / 2 - P.CORD_R
    pitch = 2 * (h - P.CORD_R) / (P.RINGS - 1)
    cords = bd.Pos(0, (P.HUB_R + r) / 2) * bd.Rectangle(2 * (h - P.CORD_R), r - P.HUB_R)
    for k in range(P.RINGS):
        cords += bd.Pos(-h + P.CORD_R + k * pitch, r) * bd.Circle(P.CORD_R)
    cords -= bd.Pos(0, P.HUB_R / 2) * bd.Rectangle(4 * h, P.HUB_R)
    return one(bd.revolve(cords, bd.Axis.X))


# -------------------------------------------------------------------------------------------------------- cradle
def mouth(x0, x1, y0, y1, top, axis=bd.Axis.Y):
    """Cutter for a lead opening, open below, its upper corners round."""
    b = box(x0, x1, y0, y1, 0, top)
    return b.fillet(P.FIL, b.edges().filter_by(axis).group_by(bd.Axis.Z)[-1])


def cradle():
    """Printed deck over battery and receiver on short hanging walls, with the socket of the power link and the shield
    under the window. The hanging walls never meet, so the pack's square corners need no notch in the print."""
    z0, w, g, r = P.FLOOR_Z + P.CR_FOOT, P.CR_WALL, P.GAP, P.R_BOSS
    bx, by, ceil = P.BAT[0] / 2 + g, P.BAT[1] / 2 + g, P.CR_CEIL
    c = box(-P.DECK_X, P.DECK_X, P.CR_Y0, P.CH_Y0 + w, ceil, P.CR_TOP)
    for x in (P.BAT_X - P.STUB_X, P.BAT_X + P.STUB_X):
        c += box(x - P.STUB / 2, x + P.STUB / 2, P.CR_Y0, P.CR_Y0 + w, z0, ceil + w / 2)
    end = P.BAT_X + bx
    c += box(end, end + w, P.BAY_Y - P.STUB / 2, P.BAY_Y + P.STUB / 2, z0, ceil + w / 2)
    for v in SIDES:
        y = P.BAY_Y + v * P.RX[1] / 4
        c += box(P.RX_X - P.STUB, P.RX_X + P.STUB, y - w / 2, y + w / 2, P.FLOOR_Z + P.RX[2] + g, ceil + w / 2)
    lx, ly = P.LINK[0] / 2 + g, P.LINK[1] / 2 + g
    c += box(-lx - w, lx + w, P.CH_Y0, P.LINK_Y + ly + w, z0, P.CH_TOP)
    c += box(-P.WINDOW_X - 1, P.WINDOW_X + 1, P.CH_Y0, P.LIP_Y - P.WALL - P.FUSE, P.CH_TOP - w, P.CH_TOP)
    for x, y in posts():
        c += box(x - r, x + r, P.CH_Y0, y + r, z0, P.CR_TOP)
    c = soften(bd.Part(c.solids()), P.FIL)
    for v in SIDES:     # low ribs down onto the pack, their sides leaning so far out that they form no notch
        y, half, lean = P.BAY_Y + v * P.BAT[1] / 4, w / 2, w / 2 + (ceil + g - P.FLOOR_Z - P.BAT[2]) * P.UNNOTCH
        low = P.FLOOR_Z + P.BAT[2] + g
        c += prism([(y - half, low), (y + half, low), (y + lean, ceil + g), (y - lean, ceil + g)], P.BAT_X - P.STUB - w, P.BAT_X + 2 * P.STUB - w)
    c -= box(-lx, lx, P.LINK_Y - ly, P.LINK_Y + ly, 0, P.TALL)
    c -= mouth(-lx - 2 * w, lx + 2 * w, P.LINK_Y - ly, P.LINK_Y + ly, P.LINK_BOTTOM + w, bd.Axis.X)
    for x, y in posts():
        c -= insert_bore((x, y, z0), UP)
    return one(c)


INK = (-D.INK_T, 0.0)
PARTS = {"tub": tub, "cover": cover, "guard_r": guard, "guard_l": lambda: one(flip(guard())), "cradle": cradle,
         "hub_r": hub, "hub_l": lambda: one(flip(hub())), "tyre": tyre,
         "face_film": lambda: face_sheet(0, P.FILM_T), "face_plate": lambda: face_sheet(P.FILM_T, P.FACE_T),
         "face_ink": lambda: on_slope(D.face_sketch(True), *INK), "face_iris": lambda: on_slope(D.face_sketch(False), *INK),
         "cover_film": cover_film, "cover_ink": D.cover_ink}
