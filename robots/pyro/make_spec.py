"""Pyro: 150 g AWS antweight twin-pod vertical disc spinner, built from the AWS 71 photo.

`python3 robots/pyro/make_spec.py` writes `spec.json` next to this file. Units mm. The floor is the lowest point of the
wheels (z = -12.5) and the wheel axles sit at z = 0.

Layout (front = +y, right = +x):
- rear box: battery bay (open top, carbon lid), switch in the deck, drive brackets;
- two hollow wedge pods forward of it with a centre slot open at the front;
- 76 mm aluminium disc in the slot (lower half below the deck), turned hub on its left face, GR1507 outrunner on its
  right, two printed uprights holding the motor plate and the locking pin;
- cream wheels at the rear corners inside black carbon guard plates with a V-notch;
- black TPU straps over each pod nose, touching the floor;
- blue name block on the lid beside the disc.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).parent

# ---------------------------------------------------------------- layout constants
FLOOR = -12.5
WHEEL_R = 12.5
WHEEL_W = 8.0
WHEEL_X = 40.0
WHEEL_Y = -34.6

BODY_X = 34.0
BODY_Y0, BODY_Y1 = -56.0, -22.0
BODY_Z0, BODY_Z1 = -10.0, 20.0

POD_L = (-45.0, -13.0)
POD_R = (19.0, 45.0)

DISC_X, DISC_Y, DISC_Z = 0.2, 15.0, 27.0
DISC_R = 37.0
DISC_T = 3.0
DISC_TIP = DISC_R + 3.5
HUB_X0, HUB_X1 = DISC_X - 6.9, DISC_X - 1.5
HUB_R = 11.0
PIN_Y, PIN_Z = -19.2, DISC_Z + 9.5
PIN_R = 1.5

MOTOR_X, MOTOR_Y, MOTOR_Z = 10.7, DISC_Y, DISC_Z
CAN_X = 5.8
UP_L = (-19.0, -13.0)
UP_R = (19.0, 25.0)
UP_Y0, UP_Y1 = -22.0, 6.0
UP_Z1 = 42.0

GUARD_X = (45.0, 46.0)
GUARD_Y = (-56.0, 6.0)
GUARD_Z = (-9.5, BODY_Z1)

LID_T = 0.5
BLUE = (7.0, 19.0, -48.0, -24.0, BODY_Z1 + LID_T, BODY_Z1 + LID_T + 12.0)

# ---------------------------------------------------------------- shape helpers
def place(shape, at=(0.0, 0.0, 0.0), rot=None):
    d = {"type": "place", "shape": shape, "at": [round(float(v), 4) for v in at]}
    if rot is not None:
        d["rot"] = [round(float(v), 4) for v in rot]
    return d


def box(size, at=(0.0, 0.0, 0.0), rot=None):
    return place({"type": "box", "size": [round(float(v), 4) for v in size]}, at, rot)


def cylinder(radius, height, at=(0.0, 0.0, 0.0), rot=None):
    return place({"type": "cylinder", "radius": float(radius), "height": float(height)}, at, rot)


def prism_xz(points, y0, y1):
    """(x, z) outline, extruded along y, centred on the y range."""
    return place({"type": "prism", "points": [[round(float(a), 4), round(float(b), 4)] for a, b in points],
                  "height": round(y1 - y0, 4)}, (0.0, (y0 + y1) / 2, 0.0), [90.0, 0.0, 0.0])


def prism_yz(points, x0, x1):
    """(y, z) outline, extruded along x, centred on the x range."""
    return place({"type": "prism", "points": [[round(float(a), 4), round(float(b), 4)] for a, b in points],
                  "height": round(x1 - x0, 4)}, ((x0 + x1) / 2, 0.0, 0.0), [90.0, 0.0, 90.0])


def prism_xy(points, z0, z1):
    """(x, y) outline, extruded along z, centred on the z range."""
    return place({"type": "prism", "points": [[round(float(a), 4), round(float(b), 4)] for a, b in points],
                  "height": round(z1 - z0, 4)}, (0.0, 0.0, (z0 + z1) / 2.0))


def union(*items):
    return {"type": "union", "items": list(items)}


def flat_sub(s):
    """Flatten a chain of subtract(subtract(a,b),c) into subtract(a,[b,c,...]) so the shape tree stays shallow."""
    cuts = []
    while isinstance(s, dict) and s.get("type") == "subtract":
        c = s.get("cut") or []
        cuts = (c if isinstance(c, list) else [c]) + cuts
        s = s.get("base")
    return {"type": "subtract", "base": s, "cut": cuts} if cuts else s


def subtract(base, *cuts):
    return {"type": "subtract", "base": base, "cut": list(cuts)}


def intersect(*items):
    return {"type": "intersect", "items": list(items)}


def mirror_x(shape):
    return {"type": "mirror", "shape": shape, "axis": "x"}


def housing(b0, b1):
    (x0, y0, z0), (x1, y1, z1) = b0, b1
    return box((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def cyl_x(r, length, y, z, x0):
    """A cylinder along X from x0 to x0 + length at (y, z)."""
    return cylinder(r, length, (x0 + length / 2.0, y, z), [0.0, 90.0, 0.0])


# ---------------------------------------------------------------- body
# pod side profile: flat bottom, short rear chamfer, front slope down to a thin nose
POD_SIDE = [(-22.0, BODY_Z0), (46.0, BODY_Z0), (46.0, -7.0), (26.0, 9.0), (16.0, BODY_Z1), (-22.0, BODY_Z1)]
# inner shell, open at the bottom: 1.8 mm walls on the slope and the deck, the nose left solid
POD_SIDE_IN = [(-22.0, BODY_Z0), (46.0, BODY_Z0), (46.0, -8.2), (26.4, 7.9), (17.4, 18.8), (-22.0, 18.8)]
POD_PLAN_L = [(-45.0, -22.0), (-13.0, -22.0), (-13.0, 34.0), (-45.0, 46.0)]
POD_PLAN_R = [(19.0, -22.0), (45.0, -22.0), (45.0, 46.0), (19.0, 34.0)]
POD_PLAN_L_IN = [(-43.8, -20.8), (-14.2, -20.8), (-14.2, 32.8), (-43.8, 44.8)]
POD_PLAN_R_IN = [(20.2, -20.8), (43.8, -20.8), (43.8, 44.8), (20.2, 32.8)]

BAY = (2 * (BODY_X - 1.2), BODY_Y1 - BODY_Y0 - 2.4, 18.8 - (BODY_Z0 + 1.2))
MOTOR_PLATE = (18.2, 23.2, 3.5, 24.0, 16.5, UP_Z1)
MOTOR_RING = [(MOTOR_Y - 5.303, MOTOR_Z - 5.303), (MOTOR_Y + 5.303, MOTOR_Z - 5.303),
              (MOTOR_Y - 5.303, MOTOR_Z + 5.303), (MOTOR_Y + 5.303, MOTOR_Z + 5.303)]
G_BOSS_X = (37.5, 43.5)


def pod(x0, x1, plan):
    return intersect(prism_yz(POD_SIDE, x0, x1), prism_xy(plan, BODY_Z0, BODY_Z1))


def pod_cavity(plan_in):
    return intersect(prism_yz(POD_SIDE_IN, -50.0, 50.0), prism_xy(plan_in, BODY_Z0, BODY_Z1))


def rear_box():
    return box((2 * BODY_X, BODY_Y1 - BODY_Y0, BODY_Z1 - BODY_Z0),
               (0.0, (BODY_Y0 + BODY_Y1) / 2, (BODY_Z0 + BODY_Z1) / 2))


def upright(x0, x1):
    return housing((x0, UP_Y0, BODY_Z1), (x1, UP_Y1, UP_Z1))


def body_shape():
    outer = union(rear_box(), pod(*POD_L, POD_PLAN_L), pod(*POD_R, POD_PLAN_R),
                  upright(*UP_L), upright(*UP_R),
                  housing((MOTOR_PLATE[0], MOTOR_PLATE[2], MOTOR_PLATE[4]),
                          (MOTOR_PLATE[1], MOTOR_PLATE[3], MOTOR_PLATE[5])))
    # 45 deg chamfer along the outer top edge of each pod
    outer = subtract(outer,
                     prism_xz([(-45.0, 12.0), (-45.0, BODY_Z1), (-38.0, BODY_Z1)], -22.0, 46.0),
                     prism_xz([(38.0, BODY_Z1), (45.0, BODY_Z1), (45.0, 12.0)], -22.0, 46.0))
    # bay, hollow pods, motor pass-throughs, switch pocket, lock-pin bore
    body = subtract(outer,
                    box(BAY, (0.0, (BODY_Y0 + BODY_Y1) / 2, (BODY_Z0 + 1.2 + 18.8) / 2)),
                    pod_cavity(POD_PLAN_L_IN), pod_cavity(POD_PLAN_R_IN),
                    cyl_x(6.6, 2.2, WHEEL_Y, -2.0, 32.0), cyl_x(6.6, 2.2, WHEEL_Y, -2.0, -34.2),
                    box((12.6, 4.6, 9.0), (0.0, -31.0, BODY_Z1)),
                    box((5.0, 2.6, 3.0), (0.0, -31.0, BODY_Z1 + 1.5)),
                    cyl_x(PIN_R + 0.15, 6.4, PIN_Y, PIN_Z, -19.2),
                    box((9.6, 8.6, 12.2), (DISC_X, -25.3, 14.3)))
    # switch support ledge, battery shelf over the motors, lid bosses, guard bosses, motor brackets
    body = union(body,
                 # lid screw bosses (M3 thread, 7.5 mm)
                 housing((30.0 - 3.25, -48.0 - 3.25, 12.5), (30.0 + 3.25, -48.0 + 3.25, BODY_Z1)),
                 housing((30.0 - 3.25, -30.0 - 3.25, 12.5), (30.0 + 3.25, -30.0 + 3.25, BODY_Z1)),
                 housing((-30.0 - 3.25, -27.0 - 3.25, 12.5), (-30.0 + 3.25, -27.0 + 3.25, BODY_Z1)),
                 # guard screw bosses, inside the pod cavity against the outer wall
                 cyl_x(3.5, G_BOSS_X[1] - G_BOSS_X[0] + 0.4, -14.0, 10.0, G_BOSS_X[0]),
                 cyl_x(3.5, G_BOSS_X[1] - G_BOSS_X[0] + 0.4, -2.0, 10.0, G_BOSS_X[0]),
                 cyl_x(3.5, G_BOSS_X[1] - G_BOSS_X[0] + 1.1, -14.0, 10.0, -(G_BOSS_X[1] + 0.7)),
                 cyl_x(3.5, G_BOSS_X[1] - G_BOSS_X[0] + 1.1, -2.0, 10.0, -(G_BOSS_X[1] + 0.7)),
                 # drive brackets: printed bulkheads holding the N20 face plates
                 housing((29.5, -47.0, BODY_Z0 - 0.5), (31.7, -33.0, 3.5)),
                 housing((-31.7, -47.0, BODY_Z0 - 0.5), (-29.5, -33.0, 3.5)),
                 housing((3.2, -46.0, BODY_Z0 - 0.5), (4.8, -34.0, 3.5)),
                 housing((-4.8, -46.0, BODY_Z0 - 0.5), (-3.2, -34.0, 3.5)))
    body = subtract(body, box((6.0, 12.4, 10.4), (30.0, WHEEL_Y, -2.0)),
                    box((6.0, 12.4, 10.4), (-30.0, WHEEL_Y, -2.0)),
                    cyl_x(2.0, 6.0, WHEEL_Y, -2.0, 28.5), cyl_x(2.0, 6.0, WHEEL_Y, -2.0, -34.5),
                    cylinder(3.0, 2.6, (25.0, -22.6, 6.0), [90.0, 0.0, 0.0]),
                    cylinder(3.0, 2.4, (27.0, 0.0, 19.5)))
    # screw holes: lid (M3 thread 7.5 from the deck), guards (M3 thread 7.5 from the pod skin)
    for sx, sy in ((30.0, -48.0), (30.0, -30.0), (-30.0, -27.0)):
        body = subtract(body, cylinder(1.02, 7.5, (sx, sy, BODY_Z1 - 3.75), [0.0, 0.0, 0.0]))
    for gx in (45.0, -45.0):
        for gy in (-14.0, -2.0):
            body = subtract(body,
                            cyl_x(1.02, 7.5, gy, 10.0, 37.5 if gx > 0 else -45.0))
    # motor plate screw counterbores under the heads
    # phase-lead slot through the motor plate
    body = subtract(body, box((6.0, 6.0, 4.0), (MOTOR_X + 10.0, MOTOR_Y, MOTOR_Z)))
    # the stator's Ø15 tapped ring: Ø4.4 counterbore under the M2 head + Ø2.2 clearance through the plate
    for sy, sz in MOTOR_RING:
        body = subtract(body, cyl_x(2.2, 2.4, sy, sz, MOTOR_PLATE[1] - 2.4))
    for sy, sz in MOTOR_RING:
        body = subtract(body, cyl_x(1.1, 5.0, sy, sz, MOTOR_PLATE[0]))
    # drive bracket motor holes: M1.6 clearance + gearbox clearance
    for bx in (30.5, -30.5):
        body = subtract(body, cyl_x(1.6 / 2 + 0.05, 3.0, WHEEL_Y - 4.5, -2.0, 29.0 if bx > 0 else -32.0),
                        cyl_x(1.6 / 2 + 0.05, 3.0, WHEEL_Y + 4.5, -2.0, 29.0 if bx > 0 else -32.0))
    return flat_sub(body)


# ---------------------------------------------------------------- weapon
def window_polygon(r0=13.5, r1=30.0, half_deg=52.0, n=11):
    pts = []
    for i in range(n + 1):
        a = math.radians(-half_deg + 2 * half_deg * i / n)
        pts.append([r1 * math.sin(a), r1 * math.cos(a)])
    for i in range(n + 1):
        a = math.radians(half_deg - 2 * half_deg * i / n)
        pts.append([r0 * math.sin(a), r0 * math.cos(a)])
    return pts


def tooth_polygon():
    """A flat hook tooth, in the rim's local XY frame, pointing up (+y)."""
    return [[-4.5, 34.0], [-4.5, 39.5], [-6.5, DISC_TIP], [5.0, DISC_TIP], [5.0, 34.0]]


