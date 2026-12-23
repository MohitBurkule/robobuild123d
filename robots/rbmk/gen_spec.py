"""RBMK spec generator: `python3 robots/rbmk/gen_spec.py robots/rbmk/spec.json`.

Frame: right = +x, front = +y, up = +z, mm. Outside sizes come from the landmark camera solve of the three photos
(pose/landmark_fit.py), scaled by the 23 mm bell of an 1806 outrunner; inside parts are laid out to fit them.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

SPEC = Path(sys.argv[1])
old = json.loads(SPEC.read_text())


# ------------------------------------------------------------------ shape helpers
def place(shape, at=(0, 0, 0), rot=(0, 0, 0)):
    return {"type": "place", "shape": shape, "at": [round(float(v), 9) for v in at], "rot": [round(float(v), 9) for v in rot]}


def box(x0, x1, y0, y1, z0, z1):
    return place({"type": "box", "size": [round(x1 - x0, 4), round(y1 - y0, 4), round(z1 - z0, 4)]},
                 ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def cyl(r, h, at=(0, 0, 0), rot=(0, 0, 0)):
    return place({"type": "cylinder", "radius": r, "height": h}, at, rot)


def prism(pts, h, at=(0, 0, 0), rot=(0, 0, 0)):
    return place({"type": "prism", "points": [[round(float(a), 9), round(float(b), 9)] for a, b in pts], "height": h}, at, rot)


def union(*items):
    return {"type": "union", "items": list(items)}


def cut(base, *tools):
    return {"type": "subtract", "base": base, "cut": list(tools)}


def both(shape):
    """Shape plus its mirror image across the centre plane."""
    return [shape, {"type": "mirror", "shape": shape, "axis": "x"}]


XZ, YZ = (90, 0, 0), (90, 0, 90)      # prism (x, y) -> (x, z) along y; (x, y) -> (y, z) along x
ALONG_X, ALONG_Y = (0, 90, 0), (90, 0, 0)


def rot_m(r):
    a, b, c = np.radians(r)
    rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return rz @ ry @ rx


def euler(m):
    """rot [rx, ry, rz] with rot_m(rot) == m."""
    b = math.asin(max(-1.0, min(1.0, -m[2, 0])))
    if abs(m[2, 0]) > 1 - 1e-9:                           # gimbal lock: put the whole turn in rx
        return [round(math.degrees(math.atan2(-m[1, 2], m[1, 1])), 9), round(math.degrees(b), 9), 0.0]
    return [round(float(v), 9) for v in np.degrees([math.atan2(m[2, 1], m[2, 2]), b, math.atan2(m[1, 0], m[0, 0])])]


# ------------------------------------------------------------------ outside dimensions (photo solve)
SHEET = 1.0
HALF_BOTTOM, HALF_TOP = 26.6, 25.0     # box half width at the floor and at the lid
Y_REAR, Y_FRONT = -26.0, 31.3
PLATE_TOP = 3.1                        # top of the base sheet
TUB_TOP = 19.05
LID = 0.75                             # stock polycarbonate 
SCREW_X, SCREW_YF, SCREW_YR = 20.8, 27.6, -12.9     # lid screw pattern
WING_DEG = 14.5
WING = [(0, -19.0), (1.5, -19.0), (10.8, 0.4), (22.6, -1.7), (22.6, 45.4), (7.1, 44.7), (0, Y_FRONT)]   # (out along wing, y)
WING_Y0 = -19.0
REAR_SHOULDER, REAR_TOP, REAR_TIP_HALF = 22.5, 30.6, 4.5
MOTOR_U, MOTOR_Y = 11.4, 24.6          # motor axis on the wing
BAR_T, T_REACH, T_HALF, T_DEPTH, TAIL = 2.5, 26.4, 11.7, 6.0, 38.2
BAR_YAW = 65.0                          # parked direction of the T end in the wing plane, from outboard toward the front: as in photo aws71
LEAD_DIR = 190.0                        # direction the motor leads leave, same sense: at the box, clear of its corner pillar
ROLLER_R, ROLLER_Y, ROLLER_Z = 6.3, 49.0, 8.4           # the rollers hang clear of the floor, the robot stands on its wings

# ------------------------------------------------------------------ inside dimensions
WALL, FLOOR = 1.5, 1.0                 # front and rear wall, floor (the side walls slope: 1.3 at the lid, thicker below)
FIT = 0.3
BEND_R = 1.5
CLEAR, INSERT_R = 1.2, 1.6              # M2 clearance / heat-set bore radii
BOSS_R = 3.2
DECK = PLATE_TOP + FLOOR               # inside floor

# ------------------------------------------------------------------ wing frame (right side)
wa = math.radians(WING_DEG)
along, normal = np.array([math.cos(wa), 0, -math.sin(wa)]), np.array([math.sin(wa), 0, math.cos(wa)])
fwd = np.array([0, 1.0, 0])
bend_c = np.array([HALF_BOTTOM, 0, PLATE_TOP - SHEET - BEND_R])
root = bend_c + (BEND_R + SHEET / 2) * normal          # wing mid surface at the end of the bend


def wing(u, v, off=0.0):
    return root + u * along + v * fwd + off * normal


FLOOR_Z = float(wing(max(u for u, _ in WING), 0, -SHEET / 2)[2])


def mirror_pt(p, s):
    return [round(float(p[0]) * s, 4), round(float(p[1]), 4), round(float(p[2]), 4)]


def ring_sector(axis_pt, rot, length, a0, a1):
    """Quarter-or-less annulus (sheet bend) about an axis; angles in the prism's own x-y plane."""
    ring = cut({"type": "cylinder", "radius": BEND_R + SHEET, "height": length},
               {"type": "cylinder", "radius": BEND_R, "height": length + 1})
    far = 3 * (BEND_R + SHEET)
    fan = [(0, 0)] + [(far * math.cos(math.radians(a)), far * math.sin(math.radians(a))) for a in (a0, (a0 + a1) / 2, a1)]
    return place({"type": "intersect", "items": [ring, {"type": "prism", "points": [list(p) for p in fan], "height": length}]},
                 axis_pt, rot)


