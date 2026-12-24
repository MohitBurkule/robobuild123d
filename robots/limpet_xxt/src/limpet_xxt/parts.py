"""Limpet XXT parts, one function per manufactured part; tub and lid are in chassis.py.

Each part is built in its OWN local frame (the spec places it with at/rot):
  side           plate centre
  flipper, hinge_block   hinge frame (origin on the hinge axis, plate along +X, top face at z=0)
  horn, drive_pin        servo output frame (origin on the output axis, arm along +X)
  wheel          axle frame (origin at the wheel centre, axis along +X)
  hinge_pin      on the hinge axis, along Y

Manufacture (as the photos suggest, see REFERENCE.md):
  side plate (x2) 2D-cut 2 mm polycarbonate hexagon; left = mirror of the right
  flipper        2D-cut 2 mm polycarbonate, chamfered front corners, screwed to the hinge block
  hinge block    FDM print: centre knuckle + flipper seat + tail lever (the tail end face is the drive face)
  horn           FDM print: hub + arm + pin tab (union of overlapping boxes, manifold), drive pin in the tab bore
  wheels (x4)    printed hub + tyre, D-bore on the motor shaft
"""
import math

import build123d as bd

from robot.cad import bay as bay_lib

from .params import *  # noqa: F401,F403

EPS = bay_lib.CUT_OVERSHOOT   # booleans pass the faces they open


# ------------------------------------------------------------------------------------------------------- helpers
def screw_hole(length, d=SCREW_CLEAR_D):
    """Through hole along Z, centred on the origin."""
    return bd.Cylinder(d / 2, length + 2 * EPS)


def y_cyl(r, length):
    """Cylinder with its axis on Y, centred on the origin."""
    return bd.Rot(90, 0, 0) * bd.Cylinder(r, length)


def x_cyl(r, length):
    """Cylinder with its axis on X, centred on the origin."""
    return bd.Rot(0, 90, 0) * bd.Cylinder(r, length)


def _fillet_edges(part, r, cand):
    """Fillet the edges selected by `cand(part)` at radius r. Tries one batch; on failure, trials each
    edge alone on the original shape, then batches the ones that work (so one bad edge does not leave
    the whole seam sharp)."""
    edges = cand(part)
    if not edges:
        return part
    try:
        return part.fillet(r, edges)
    except Exception:  # noqa: BLE001
        pass
    def key(e):
        c = e.center()
        return (round(c.X, 3), round(c.Y, 3), round(c.Z, 3))
    good, bad = set(), []
    for e in edges[:24]:
        try:
            part.fillet(r, [e])
            good.add(key(e))
        except Exception:  # noqa: BLE001
            bad.append(key(e))
    if bad:
        print(f"fillet rejected {len(bad)} edge(s), e.g. {bad[:3]}")
    if good:
        try:
            return part.fillet(r, [e for e in cand(part) if key(e) in good])
        except Exception:  # noqa: BLE001
            pass
    if not good:
        print(f"fillet skipped ({len(edges)} edges)")
    return part


# --------------------------------------------------------------------------------------------------- side plates
def _side_plate(side):
    """Hexagonal PC plate (chamfered corners, photos) in its own frame, centred on the plate."""
    c = PLATE_CHAMFER
    x0, x1, z0, z1 = BODY_X0, BODY_X1, PLATE_Z0, PLATE_Z0 + PLATE_H
    pts = [(x0 + c, z0), (x1 - c, z0), (x1, z0 + c), (x1, z1 - c), (x1 - c, z1), (x0 + c, z1), (x0, z1 - c), (x0, z0 + c)]
    plate = bd.Rot(90, 0, 0) * bd.extrude(bd.Polygon(*pts, align=None), amount=SHEET_T)   # XZ outline, Y thickness
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    for x in STANDOFF_XS:
        for z in PLATE_SCREWS_Z:
            plate = plate - bd.Pos(x, -SHEET_T / 2, z) * y_cyl(PLATE_HOLE_D / 2, SHEET_T + 2 * EPS)
    bb = plate.bounding_box()
    plate = plate.moved(bd.Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -(bb.min.Z + bb.max.Z) / 2))
    return plate


def side_plate_right():
    return _side_plate(-1)


def side_plate_left():
    return _side_plate(1)


def side_at(side):
    x0, x1, z0, z1 = BODY_X0, BODY_X1, PLATE_Z0, PLATE_Z0 + PLATE_H
    return ((x0 + x1) / 2, side * SIDE_Y, (z0 + z1) / 2)


# ------------------------------------------------------------------------------------------------------ flipper
def flipper():
    """Flipper plate in the hinge frame: hinge axis = Y through the origin, plate along +X, top face z = 0."""
    c = FLIP_CHAMFER
    h, L = FLIP_W / 2, FLIP_LEN
    pts = [(HINGE_BOSS_D / 2, -h), (L - c, -h), (L, -h + c), (L, h - c), (L - c, h), (HINGE_BOSS_D / 2, h)]
    plate = bd.extrude(bd.Polygon(*pts, align=None), amount=-SHEET_T)
    for y in (-HINGE_BOLT_Y, HINGE_BOLT_Y):
        plate = plate - bd.Pos(BOLT_HB_X, y, -SHEET_T / 2) * screw_hole(SHEET_T)
    return plate