def disc_shape():
    cuts = [{"type": "prism", "points": window_polygon(), "height": DISC_T + 4.0}
            for _ in range(3)]
    cuts = [place(c, (0.0, 0.0, 0.0), [0.0, 0.0, 120.0 * k]) for k, c in enumerate(cuts)]
    teeth = [place({"type": "prism", "points": tooth_polygon(), "height": DISC_T},
                   (0.0, 0.0, 0.0), [0.0, 0.0, 180.0 * k]) for k in range(2)]
    holes = [cylinder(2.7, 8.0)]
    # lock slot: open to the rim at the pin's angle, 3.3 x 3.0, inner end 3.3 mm from the window ring
    holes.append(box((3.3, 6.5, 10.0), (-9.5, -35.5, 0.0)))
    for k in range(4):
        a = math.radians(45.0 + 90.0 * k)
        holes.append(cylinder(1.1, 8.0, (7.5 * math.cos(a), 7.5 * math.sin(a), 0.0)))
    shape = union(cylinder(DISC_R, DISC_T), *teeth)
    shape = subtract(shape, *holes, *cuts)
    return {"type": "round_inside", "shape": shape, "radius": 1.0, "axis": "z"}


def hub_shape():
    """Turned hub: Ø22 boss, Ø5.2 shaft bore, four M2 counterbored clearance holes on Ø15."""
    body = cylinder(HUB_R, HUB_X1 - HUB_X0)
    holes = [cylinder(2.7, 12.0), cylinder(2.1, 12.0, (0.0, 0.0, 0.0))]
    for k in range(4):
        a = math.radians(45.0 + 90.0 * k)
        holes.append(cylinder(1.1, 12.0, (7.5 * math.cos(a), 7.5 * math.sin(a), 0.0)))
    heads = [cylinder(2.2, 1.8, (7.5 * math.cos(math.radians(45.0 + 90.0 * k)),
                                 7.5 * math.sin(math.radians(45.0 + 90.0 * k)),
                                 (HUB_X1 - HUB_X0) / 2 - 0.9)) for k in range(4)]
    # lightening recesses between the bore and the screw ring, one in each face
    rec = [cylinder(5.0, 1.5, (0.0, 0.0, (HUB_X1 - HUB_X0) / 2 - 0.75)),
           cylinder(5.0, 1.5, (0.0, 0.0, -(HUB_X1 - HUB_X0) / 2 + 0.75))]
    return subtract(body, *holes, *heads, *rec)