# ------------------------------------------------------------------ motors and bars
motor_c = wing(MOTOR_U, MOTOR_Y, SHEET / 2 + 9.25)       # catalog body runs +-9.25 along its axis
BAR_OFF = 9.25 + BAR_T / 2
SHAFT_END = BAR_T / 2 + 0.5                               # above the bar centre
SHAFT_L = 2 * 9.25 + BAR_T + 0.5 - 1.2                    # stops 1.2 mm above the wing
SHAFT_MID = SHAFT_END - SHAFT_L / 2
bar_dir = math.cos(math.radians(BAR_YAW)) * along + math.sin(math.radians(BAR_YAW)) * fwd
LEAD_YAW = math.radians(LEAD_DIR)
lead_dir = math.cos(LEAD_YAW) * along + math.sin(LEAD_YAW) * fwd


def motor_frame(s):
    """Rotation of the motor (local +x = spin axis, local -y = lead exit), s = +1 right, -1 left."""
    m = np.array([s, 1, 1])
    ax, ay = normal * m, -lead_dir * m
    return np.column_stack([ax, ay, np.cross(ax, ay)])


def bar_frame(s):
    """Bar plate frame: local z = spin axis, local +y = T end."""
    m = np.array([s, 1, 1])
    az, ay = normal * m, bar_dir * m
    return np.column_stack([np.cross(ay, az), ay, az])


BELL_IN_BAR = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)   # bell axis along the bar's normal, its top holes under the bar's
MOUNTS = [(0.0, 8.0), (0.0, -8.0)]                       # base holes used (motor local y, z): one of the 12 mm pair is under the leads, the other would drag its head on the floor
TOP_HOLE = 9.0 / 2 / math.sqrt(2)

T_SLOT = (8.5, T_REACH - T_DEPTH - 1.5)
LOCK_AT = T_SLOT[1] - 1.6
lock_uv = (MOTOR_U + LOCK_AT * math.cos(math.radians(BAR_YAW)), MOTOR_Y + LOCK_AT * math.sin(math.radians(BAR_YAW)))


def bar_shape():
    """T-hammer one end, long tapered tail the other; the tail slot length is solved so the bar balances on its axis."""
    from shapely.geometry import Polygon, box as rect
    arm, tip, slot, tail_slot = 4.6, 3.2, 1.25, 1.75    # the T slot stays narrow: the locking pin sits in it
    hub, hub_y = 7.4, 4.2                                 # flat-sided hub: one wall outside the bell screws
    right = [(tip, -TAIL), (arm, -hub_y - 2.5), (arm, -hub_y - 1), (hub - 1, -hub_y - 1), (hub, -hub_y), (hub, hub_y),
             (hub - 1, hub_y + 1), (arm, hub_y + 1), (arm, T_REACH - T_DEPTH),
             (T_HALF, T_REACH - T_DEPTH), (T_HALF, T_REACH - 1.5), (T_HALF - 3, T_REACH), (T_HALF - 7, T_REACH + 0.9)]    # the striking face is bowed
    edge = right + [(-x, y) for x, y in reversed(right)]
    holes = [(0, 0, 1.05)] + [(a * TOP_HOLE, b * TOP_HOLE, 1.1) for a in (1, -1) for b in (1, -1)]
    body = Polygon(edge).difference(rect(-slot, T_SLOT[0], slot, T_SLOT[1]))
    lo, hi = 9.5, TAIL - 3.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if body.difference(rect(-tail_slot, -mid, tail_slot, -8.5)).centroid.y < 0 else (lo, mid)
    print("tail slot end", round(lo, 2), "of", TAIL)
    h = BAR_T + 1
    slots = [box(-w, w, a, b, -h / 2, h / 2) for w, a, b in ((slot, *T_SLOT), (tail_slot, -lo, -8.5))]
    return {"type": "round_inside", "radius": 0.5, "axis": "z", "shape": cut(prism(edge, BAR_T), *[cyl(r, h, (x, y, 0)) for x, y, r in holes], *slots)}


