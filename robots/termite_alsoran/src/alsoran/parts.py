"""Solids of Alsoran, all in world coordinates at rest except the wheel parts (own axle at the origin)."""
from build123d import (Align, Axis, Box, Cylinder, FontStyle, Location, Plane, Polygon, Pos, PolarLocations, RectangleRounded, Rot, Sketch, Solid,
                       Spline, Text, extrude, fillet, loft, make_face)
from shapely.geometry import Polygon as ShapelyPolygon

from robot.cad.rounding import at_mid, ease_many
from robot.shapes import both, box, mirror_x, one, prism_x, prism_y, rod_x, rod_z

from . import params as P

DOWN_FROM = (Align.CENTER, Align.CENTER, Align.MAX)
WEB_X = P.BEAM_X0 + P.BEAM_WEB
ROOF = P.BEAM_X1 - WEB_X          # the cap's underside slopes at 45 degrees, so it prints without support


def upright(part, radius, where=lambda e: True):
    return fillet([e for e in part.edges().filter_by(Axis.Z) if where(e)], radius)


# ---------------------------------------------------------------- frames
def plate_plane():
    """On the plate's top face at its rear edge: x = robot right, y = down the slope, z = out of the face."""
    return Plane(Location((0, P.PLATE_Y0, P.PLATE_Z0), (-P.PLATE_A, 0, 0)))


def lip_frame():
    """On the nose's front edge: y = along the lip, z = up."""
    return Pos(0, P.NOSE_Y, P.SLOT_Z) * Rot(-P.LIP_A, 0, 0)


def down_slope(y):
    """Distance down the plate's face for a world y."""
    return (y - P.PLATE_Y0) / (P.PLATE_Y1 - P.PLATE_Y0) * P.PLATE_L


# ---------------------------------------------------------------- tub
def splayed(inset, back, z0, front):
    """Block between the leaning side walls and the leaning rear walls of the wedge, `inset` inside their outside."""
    def section(z):
        rear = P.step_y(z) + back
        half = [(P.side_x(rear, z) - inset, rear), (P.side_x(front, z) - inset, front)]
        return Pos(0, 0, z) * Polygon(*half, *[(-x, y) for x, y in reversed(half)], align=None)

    return loft([section(z0), section(P.FAR / 2)], ruled=True)


def wall_line():
    """Side profile of the wedge's walls and nose."""
    return [(0, P.BELLY_Z), (P.NOSE_Y, P.BELLY_Z), (P.NOSE_Y, P.NOSE_Z), (P.SEAT_Y, P.SEAT_Z), (P.KNEE_Y, P.KNEE_Z), (P.STEP_Y, P.TOP_Z), (0, P.TOP_Z)]


def back_block(inset, z0):
    x = P.BACK_X - inset
    block = box(-x, x, P.BACK_Y0 + min(inset, P.REAR_WALL), P.BACK_Y1, z0, P.TOP_Z if not inset else P.FAR)
    return upright(block, P.BACK_R if not inset else P.BACK_IN_R, lambda e: e.center().Y < 0)


def on_ledge(p):
    """The nose's upper rear edge, an outside corner of the print."""
    return abs(p.X) < P.BITE and abs(p.Y - P.NOSE_BACK) < P.BITE and p.Z > P.DECK_Z + P.BITE


def shell():
    """Floor, side walls, rear wall and solid nose."""
    wedge = splayed(0, 0, P.BELLY_Z, P.NOSE_Y) & prism_x(wall_line(), -P.FAR, P.FAR)
    room = splayed(P.SIDE_WALL, P.STEP_WALL, P.DECK_Z, P.NOSE_BACK)
    # the plate's front edge lies in a rebate of the nose
    seat = splayed(P.SIDE_WALL, P.STEP_WALL, P.DECK_Z, P.PLATE_Y1 + P.FIT) & prism_x(
        [(P.NOSE_BACK - 1, P.under(P.NOSE_BACK - 1)), (P.PLATE_Y1 + P.FIT, P.under(P.PLATE_Y1 + P.FIT)), (P.PLATE_Y1 + P.FIT, P.FAR), (P.NOSE_BACK - 1, P.FAR)],
        -P.FAR, P.FAR)
    hollow = one(room + seat)
    below_rim = [e for e in hollow.edges() if (e @ 0.5).Z < P.FAR / 2 - P.BITE and not on_ledge(e @ 0.5)]
    body = wedge + back_block(0, P.BELLY_Z)
    return body - fillet(below_rim, P.ROUND) - back_block(P.BACK_WALL, P.DECK_Z)


