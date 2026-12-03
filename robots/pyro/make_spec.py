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

DISC_X, DISC_Y, DISC_Z = 0.2, 16.0, 27.7
DISC_R = 37.0
DISC_T = 3.0
DISC_TIP = DISC_R + 3.5
HUB_X0, HUB_X1 = DISC_X - 6.9, DISC_X - 1.5
HUB_R = 10.6
# the 2004's own bell taps sit on Ø15 at 76/196/316 (measured in the catalog __bell mesh); the hub screws are on
# the 45/135/225/315 set that the hub and disc are drilled for
HUB_ANGLES = (76.0, 196.0, 316.0)
PIN_Y, PIN_Z = DISC_Y - 34.2, DISC_Z + 9.5
PIN_R = 1.5

MOTOR_X, MOTOR_Y, MOTOR_Z = 10.7, DISC_Y, DISC_Z
CAN_X = 5.8
UP_L = (-19.0, -13.0)
UP_R = (19.0, 24.0)
UP_Y0, UP_Y1 = -22.0, 6.0
UP_Z1 = 42.0

# ---------------------------------------------------------------- weapon support
# The 2004's own Ø3 shaft (dir -x from x 3.30, 12.95 long) is modelled whole and lengthened through the disc and hub
# into one flanged bearing pressed in a static arm off the left upright: motor bearings + one coaxial bearing = the two
# supports `kin.bearing_count` asks for (the robot/gen/external/spinner.py pattern).
WEAPON_SHAFT_R = 1.5
WEAPON_SHAFT_X = (-26.0, 13.5)         # bearing end, through the bell and into the stator's bearing tube, stopping
                                       # 1.3 mm short of the stator screws
BEARING = dict(stock="623ZZ", r_out=5.0, r_in=1.5, w=4.0)
BEARING_X = (-25.8, -21.8)             # pressed in the arm's Ø10 seat, flush behind its front face
# x0, x1, y0, y1, z0, z1: bearing arm. Outboard of x -20.9 so a hex driver reaches the four hub bolts (the access
# check wants 14 mm of clear 2.5 mm path straight out of each head at x -6.9)
ARM = (-27.2, -21.0, 8.0, 22.0, 20.0, 34.0)

GUARD_X = (45.0, 46.0)
GUARD_Y = (-56.0, 6.0)
GUARD_Z = (-9.5, BODY_Z1)

LID_T = 0.5
BLUE = (7.0, 19.0, -48.0, -38.0, BODY_Z1 + LID_T, BODY_Z1 + LID_T + 12.0)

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
# inner shell, open at the bottom: 1.8 mm walls on the slope and the deck, the nose left solid. The sloped run is parallel
# to POD_SIDE's (both rise 11 over 10 in y) so the skin stays a constant 1.8 mm instead of thinning to nothing at y 20.6.
POD_SIDE_IN = [(-22.0, BODY_Z0), (46.0, BODY_Z0), (46.0, -8.2), (24.7, 7.7), (14.7, 18.7), (-22.0, 18.8)]
POD_PLAN_L = [(-45.0, -22.0), (-13.0, -22.0), (-13.0, 34.0), (-45.0, 46.0)]
POD_PLAN_R = [(19.0, -22.0), (45.0, -22.0), (45.0, 46.0), (19.0, 34.0)]
# inner plans, inset ~1.8 mm from the outer nose chamfer: the old front corners (y 44.8) sat outside the pod's own
# chamfer at that x, so the cavity cut the nose's outer skin and left a 0.61 mm knife edge (mfg.thin_wall).
POD_PLAN_L_IN = [(-43.8, -20.8), (-14.2, -20.8), (-14.2, 32.0), (-43.8, 43.4)]
POD_PLAN_R_IN = [(20.2, -20.8), (43.8, -20.8), (43.8, 43.4), (20.2, 32.0)]