# ------------------------------------------------------------------ switch (rear wall, lever through the rear plate)
SW_Z = 11.6
SW_EARS = (-7.5, 7.5)
SW_FLANGE_FACE = 2.25                                    # flange outer face in the switch frame
sw_y = Y_REAR + SW_FLANGE_FACE
SW_LEVER = (1.75, 2.9, 3.0)                              # offset, width, height
SW_LEVER_TRAVEL = 3.0
REAR_FACE = Y_REAR - SHEET
SW_FLANGE = (10.0, 2.9, 0.5)                             # half length, half height, thickness
SW_X = 0.0
NUT_ACCESS = 5.9                                         # M2 nut across corners / 2 plus the socket wall
NUT_ROT = euler(np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float))   # flats toward the switch body


def sw_cut(y0, y1, grow):
    """Lever opening: the lever slides 3 mm sideways."""
    return box(SW_X + SW_LEVER[0] - SW_LEVER_TRAVEL - SW_LEVER[1] / 2 - grow, SW_X + SW_LEVER[0] + SW_LEVER[1] / 2 + grow, y0, y1,
               SW_Z - SW_LEVER[2] / 2 - grow, SW_Z + SW_LEVER[2] / 2 + grow)


# ------------------------------------------------------------------ base sheet
corners = [(sx * SCREW_X, y) for sx in (1, -1) for y in (SCREW_YR, SCREW_YF)]
REAR_BEND_Y = Y_REAR + BEND_R                             # bend tangent, so the upright plate lies on the rear wall
rear_half = 27.4
LIGHT_X, LIGHT_Y, LIGHT_R, LIGHT_MID = 17.0, 20.5, 3.0, 3.0   # half sizes, corner radius, y of the middle
centre = union(box(-HALF_BOTTOM, HALF_BOTTOM, WING_Y0, Y_FRONT, PLATE_TOP - SHEET, PLATE_TOP),
               box(-rear_half, rear_half, REAR_BEND_Y, WING_Y0, PLATE_TOP - SHEET, PLATE_TOP))
wing_tools = [cyl(1.1, 4, (*lock_uv, 0))]
for my, mz in MOUNTS:
    d = -my * np.array([math.cos(LEAD_YAW), math.sin(LEAD_YAW)]) + mz * np.array([-math.sin(LEAD_YAW), math.cos(LEAD_YAW)])
    wing_tools.append(cyl(CLEAR, 4, (MOTOR_U + d[0], MOTOR_Y + d[1], 0)))
wing_flat = place(cut(prism(WING, SHEET), *wing_tools), root, (0, WING_DEG, 0))
# bend: annulus about y; prism frame (x, y)->(x, z) needs the XZ rotation
wing_bend = ring_sector((bend_c[0], (WING_Y0 + Y_FRONT) / 2, bend_c[2]), XZ, Y_FRONT - WING_Y0, 90 - WING_DEG, 90)
RZ = PLATE_TOP + BEND_R
rear_bend = ring_sector((0, REAR_BEND_Y, RZ), YZ, 2 * rear_half, 180, 270)
rear_plate = prism([(-rear_half, RZ), (rear_half, RZ), (rear_half, REAR_SHOULDER), (REAR_TIP_HALF, REAR_TOP),
                    (-REAR_TIP_HALF, REAR_TOP), (-rear_half, REAR_SHOULDER)], SHEET, (0, Y_REAR - SHEET / 2, 0), XZ)
base_shape = cut(union(centre, *both(union(wing_bend, wing_flat)), rear_bend, rear_plate),
                 *[cyl(CLEAR, 4, (x, y, PLATE_TOP)) for x, y in corners],
                 *[cyl(CLEAR, 4, (SW_X + x, REAR_FACE, SW_Z), ALONG_Y) for x in SW_EARS],
                 sw_cut(REAR_FACE - 1, Y_REAR + 0.01, 0.6),
                 place(union(box(-LIGHT_X, LIGHT_X, LIGHT_R - LIGHT_Y, LIGHT_Y - LIGHT_R, 0, 2 * PLATE_TOP),       # lightening window under the tub floor
                             box(LIGHT_R - LIGHT_X, LIGHT_X - LIGHT_R, -LIGHT_Y, LIGHT_Y, 0, 2 * PLATE_TOP),
                             *[cyl(LIGHT_R, 2 * PLATE_TOP, (a * (LIGHT_X - LIGHT_R), b * (LIGHT_Y - LIGHT_R), PLATE_TOP)) for a in (1, -1) for b in (1, -1)]),
                       (0, LIGHT_MID, 0)))

