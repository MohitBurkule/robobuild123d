"""Recycler 5 (AWS 65-67): 150 g drum spinner, modelled from its own three photos.

`python3 robots/recycler/make_spec.py` writes spec.json next to this file. The numbers are in src/recycler/params.py, the tub and
the lid (robot.cad.chassis) in src/recycler/tub.py; the other parts are drawn here. Units mm. Front = +y, robot's right = +x
(the photos look at the front, so the robot's right is on the image left). The code measures `u` = distance towards the
robot's LEFT, and the shape helpers place it at x = -u. Wheel axles at z = 0, floor at z = -WHEEL_R.

Read from the photos: a drum of printed segments with thin steel hook plates clamped between them by two tie rods; an
outrunner in a round housing on the robot's left; a dead shaft sticking out of the right arm; a perforated front wall;
a lid with a window over a Blue Arrow servo; the servo's self-righting arm lying over the lid's front edge (the wiki
says it has a srimech); ribbed pink tyres in black outboard pods. Scale: the 4 inch cube of AWS 67 = pod to pod width.
"""

from __future__ import annotations

import sys
from math import cos, hypot, radians, sin
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from recycler import params as P  # noqa: E402

from robot.specgen import write_spec  # noqa: E402

BLEND = "src/recycler/blend.py"

BLACK, BLACK2, PINK, STEEL, GREEN = "#1c1f21", "#25292b", "#e8798c", "#c9ced2", "#1f4a38"


# ------------------------------------------------------------------ shape helpers (first coordinate = u, x = -u)
def place(shape, at=(0, 0, 0), rot=(0, 0, 0)):
    return {"type": "place", "shape": shape, "at": [round(float(v), 4) for v in at], "rot": list(rot)}