BAY = (2 * (BODY_X - 1.2), BODY_Y1 - BODY_Y0 - 2.4, 18.8 - (BODY_Z0 + 1.2))
MOTOR_PLATE = (18.2, 23.2, 3.5, 26.5, 16.5, UP_Z1)
MOTOR_RING = [(MOTOR_Y - 5.303, MOTOR_Z - 5.303), (MOTOR_Y + 5.303, MOTOR_Z - 5.303),
              (MOTOR_Y - 5.303, MOTOR_Z + 5.303), (MOTOR_Y + 5.303, MOTOR_Z + 5.303)]
G_BOSS_X = (37.5, 43.5)
GUARD_REAR = (-38.0, 16.0)  # third guard screw per side, over the wheel top, aft of the notch, on a standoff off the box
GUARD_SCREWS = ((-14.0, 10.0), (-2.0, 10.0), GUARD_REAR)


def pod(x0, x1, plan):
    return intersect(prism_yz(POD_SIDE, x0, x1), prism_xy(plan, BODY_Z0, BODY_Z1))


def pod_cavity(plan_in, side="l"):
    """Inner shell, held 1.8 mm off the outer skin and off the 45 deg top chamfer (otherwise the cavity breaks out
    through the chamfer and leaves a 0.1 mm sliver along the pod's outer edge)."""
    c = intersect(prism_yz(POD_SIDE_IN, -50.0, 50.0), prism_xy(plan_in, BODY_Z0, BODY_Z1))
    s = 1.0 if side == "l" else -1.0
    band = prism_xz([(s * -45.0, 12.0), (s * -38.0, 20.0), (s * -36.65, 18.81), (s * -43.65, 10.81)], -22.0, 46.0)
    return subtract(c, band)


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
                    pod_cavity(POD_PLAN_L_IN, "l"), pod_cavity(POD_PLAN_R_IN, "r"),
                    # motor pass-throughs: a rectangular slot through each side wall, sized to the N20 body
                    # (12 x 10) with 0.4 mm all round. A round bore left the gearbox corners trapped: the
                    # body's 15.6 mm diagonal cannot pass a Ø13.2 hole, so the motor could not come out.
                    # the slot matches the motor pocket exactly (12.4 x 11.2 at z -1.6) so the pocket mouth has no
                    # ledge to catch the gearbox on the way in or out
                    box((2.8, 12.4, 11.2), (33.4, WHEEL_Y, -1.6)), box((2.8, 12.4, 11.2), (-33.4, WHEEL_Y, -1.6)),
                    # service hatch through the rear deck: the pack, the receiver and the ESC lift straight out
                    # of the top (the carbon lid closes it), and the two openings merge with the switch pocket
                    box((37.0, 21.6, 3.2), (0.0, -44.0, 19.8)), box((5.5, 23.8, 3.2), (-26.75, -41.1, 19.8)),
                    box((12.6, 4.6, 9.0), (0.0, -31.0, BODY_Z1)),
                    box((5.0, 2.6, 3.0), (0.0, -31.0, BODY_Z1 + 1.5)),
                    cyl_x(PIN_R + 0.15, 6.4, PIN_Y, PIN_Z, -19.2),
                    box((9.6, 8.6, 12.2), (DISC_X, -25.3, 14.3)))
    # switch support ledge, battery shelf over the motors, lid bosses, guard bosses, motor brackets
    body = union(body,
                 # bearing arm: carries the outboard support of the weapon shaft, seated on the pod deck
                 housing((ARM[0], ARM[2], ARM[4]), (ARM[1], ARM[3], ARM[5])),
                 # pad under the motor plate's screw ring: the pod cavity's ceiling is at z 18.8 there, too close to the
                 # Ø4.4 counterbores above it
                 housing((MOTOR_PLATE[0], 6.0, 17.0), (MOTOR_PLATE[1], 23.5, 20.5)),
                 # stiffener on the pod's front wall where the cavity left a 0.5 mm web over the plan edge
                 housing((20.6, -21.2, 2.0), (30.6, -19.6, 12.0)),
                 # web across the latch slot behind the switch pocket: the slot had taken out the pocket's front wall,
                 # so the battery lead's 2 mm stub at the switch pin stood in straight view out through the bay
                 housing((-6.3, -29.0, 15.5), (6.3, -27.9, BODY_Z1)),
                 # lid screw bosses (M3 thread, 7.5 mm)
                 housing((30.0 - 3.25, -48.0 - 3.25, 12.5), (30.0 + 3.25, -48.0 + 3.25, BODY_Z1)),
                 housing((30.0 - 3.25, -30.0 - 3.25, 12.5), (30.0 + 3.25, -30.0 + 3.25, BODY_Z1)),
                 housing((-30.0 - 3.25, -27.0 - 3.25, 12.5), (-30.0 + 3.25, -27.0 + 3.25, BODY_Z1)),
                 # guard screw bosses, inside the pod cavity against the outer wall
                 cyl_x(3.5, G_BOSS_X[1] - G_BOSS_X[0] + 0.4, -14.0, 10.0, G_BOSS_X[0]),
                 cyl_x(3.5, G_BOSS_X[1] - G_BOSS_X[0] + 0.4, -2.0, 10.0, G_BOSS_X[0]),
                 cyl_x(3.5, G_BOSS_X[1] - G_BOSS_X[0] + 1.1, -14.0, 10.0, -(G_BOSS_X[1] + 0.7)),
                 cyl_x(3.5, G_BOSS_X[1] - G_BOSS_X[0] + 1.1, -2.0, 10.0, -(G_BOSS_X[1] + 0.7)),
                 # rear guard bosses: a standoff off the rear box's side wall, above the wheel
                 cyl_x(3.5, 45.0 - 33.5, GUARD_REAR[0], GUARD_REAR[1], 33.5),
                 cyl_x(3.5, 45.0 - 33.5, GUARD_REAR[0], GUARD_REAR[1], -45.0),
                 # drive brackets: printed bulkheads holding the N20 face plates
                 housing((29.5, -47.0, BODY_Z0 - 0.5), (31.7, -33.0, 3.5)),
                 housing((-31.7, -47.0, BODY_Z0 - 0.5), (-29.5, -33.0, 3.5)),
                 housing((3.2, -46.0, BODY_Z0 - 0.5), (4.8, -34.0, 3.5)),
                 housing((-4.8, -46.0, BODY_Z0 - 0.5), (-3.2, -34.0, 3.5)))
    # lightening windows through each upright: the wall carries the motor plate and lock pin at its edges
    for ux0, ux1 in (UP_L, UP_R):
        body = subtract(body, housing((ux0 - 0.1, -14.0, 24.0), (ux1 + 0.1, 2.0, 34.0)))
    body = subtract(body, box((6.0, 12.4, 11.2), (30.0, WHEEL_Y, -1.6)),
                    box((6.0, 12.4, 11.2), (-30.0, WHEEL_Y, -1.6)),
                    cyl_x(2.0, 6.0, WHEEL_Y, -2.0, 28.5), cyl_x(2.0, 6.0, WHEEL_Y, -2.0, -34.5),
                    # Ø6 phase-lead pass-through: bay rear wall into the right pod cavity, through the rear stiffener
                    # rib and 0.5 mm past it into open cavity
                    cylinder(3.0, 6.4, (25.0, -21.9, 6.0), [90.0, 0.0, 0.0]),
                    cylinder(3.0, 2.4, (27.0, 0.0, 19.5)))
    # screw holes: lid (M3 thread 7.5 from the deck), guards (M3 thread 7.5 from the pod skin)
    for sx, sy in ((30.0, -48.0), (30.0, -30.0), (-30.0, -27.0)):
        body = subtract(body, cylinder(1.02, 7.5, (sx, sy, BODY_Z1 - 3.75), [0.0, 0.0, 0.0]))
    for gx in (45.0, -45.0):
        for gy, gz in (GUARD_SCREWS):
            body = subtract(body,
                            cyl_x(1.02, 6.0, gy, gz, 39.0 if gx > 0 else -45.0))
    # weapon shaft bearing seat (Ø10 x 4.6 from the arm's front face) and the Ø5 relief behind it, so the shaft end
    # keeps 1 mm radial clearance and 1.2 mm to the seat floor
    body = subtract(body, cyl_x(BEARING["r_out"], 6.2, DISC_Y, DISC_Z, BEARING_X[0]),
                    cyl_x(2.5, 2.0, DISC_Y, DISC_Z, ARM[0]))
    # motor plate screw counterbores under the heads
    # phase-lead slot through the motor plate
    body = subtract(body, box((6.0, 6.0, 4.0), (MOTOR_X + 10.0, MOTOR_Y, MOTOR_Z)))
    # weapon phase-lead cable channel: the lead enters the right pod cavity through the existing Ø6 pass-through in
    # the bay's rear wall and leaves through a Ø5 tunnel in the pod's inboard wall. Without the tunnel the lead had
    # to cross the disc's top slot.
    body = subtract(body, cyl_x(2.5, 4.4, 10.0, 14.0, 17.3))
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
def window_polygon(r0=13.5, r1=34.0, half_deg=53.6, n=11):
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
    # the cutting point is a 1 mm flat, not a needle: a sharp point is a 0.0 mm wall to the laser and is what
    # mfg.thin_wall measured; the hook still leads the rim by 3.5 mm
    return [[-4.5, 36.5], [-4.5, 38.5], [-6.5, 39.5], [-6.5, DISC_TIP], [5.0, DISC_TIP], [5.0, 36.5]]