# ------------------------------------------------------------------ tub
slope = (HALF_BOTTOM - HALF_TOP) / (TUB_TOP - PLATE_TOP)


def half_at(z):
    return HALF_BOTTOM - slope * (z - PLATE_TOP)


depth, mid_y = Y_FRONT - Y_REAR, (Y_FRONT + Y_REAR) / 2
outer = prism([(-half_at(PLATE_TOP), PLATE_TOP), (half_at(PLATE_TOP), PLATE_TOP), (HALF_TOP, TUB_TOP), (-HALF_TOP, TUB_TOP)],
              depth, (0, mid_y, 0), XZ)
SIDE_WALL = 1.4
G = 0.15                                                  # pocket gap per side
ROOM_X = HALF_TOP - SIDE_WALL                                 # inner face of the side walls
BAT = dict(x0=-6.55, x1=10.45, y0=-12.4, y1=23.6, z1=DECK + 11)
RX = dict(x0=G - ROOM_X, x1=G - ROOM_X + 14, y0=-4.0, y1=16.0, z1=DECK + 4)
ESC = dict(x0=ROOM_X - G - 11, x1=ROOM_X - G, y0=-6.0, y1=16.0)
ESC_Z = (DECK + 2, DECK + 6)                              # two boards stacked
RIB, RIB_H = 0.9, 3.0


def rib_x(x, y0, y1, h=RIB_H):
    """Rib whose inner face is at x; RIB thick toward the outside of the robot."""
    return box(min(x, x + math.copysign(RIB, x)), max(x, x + math.copysign(RIB, x)), y0, y1, DECK - 0.2, DECK + h)


def rib_y(y, side, x0, x1, h=RIB_H):
    return box(x0, x1, min(y, y + side * RIB), max(y, y + side * RIB), DECK - 0.2, DECK + h)


STACK_H = 8.0
ribs = [rib_y(BAT["y0"] - G, -1, -5, 5), rib_y(BAT["y1"] + G, 1, -5, 8), box(RX["x1"] + G, BAT["x0"] - G, -3.5, 0, DECK - 0.2, DECK + RIB_H),
        rib_x(BAT["x1"] + G, 19.5, 22.5), rib_x(BAT["x1"] + G, -10.5, -8.0), rib_x(BAT["x0"] - G, 18.0, 22.5), rib_x(BAT["x0"] - G, -10.5, -8.0),
        rib_y(RX["y0"] - G, -1, -20, -11), rib_y(RX["y1"] + G, 1, -20, -11),
        rib_y(ESC["y0"] - G, -1, ESC["x0"] + 3.6, ESC["x0"] + 6.2, STACK_H), rib_y(ESC["y1"] + G, 1, ESC["x0"] - 0.1, ESC["x0"] + 2.3, STACK_H),
        box(ESC["x0"] - G - RIB, ESC["x0"] - G, 5, 9, DECK - 0.2, DECK + STACK_H)]
FRONT_SCREWS = [(6.0, 16.1), (11.6, 16.1)]                # (x, z) of the bracket screws: above the rollers, so a driver reaches them
INSERT_PAD = 3.0                                          # thickness added behind the front wall for its inserts
PAD_Y = Y_FRONT - WALL - INSERT_PAD
CORNER_R = 1.2                                            # inside corners of the cavity
room = [RX["x0"] - G, ESC["x1"] + G, Y_REAR + WALL, Y_FRONT - WALL]    # the side walls are the outer pocket walls
far = 2 * HALF_BOTTOM
islands = [{"rect": q} for q in ([FRONT_SCREWS[0][0] - BOSS_R, far, PAD_Y, far], [-far, -FRONT_SCREWS[0][0] + BOSS_R, PAD_Y, far])]
for x, y in corners:                                      # a square pillar in each corner, grown out of the side wall
    side = math.copysign(1, x)
    islands.append({"rect": sorted([x - side * BOSS_R, side * far]) + ([min(y - BOSS_R, PAD_Y - 2.2 * CORNER_R), far] if y > 0 else [y - BOSS_R, y + BOSS_R])})
pockets = [[BAT["x0"] - G, BAT["x1"] + G, BAT["y0"] - G, BAT["y1"] + G], [RX["x0"] - G, RX["x1"] + G, RX["y0"] - G, RX["y1"] + G],
           [ESC["x0"] - G, ESC["x1"] + G, ESC["y0"] - G, ESC["y1"] + G]]
lead = motor_c + rot_m(euler(motor_frame(1))) @ np.array([-7.5, -12.5, 0])
LEAD_R = 1.5
lead_y = min(lead[1], PAD_Y - 2.2 * CORNER_R - CORNER_R / 2 - LEAD_R)  # clear of the corner pillar
lead_hole = cyl(LEAD_R, 8, (HALF_BOTTOM - 1.5, lead_y, DECK + LEAD_R + 0.3), ALONG_X)
heel = prism([(Y_REAR - 1, PLATE_TOP - 1), (Y_REAR + 2, PLATE_TOP - 1), (Y_REAR - 1, PLATE_TOP + 2)], 2 * HALF_BOTTOM + 2, (0, 0, 0), YZ)