def under_line(y0, y1, drop=0.0):
    """Side profile under the beams' top line from y0 to y1, down to the floor plate."""
    ys = [y0] + ([P.PLATE_Y0] if y0 < P.PLATE_Y0 < y1 else []) + [y1]
    return [(y0, P.DECK_Z - P.BITE)] + [(y, P.beam_top(y) - drop) for y in ys] + [(y1, P.DECK_Z - P.BITE)]


def beam():
    """Side beam (right): thin web on the inner face, wide cap on top, a full-width block where the plate's screws bite."""
    end = P.BEAM_BOSS[1]
    part = prism_x(under_line(P.BEAM_Y0, end), P.BEAM_X0, P.BEAM_X1)
    for y0, y1 in ((P.BEAM_Y0 - 1, P.PLATE_Y0), (P.PLATE_Y0, end + 1)):
        z0, z1 = P.beam_top(y0), P.beam_top(y1)
        roof = [(WEB_X, z0 - P.BEAM_CAP - ROOF), (P.BEAM_X1 + 1, z0 - P.BEAM_CAP + 1), (P.BEAM_X1 + 1, -P.FAR), (WEB_X, -P.FAR)]
        face = Pos(0, y0, 0) * Plane.XZ * Polygon(*roof, align=None)
        run = ((y1 - y0) ** 2 + (z1 - z0) ** 2) ** 0.5
        part -= extrude(face, run, dir=(0, (y1 - y0) / run, (z1 - z0) / run)) - box(0, P.FAR, *P.BEAM_BOSS, -P.FAR, P.FAR)
    return part


def door(y0, y1):
    """Opening for wires under the centre beam, with a pointed roof."""
    mid, top = (y0 + y1) / 2, P.DECK_Z + P.DOOR_H
    return prism_x([(y0, P.DECK_Z), (y1, P.DECK_Z), (y1, top), (mid, top + (y1 - y0) / 2), (y0, top)], -P.MID_X - 1, P.MID_X + 1)


def middle():
    """Thin centre beam, wider where the plate's screws bite, with the post that ends in the upright tab, and the yoke round the post."""
    web = prism_x(under_line(P.POST_Y0, P.MID_BOSS[1]), -P.MID_WEB / 2, P.MID_WEB / 2)
    for gap in P.MID_DOORS:
        web -= door(*gap)
    y0, y1 = P.MID_BOSS
    boss = prism_x([(y0, P.beam_top(y0) - P.MID_DEPTH), (y0, P.beam_top(y0)), (y1, P.beam_top(y1)), (y1, max(P.beam_top(y1) - P.MID_DEPTH, P.DECK_Z - P.BITE))], -P.MID_X, P.MID_X)
    post = box(-P.TAB_X, P.TAB_X, P.POST_Y0, P.YOKE_Y1, P.DECK_Z - P.BITE, P.YOKE_Z)
    legs = both(box(P.YOKE_X0, P.YOKE_X1, P.POST_Y0, P.YOKE_Y1, P.DECK_Z - P.BITE, P.YOKE_Z))
    tie = box(-P.YOKE_X1, P.YOKE_X1, P.YOKE_Y1 - P.RIB, P.YOKE_Y1, P.DECK_Z - P.BITE, P.YOKE_WEB_Z)
    return web + boss + post + legs + tie + tab()


def tab():
    """Upright tab, curled forward at the tip."""
    y0, rise = P.YOKE_Y1 - P.TAB_T, P.TAB_Z - P.YOKE_Z
    zs = [P.YOKE_Z - 1] + [P.YOKE_Z + rise * k / 4 for k in range(1, 5)]
    lean = [P.TAB_LEAN * (max(z - P.YOKE_Z, 0) / rise) ** 2 for z in zs]
    side = [(y0 + s, z) for s, z in zip(lean, zs)] + [(y0 + s + P.TAB_T, z) for s, z in reversed(list(zip(lean, zs)))]
    return prism_x(side, -P.TAB_X, P.TAB_X)