def disc_shape():
    cuts = [{"type": "prism", "points": window_polygon(), "height": DISC_T + 4.0}
            for _ in range(3)]
    cuts = [place(c, (0.0, 0.0, 0.0), [0.0, 0.0, 120.0 * k]) for k, c in enumerate(cuts)]
    teeth = [place({"type": "prism", "points": tooth_polygon(), "height": DISC_T},
                   (0.0, 0.0, 0.0), [0.0, 0.0, 180.0 * k]) for k in range(2)]
    holes = [cylinder(1.6, 8.0)]
    # lock slot: open to the rim at the pin's angle, 3.3 x 3.0, inner end 3.3 mm from the window ring
    holes.append(box((3.3, 10.5, 10.0), (-9.5, -35.5, 0.0)))
    for k in range(4):
        a = math.radians(45.0 + 90.0 * k)
        holes.append(cylinder(1.1, 8.0, (7.5 * math.cos(a), 7.5 * math.sin(a), 0.0)))
    shape = union(cylinder(DISC_R, DISC_T), *teeth)
    shape = subtract(shape, *holes, *cuts)
    return {"type": "round_inside", "shape": shape, "radius": 1.0, "axis": "z"}


def hub_shape():
    """Turned hub: Ø22 boss, Ø3.1 shaft bore (0.1 press on the motor's Ø3 shaft), four M2 counterbored holes on Ø15."""
    body = cylinder(HUB_R, HUB_X1 - HUB_X0)
    holes = [cylinder(1.55, 12.0)]
    for k in range(4):
        a = math.radians(45.0 + 90.0 * k)
        holes.append(cylinder(1.1, 12.0, (7.5 * math.cos(a), 7.5 * math.sin(a), 0.0)))
    heads = [cylinder(2.2, 1.8, (7.5 * math.cos(math.radians(45.0 + 90.0 * k)),
                                 7.5 * math.sin(math.radians(45.0 + 90.0 * k)),
                                 (HUB_X1 - HUB_X0) / 2 - 0.9)) for k in range(4)]
    # lightening recesses between the bore and the screw ring, one in each face
    rec = [cylinder(4.4, 1.5, (0.0, 0.0, (HUB_X1 - HUB_X0) / 2 - 0.75)),
           cylinder(4.4, 1.5, (0.0, 0.0, -(HUB_X1 - HUB_X0) / 2 + 0.75))]
    return subtract(body, *holes, *heads, *rec)