def switch_notch(half_x, z0, rad):
    """Opening in the rear wall behind the switch, up to the lid: a socket reaches the nuts and the rear plate closes it."""
    y0, y1, top = Y_REAR - 1, Y_REAR + WALL + 1, TUB_TOP + 1
    return union(box(-half_x, half_x, y0, y1, z0 + rad, top), box(-half_x + rad, half_x - rad, y0, y1, z0, top),
                 *[cyl(rad, y1 - y0, (a * (half_x - rad), (y0 + y1) / 2, z0 + rad), ALONG_Y) for a in (1, -1)])


RELIEF = [(-7.0, 1.0), (11.0, 16.5)]                      # y spans where the thick foot of the sloped wall is hollowed; the boards rest on the rest
relief = [prism([(ROOM_X - 0.1, DECK), (half_at(DECK) - SIDE_WALL, DECK), (ROOM_X, TUB_TOP), (ROOM_X - 0.1, TUB_TOP)], b - a, (0, (a + b) / 2, 0), XZ) for a, b in RELIEF]
tub_cuts = [heel, *[q for c in relief for q in both(c)], *both(lead_hole),
                *[cyl(INSERT_R, 2 * TUB_TOP, (x, y, TUB_TOP)) for x, y in corners],      # through bores: no notch at a blind end
                *[q for x, z in FRONT_SCREWS for q in both(cyl(INSERT_R, 12, (x, Y_FRONT, z), ALONG_Y))],
                switch_notch(SW_EARS[-1] + NUT_ACCESS, SW_Z - NUT_ACCESS, CORNER_R),
                ]

lid_shape = cut(box(-HALF_TOP, HALF_TOP, Y_REAR, Y_FRONT, TUB_TOP, TUB_TOP + LID),
                *[cyl(CLEAR, 3, (x, y, TUB_TOP)) for x, y in corners])

# ------------------------------------------------------------------ TPU hold-down: one web under the lid with a foot on each board
web_z = (BAT["z1"] + G, TUB_TOP - 0.05)
esc_top = ESC_Z[1] + 2
web_y = (Y_REAR + G, Y_FRONT - WALL - INSERT_PAD - G)
clamp_shape = union(box(room[0] + G, room[1] - G, 3, 7, *web_z), box(-1.6, 1.6, *web_y, *web_z), box(-7, 7, web_y[1] - 5, web_y[1], *web_z),
                    box(-18, -13, 3, 9, RX["z1"] + G, web_z[1]), box(13, 18, 3, 9, esc_top + G, web_z[1]))

# ------------------------------------------------------------------ front roller block
axle_z = ROLLER_Z
DIV0 = 0.5                                                # divider inner face off the centre plane
BRACKET_TOP = FRONT_SCREWS[0][1] + 2.2
br = 1.0                                                  # bracket inside bend radius
fy = Y_FRONT + SHEET
prof = [(fy + br, 6.0), (fy + br, BRACKET_TOP), (Y_FRONT + 8, BRACKET_TOP), (ROLLER_Y + 1, axle_z + 6.6), (ROLLER_Y + 5.5, axle_z + 2),
        (ROLLER_Y + 5.5, axle_z - 4), (ROLLER_Y + 3, axle_z - 6), (ROLLER_Y - 1, axle_z - 4.5)]
divider = prism(prof, SHEET, (DIV0 + SHEET / 2, 0, 0), YZ)
bx, by = DIV0 + SHEET + br, fy + br
bend_ring = cut(cyl(br + SHEET, BRACKET_TOP - 6, (bx, by, BRACKET_TOP / 2 + 3)), cyl(br, BRACKET_TOP, (bx, by, BRACKET_TOP / 2 + 3)))
bend_b = {"type": "intersect", "items": [bend_ring, box(DIV0, bx, Y_FRONT, by, 6.0, BRACKET_TOP)]}
face_plate = box(bx, 14.0, Y_FRONT, fy, 6.0, BRACKET_TOP)
bracket_shape = cut(union(face_plate, bend_b, divider), cyl(1.5, 6, (DIV0, ROLLER_Y, axle_z), ALONG_X),
                    *[cyl(CLEAR, 4, (x, Y_FRONT, z), ALONG_Y) for x, z in FRONT_SCREWS])
D_X = 13.0
d_prof = [(ROLLER_Y - 11, axle_z + 2), (ROLLER_Y - 9.5, axle_z + 6.5), (ROLLER_Y - 3, axle_z + 7), (ROLLER_Y + 3.5, axle_z + 5),
          (ROLLER_Y + 5.5, axle_z), (ROLLER_Y + 4, axle_z - 5.5), (ROLLER_Y, axle_z - 7.8), (ROLLER_Y - 6, axle_z - 6.5), (ROLLER_Y - 8, axle_z - 2)]