def cradles():
    """Shelves and cheeks round both gearmotors."""
    part = None
    for x0, x1 in P.MOTOR_SHELVES:
        shelf = both(box(x0, x1, P.BACK_Y0 + P.BITE, P.CHEEK_Y0 + P.BITE, P.DECK_Z - P.BITE, P.AXLE_Z - P.MOTOR_HZ))
        part = shelf if part is None else part + shelf
    return part + both(box(P.CHEEK_X0, WEB_X, P.CHEEK_Y0, P.CHEEK_Y0 + P.RIB, P.DECK_Z - P.BITE, P.CHEEK_Z))


def hook(x0, x1, y, top):
    """Hook over the rear end (at y) of a part that is `top` high; its underside is as wide as the lap."""
    wall = box(x0, x1, y - P.FIT - P.RIB, y - P.FIT, P.DECK_Z - P.BITE, top + P.SLIDE + P.HOOK_T)
    return wall + box(x0, x1, y - P.FIT - P.BITE, y + P.HOOK, top + P.SLIDE, top + P.SLIDE + P.HOOK_T)


def bays():
    """Hooks at the rear ends of battery and board, fences along their inner sides."""
    esc_in, bat_in = P.ESC_X - P.ESC_W / 2 - P.FIT, P.BAT_X + P.BAT_W / 2 + P.FIT
    esc_top, bat_top = P.ESC_Z + P.ESC_H / 2, P.BAT_Z + P.BAT_H / 2
    part = hook(P.CHEEK_X0, P.BEAM_X0 + P.BITE, P.ESC_Y0, esc_top) + hook(-P.BEAM_X0 - P.BITE, bat_in, P.BAT_Y0, bat_top)
    for x0, x1, y, top in ((esc_in - P.RIB, esc_in, P.ESC_Y0, esc_top), (bat_in, bat_in + P.RIB, P.BAT_Y0, P.BAT_Z)):
        for start in (y + P.HOOK, y + 3 * P.FENCE_L):
            part += box(x0, x1, start, start + P.FENCE_L, P.DECK_Z - P.BITE, top)
    return part


def switch_box():
    """Box round the slide switch on the floor, its slider reached through a slot in the belly."""
    dx, dy, top = P.SW_W / 2 + P.SW_FIT, P.SW_L / 2 + P.SW_FIT, P.SW_Z
    outside = box(P.SW_X - dx - P.RIB, P.SW_X + dx + P.RIB, P.SW_Y - dy - P.RIB, P.SW_Y + dy + P.RIB, P.DECK_Z - P.BITE, top)
    return outside, box(P.SW_X - dx, P.SW_X + dx, P.SW_Y - dy, P.SW_Y + dy, P.DECK_Z, P.FAR)


def switch_slot():
    x, y, half = P.SW_W / 2 + P.SW_FIT, P.SW_L / 2 + P.SW_FIT, P.SW_SLOT_W / 2
    z0, z1 = P.BELLY_Z - 1, P.DECK_Z + P.BITE
    return Pos(P.SW_X, P.SW_Y, 0) * (box(-half, half, -P.SW_SLOT_L / 2, y, z0, z1) + box(-x, x, P.SW_L / 2 - P.SW_SLOT_END, y, z0, z1))


def motor_holes():
    """Shaft and its collar, two countersunk M1.6 screws in the wall outside each gearbox."""
    x0, x1 = P.BACK_IN - 1, P.BACK_X + 1
    holes = rod_x(P.COLLAR_R + 2 * P.FIT, x0, x1, 0, P.AXLE_Z)
    for side in (1, -1):
        y = side * P.FACE_SCREW
        holes += rod_x(P.FACE_CLEAR / 2, x0, x1, y, P.AXLE_Z)
        csk = Pos(P.BACK_X, y, P.AXLE_Z) * Rot(0, 90, 0) * Cylinder(P.FACE_CSK_D / 2, 2 * P.FACE_CSK_K)
        cone = [(P.BACK_X, P.FACE_CSK_D / 2), (P.BACK_X - (P.FACE_CSK_D - P.FACE_CLEAR) / 2, P.FACE_CLEAR / 2)]
        holes += (csk & box(P.BACK_X, x1, -P.FAR, P.FAR, 0, P.FAR)) + cone_x(y, *cone[0], *cone[1])
    return both(holes)