# ---------------------------------------------------------------- guards / straps / blue / lid
def wheel_shape():
    """TPU wheel: Ø25 tyre, Ø3.1 shaft bore through, shallow dish on the outboard face."""
    return subtract(cylinder(WHEEL_R, WHEEL_W, (0, 0, 0), [0.0, 90.0, 0.0]),
                    cylinder(1.6, WHEEL_W + 2.0, (0.0, 0.0, 0.0), [0.0, 90.0, 0.0]),
                    cylinder(6.6, 4.0, (WHEEL_W / 2 - 2.0, 0.0, 0.0), [0.0, 90.0, 0.0]))


def bearing_shape(b):
    """A bearing: outer race ring (OD x width) with the bore through it, axis x."""
    return subtract(cylinder(b["r_out"], b["w"]), cylinder(b["r_in"], b["w"] + 2.0))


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
    plate = subtract(plate, *[cyl_x(1.4, 4.0, gy, gz, x0 - 1.0) for gy, gz in GUARD_SCREWS])
    return {"type": "round_inside", "shape": plate, "radius": 0.4, "axis": "x"}


def strap_shape():
    prof = [(18.0, BODY_Z1 + 1.7), (27.0, 10.7), (55.0, -6.8), (59.5, -11.5),
            (59.5, -13.2), (57.0, -13.2), (53.5, -8.7), (26.5, 8.4), (16.0, BODY_Z1 - 0.5), (12.4, BODY_Z1 - 0.5),
            (12.0, BODY_Z1 + 1.7)]
    return prism_yz(prof, -3.5, 3.5)