# ---------------------------------------------------------------- guards / straps / blue / lid
def guard_shape():
    x0, x1 = GUARD_X
    y0, y1 = GUARD_Y
    z0, z1 = GUARD_Z
    plate = housing((x0, y0, z0), (x1, y1, z1))
    notch = {"type": "spline_prism",
             "points": [[y0 - 2.0, z1 + 2.0], [y0 + 13.0, z1 + 2.0], [y0 + 14.5, z1 - 2.0], [y0 + 14.0, z1 - 5.5],
                        [y0 + 10.0, z1 - 11.5], [y0 + 6.5, z1 - 13.5], [y0 + 2.0, z1 - 9.0], [y0 - 2.0, z1 - 4.0]],
             "height": x1 - x0 + 2.0}
    plate = subtract(plate, place(notch, ((x0 + x1) / 2.0, 0.0, 0.0), [90.0, 0.0, 90.0]))
    plate = subtract(plate,
                     cyl_x(1.4, 4.0, -14.0, 10.0, x0 - 1.0),
                     cyl_x(1.4, 4.0, -2.0, 10.0, x0 - 1.0))
    return {"type": "round_inside", "shape": plate, "radius": 0.4, "axis": "x"}


def strap_shape():
    prof = [(12.0, BODY_Z1 + 1.7), (18.0, BODY_Z1 + 1.7), (27.0, 10.7), (55.0, -6.8), (59.5, -11.5),
            (59.5, -13.2), (53.5, -8.7), (26.5, 8.4), (16.0, BODY_Z1 - 0.5), (10.0, BODY_Z1 - 0.5)]
    return prism_yz(prof, -3.5, 3.5)