d_shape = cut(prism(d_prof, SHEET, (D_X + SHEET / 2, 0, 0), YZ), cyl(1.5, 4, (D_X, ROLLER_Y, axle_z), ALONG_X))
rw = (D_X - 0.35 - DIV0 - SHEET - 0.35) / 2
roller = place({"type": "revolve", "profile": [[1.6, -rw], [ROLLER_R - 0.9, -rw], [ROLLER_R, -rw + 0.9], [ROLLER_R, rw - 0.9], [ROLLER_R - 0.9, rw], [1.6, rw]]},
               (0, 0, 0), ALONG_X)
roller_x = DIV0 + SHEET + 0.35 + rw

# ------------------------------------------------------------------ spec records
parts, fasteners, conn = [], [], []


def part(id, kind, at=(0, 0, 0), rot=(0, 0, 0), **kw):
    parts.append({"id": id, "kind": kind, "at": [round(float(v), 4) for v in at], "rot": [round(float(v), 9) for v in rot], **kw})


def screw(id, size, at, d, through, into, head="button", **kw):
    fasteners.append({"id": id, "designation": size, "at": [round(float(v), 4) for v in at], "dir": [round(float(v), 5) for v in d],
                      "through": through, "threads_into": into, "tool": "hex1.3", "removable": True, "head": head, **kw})


def join(a, b, method, reason, **kw):
    conn.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


ALU, DARK, STEEL = "#b7bdc1", "#2c2e31", "#9aa3a8"
part("chassis", "structure", material="nylon", process="fdm", print_orientation="+z", model="tub.py",
     params={"outer": outer, "ribs": ribs, "cuts": tub_cuts, "room": room, "islands": islands, "pockets": pockets, "deck": DECK, "top": TUB_TOP + 1, "radius": CORNER_R}, color="#c4cacd",
     label="box body (printed here; the real robot's box is folded aluminium)")
part("base_plate", "plate", material="aluminium", process="sheet_bent", shape=base_shape, color=ALU,
     label=f"1 mm aluminium base: motor wings folded down {WING_DEG:g} deg, rear plate folded up 90 deg")
part("lid", "plate", material="pc", process="laser", shape=lid_shape, color="#d4e6ea", label=f"{LID:g} mm clear polycarbonate lid")
part("holddown", "other", material="tpu", process="fdm", print_orientation="-z", shape=clamp_shape, color="#d9dde0", solid_fraction=0.5,
     label="TPU web clamped under the lid: presses on the battery, receiver and ESC stack")

for i, (x, y) in enumerate(corners):
    part(f"ins_t{i}", "insert", (x, y, TUB_TOP - 1.5), catalog="heatset_m2", retained="press_fit")
    part(f"ins_b{i}", "insert", (x, y, PLATE_TOP + 1.5), catalog="heatset_m2", retained="press_fit")
    screw(f"lid_s{i}", "M2x4", (x, y, TUB_TOP + LID), (0, 0, -1), ["lid"], f"ins_t{i}")
    screw(f"base_s{i}", "M2x4", (x, y, PLATE_TOP - SHEET), (0, 0, 1), ["base_plate"], f"ins_b{i}")
for i, x in enumerate(SW_EARS):
    part(f"nut_sw{i}", "nut", (SW_X + x, Y_REAR + SW_FLANGE[2] + 0.8, SW_Z), NUT_ROT, catalog="nut_m2")
    screw(f"sw_s{i}", "M2x4", (SW_X + x, REAR_FACE, SW_Z), (0, 1, 0), ["base_plate", "el_switch"], f"nut_sw{i}")