def cone_x(y, xa, ra, xb, rb):
    return Solid.make_cone(ra, rb, xa - xb, Plane(origin=(xa, y, P.AXLE_Z), z_dir=(-1, 0, 0)))


def rod_holes():
    """The rod is pressed in the two side beams; it goes in through a hole in the right wall, behind the wheel."""
    tight = both(rod_x(P.ROD_R - P.ROD_PRESS, P.BEAM_X0 - 1, P.BEAM_X1 + BACK_GAP, P.ROD_Y, P.ROD_Z))
    loose = P.ROD_R + P.ROD_PASS
    return tight + rod_x(loose, -P.BEAM_X0 + BACK_GAP, P.BEAM_X0 - BACK_GAP, P.ROD_Y, P.ROD_Z) + rod_x(loose, P.BEAM_X1, P.BACK_X + 1, P.ROD_Y, P.ROD_Z)


BACK_GAP = 0.2


def plate_screws():
    """[(x, y)] of all six screws on the plate's top face."""
    sides, middle_ = P.PLATE_SCREWS[:2], P.PLATE_SCREWS[2:]
    return [(sx * x, y) for sx in (1, -1) for x, y in sides] + list(middle_)


def screw_holes(radius, depth):
    holes = None
    for x, y in plate_screws():
        hole = Location(plate_plane()) * Pos(x, down_slope(y), 0) * Cylinder(radius, 2 * depth)
        holes = hole if holes is None else holes + hole
    return holes


def loaded(p):
    """Corners of the tub that carry load and touch no bought part: nose, side walls, screw blocks."""
    clear_of_parts = p.Y > P.PLATE_Y0 or abs(p.X) > P.BEAM_X1 + P.BITE or p.Z > P.BEAM_Z0 - P.BEAM_CAP - ROOF
    in_switch_box = abs(p.X - P.SW_X) < P.SW_W and abs(p.Y - P.SW_Y) < P.SW_L
    in_bay = abs(p.X) < P.BEAM_X0 + P.BITE and p.Y < P.BAT_Y1 + P.POST_T and p.Z < P.DECK_Z + P.BITE
    # a fillet here would run on along the whole beam, under battery and board
    beside_parts = abs(abs(p.X) - P.BEAM_X0) < P.BITE and p.Z < P.DECK_Z + P.BITE
    return clear_of_parts and not in_switch_box and not in_bay and not beside_parts and p.Y < P.PLATE_Y1 + 2 * P.FIT


def eased(solid, where=None):
    """Inside corners rounded; the next smaller radius where the first finds no room."""
    return ease_many(solid, (P.ROUND, P.ROUND * 0.95, P.ROUND / 2), where and at_mid(where))


def tub():
    outside, inside = switch_box()
    keep = splayed(P.SIDE_WALL / 2, P.STEP_WALL / 2, P.BELLY_Z, P.NOSE_Y) + back_block(P.BACK_WALL - P.BITE, P.BELLY_Z)
    fittings = both(beam()) + middle() + ((cradles() + bays()) & keep) + outside
    part = shell() + fittings
    part -= inside + switch_slot() + motor_holes() + rod_holes() + screw_holes(P.M2_PILOT / 2, P.SCREW_L)
    part -= lip_slot() + both(pin_hole())
    return eased(one(part, clean="last"), loaded)


# ---------------------------------------------------------------- top plate, label, tape
def plate_outline():
    x0, x1, cx, cy = P.PLATE_X0, P.PLATE_X1, P.PLATE_CUT_X, P.PLATE_CUT_Y
    side = x0 + (x1 - x0) * cy / P.PLATE_L
    half = [(x0 - cx, 0), (side, cy), (x1, P.PLATE_L)]
    return Polygon(*half, *[(-x, y) for x, y in reversed(half)], align=None)