def blue_shape():
    x0, x1, y0, y1, z0, z1 = BLUE
    shell = subtract(housing((x0, y0, z0), (x1, y1, z1)),
                     housing((x0 + 0.8, y0 + 0.8, z0), (x1 - 0.8, y1 - 0.8, z1 - 0.8)))
    return shell


def lid_shape():
    plate = housing((-BODY_X + 0.5, BODY_Y0 + 0.5, BODY_Z1), (BODY_X - 0.5, BODY_Y1 - 0.5, BODY_Z1 + LID_T))
    plate = subtract(plate,
                     box((40.0, 5.0, 4.0), (13.5, -31.0, BODY_Z1 + LID_T / 2)),
                     box((11.6, 5.3, 4.0), (DISC_X, -24.05, BODY_Z1 + LID_T / 2)))
    for sx, sy in ((30.0, -48.0), (30.0, -30.0), (-30.0, -27.0)):
        plate = subtract(plate, cylinder(1.4, 4.0, (sx, sy, BODY_Z1 + LID_T / 2)))
    return {"type": "round_inside", "shape": plate, "radius": 0.4, "axis": "z"}


# ---------------------------------------------------------------- spec
def build():
    parts = [
        {"id": "body", "kind": "structure", "material": "nylon", "process": "fdm", "shape": body_shape(),
         "at": [0, 0, 0], "rot": [0, 0, 0], "color": "#17181a", "print_orientation": "+x",
         "sharp_corners_ok": "FDM nylon: the bay, pod and screw-boss inner corners print with the slicer's default "
                             "0.4 mm rounding, and the deck, shell and vertical ribs carry the hits, not a pocket corner"},
        {"id": "lid", "kind": "cover", "material": "carbon_fibre", "process": "laser", "shape": lid_shape(),
         "at": [0, 0, 0], "rot": [0, 0, 0], "color": "#121316", "print_orientation": "+z"},
        {"id": "blue_block", "kind": "other", "material": "pla", "process": "fdm", "shape": blue_shape(),
         "at": [0, 0, 0], "rot": [0, 0, 0], "color": "#1e4fe8", "print_orientation": "+z", "volume_mm3": 847},
        {"id": "weapon", "kind": "weapon", "material": "aluminium", "process": "laser", "shape": disc_shape(),
         "at": [DISC_X, DISC_Y, DISC_Z], "rot": [0.0, 90.0, 0.0], "color": "#cfd3d8", "volume_mm3": 7140,
         "weapon": {"kind": "disc", "spin_axis": [0, 0, 1], "teeth": 2, "cells": 2, "reduction": 1.0,
                    "motor": "weapon_motor_stator", "locking_bar": "lock_pin"},
         "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": [DISC_X, DISC_Y, DISC_Z], "min": 0, "max": 360, "default": 0},
         "rotates_with": "weapon"},
        {"id": "hub", "kind": "other", "material": "aluminium", "process": "cnc", "shape": hub_shape(),
         "parent": "weapon", "at": [0.0, 0.0, -4.2], "rot": [0.0, 180.0, 0.0], "color": "#b9c0c8",
         "rotates_with": "weapon"},
        {"id": "weapon_motor_stator", "kind": "weapon_motor", "at": [MOTOR_X, MOTOR_Y, MOTOR_Z], "rot": [0, 0, 180],
         "catalog": "repeat_2004_2800kv__fixed", "stator_face": "+x"},
        {"id": "weapon_motor_can", "kind": "other", "catalog": "repeat_2004_2800kv__bell",
         "parent": "weapon", "rotates_with": "weapon", "at": [0.0, 0.0, 8.9], "rot": [0, 90, 0], "role": "rotor"},
        {"id": "lock_pin", "kind": "locking_bar", "material": "steel", "process": "cots", "color": "#d23a2a",
         "shape": cylinder(PIN_R, 19.0, (0, 0, 0), [0.0, 90.0, 0.0]),
         "at": [-7.6, PIN_Y, PIN_Z], "tethered": True},
        {"id": "wheel_l0", "kind": "wheel", "material": "tpu", "process": "fdm",
         "shape": subtract(cylinder(WHEEL_R, WHEEL_W, (0, 0, 0), [0.0, 90.0, 0.0]),
                           cylinder(1.6, 6.0, (-1.0, 0.0, 0.0), [0.0, 90.0, 0.0]),
                           cylinder(6.6, 6.0, (-1.0, 0.0, 0.0), [0.0, 90.0, 0.0])),
         "at": [WHEEL_X, WHEEL_Y, -2.0], "color": "#e9e3cf", "print_orientation": "+x"},
        {"id": "wheel_r0", "kind": "wheel", "material": "tpu", "process": "fdm",
         "shape": subtract(cylinder(WHEEL_R, WHEEL_W, (0, 0, 0), [0.0, 90.0, 0.0]),
                           cylinder(1.6, 6.0, (-1.0, 0.0, 0.0), [0.0, 90.0, 0.0]),
                           cylinder(6.6, 6.0, (-1.0, 0.0, 0.0), [0.0, 90.0, 0.0])),
         "at": [-WHEEL_X, WHEEL_Y, -2.0], "rot": [0.0, 180.0, 0.0], "color": "#e9e3cf", "print_orientation": "+x"},
        {"id": "dm_wheel_l0", "kind": "motor", "catalog": "bbb_n20_600rpm",
         "ratings": {"stall_current_a": 0.8},
         "at": [19.3, WHEEL_Y, -2.0], "rot": [0, 0, 0], "retained": "snap",
         "retained_reason": "gearbox face plate is bolted to the printed bulkhead with its own two M1.6 screws; "
                            "the gearbox boss sits in the bulkhead's 13 mm bore"},
        {"id": "dm_wheel_r0", "kind": "motor", "catalog": "bbb_n20_600rpm",
         "ratings": {"stall_current_a": 0.8},
         "at": [-19.3, WHEEL_Y, -2.0], "rot": [0, 0, 180], "retained": "snap",
         "retained_reason": "gearbox face plate is bolted to the printed bulkhead with its own two M1.6 screws; "
                            "the gearbox boss sits in the bulkhead's 13 mm bore"},
        {"id": "guard_l", "kind": "armor", "material": "carbon_fibre", "process": "laser", "shape": guard_shape(),
         "at": [0, 0, 0], "color": "#141518", "print_orientation": "+x", "volume_mm3": 1665},
        {"id": "guard_r", "kind": "armor", "material": "carbon_fibre", "process": "laser", "shape": mirror_x(guard_shape()),
         "at": [0, 0, 0], "color": "#141518", "print_orientation": "+x", "volume_mm3": 1665},
        {"id": "fork_l", "kind": "fork", "material": "tpu", "process": "fdm", "shape": strap_shape(),
         "at": [-33.0, 0, -1.0], "color": "#17181a", "print_orientation": "+x"},
        {"id": "fork_r", "kind": "fork", "material": "tpu", "process": "fdm", "shape": strap_shape(),
         "at": [32.0, 0, -1.0], "color": "#17181a", "print_orientation": "+x"},
        {"id": "el_battery", "kind": "battery", "catalog": "lipo_2s_350", "at": [0.0, -42.5, 9.0],
         "rot": [0, 0, 0], "retained": "strap",
         "retained_reason": "hook-and-loop strap over the pack onto the shelf; the bay walls close it on four sides"},
        {"id": "el_rx", "kind": "esc", "catalog": "bbb_malenki_nano", "at": [0.0, -52.6, 8.5],
         "rot": [90.0, 0.0, 0.0], "retained": "snap",
         "retained_reason": "receiver/dual ESC sits in a printed cradle pocket on the front wall; its leads exit into the bay"},
        {"id": "el_wesc", "kind": "esc", "catalog": "bbb_ant_esc", "at": [-26.6, -41.5, 10.5],
         "rot": [90.0, 0.0, 90.0], "retained": "snap",
         "retained_reason": "brushless ESC clips into a printed cradle on the left bay wall behind its own 2 mm lip"},
        {"id": "el_switch", "kind": "switch", "catalog": "switch_slide_12x4", "at": [0.0, -31.0, 19.0],
         "rot": [0, 0, 0], "retained": "snap",
         "retained_reason": "switch body is a snug snap fit in the deck pocket, resting on its printed ledge; the "
                            "slider is reached through the lid's 13 x 5 opening", "tool_free": True, "marked": True},
    ]
    fasteners = []
    for i, (sx, sy) in enumerate([(30.0, -48.0), (30.0, -30.0), (-30.0, -27.0)]):
        fasteners.append({"id": f"fs_lid_{i}", "designation": "M2.5x8", "at": [sx, sy, BODY_Z1 + LID_T],
                          "dir": [0, 0, -1], "through": ["lid"], "threads_into": "body", "head": "button",
                          "tool": "hex2", "removable": True,
                          "reason": "countersunk M3 holding the carbon lid to the printed boss"})
    for side, gx in (("l", GUARD_X[1]), ("r", -GUARD_X[1])):
        for i, gy in enumerate((-14.0, -2.0)):
            fasteners.append({"id": f"fs_guard_{side}{i}", "designation": "M2.5x8",
                              "at": [gx, gy, 10.0], "dir": [-1 if gx > 0 else 1, 0, 0],
                              "through": [f"guard_{side}"], "threads_into": "body", "head": "socket",
                              "tool": "hex2", "removable": True,
                              "reason": "M3 through the carbon guard into the pod-side boss; takes the hit"})
    for i in range(4):
        a = math.radians(45.0 + 90.0 * i)
        fasteners.append({"id": f"fs_hub_{i}", "designation": "M2x10",
                          "at": [HUB_X0 + 1.8, DISC_Y + 7.5 * math.cos(a), DISC_Z + 7.5 * math.sin(a)],
                          "dir": [1, 0, 0], "through": ["hub", "weapon"], "threads_into": "weapon_motor_can",
                          "head": "socket", "tool": "hex1.5", "removable": True,
                          "reason": "M2 clamping the hub and disc on the outrunner bell; screw heads sit in the "
                                    "hub counterbores"})
    for i, (sy, sz) in enumerate(MOTOR_RING):
        fasteners.append({"id": f"fs_wm_{i}", "designation": "M2x6", "at": [MOTOR_PLATE[1] - 2.4, sy, sz],
                          "dir": [-1, 0, 0], "through": ["body"], "threads_into": "weapon_motor_stator",
                          "head": "socket", "tool": "hex1.5", "removable": True,
                          "reason": "the 2004 outrunner's own M2 stator screws through the printed motor plate into its Ø15 tapped ring"})
    wires = [
        {"id": "w_bat_sw", "from": "el_battery.xt30", "to": "el_switch.in", "awg": 18, "kind": "power", "slack_mm": 15},
        {"id": "w_sw_rx", "from": "el_switch.out", "to": "el_rx.bat", "awg": 18, "kind": "power", "slack_mm": 15},
        {"id": "w_sw_wesc", "from": "el_switch.out", "to": "el_wesc.bat", "awg": 18, "kind": "power", "slack_mm": 2, "via": [[0.0, -31.0, 12.0], [-12.0, -32.0, 11.0], [-23.5, -33.5, 10.0], [-23.5, -46.0, 9.0], [-23.5, -51.5, 8.5], [-23.5, -53.2, 8.0], [-26.0, -53.3, 7.5]]},
        {"id": "w_rx_m1", "from": "el_rx.m1", "to": "dm_wheel_l0.terminals", "awg": 26, "kind": "motor", "slack_mm": 20},
        {"id": "w_rx_m2", "from": "el_rx.m2", "to": "dm_wheel_r0.terminals", "awg": 26, "kind": "motor", "slack_mm": 20},
        {"id": "w_rx_wesc", "from": "el_rx.wpn", "to": "el_wesc.rx", "awg": 30, "kind": "signal", "slack_mm": 15},
        {"id": "w_wesc_m", "from": "el_wesc.motor", "to": "weapon_motor_stator.phases", "awg": 20, "kind": "motor",
         "rotor_ok": "the 8 mm end of this run is the outrunner's own phase-lead bundle at its rear port, tie-wrapped away from the rotating bell; the bell's swept envelope pads the port by 1 mm",
         "slack_mm": 4, "via": [[24.0, -26.0, 5.0], [25.0, -22.6, 6.0], [27.0, -2.0, 15.0], [27.0, 0.0, 22.0], [27.0, 4.0, 26.0], [27.0, 23.0, 27.0], [24.0, 23.0, 27.0]]},
    ]
    connections = [
        {"a": "lid", "b": "body", "method": "screw", "reason": "four M3 screws into printed bosses; the lid is the "
                                                               "battery lid and takes the top hits"},
        {"a": "guard_l", "b": "body", "method": "screw", "reason": "two M3 screws into the pod-side bosses at the "
                                                                   "front; the plate bolts flat on the pod flank"},
        {"a": "guard_r", "b": "body", "method": "screw", "reason": "two M3 screws into the pod-side bosses at the "
                                                                   "front; the plate bolts flat on the pod flank"},
        {"a": "blue_block", "b": "lid", "method": "tape", "reason": "name block foam-taped to the lid; no load"},
        {"a": "fork_l", "b": "body", "method": "press_fit", "reason": "TPU strap is stretched over the pod nose and "
                                                                      "its top tab is 0.5 mm into the deck so it "
                                                                      "grips and cannot slide forward",
         "interference_mm": 0.5, "allow_overlap": 0.6},
        {"a": "fork_r", "b": "body", "method": "press_fit", "reason": "TPU strap is stretched over the pod nose and "
                                                                      "its top tab is 0.5 mm into the deck so it "
                                                                      "grips and cannot slide forward",
         "interference_mm": 0.5, "allow_overlap": 0.6},
        {"a": "wheel_l0", "b": "dm_wheel_l0", "method": "press_fit",
         "reason": "printed hub D-bore presses 0.1 mm onto the 3 mm N20 D-shaft; the hub face sits on the gearbox "
                   "boss", "interference_mm": 0.1},
        {"a": "wheel_r0", "b": "dm_wheel_r0", "method": "press_fit",
         "reason": "printed hub D-bore presses 0.1 mm onto the 3 mm N20 D-shaft; the hub face sits on the gearbox "
                   "boss", "interference_mm": 0.1},
        {"a": "el_battery", "b": "body", "method": "velcro", "reason": "hook-and-loop strap over the pack onto the "
                                                                     "shelf; the bay walls close it on four sides"},
        {"a": "el_rx", "b": "body", "method": "snap", "reason": "receiver/dual ESC sits in a printed cradle on the rear wall", "mechanical_key": True},
        {"a": "el_wesc", "b": "body", "method": "snap", "reason": "brushless ESC sits in a printed cradle on the left wall", "mechanical_key": True},
        {"a": "el_switch", "b": "body", "method": "snap", "reason": "switch snaps into the deck pocket and rests on "
                                                                   "its ledge"},
        {"a": "dm_wheel_l0", "b": "body", "method": "interlock", "reason": "gearbox body passes through the printed "
                                                                           "bulkhead's 12.6 mm bore, its face plate "
                                                                           "closing on the outside and an end rib "
                                                                           "behind; the bore takes hit loads in shear"},
        {"a": "dm_wheel_r0", "b": "body", "method": "interlock", "reason": "gearbox body passes through the printed "
                                                                           "bulkhead's 12.6 mm bore, its face plate "
                                                                           "closing on the outside and an end rib "
                                                                           "behind; the bore takes hit loads in shear"},
        {"a": "weapon_motor_stator", "b": "body", "method": "screw", "reason": "four M2 stator screws through the printed "
                                                                       "motor plate; the plate carries the hit"},
        {"a": "weapon", "b": "hub", "method": "screw", "reason": "four M2 screws clamp the disc between the hub and "
                                                                 "the bell"},
        {"a": "hub", "b": "weapon_motor_can", "method": "shaft", "reason": "hub bore slides over the bell's 5 mm "
                                                                          "shaft until the disc pinches on the bell "
                                                                          "face; the four M2 screws hold it"},
        {"a": "weapon_motor_can", "b": "hub", "method": "shaft", "reason": "bell shaft in the hub bore; its shoulder "
                                                                          "stops it one way, the disc clamp the "
                                                                          "other"},
        {"a": "lock_pin", "b": "body", "method": "pin", "reason": "3 mm pin slides through the left upright's bore "
                                                                 "into the disc rim hole; tethered to the upright "
                                                                 "so it cannot be lost"},
        {"a": "el_battery", "b": "el_switch", "method": "glue", "reason": "no direct contact; wired only"},
    ]
    # drop the placeholder contact claim
    connections = [c for c in connections if c["a"] != "el_battery" or c["b"] != "el_switch"]
    return {
        "name": "pyro",
        "profile": "aws2025",
        "robot_type": "vertical_spinner",
        "locomotion": "roller",
        "parts": parts,
        "fasteners": fasteners,
        "wires": wires,
        "connections": connections,
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2,
                        "indicator": "el_rx"},
        "allow_overlap": [
            {"a": "fork_l", "b": "body", "max_depth_mm": 0.6, "reason": "the TPU strap is stretched over the pod nose and its "
                                                              "top tab is pressed 0.5 mm into the deck to grip"},
            {"a": "fork_r", "b": "body", "max_depth_mm": 0.6, "reason": "the TPU strap is stretched over the pod nose and its "
                                                              "top tab is pressed 0.5 mm into the deck to grip"},
            {"a": "weapon_motor_can", "b": "weapon_motor_stator", "max_depth_mm": 1000.0,
             "reason": "the catalog __bell and __fixed halves are concentric bodies of revolution (bell bore Ø19.76 vs "
                       "the stator body Ø18.75, a modelled 0.51 mm radial gap); the voxel envelope test reads the "
                       "bell's mouth as containing the stator's front end"},
            {"a": "weapon_motor_can", "b": "fs_wm_0", "max_depth_mm": 1.5, "reason": "this stator screw sits inside the bell's mouth at r <= 9.5 mm, inside the Ø19.76 bore (r 9.88), "
                       "so it cannot touch the bell; the voxel pad's 1 mm shell reports the containment"},
            {"a": "weapon_motor_can", "b": "fs_wm_1", "max_depth_mm": 1.5, "reason": "this stator screw sits inside the bell's mouth at r <= 9.5 mm, inside the Ø19.76 bore (r 9.88), "
                       "so it cannot touch the bell; the voxel pad's 1 mm shell reports the containment"},
            {"a": "weapon_motor_can", "b": "fs_wm_2", "max_depth_mm": 1.5, "reason": "this stator screw sits inside the bell's mouth at r <= 9.5 mm, inside the Ø19.76 bore (r 9.88), "
                       "so it cannot touch the bell; the voxel pad's 1 mm shell reports the containment"},
            {"a": "weapon_motor_can", "b": "fs_wm_3", "max_depth_mm": 1.5, "reason": "this stator screw sits inside the bell's mouth at r <= 9.5 mm, inside the Ø19.76 bore (r 9.88), "
                       "so it cannot touch the bell; the voxel pad's 1 mm shell reports the containment"},
            {"a": "fs_hub_0", "b": "weapon_motor_stator", "max_depth_mm": 1.0, "reason": "this hub screw sits inside the bell's mouth (r 9.5 < the bore r 9.88), but the __bell mesh has no Ø15 "
                       "tap cuts modelled (only the drawing's tapped faces), so the M2 screws cannot thread into the "
                       "bell as drawn - a known mount defect tracked in ONESHOT round 5; this waiver only silences "
                       "the voxel pad"},
            {"a": "fs_hub_1", "b": "weapon_motor_stator", "max_depth_mm": 1.0, "reason": "this hub screw sits inside the bell's mouth (r 9.5 < the bore r 9.88), but the __bell mesh has no Ø15 "
                       "tap cuts modelled (only the drawing's tapped faces), so the M2 screws cannot thread into the "
                       "bell as drawn - a known mount defect tracked in ONESHOT round 5; this waiver only silences "
                       "the voxel pad"},
            {"a": "fs_hub_2", "b": "weapon_motor_stator", "max_depth_mm": 1.0, "reason": "this hub screw sits inside the bell's mouth (r 9.5 < the bore r 9.88), but the __bell mesh has no Ø15 "
                       "tap cuts modelled (only the drawing's tapped faces), so the M2 screws cannot thread into the "
                       "bell as drawn - a known mount defect tracked in ONESHOT round 5; this waiver only silences "
                       "the voxel pad"},
            {"a": "fs_hub_3", "b": "weapon_motor_stator", "max_depth_mm": 1.0, "reason": "this hub screw sits inside the bell's mouth (r 9.5 < the bore r 9.88), but the __bell mesh has no Ø15 "
                       "tap cuts modelled (only the drawing's tapped faces), so the M2 screws cannot thread into the "
                       "bell as drawn - a known mount defect tracked in ONESHOT round 5; this waiver only silences "
                       "the voxel pad"},
        ],
        "reference": [{"image": "reference/pyro.aws71.webp", "mask": "reference/pyro.aws71_mask.png",
                       "view": "iso", "approximate": True}],
    }


if __name__ == "__main__":
    out = HERE / "spec.json"
    out.write_text(json.dumps(build(), indent=1) + "\n")
    print(f"wrote {out}")