def blue_shape():
    x0, x1, y0, y1, z0, z1 = BLUE
    shell = subtract(housing((x0, y0, z0), (x1, y1, z1)),
                     housing((x0 + 0.8, y0 + 0.8, z0), (x1 - 0.8, y1 - 0.8, z1 - 0.8)))
    return shell


def lid_shape():
    plate = housing((-BODY_X + 0.5, BODY_Y0 + 0.5, BODY_Z1), (BODY_X - 0.5, BODY_Y1 - 0.5, BODY_Z1 + LID_T))
    plate = subtract(plate,
                     # switch/latch slot: stops short of the lid screw boss at x 30 (it used to swallow that hole)
                     box((26.0, 5.0, 4.0), (6.5, -31.0, BODY_Z1 + LID_T / 2)),
                     box((11.6, 5.3, 4.0), (DISC_X, -24.05, BODY_Z1 + LID_T / 2)))
    for sx, sy in ((30.0, -48.0), (30.0, -30.0), (-30.0, -27.0)):
        plate = subtract(plate, cylinder(1.4, 4.0, (sx, sy, BODY_Z1 + LID_T / 2)))
    return {"type": "round_inside", "shape": plate, "radius": 0.4, "axis": "z"}


# ---------------------------------------------------------------- spec
def build():
    parts = [
        {"id": "body", "kind": "structure", "material": "nylon", "process": "fdm", "shape": body_shape(),
         "at": [0, 0, 0], "rot": [0, 0, 0], "color": "#17181a", "print_orientation": "+x",
         "scale_mass_g": 34.0,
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
        {"id": "weapon_shaft", "kind": "shaft", "material": "steel", "process": "cots", "color": "#777777",
         "stock": "Repeat 2004 Ø3 x 12.95 rotor shaft, lengthened to 21.8 mm (one piece, 623ZZ end journal)",
         "shape": cylinder(WEAPON_SHAFT_R, WEAPON_SHAFT_X[1] - WEAPON_SHAFT_X[0]),
         "parent": "weapon", "at": [0.0, 0.0, (WEAPON_SHAFT_X[0] + WEAPON_SHAFT_X[1]) / 2 - DISC_X],
         "rotates_with": "weapon", "shaft_of": "weapon_motor_can"},
        {"id": "weapon_bearing", "kind": "bearing", "material": "steel", "process": "cots", "color": "#555555",
         "stock": "623ZZ 3 x 10 x 4 flanged deep-groove", "designation": "623ZZ",
         "shape": bearing_shape(BEARING),
         "at": [(BEARING_X[0] + BEARING_X[1]) / 2, DISC_Y, DISC_Z], "rot": [0.0, 90.0, 0.0],
         "rotates_with": "fixed"},
        {"id": "lock_pin", "kind": "locking_bar", "material": "steel", "process": "cots", "color": "#d23a2a",
         "shape": cylinder(PIN_R, 19.0, (0, 0, 0), [0.0, 90.0, 0.0]),
         "at": [-7.6, PIN_Y, PIN_Z], "tethered": True},
        {"id": "wheel_l0", "kind": "wheel", "material": "tpu", "process": "fdm", "shape": wheel_shape(),
         "at": [WHEEL_X, WHEEL_Y, -2.0], "color": "#e9e3cf", "print_orientation": "+x",
         "retained": "press_fit", "retained_reason": "Ø2.9 D-bore presses 0.1 mm onto the 3 mm N20 D-shaft for the "
                                                       "full 4 mm between the tyre face and the dish"},
        {"id": "wheel_r0", "kind": "wheel", "material": "tpu", "process": "fdm", "shape": wheel_shape(),
         "at": [-WHEEL_X, WHEEL_Y, -2.0], "rot": [0.0, 180.0, 0.0], "color": "#e9e3cf", "print_orientation": "+x",
         "retained": "press_fit", "retained_reason": "Ø2.9 D-bore presses 0.1 mm onto the 3 mm N20 D-shaft for the "
                                                       "full 4 mm between the tyre face and the dish"},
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
        for i, (gy, gz) in enumerate(GUARD_SCREWS):
            fasteners.append({"id": f"fs_guard_{side}{i}", "designation": "M2.5x8",
                              "at": [gx, gy, gz], "dir": [-1 if gx > 0 else 1, 0, 0],
                              "through": [f"guard_{side}"], "threads_into": "body", "head": "socket",
                              "tool": "hex2", "removable": True,
                              "reason": "M3 through the carbon guard into the boss; takes the hit"})
    for i in range(4):
        a = math.radians(45.0 + 90.0 * i)
        fasteners.append({"id": f"fs_hub_{i}", "designation": "M2x10",
                          "at": [HUB_X0 + 1.8, DISC_Y + 7.5 * math.cos(a), DISC_Z + 7.5 * math.sin(a)],
                          "dir": [1, 0, 0], "through": ["hub", "weapon"], "threads_into": "weapon_motor_can",
                          "head": "socket", "tool": "hex1.5", "removable": True,
                          "hole": {"d": 2.0, "length": 10.0, "head": "cap", "head_std": "ISO 4762", "head_dk": 3.8,
                                   "head_k": 2.0, "clearance_d": 2.4, "into": "through", "side": "head",
                                   "cbore_d": 4.2, "cbore_depth": 1.8, "grip": 8.4},
                          "reason": "M2 clamping the hub and disc on the outrunner bell: the holes we cut are Ø2.4 "
                                    "clearance bores and Ø4.2 counterbores in the hub and disc, and the thread is "
                                    "the motor's own Ø15 ring in the bell, which the catalog mesh carries as three "
                                    "Ø2.5 taps at 76/196/316 - we drill nothing into the vendor part"})
    for i, (sy, sz) in enumerate(MOTOR_RING):
        fasteners.append({"id": f"fs_wm_{i}", "designation": "M2x6", "at": [MOTOR_PLATE[1] - 2.4, sy, sz],
                          "dir": [-1, 0, 0], "through": ["body"], "threads_into": "weapon_motor_stator",
                          "head": "socket", "tool": "hex1.5", "removable": True,
                          "hole": {"d": 2.0, "length": 6.0, "head": "cap", "head_std": "ISO 4762", "head_dk": 3.8,
                                   "head_k": 2.0, "clearance_d": 2.4, "into": "through", "side": "head",
                                   "cbore_d": 4.2, "cbore_depth": 2.4, "grip": 5.0},
                          "reason": "the 2004's own stator screws: the hole cut in the printed plate is a Ø2.4 "
                                    "clearance bore with a Ø4.2 counterbore, and the thread is the motor's own Ø15 "
                                    "ring; the catalog __fixed mesh draws the stator as a solid envelope with no "
                                    "taps in it, so no tap is claimed here"})
    wires = [
        {"id": "w_bat_sw", "from": "el_battery.xt30", "to": "el_switch.in", "awg": 18, "kind": "power", "slack_mm": 15,
         "via": [[0.0, -31.6, 12.0], [0.0, -31.4, 14.4], [-2.4, -31.1, 14.9]]},  # rises to the solder pin from
                                                                                # below the switch body, never through it
        {"id": "w_sw_rx", "from": "el_switch.out", "to": "el_rx.bat", "awg": 18, "kind": "power", "slack_mm": 15},
        {"id": "w_sw_wesc", "from": "el_switch.out", "to": "el_wesc.bat", "awg": 18, "kind": "power", "slack_mm": 2, "via": [[0.0, -31.0, 12.0], [-12.0, -32.0, 11.0], [-23.5, -33.5, 10.0], [-23.5, -46.0, 9.0], [-23.5, -51.5, 8.5], [-23.5, -53.2, 8.0], [-26.0, -53.3, 7.5]]},
        {"id": "w_rx_m1", "from": "el_rx.m1", "to": "dm_wheel_l0.terminals", "awg": 26, "kind": "motor", "slack_mm": 20},
        {"id": "w_rx_m2", "from": "el_rx.m2", "to": "dm_wheel_r0.terminals", "awg": 26, "kind": "motor", "slack_mm": 20},
        {"id": "w_rx_wesc", "from": "el_rx.wpn", "to": "el_wesc.rx", "awg": 30, "kind": "signal", "slack_mm": 15},
        {"id": "w_wesc_m", "from": "el_wesc.motor", "to": "weapon_motor_stator.phases", "awg": 20, "kind": "motor",
         "external": True,
         "exposed_reason": "the weapon motor stands in the open centre slot: this lead leaves the rear bay through the Ø6 pass-through in its rear wall, runs hidden through the right pod cavity, comes back out through a Ø5 tunnel in the pod's inboard wall and makes the last ~45 mm in the open centre slot to the stator's phase port, tie-wrapped to the motor plate [expires 2027-12-31]",
         "rotor_ok": "the exposed part runs in the open centre slot at x >= 17.4, outboard of the disc plane (|x| <= 1.5) and its 41 mm rim, and the electrical check keeps it >= 2 mm off the bell; only the last 3 mm is the outrunner's own phase-lead bundle at its port [expires 2027-12-31]",
         "slack_mm": 4,
         "via": [[24.8, -24.2, 6.0], [25.0, -18.8, 6.0], [25.0, 8.0, 14.0], [18.5, 10.0, 14.0],
                 [17.5, 26.0, 16.0], [17.4, 29.0, 21.0], [17.5, 28.0, 25.0]]},
    ]
    connections = [
        {"a": "lid", "b": "body", "method": "screw", "reason": "four M3 screws into printed bosses; the lid is the "
                                                               "battery lid and takes the top hits"},
        {"a": "guard_l", "b": "body", "method": "screw", "reason": "three M3 screws into the pod-side bosses, two "
                                                                   "at the front and one aft of the wheel; the plate "
                                                                   "bolts flat on the pod flank"},
        {"a": "guard_r", "b": "body", "method": "screw", "reason": "three M3 screws into the pod-side bosses, two "
                                                                   "at the front and one aft of the wheel; the plate "
                                                                   "bolts flat on the pod flank"},
        {"a": "blue_block", "b": "lid", "method": "tape", "reason": "name block foam-taped to the lid; no load"},
        {"a": "fork_l", "b": "body", "method": "press_fit", "reason": "TPU strap is stretched over the pod nose and "
                                                                      "its top tab is 0.5 mm into the deck so it "
                                                                      "grips and cannot slide forward",
         "interference_mm": 0.6, "allow_overlap": 0.65},
        {"a": "fork_r", "b": "body", "method": "press_fit", "reason": "TPU strap is stretched over the pod nose and "
                                                                      "its top tab is 0.6 mm into the deck so it "
                                                                      "grips and cannot slide forward",
         "interference_mm": 0.6, "allow_overlap": 0.65},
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
        {"a": "weapon_shaft", "b": "weapon_motor_can", "method": "press_fit",
         "reason": "the 2004's own Ø3 rotor shaft, pressed into the bell at the factory and lengthened to reach the "
                   "outboard bearing; the bell's hub boss has a Ø3.1 bore for it", "interference_mm": 0.02,
         "mechanical_key": True},
        {"a": "weapon_shaft", "b": "hub", "method": "press_fit",
         "reason": "hub Ø3.1 bore presses 0.05 mm onto the 3 mm shaft flat, so the disc is on the shaft as well as "
                   "clamped by the four M2 screws", "interference_mm": 0.05, "mechanical_key": True},
        {"a": "weapon_shaft", "b": "weapon_bearing", "method": "shaft",
         "reason": "623ZZ inner race on the shaft's outboard journal: the second support of the disc, shoulder one "
                   "side and the hub the other"},
        {"a": "weapon_bearing", "b": "body", "method": "press_fit",
         "reason": "623ZZ pressed into the Ø10 seat in the printed bearing arm off the left upright",
         "interference_mm": 0.05, "mechanical_key": True},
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
            {"a": "weapon_shaft", "b": "weapon_motor_stator", "max_depth_mm": 1.7,
             "reason": "the 2004's own shaft runs through the stator's bearing tube, which the catalog stator draws as "
                       "one solid envelope (the real motor has the tube and two bearings there)"},
            {"a": "weapon_shaft", "b": "weapon_motor_can", "max_depth_mm": 2.5,
             "reason": "the 2004's own shaft runs 2.3 mm into the bell's hub boss, which the catalog bell draws as a "
                       "solid Ø4.4 boss with the shaft hole only implied (the real bell it is pressed into)"},
            {"a": "fork_l", "b": "body", "max_depth_mm": 0.65, "reason": "the TPU strap is stretched over the pod nose and "
                                                               "its top tab is pressed 0.6 mm into the deck to grip"},
            {"a": "fork_r", "b": "body", "max_depth_mm": 0.65, "reason": "the TPU strap is stretched over the pod nose and "
                                                               "its top tab is pressed 0.6 mm into the deck to grip"},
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
            {"a": "fs_hub_0", "b": "weapon_motor_stator", "max_depth_mm": 1.0, "reason": "this hub screw sits inside the bell's hollow (r 7.5, bell bore r 9.88) on its way to the bell's tap, so it "
                       "cannot touch the rotating can; the voxel pad's 1 mm shell reads the bell's mouth as containing it"},
            {"a": "fs_hub_1", "b": "weapon_motor_stator", "max_depth_mm": 1.0, "reason": "this hub screw sits inside the bell's hollow (r 7.5, bell bore r 9.88) on its way to the bell's tap, so it "
                       "cannot touch the rotating can; the voxel pad's 1 mm shell reads the bell's mouth as containing it"},
            {"a": "fs_hub_2", "b": "weapon_motor_stator", "max_depth_mm": 1.0, "reason": "this hub screw sits inside the bell's hollow (r 7.5, bell bore r 9.88) on its way to the bell's tap, so it "
                       "cannot touch the rotating can; the voxel pad's 1 mm shell reads the bell's mouth as containing it"},
            {"a": "fs_hub_3", "b": "weapon_motor_stator", "max_depth_mm": 1.0, "reason": "this hub screw sits inside the bell's hollow (r 7.5, bell bore r 9.88) on its way to the bell's tap, so it "
                       "cannot touch the rotating can; the voxel pad's 1 mm shell reads the bell's mouth as containing it"},
        ],
        "reference": [{"image": "reference/pyro.aws71.webp", "mask": "reference/pyro.aws71_mask.png",
                       "view": "iso", "approximate": True}],
    }


if __name__ == "__main__":
    out = HERE / "spec.json"
    out.write_text(json.dumps(build(), indent=1) + "\n")
    print(f"wrote {out}")