def foot(x, y1, top, width=P.POST_W):
    """Foot under the plate that sits on top of a part and in front of its front end at y1."""
    lap = P.HOOK
    solid = box(x - width / 2, x + width / 2, y1 - lap, y1 + P.FOOT_GAP + P.POST_T, P.DECK_Z + P.FIT, P.FAR)
    return solid - box(-P.FAR, P.FAR, 0, y1 + P.FOOT_GAP, -P.FAR, top + P.SLIDE)


def feet():
    part = None
    esc_top, bat_top = P.ESC_Z + P.ESC_H / 2, P.BAT_Z + P.BAT_H / 2
    for x, y1, top in ((P.ESC_X - P.POST_X, P.ESC_Y1, esc_top), (P.ESC_X + P.POST_X, P.ESC_Y1, esc_top),
                       (P.BAT_X - P.POST_X, P.BAT_Y1, bat_top), (P.BAT_X + P.POST_X, P.BAT_Y1, bat_top)):
        f = foot(x, y1, top)
        part = f if part is None else part + f
    half = P.SW_POST / 2
    part += box(P.SW_X - half, P.SW_X + half, P.SW_Y - half, P.SW_Y + half, P.SW_Z + P.SW_H / 2 + P.SLIDE, P.FAR)
    below = [(0, 0), (0, P.plate_z(0) - P.PLATE_DROP / 2), (P.FAR * 2, P.plate_z(P.FAR * 2) - P.PLATE_DROP / 2), (P.FAR * 2, -P.FAR)]
    return part & prism_x(below, -P.FAR, P.FAR)


def plate():
    sheet = extrude(plate_plane() * plate_outline(), -P.PLATE_T)
    front = sheet.edges().filter_by(Axis.X).sort_by(Axis.Z)[0]
    return eased(one(fillet(front, P.PLATE_NOSE_R) + feet() - screw_holes(P.M2_CLEAR / 2, P.PLATE_T)))


def label_mid():
    """Label's centre on the plate, where the flat films `label` and `name` are placed with the plate's tilt."""
    y = (P.LABEL_Y0 + P.LABEL_Y1) / 2
    return 0, y, P.plate_z(y)


def label_h():
    return down_slope(P.LABEL_Y1) - down_slope(P.LABEL_Y0)


def inked(letter):
    """The letter as ink leaves it: every corner rounded, each contour one smooth closed curve."""
    ring = lambda wire: [tuple(wire @ (k / SAMPLES))[:2] for k in range(SAMPLES)]  # noqa: E731
    soft = ShapelyPolygon(ring(letter.outer_wire()), [ring(w) for w in letter.inner_wires()])
    for grow in (P.PEN_R, -2 * P.PEN_R, P.PEN_R):
        soft = soft.buffer(grow)
    smooth = lambda line: make_face(Spline(*[line.interpolate(k / KNOTS, normalized=True).coords[0] for k in range(KNOTS)], periodic=True))  # noqa: E731
    face = smooth(soft.exterior)
    for hole in soft.interiors:
        face -= smooth(hole)
    return face


def lettering():
    lines = Sketch()
    for text, v in zip(P.NAME, P.NAME_V):
        letters = Text(text, P.NAME_H, font=P.FONT, font_style=FontStyle.REGULAR).faces()
        lines += [Pos(0, (1 / 2 - v) * label_h()) * inked(f) for f in letters]
    return lines


READ = Rot(0, 0, 180)             # the text reads from in front of the robot
SAMPLES, KNOTS = 400, 64          # points per contour: read from the font, and kept on the smooth curve


def label():
    return extrude(READ * (RectangleRounded(2 * P.LABEL_X, label_h(), P.LABEL_R) - lettering()), P.LABEL_T)


def name():
    return extrude(READ * lettering(), P.LABEL_T)