def bx(x0, x1, y0, y1, z0, z1):
    (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
    return place({"type": "box", "size": [round(x1 - x0, 4), round(y1 - y0, 4), round(z1 - z0, 4)]},
                 (-(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def cx(r, x0, x1, y, z):
    x0, x1 = sorted((x0, x1))
    return place({"type": "cylinder", "radius": r, "height": round(x1 - x0, 4)}, (-(x0 + x1) / 2, y, z), (0, 90, 0))


def yz(points, x0, x1):
    """(y, z) outline extruded along x."""
    x0, x1 = sorted((x0, x1))
    return place({"type": "prism", "points": [[round(a, 4), round(b, 4)] for a, b in points],
                  "height": round(x1 - x0, 4)}, (-(x0 + x1) / 2, 0, 0), (90, 0, 90))


def channel(*b):
    """Box with rounded edges, for cavities in printed parts."""
    box = bx(*b)
    return {**box, "shape": {"type": "model", "file": BLEND, "params": {"box": box["shape"]["size"], "radius": P.CORNER}}}


def U(*items):
    return {"type": "union", "items": list(items)}


def blend(shape, axis="Z", r=P.CORNER):
    """Fillet every inside corner (blend.py), so printed parts have no notch where walls, posts and floors meet."""
    return {"type": "model", "file": BLEND, "params": {"shape": shape, "radius": r, "axis": axis}}


def S(base, *cuts):
    return {"type": "subtract", "base": base, "cut": list(cuts)}


# ------------------------------------------------------------------ arms
def side_holes(s):
    return [cx(1.2, s * (P.HX - 1), s * (P.XO + 1), y, z) for y, z in P.SIDE_SCREWS]


FOOT_Z = P.FLOOR + 0.35


def foot(x0, x1):
    return yz([(P.DY - 1.0, P.DZ - 6), (P.DY + 7.0, P.DZ - 6), (P.DY + 11.5, FOOT_Z), (P.DY + 6.5, FOOT_Z)], x0, x1)


def tab(x0, x1):
    return yz([(P.ARM_Y0, -13.4), (P.Y1 - 0.3, -13.4), (P.Y1 - 0.3, P.ARM_TOP), (P.ARM_Y0, P.ARM_TOP)], x0, x1)


def arm_right():
    """Flat plate: the tub carries a pad (tub()) that brings its side out to the plate."""
    x0, x1 = P.ARM_R
    web = yz([(P.ARM_Y0, -13.4), (P.Y1, -13.4), (P.DY, P.DZ - 8.0), (P.DY, P.DZ + 8.0), (P.Y1 + 4, P.ARM_TOP), (P.ARM_Y0, P.ARM_TOP)], x0, x1)
    body = U(web, cx(P.ROD_AT + LOCK_HOLE_R + 1.6, x0, x1, P.DY, P.DZ), foot(x0, x1))
    return S(blend(body, "X"), cx(P.SHAFT_R + P.SPIN_GAP, x0 - 1, x1 + 1, P.DY, P.DZ), cx(P.BRG[1] / 2, x1 - P.BRG[2], x1 + 1, P.DY, P.DZ),
             cx(LOCK_HOLE_R, x0 - 1, x1 + 1, P.DY, P.DZ + LOCK_R), *side_holes(-1))


LOCK_R, LOCK_HOLE_R = -P.ROD_AT, 1.3     # hole for the 2 mm weapon locking pin


def ears():
    return [(P.DY + P.EAR_AT * cos(radians(a)), P.DZ + P.EAR_AT * sin(radians(a))) for a in P.EAR_DEG]


LEAD_BOX = (P.CAP_L[0] - 1.2, P.DY - 15.2, P.DY - 4.6)     # outer face, y range of the box that takes the phase leads out of the cup


def arm_left():
    """Bearing wall, motor cup open to the outside, and the web back to the tub with the phase leads inside it."""
    x0, x1 = P.ARM_L
    x2 = P.CAP_L[0]
    web = yz([(P.ARM_Y0 + 8, -13.4), (P.Y1, -13.4), (P.DY, 1 - P.DR), (P.DY, P.DR - 1), (P.Y1 + 2, P.ARM_TOP), (P.ARM_Y0 + 8, P.ARM_TOP)],
             P.HX, x1)
    body = U(tab(P.HX, x1), web, cx(P.DR, x0, x2, P.DY, P.DZ), foot(x0, P.HX),
             bx(x1 - 0.1, x2, *LEAD_BOX[1:], -3.1, P.LEAD_Z[1] + 1.0),
             *[cx(P.EAR_R, x2 - P.EAR_LEN, x2, y, z) for y, z in ears()])
    chan = (P.HX + 1.4, x1 - 1.6)
    cuts = [cx(P.CUP_R, P.BRG_WALL[1], x2 + 1, P.DY, P.DZ),
            cx(P.BRG[1] / 2, x0 - 1, x0 + P.BRG[2], P.DY, P.DZ), cx(P.SHAFT_R + P.SPIN_GAP, x0, P.BRG_WALL[1] + 1, P.DY, P.DZ),
            channel(*chan, P.LEAD_Y[0], P.DY - 13.0, *P.LEAD_Z),                                          # lead channel inside the arm
            channel(chan[0], LEAD_BOX[0], P.DY - 14.0, P.DY - 4.6, -1.6, P.LEAD_Z[1]),               # out of the motor cup
            channel(P.HX - 3, P.HX + 2.9, *P.LEAD_Y, *P.LEAD_IN_Z), channel(*chan, *P.LEAD_Y, P.LEAD_IN_Z[0], P.LEAD_Z[1])]
    cuts.append(channel(P.HX - 3, x1 - 1.7, 36.6, 41.4, -7.0, 2.6))                        # lightening, open to the drum side
    cuts += [cx(0.8, P.HX - 1, x2 + 1, y, z) for y, z in ears()]
    return S(blend(body, "X"), *cuts, *side_holes(1))


def motor_plate():
    """Round plate the motor bolts to; it closes the cup from outside."""
    x0, x1 = P.CAP_L
    return S(blend(U(cx(P.DR, x0, x1, P.DY, P.DZ), *[cx(P.EAR_R, x0, x1, y, z) for y, z in ears()])),
             cx(1.8, x0 - 1, x1 + 1, P.DY, P.DZ), *[cx(1.2, x0 - 1, x1 + 1, y, z) for y, z in (*motor_screws(), *ears())])


def motor_screws():
    k = P.MOT_PCD / 2 * 2 ** -0.5
    return [(P.DY - k, P.DZ - k), (P.DY + k, P.DZ + k), (P.DY - k, P.DZ + k), (P.DY + k, P.DZ - k)]


# ------------------------------------------------------------------ pods
def bar_yz(a, b, r, x0, x1):
    """Straight web, 2r wide, between two posts at (y, z)."""
    n = hypot(b[0] - a[0], b[1] - a[1])
    dy, dz = -(b[1] - a[1]) / n * r, (b[0] - a[0]) / n * r
    return yz([(a[0] + dy, a[1] + dz), (b[0] + dy, b[1] + dz), (b[0] - dy, b[1] - dz), (a[0] - dy, a[1] - dz)], x0, x1)


def head_seat(x, s, y, z):
    """Recess for an M2 button head: flat to the head's edge, then a rounded corner."""
    return {"type": "fillet", "shape": cx(1.95 + P.CORNER, x, x + s * 6, y, z), "radius": P.CORNER}


def pod(s):
    """Outboard wheel guard: D-shaped plate, a wall ahead of the wheel and three posts the side screws clamp."""
    r = P.WHEEL_R - 1.3
    arm_face = P.ARM_L[1] if s > 0 else -P.ARM_R[0]
    xi = P.XO - P.POD_T
    y_wall = P.WHEEL_R + P.CLR
    outline = U(cx(r, s * xi, s * P.XO, 0, 0), bx(s * xi, s * P.XO, 0, y_wall + 1, -r, r - 3.5),
                yz([(y_wall, -r), (33, -r), (36.8, -r + 5), (36.8, 3.5), (30, r - 3.5), (y_wall, r - 3.5)], s * xi, s * P.XO))
    front = bx(s * (P.HX + 0.1), s * (xi + 0.1), y_wall, y_wall + P.WALL, -r, r - 3.5)
    posts = [cx(P.POST_R, s * arm_face, s * (xi + 0.1), y, z) for y, z in P.SIDE_SCREWS]
    posts += [bar_yz(a, b, 0.9 * P.POST_R, s * arm_face, s * (xi + 0.1)) for a, b in zip(P.SIDE_SCREWS, P.SIDE_SCREWS[1:])]
    cuts = [c for y, z in P.SIDE_SCREWS for c in (cx(1.2, s * (arm_face - 1), s * (P.XO + 1), y, z),
                                               head_seat(s * (P.XO - P.HEAD_IN), s, y, z))]
    return S(blend(U(outline, front, *posts)), *cuts)


# ------------------------------------------------------------------ drum
def lobes(r, x0, x1):
    return [cx(r, x0, x1, P.DY + s * P.ROD_AT, P.DZ) for s in (1, -1)]


WXC = -(P.TOOTH_X[1] + P.TOOTH_T + P.TOOTH_X[2]) / 2             # x of the weapon part's own centre


def local(shape):
    """Drum parts are drawn in the world and stored in the drum frame (origin on the spin axis)."""
    return place(shape, (-WXC, -P.DY, -P.DZ))


def segment(x0, x1, lobe=None):
    l0, l1 = lobe or (x0, x1)
    ring = S(cx(P.DR, x0, x1, P.DY, P.DZ), cx(P.TUBE_R, x0 - 1, x1 + 1, P.DY, P.DZ))
    return S(U(ring, *lobes(P.LOBE_R, l0, l1)), *lobes(P.ROD_R + 0.1, x0 - 1, x1 + 1))


def hook_plate():
    """One laser profile: ring, two rod lugs and two hooks 180 deg apart (local x = y, local y = z)."""
    def d(r, x=0.0, y=0.0):
        return place({"type": "cylinder", "radius": r, "height": P.TOOTH_T}, (x, y, 0))

    def big(r, x=0.0, y=0.0):
        return place({"type": "cylinder", "radius": r, "height": 3 * P.TOOTH_T}, (x, y, 0))
    hook = [[-5.0, 10.6], [-4.4, 11.6], [-1.6, P.TIP_R - 0.1], [1.4, P.TIP_R - 0.1], [1.4, 10.6]]
    hooks = [place({"type": "prism", "points": hook, "height": P.TOOTH_T}, (0, 0, 0), (0, 0, a)) for a in (0, 180)]
    ring = S(d(P.DR), big(P.TUBE_R - 0.2))
    p = S(U(ring, *hooks, d(P.LOBE_R + 0.2, P.ROD_AT), d(P.LOBE_R + 0.2, -P.ROD_AT)), big(1.1, P.ROD_AT), big(1.1, -P.ROD_AT))
    return {"type": "round_inside", "shape": p, "radius": 0.5, "axis": "z"}


CAP_X = (P.DX0 + 5.5, P.DX0 + 7.0)      # right end cap; the left one mirrors it
CAP_XL = (P.DX1 - 7.0, P.DX1 - 5.5)
LOCK_LOBE = (P.DX0, P.DX0 + 2.6)


def lock_lobes(r, x0, x1):
    return [cx(r, x0, x1, P.DY, P.DZ + s * P.ROD_AT) for s in (1, -1)]


def pin_segment():
    """Dead-shaft end: rod lobes behind the end cap, a lobe for the locking pin in front of it and one to balance it."""
    x0, x1 = P.DX0, P.TOOTH_X[0]
    return local(S(U(segment(x0, x1, (CAP_X[1], x1)), *lock_lobes(P.LOBE_R, *LOCK_LOBE)), *lock_lobes(LOCK_HOLE_R, x0 - 1, LOCK_LOBE[1] + 1)))


def end_cap(caps, boss, lock=False):
    """Plate clamped on the rod lobes and pressed on the shaft. On the right, two notches pass the locking-pin lobes."""
    p = S(U(cx(P.TUBE_R, *caps, P.DY, P.DZ), cx(3.8, *boss, P.DY, P.DZ)), cx(P.SHAFT_R, P.DX0, P.DX1, P.DY, P.DZ), *lobes(1.1, P.DX0, P.DX1))
    if lock:
        gap = P.LOBE_R + 0.4
        p = S(p, *lock_lobes(gap, P.DX0, 0), *[bx(P.DX0, 0, P.DY - gap, P.DY + gap, P.DZ + s * P.ROD_AT, P.DZ + s * 12) for s in (1, -1)])
    return p


def shaft():
    """Turned 4 mm drum shaft, from outside the right arm through both bearings into the coupling."""
    return cx(P.SHAFT_R, P.ARM_R[0] - P.SHAFT_OUT, P.CPL[0] + 1.9, P.DY, P.DZ)


def motor_shaft():
    return cx(P.JOURNAL_R, P.CPL[0] + 2.1, P.WMX + 2.8, P.DY, P.DZ)


def coupling():
    """TPU sleeve: 4 mm bore on the drum shaft, 1.5 mm bore on the motor shaft."""
    return S(cx(4.5, *P.CPL, P.DY, P.DZ), cx(P.SHAFT_R, P.CPL[0] - 1, P.CPL[0] + 2.0, P.DY, P.DZ), cx(P.JOURNAL_R, P.CPL[0], P.CPL[1] + 1, P.DY, P.DZ))


def bearing(brg, x0):
    bore, od, w = brg
    return S(cx(od / 2, x0, x0 + w, P.DY, P.DZ), cx(bore / 2, x0 - 1, x0 + w + 1, P.DY, P.DZ))


# ------------------------------------------------------------------ wheels
HUB_R = 14.0


def tyre(s):
    x0, x1 = s * (P.WX - P.WHEEL_W / 2), s * (P.WX + P.WHEEL_W / 2)
    return S(cx(P.WHEEL_R, x0, x1, 0, 0), cx(HUB_R, x0 - s, x1 + s, 0, 0))


def hub(s):
    xi, xo = P.WX - P.WHEEL_W / 2, P.WX + P.WHEEL_W / 2
    h = U(S(cx(HUB_R, s * xi, s * xo, 0, 0), cx(HUB_R - 1.5, s * (xi - 1), s * (xo + 1), 0, 0)),
          cx(HUB_R - 1, s * xi, s * (xi + 1.6), 0, 0), cx(3.4, s * xi, s * (xi + 7.6), 0, 0))
    holes = [place({"type": "cylinder", "radius": 2.6, "height": 6}, (-s * xi, 7.4 * c, 7.4 * d), (0, 90, 0))
             for c, d in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    return S(h, cx(P.DRIVE.shaft_r + 0.05, s * (xi - 1), s * (xi + 9), 0, 0), *holes)


# ------------------------------------------------------------------ self-righting arm
def sr_arm():
    x0, x1 = P.SR_X[0], P.SR_X[1] - 0.3
    zt = P.ZL + P.LID_T
    bar = yz([(P.SR_Y - 3.0, P.SR_Z + 2.6), (P.SR_Y + 5.5, zt + 3.0), (39.4, zt + 3.0), (39.9, zt + 2.5), (39.9, 9.4),
              (37.4, 9.4), (37.4, zt + 0.5), (P.SR_Y + 8.5, zt + 0.5), (P.SR_Y + 3.6, P.SR_Z - 1.6)], x0 + 0.5, x1)
    return U(cx(4.0, x0, x1, P.SR_Y, P.SR_Z), bar)


# ------------------------------------------------------------------ spec
def part(pid, kind, shape, material, process, color, **kw):
    return {"id": pid, "kind": kind, "material": material, "process": process, "at": [0, 0, 0], "rot": [0, 0, 0],
            "color": color, "shape": shape, **kw}


def printed(name):
    """A part drawn in src/recycler/tub.py."""
    return {"type": "model", "file": "src/build_recycler.py", "params": {"part": name}}


def spec():
    parts = [part("chassis", "structure", printed("chassis"), "nylon", "fdm", BLACK, print_orientation="+z"),
             part("lid", "structure", printed("lid"), "nylon", "fdm", BLACK2, print_orientation="-z"),
             part("drum_arm_l", "structure", arm_left(), "nylon", "fdm", BLACK, print_orientation="+x"),
             part("drum_arm_r", "structure", arm_right(), "nylon", "fdm", BLACK, print_orientation="-x")]
    spin = {"parent": "weapon", "rotates_with": "rotor_weapon"}
    ends = [P.DX0, *[v for t in P.TOOTH_X for v in (t, t + P.TOOTH_T)], P.DX1]
    parts.append(part("weapon", "weapon", local(segment(ends[4], ends[5])), "nylon", "fdm", BLACK, print_orientation="-x",
                  weapon={"kind": "drum", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": 1.0,
                          "motor": "weapon_motor_stator"},
                  joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [WXC, P.DY, P.DZ], "min": 0, "max": 360, "default": 0},
                  rotates_with="rotor_weapon"))
    parts[-1]["at"] = [WXC, P.DY, P.DZ]
    parts.append(part("drum_seg_0", "other", pin_segment(), "nylon", "fdm", BLACK, print_orientation="-x", **spin))
    parts.append(part("drum_seg_4", "other", local(segment(ends[8], ends[9], (ends[8], CAP_XL[0]))), "nylon", "fdm", BLACK, print_orientation="+x", **spin))
    for i in (1, 3):
        x0, x1 = ends[2 * i], ends[2 * i + 1]
        parts.append(part(f"drum_seg_{i}", "other", local(segment(x0, x1)), "nylon", "fdm", BLACK, print_orientation="-x", **spin))
    for i, t in enumerate(P.TOOTH_X):
        p = part(f"hook_{i}", "other", hook_plate(), "steel", "laser", STEEL, role="tooth", **spin)
        p["at"], p["rot"] = [-(t + P.TOOTH_T / 2) - WXC, 0, 0], [90, 0, 90]
        parts.append(p)
    parts.append(part("drum_endcap", "other", local(end_cap(CAP_X, (CAP_X[0], CAP_X[1] + 2), lock=True)), "aluminium", "cnc", "#a9aaa5", **spin))
    parts.append(part("drum_endcap_l", "other", local(end_cap(CAP_XL, (CAP_XL[0] - 2, CAP_XL[1]))), "aluminium", "cnc", "#a9aaa5", **spin))
    for i, s in enumerate((1, -1)):
        parts.append(part(f"tie_rod_{i}", "other", local(cx(P.ROD_R, CAP_X[0] - P.NUT_M2_T, CAP_XL[1] + P.NUT_M2_T, P.DY + s * P.ROD_AT, P.DZ)), "titanium",
                      "cots", STEEL, label="M2 titanium studding tie rod", **spin))
        for side, x in (("l", CAP_XL[1] + P.NUT_M2_T / 2), ("r", CAP_X[0] - P.NUT_M2_T / 2)):
            parts.append({"id": f"tie_nut_{i}{side}", "kind": "nut", "catalog": "nut_m2", "at": [-x - WXC, s * P.ROD_AT, 0],
                      "rot": [0, 90, 0], **spin})
    parts.append(part("drum_shaft", "shaft", local(shaft()), "titanium", "turned", STEEL, **spin))
    for side, x in (("r", P.ARM_R[1] - P.BRG[2]), ("l", P.BRG_WALL[0])):
        parts.append(part(f"drum_bearing_{side}", "bearing", bearing(P.BRG, x), "steel", "cots", STEEL, designation="MR84ZZ",
                      stock="MR84ZZ 4 x 8 x 3", rotates_with="fixed"))
    parts.append(part("motor_plate", "structure", motor_plate(), "nylon", "fdm", BLACK2, print_orientation="-x"))
    parts.append(part("coupling", "other", coupling(), "tpu", "fdm", "#d23a2a", print_orientation="+x", rotates_with="rotor_weapon"))
    parts.append(part("weapon_motor_shaft", "shaft", motor_shaft(), "steel", "cots", STEEL, shaft_of="weapon_motor_can",
                  stock="the TC1404's own 1.5 mm shaft", rotates_with="rotor_weapon"))
    parts.append({"id": "weapon_motor_stator", "kind": "weapon_motor", "catalog": "brotherhobby_tc1404_3800kv__fixed",
              "at": [-P.WMX, P.DY, P.DZ], "rot": [0, 0, 0]})
    parts.append({"id": "weapon_motor_can", "kind": "other", "catalog": "brotherhobby_tc1404_3800kv__bell", "role": "rotor",
              "at": [-P.WMX, P.DY, P.DZ], "rot": [0, 0, 0], "rotates_with": "rotor_weapon"})
    for s, side in ((1, "l"), (-1, "r")):
        out = "-x" if s > 0 else "+x"
        inw = "+x" if s > 0 else "-x"
        parts += [part(f"pod_{side}", "armor", pod(s), "nylon", "fdm", BLACK, print_orientation=inw),
              part(f"wheel_{side}", "wheel", tyre(s), "tpu", "fdm", PINK, tyre_of=f"hub_{side}", print_orientation=out),
              part(f"hub_{side}", "other", hub(s), "nylon", "fdm", BLACK2, print_orientation=out),
              {"id": f"drive_{side}", "kind": "motor", "catalog": P.DRIVE_MOTOR, "at": [-s * P.MX, 0, 0],
               "rot": list(P.DRIVE.spec_rot(-s))}]
    parts.append({"id": "servo", "kind": "servo", "catalog": P.SERVO, "at": [-P.SX, P.SY, P.SZ], "rot": list(P.SERVO_ROT),
              "retained": "pocket", "exposed": True, "exposed_reason": "the lid window over the servo label is on the real robot (all three photos)",
              "retained_reason": "both ears sit in slots of printed posts and the lid closes the slots"})
    parts.append(part("sr_arm", "other", sr_arm(), "nylon", "fdm", GREEN, print_orientation="-x", actuated_by="servo",
                  joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, P.SR_Y, P.SR_Z], "min": 0, "max": 80, "default": 0}))
    parts += [{"id": "battery", "kind": "battery", "catalog": P.BATTERY, "at": [-P.BAT[0], P.BAT[1], P.ZF + P.BAT[4] / 2 + 0.01],
           "rot": [0, 0, 0], "retained": "pocket",
           "retained_reason": "printed floor rails on every side (0.25 mm) and the servo and arm trough above it"},
          {"id": "rx_esc", "kind": "esc", "catalog": P.RX_BOARD, "at": [-P.RX[0], P.RX[1], P.RX_Z + P.RX[4] / 2], "rot": [0, 0, 0],
           "retained": "pocket", "retained_reason": "board edge pocket in two printed ribs; two lid posts close it from above"},
          {"id": "weapon_esc", "kind": "esc", "catalog": P.WEAPON_ESC, "at": [-P.ESC[0], P.ESC[1], P.ZF + P.ESC[4] / 2 + 0.01], "rot": [90, 0, 180],
           "retained": "pocket", "retained_reason": "stands between printed rails, the receiver board closes it from above"},
          {"id": "switch", "kind": "switch", "catalog": P.SWITCH, "at": [-P.SW_AT[0], P.SW_AT[1], P.SW_SEAT - P.SWITCH_DROP], "rot": [0, 0, 0],
           "tool_free": True, "marked": True, "label": "POWER ON/OFF", "off_dir": [-1, 0, 0]}]

    F = []
    for s, side in ((1, "l"), (-1, "r")):
        for i, (y, z) in enumerate(P.SIDE_SCREWS):
            F.append({"id": f"f_side_{side}{i}", "designation": "M2x20", "at": [-s * (P.XO - P.HEAD_IN), y, z], "dir": [s, 0, 0],
                      "through": [f"pod_{side}", f"drum_arm_{side}"], "threads_into": "chassis", "tool": "hex1.3",
                      "removable": True, "head": "button"})
    for i, (y, z) in enumerate(motor_screws()[:2]):
        F.append({"id": f"f_wmot{i}", "designation": "M2x4", "at": [-P.CAP_L[1], y, z], "dir": [1, 0, 0],
                  "through": ["motor_plate"], "threads_into": "weapon_motor_stator", "tool": "hex1.3", "removable": True,
                  "head": "button"})
    for i, (y, z) in enumerate(ears()):
        F.append({"id": f"f_plate{i}", "designation": "M2x8", "at": [-P.CAP_L[1], y, z], "dir": [1, 0, 0], "through": ["motor_plate"],
                  "threads_into": "drum_arm_l", "tool": "hex1.3", "removable": True, "head": "button"})
    for i, (x, y) in enumerate(P.LID_SCREWS):
        top = P.ZL + P.LID_T
        F.append({"id": f"f_lid{i}", "designation": "M2x8", "at": [-x, y, top], "dir": [0, 0, -1], "through": ["lid"],
                  "threads_into": "chassis", "tool": "hex1.3", "removable": True, "head": "button"})
    for i, d in enumerate((P.SW_PITCH / 2, -P.SW_PITCH / 2)):
        F.append({"id": f"f_sw{i}", "designation": "M2x6", "at": [-P.SW_AT[0] - d, P.SW_AT[1], P.SW_SEAT + 0.51], "dir": [0, 0, -1],
                  "through": ["switch"], "threads_into": "lid", "tool": "hex1.3", "removable": True, "head": "button",
                  "reason": "the ears seat on two bosses and the screws clamp them down; the body side walls only locate the switch"})
    W = [("w_bat_sw", "battery.xt30", "switch.in", "power", 22), ("w_sw_rx", "switch.out", "rx_esc.bat", "power", 24),
         ("w_sw_wesc", "switch.out", "weapon_esc.bat", "power", 22), ("w_m1", "rx_esc.m1", "drive_l.terminals", "motor", 26),
         ("w_m2", "rx_esc.m2", "drive_r.terminals", "motor", 26), ("w_wsig", "rx_esc.wpn", "weapon_esc.rx", "signal", 28),
         ("w_servo", "rx_esc.wpn", "servo.signal", "signal", 28), ("w_phases", "weapon_esc.motor", "weapon_motor_stator.phases", "motor", 24)]
    wires = [dict(zip(("id", "from", "to", "kind", "awg"), w), slack_mm=10) for w in W]
    wires[-1]["rotor_ok"] = ("the phase leads leave the fixed stator base inside the housing cup and run in the arm's "
                             "channel; they never pass the drum")
    wires[-2]["rotor_ok"] = "the servo lead passes under the lid's printed trough, whose floor and wall separate it from the arm"
    C = [("lid", "chassis", "screw", "lid screwed down on four printed columns; the wall tops locate it", None),
         ("drum_arm_l", "chassis", "screw", "arm tab bolted sideways through the tub side wall into the corner column", None),
         ("drum_arm_r", "chassis", "screw", "arm tab bolted sideways through the tub side wall into the corner column", None),
         ("pod_l", "drum_arm_l", "screw", "wheel pod posts clamped on the arm tab by the same three side screws", None),
         ("pod_r", "drum_arm_r", "screw", "wheel pod posts clamped on the arm tab by the same three side screws", None),
         ("motor_plate", "drum_arm_l", "screw", "round motor plate spigots into the cup and is held by three M2 screws in its ears", None),
         ("weapon_motor_stator", "motor_plate", "screw", "outrunner stator base bolted with M2 screws to the motor plate", None),
         ("weapon_motor_shaft", "weapon_motor_can", "press_fit", "the motor's own shaft, fixed in its bell; it carries the flexible coupling", 0.02),
         ("coupling", "weapon_motor_shaft", "press_fit", "TPU sleeve glued on the motor shaft: a flexible coupling, it passes torque and takes up misalignment", 0.02),
         ("coupling", "drum_shaft", "press_fit", "TPU sleeve glued on the 4 mm drum shaft: a flexible coupling", 0.02),
         ("drum_endcap_l", "drum_seg_4", "press_fit", "aluminium end cap pressed in the drum bore against the rod lobes, clamped by the rods", 0.05),
         ("drum_endcap", "drum_seg_0", "press_fit", "aluminium end cap pressed in the drum bore against the rod lobes, clamped by the rods", 0.05),
         ("drum_shaft", "drum_endcap", "press_fit", "end cap boss pressed on the 4 mm shaft with retaining compound", 0.02),
         ("drum_shaft", "drum_endcap_l", "press_fit", "end cap boss pressed on the 4 mm shaft with retaining compound", 0.02),
         ("drum_shaft", "drum_bearing_r", "shaft", "MR84ZZ inner race on the 4 mm shaft", None),
         ("drum_shaft", "drum_bearing_l", "shaft", "MR84ZZ inner race on the 4 mm shaft", None),
         ("drum_bearing_r", "drum_arm_r", "press_fit", "MR84ZZ pressed into its seat in the right arm", 0.05),
         ("drum_bearing_l", "drum_arm_l", "press_fit", "MR84ZZ pressed into its seat in the wall between drum and motor cup", 0.05),
         ("servo", "chassis", "interlock", "servo ears held in the slots of two printed posts, closed on top by the lid", None),
         ("sr_arm", "servo", "shaft", "self-righting arm pressed on the servo's output spline; the servo turns it", None),
         ("battery", "chassis", "interlock", "battery boxed by printed floor rails 0.25 mm per side, held down by the lid trough", None),
         ("rx_esc", "chassis", "interlock", "receiver board notched into two printed ribs (0.25 mm per side), held down by two lid posts", None),
         ("weapon_esc", "chassis", "interlock", "weapon ESC on edge between printed rails (0.15 mm per side), closed above by the receiver", None),
         ("switch", "lid", "screw", "switch ears seated in the lid recess and screwed down into two printed bosses", None)]
    stack = ["drum_seg_0", "hook_0", "drum_seg_1", "hook_1", "weapon", "hook_2", "drum_seg_3", "hook_3", "drum_seg_4"]
    for a, b in zip(stack, stack[1:]):
        C.append((a, b, "interlock", "face to face in the drum stack, clamped by the two M2 tie rods and their nuts", None))
    for i in (0, 1):
        C += [(f"tie_rod_{i}", h, "pin", "M2 tie rod through the plate's lug; it drives the hook plate in shear", None)
              for h in stack]
        C += [(f"tie_nut_{i}{e}", f"tie_rod_{i}", "press_fit", "M2 nut on the tie rod end, threadlocked, clamps the drum stack", None)
              for e in "lr"]
        C += [(f"tie_rod_{i}", cap, "pin", "M2 tie rod through the end cap; the nut clamps the cap on the stack", None)
              for cap in ("drum_endcap", "drum_endcap_l")]
    for s in "lr":
        C += [(f"drive_{s}", "chassis", "interlock", "N10 in a printed cradle (0.25 mm per side), face on the side wall, held down by the lid rib", None),
              (f"hub_{s}", f"drive_{s}", "press_fit", "hub D-bore pressed on the 3 mm gearmotor D-shaft; the flat carries the torque", 0.1),
              (f"wheel_{s}", f"hub_{s}", "press_fit", "TPU tyre stretched over the hub rim; traction load carried by the stretch", 0.1)]
    conns = []
    for a, b, m, why, i in C:
        c = {"a": a, "b": b, "method": m, "reason": why}
        if i:
            c["interference_mm"] = i
        conns.append(c)
    return {"weapon_lock": {"type": "removable_pin", "holes": ["drum_arm_r", "drum_seg_0"],
                            "note": "2 mm red steel pin through the right arm into the drum's end lobe, pulled before a fight"},
            "name": "recycler", "profile": "aws2025", "robot_type": "drum", "locomotion": "roller", "generator": "make_spec.py",
            "reference_copy": {"robot": "Recycler 5", "source": "AWS wiki photos (AWS 65-67), https://aws.fandom.com/wiki/Recycler"},
            "proven_design": {"robot": "Recycler 5 (AWS 65-67)", "source": "https://aws.fandom.com/wiki/Recycler"},
            "parts": parts, "fasteners": F, "wires": wires, "connections": conns,
            "reference": [{"image": "reference/recycler.aws67.webp", "mask": "reference/recycler.aws67_mask.png",
                           "view": "iso", "approximate": True}],
            "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2}}


if __name__ == "__main__":
    write_spec(HERE, spec(), holes=True)