for name, s in (("r", 1), ("l", -1)):
    word = "right" if s > 0 else "left"
    m, wid, mid = motor_frame(s), f"weapon_{name}", f"weapon_motor_{name}"
    stator = f"{mid}_stator"
    mc = np.array(mirror_pt(motor_c, s))
    can, shaft, bar_c, axis = f"{mid}_can", f"weapon_shaft_{name}", mc + BAR_OFF * m[:, 0], m[:, 0]
    part(stator, "weapon_motor", mc, euler(m), catalog="bbb_be1806_2300kv__fixed", stator_face="-x", exposed=True, rotates_with="fixed", color="#1d1e21",
         label=f"{word} 1806 outrunner: base and stator, standing on the folded wing")
    part(wid, "weapon", bar_c, euler(bar_frame(s)), material="steel", process="laser", shape=bar_shape(), secondary_ops=["drilled"],
         color=DARK, rotates_with=wid,
         joint={"kind": "revolute", "axis": [round(float(v), 9) for v in axis], "pivot": [round(float(v), 6) for v in bar_c],
                "min": 0, "max": 360, "default": 0},
         weapon={"kind": "bar", "motor": stator, "cells": 2, "reduction": 1.0, "spin_axis": [0, 0, 1], "spin_dir": "ccw" if s > 0 else "cw",
                 "supported_both_ends": False, "teeth": 2, "locking_bar": f"lock_pin_{name}"},
         label=f"{BAR_T:g} mm steel T-bar, {T_REACH + TAIL:.0f} mm long, 4 M2 into the bell")
    in_bar = bar_frame(s).T
    part(can, "other", in_bar @ (mc - bar_c), euler(BELL_IN_BAR), catalog="bbb_be1806_2300kv__bell", parent=wid, rotates_with=wid,
         role="rotor", exposed=True, color="#1d1e21", label=f"{word} motor bell")
    part(shaft, "shaft", (0, 0, SHAFT_MID), material="steel", process="cots", stock="2 mm silver steel rod", shape=cyl(1.0, SHAFT_L),
         parent=wid, rotates_with=wid, shaft_of=stator, color=STEEL, label="the motor's own shaft, through the bar")
    join(can, wid, "screw", "bar bolted flat on the bell face with four M2 screws in the bell's 9 mm hole circle")
    join(stator, can, "shaft", "outrunner bell turns on the stator's internal bearings")
    join(wid, shaft, "shaft", "bar is centred on the motor's own shaft; the motor bearings carry it, as on the real robot")
    for j, (a, b) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))):
        p = bar_c + bar_frame(s) @ np.array([a * TOP_HOLE, b * TOP_HOLE, BAR_T / 2])
        screw(f"bar_{name}{j}", "M2x4", p, -bar_frame(s)[:, 2], [wid], can, rotates_with=wid)
    for j, (a, b) in enumerate(MOUNTS):
        p = mc + m @ np.array([-9.25 - SHEET, a, b])
        screw(f"mot_{name}{j}", "M2x3", p, m[:, 0], ["base_plate"], stator)
    low, high = wing(*lock_uv, -SHEET / 2), wing(*lock_uv, SHEET / 2 + 2 * 9.25 + BAR_T + 2.5)
    part(f"lock_pin_{name}", "locking_bar", mirror_pt((low + high) / 2, s), (0, WING_DEG * s, 0), material="steel", process="cots",
         stock="2 mm steel rod", shape=cyl(1.0, round(float(np.linalg.norm(high - low)), 2)), color="#e0301e", tethered=True,
         label="red REMOVE BEFORE FIGHT pin through the bar slot into the wing")
    join(f"lock_pin_{name}", "base_plate", "pin", "2 mm pin through the bar slot into a hole in the wing stops the bar turning while the robot is handled")
    # front roller block
    mir = (lambda sh: sh) if s > 0 else (lambda sh: {"type": "mirror", "shape": sh, "axis": "x"})
    part(f"bracket_{name}", "plate", material="aluminium", process="sheet_bent", shape=mir(bracket_shape), color=ALU,
         label=f"{word} folded aluminium roller bracket")
    part(f"roller_plate_{name}", "plate", material="aluminium", process="laser", shape=mir(d_shape), color="#3a3c3f", label="outer roller plate, black anodised aluminium")
    part(f"roller_{name}", "other", (roller_x * s, ROLLER_Y, axle_z), material="tpu", process="fdm", print_orientation="+x", shape=roller,
         color="#2b8bd8", label="blue nose roller, passive")
    for j, (x, z) in enumerate(FRONT_SCREWS):
        part(f"ins_f{name}{j}", "insert", (x * s, Y_FRONT - 1.5, z), ALONG_Y, catalog="heatset_m2", retained="press_fit")
        screw(f"front_{name}{j}", "M2x4", (x * s, fy, z), (0, -1, 0), [f"bracket_{name}"], f"ins_f{name}{j}")
        join(f"ins_f{name}{j}", "chassis", "press_fit", "heat-set insert melted into its boss in the front wall", interference_mm=0.1)
    join(f"roller_{name}", "roller_axle", "shaft", "passive roller turns freely on the 3 mm axle, held sideways between the divider and the outer plate")
    for q in ("bracket", "roller_plate"):
        join("roller_axle", f"{q}_{name}", "press_fit", "3 mm axle pressed through the reamed plate hole; carries the nose load into the brackets",
             interference_mm=0.05, mechanical_key=True)
    z = ESC_Z[0 if s > 0 else 1]
    part(f"el_wesc_{name}", "esc", ((ESC["x0"] + ESC["x1"]) / 2, (ESC["y0"] + ESC["y1"]) / 2, z), (0, 0, 90), catalog="bbb_ant_esc", retained="pocket")
for i in range(len(corners)):
    for q in "tb":
        join(f"ins_{q}{i}", "chassis", "press_fit", "heat-set insert melted into its corner boss", interference_mm=0.1)

AXLE_L = 2 * (D_X + SHEET) + 1
part("roller_axle", "shaft", (0, ROLLER_Y, axle_z), material="steel", process="cots", stock="3 x 0.5 mm stainless tube",
     shape=cut(cyl(1.5, AXLE_L, rot=ALONG_X), cyl(1.0, AXLE_L + 2, rot=ALONG_X)), color=STEEL, label="3 mm roller axle, tube")