def hinge_block():
    """Printed centre knuckle + flipper seat + tail lever, in the hinge frame (child of the flipper)."""
    knuckle_w = BLOCK_KNUCKLE_W - 2 * CLEAR
    knuckle = y_cyl(HINGE_BOSS_D / 2, knuckle_w)
    def _rims(p):    # round the knuckle's OUTER end rims only (load zone of the hinge pin; bore cut after union)
        return [e for e in p.edges()
                if abs(abs(e.center().Y) - knuckle_w / 2) < RIM_TOL
                and math.hypot(e.center().X, e.center().Z) > HINGE_BOSS_D / 2 - BORE_GUARD]
    knuckle = _fillet_edges(knuckle, KNUCKLE_RIM_FILLET_R, _rims)
    seat = bd.Pos(SEAT_X0 + SEAT_L / 2, 0, -SHEET_T - SEAT_H / 2) * bd.Box(SEAT_L, SEAT_W, SEAT_H)
    for y in (-HINGE_BOLT_Y, HINGE_BOLT_Y):
        seat = seat - bd.Pos(BOLT_HB_X, y, -SHEET_T - SEAT_H / 2) * bd.Cylinder(SEAT_HOLE_D / 2, SEAT_H + 2 * EPS)

    def _top(p):    # round the seat's top rim: perimeter edges and insert-bore mouths (bolt load zone)
        return [e for e in p.edges() if abs(e.center().Z + SHEET_T) < RIM_TOL]
    seat = _fillet_edges(seat, SEAT_TOP_FILLET_R, _top)
    # web: the knuckle circle (r 2.6) curves away below z=-2.0, so the seat (top at -SHEET_T) never reaches it;
    # this thin web at the seat's top rim fuses knuckle and seat while staying clear of the servo tray
    web = bd.Pos((SEAT_WEB_X0 + SEAT_WEB_X1) / 2, 0, -SHEET_T - SEAT_WEB_H / 2) * \
        bd.Box(SEAT_WEB_X1 - SEAT_WEB_X0, SEAT_W, SEAT_WEB_H)
    block = knuckle + web + seat
    tail = bd.Pos(-TAIL_L / 2, 0, 0) * bd.Box(TAIL_L, TAIL_W, TAIL_H)
    block = block + tail
    block = block - y_cyl(KNUCKLE_BORE_R, BLOCK_KNUCKLE_W + 2 * EPS)   # pin bore through the whole block
    def _seams(p):    # round the concave web seams (knuckle and seat)
        return [e for e in p.edges()
                if SEAT_WEB_X0 - RIM_TOL <= e.center().X <= HINGE_BOSS_D / 2
                and -SHEET_T - SEAM_DZ < e.center().Z < -SHEET_T + SEAM_DZ_TOP]
    block = _fillet_edges(block, SEAT_WEB_FILLET_R, _seams)
    return block


def horn():
    """Servo horn in the servo output frame: hub on the axis, arm out to the pin tab (overlapping boxes, manifold)."""
    hub = y_cyl(3.0, 2 * HORN_HALF_Y)
    arm = bd.Pos(HORN_R / 2 - 1.5, 0, 0) * bd.Box(HORN_R + 3.0, 2 * HORN_HALF_Y, HORN_ARM_W)
    tab = bd.Pos(HORN_R, 0, 0) * bd.Box(HORN_TAB[0], 2 * HORN_HALF_Y, HORN_TAB[1])
    bore = bd.Pos(HORN_R, 0, 0) * y_cyl(HORN_PIN_BORE_R, 2 * HORN_HALF_Y + 2 * EPS)
    return hub + arm + tab - bore


def drive_pin():
    """M2 drive pin through the horn tab bore, inner end bearing on the tail end face (horn frame)."""
    return bd.Pos(HORN_R, (PIN_Y0 + PIN_Y1) / 2, 0) * y_cyl(HINGE_PIN_D / 2, PIN_Y1 - PIN_Y0)


def hinge_pin():
    """M2 hinge pin through all knuckles, along Y centred on the hinge axis."""
    return y_cyl(HINGE_PIN_D / 2, FLIP_W + 2.0)


# ------------------------------------------------------------------------------------------------------- wheels
def wheel():
    """Wheel in the axle frame: printed hub + tyre with a D-bore matching the N10 shaft flat."""
    bore = x_cyl(BORE_R, WHEEL_W + 2 * EPS) & bd.Pos(0, 0, BORE_FLAT_Z - 1.5) * bd.Box(WHEEL_W + 2 * EPS, BORE_FLAT_W, 3.0)
    return x_cyl(WHEEL_D / 2, WHEEL_W) - bore