def tape():
    """Grey tape over the nose, wall to wall, one flat strip."""
    dy, dz = P.NOSE_Y - P.SEAT_Y, P.NOSE_Z - P.SEAT_Z
    run = (dy ** 2 + dz ** 2) ** (1 / 2)
    face = Plane(origin=(0, P.SEAT_Y, P.SEAT_Z), x_dir=(1, 0, 0), z_dir=(0, -dz, dy))
    half = [(P.side_x(P.SEAT_Y + dy * v / run, P.SEAT_Z + dz * v / run) - P.TAPE_EDGE, v) for v in (P.TAPE_EDGE, run - P.TAPE_EDGE)]
    return extrude(face * Polygon(*half, *[(-x, y) for x, y in reversed(half)], align=None), P.TAPE_T)


# ---------------------------------------------------------------- lip
def lip():
    """Tongue in the slot, then the full-width sheet."""
    half = [(P.TONGUE_X, -P.LIP_IN), (P.TONGUE_X, P.LIP_T), (P.LIP_X0, P.LIP_T), (P.LIP_X1, P.LIP_L)]
    sheet = extrude(Polygon(*half, *[(-x, y) for x, y in reversed(half)], align=None), P.LIP_T / 2, both=True)
    inner = [e for e in sheet.edges().filter_by(Axis.Z) if abs(abs(e.center().X) - P.TONGUE_X) < P.SLOT_GAP and e.center().Y > 0]
    sheet = fillet(inner, P.LIP_T / 2)
    return lip_frame() * (sheet - both(Pos(P.PIN_X, -P.PIN_IN, 0) * Cylinder(P.PIN_R + P.SLOT_GAP, 4 * P.LIP_T)))


def lip_slot():
    return lip_frame() * Pos(0, -P.FIT / 2, 0) * Box(2 * (P.TONGUE_X + P.FIT), 2 * P.LIP_IN + P.FIT, P.LIP_T + 2 * P.SLOT_GAP)


def pin_hole():
    """Blind above, open in the belly."""
    return lip_frame() * Pos(P.PIN_X, -P.PIN_IN, P.PIN_L - P.PIN_LOW) * Cylinder(P.PIN_R - P.PIN_PRESS, P.FAR, align=DOWN_FROM)


# ---------------------------------------------------------------- wheels
UPX = Rot(0, 90, 0)


def drum():
    """Seat of the tyre: a cylinder that flares into the rim ring at each face."""
    body = Cylinder(P.HUB_R, P.WHEEL_W)
    for s in (1, -1):
        flare = Solid.make_cone(P.HUB_R, P.HUB_RIM_R, P.HUB_FLARE, Plane((0, 0, s * (P.TYRE_W / 2 - P.HUB_FLARE)), z_dir=(0, 0, s)))
        body += flare
    return body


def tyre():
    body = Cylinder(P.WHEEL_R, P.TYRE_W) - drum()
    slot = Pos(P.WHEEL_R, 0, 0) * Box(2 * P.SLOT_DEPTH, P.SLOT_W, 2 * P.TYRE_W)
    for loc in PolarLocations(0, P.BLOCKS):
        body -= loc * slot
    return UPX * body


def hub(side=1):
    """White drum with a rim ring on each face; web and D bore on the motor side."""
    w = P.WHEEL_W
    ring = (w - P.TYRE_W) / 2
    body = drum()
    for s in (1, -1):
        body += Pos(0, 0, s * (w - ring) / 2) * Cylinder(P.HUB_RIM_R, ring)
    body -= Pos(0, 0, P.HUB_WALL) * Cylinder(P.HUB_R - P.HUB_WALL, w)
    body = eased(one(body + Cylinder(P.HUB_BOSS_R, w)))
    bore = Cylinder(P.SHAFT_D / 2, 2 * w) - Pos(-P.SHAFT_FLAT - P.SHAFT_D, 0, 0) * Box(2 * P.SHAFT_D, 2 * P.SHAFT_D, 2 * w)
    right = UPX * (body - bore)            # local -X of the disc is the world's +Z, where the shaft has its flat
    return right if side > 0 else Rot(0, 0, 180) * right


PARTS = {"tub": tub, "plate": plate, "label": label, "name": name, "tape": tape, "lip": lip, "tyre": tyre, "hub_r": lambda: hub(1), "hub_l": lambda: hub(-1),
         "rod": lambda: rod_x(P.ROD_R, -P.ROD_X, P.ROD_X), "pin": lambda: Cylinder(P.PIN_R, P.PIN_L)}