part("el_battery", "battery", ((BAT["x0"] + BAT["x1"]) / 2, (BAT["y0"] + BAT["y1"]) / 2, DECK + 5.5), (0, 0, 90), catalog="lipo_2s_350", retained="pocket")
part("el_rx", "receiver", ((RX["x0"] + RX["x1"]) / 2, (RX["y0"] + RX["y1"]) / 2, DECK + 2), (0, 0, -90), catalog="rx_fs_ia6_decased", retained="pocket")
sw_m = np.column_stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
part("el_switch", "switch", (SW_X, sw_y, SW_Z), euler(sw_m.astype(float)), catalog="switch_bbb_ant_rvrn2", tool_free=True, marked=True,
     label="POWER ON/OFF", off_dir=[0, -1, 0])
for a in ("el_battery", "el_rx", "el_wesc_r", "el_wesc_l"):
    join(a, "chassis", "interlock", "sits between printed ribs on the tub floor and is pressed down by the TPU web under the screwed lid")
join("holddown", "lid", "interlock", "TPU web is trapped between the screwed-down lid and the parts it presses on, so it cannot move")

wires = [dict(id=i, **{"from": a, "to": b}, kind=k, awg=g, slack_mm=10) for i, a, b, k, g in (
    ("w_bat_sw", "el_battery.xt30", "el_switch.in", "power", 20),
    ("w_sw_wesc_r", "el_switch.out", "el_wesc_r.bat", "power", 22),
    ("w_sw_wesc_l", "el_switch.out", "el_wesc_l.bat", "power", 22),
    ("w_rx_wesc_r", "el_rx.esc", "el_wesc_r.rx", "signal", 28),
    ("w_rx_wesc_l", "el_rx.servo", "el_wesc_l.rx", "signal", 28),
    ("w_ph_r", "el_wesc_r.motor", "weapon_motor_r_stator.phases", "motor", 22),
    ("w_ph_l", "el_wesc_l.motor", "weapon_motor_l_stator.phases", "motor", 22))]

spec = {
    "name": "rbmk", "profile": "aws2025", "robot_type": "horizontal_spinner", "locomotion": "shuffler",
    "proven_design": {"robot": "RBMK", "source": "AWS 71, 74 and 76 photos (aws.fandom.com/wiki/RBMK)"},
    "reference_copy": {"robot": "RBMK", "source": "AWS wiki photos aws71, aws74, aws76"},
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": conn, "reference": old.get("reference"),
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "can_run_inverted": False,
}
SPEC.write_text(json.dumps(spec, indent=1) + "\n")
subprocess.run([sys.executable, "-m", "robot", "fasteners", str(SPEC), "--fill"], check=True, stdout=subprocess.DEVNULL)
spec = json.loads(SPEC.read_text())
for f in spec["fasteners"]:
    if f["threads_into"].startswith("nut_"):              # plain nut behind the switch ear: there is no pocket to seat it in
        f["hole"] = {k: v for k, v in f["hole"].items() if not k.startswith("nut")} | {"into": "through", "side": "head"}
SPEC.write_text(json.dumps(spec, indent=1) + "\n")
print("floor", round(FLOOR_Z, 2), "motor", motor_c.round(2), "lead", lead.round(2), "lock", np.round(lock_uv, 1))

# ------------------------------------------------------------------ the bars spin freely: same robot, bars at each photo's angles
shots = json.loads((SPEC.parent / "pose" / "landmarks.json").read_text())["photos"]
for shot in ("rbmk.aws74", "rbmk.aws76"):
    posed, turned = json.loads(json.dumps(spec)), {}
    posed["parts"] = [p for p in posed["parts"] if p["kind"] != "locking_bar"]         # the pins are out in the photos
    posed["connections"] = [c for c in posed["connections"] if "lock_pin" not in c["a"] + c["b"]]
    for name, parked in (("r", BAR_YAW), ("l", 180 - BAR_YAW)):
        bar = next(p for p in posed["parts"] if p["id"] == f"weapon_{name}")
        bar["weapon"].pop("locking_bar")
        turned[bar["id"]] = round((shots[shot]["bar_yaw_deg"][name.upper()] - parked) % 360, 1)
        x, y, z = bar["joint"]["axis"]
        k, t = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]), math.radians(turned[bar["id"]])
        turn, pivot = np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * k @ k, np.array(bar["joint"]["pivot"])
        for f in posed["fasteners"]:
            if f["id"].startswith(f"bar_{name}"):
                f["at"] = [round(float(v), 4) for v in pivot + turn @ (np.array(f["at"]) - pivot)]
    posed["start_pose"] = turned
    (SPEC.parent / f"spec_{shot.split('.')[1]}.json").write_text(json.dumps(posed, indent=1) + "\n")
