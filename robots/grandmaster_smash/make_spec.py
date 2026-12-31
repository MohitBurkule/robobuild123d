"""Grandmaster Smash: 150 g drum spinner copied from the AWS 72 / 73 / 69 photos.

`python3 robots/grandmaster_smash/make_spec.py` writes `spec.json` next to this file, with the hole records measured on the built parts.

Frame: x = robot right, y = forward, z = up, mm. The wheel axle is at z = 0 and the floor at z = -WHEEL_R.
Sizes come from a two-photo camera solve (aws72 + aws73 share one set of dimensions, see REFERENCE.md), scaled by
SCALE so catalogue 2S / N10 parts fit inside the thin body (the current rule is a 150 mm square).

Architecture, read from the photos:
- thin flat tub with a screwed lid (src/grandmaster/tub.py, on robot.cad.chassis); each end is a "picture frame" round its wheel;
- GR1507 outrunner bolted by its 4-arm cross to a clear plate on the tub's left lug; the green drum sits over the bell,
  held by four long M2 screws in its open face; a gold ring with two teeth is screwed on the drum's inner end;
- a clear upright and a steel fork on each front lug, two M3 bolts through the three of them.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from grandmaster import params as P  # noqa: E402
from robot.specgen import DOWN, ORIGIN, buyer, connector, modeller, overlapper, revolute, screwer, tidy, wirer, write_spec  # noqa: E402


# ---------------------------------------------------------------- shape helpers
def r4(v):
    return round(float(v), 4)


def place(shape, at=(0, 0, 0), rot=None):
    d = {"type": "place", "shape": shape, "at": [r4(v) for v in at]}
    if rot:
        d["rot"] = [r4(v) for v in rot]
    return d


def block(x0, x1, y0, y1, z0, z1):
    return place({"type": "box", "size": [r4(x1 - x0), r4(y1 - y0), r4(z1 - z0)]},
                 ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def cyl_x(r, x0, x1, y, z):
    return place({"type": "cylinder", "radius": r4(r), "height": r4(x1 - x0)}, ((x0 + x1) / 2, y, z), (0, 90, 0))


def prism_yz(pts, x0, x1):
    return place({"type": "prism", "points": [[r4(a), r4(b)] for a, b in pts], "height": r4(x1 - x0)},
                 ((x0 + x1) / 2, 0, 0), (90, 0, 90))


def union(*items):
    return {"type": "union", "items": list(items)}


def cut(base, *cuts):
    return {"type": "subtract", "base": base, "cut": list(cuts)}


def mirror_x(s):
    return {"type": "mirror", "shape": s, "axis": "x"}


def arc(cy, cz, r, a0, a1, n):
    return [(cy + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def polar(n, r, phase=0.0):
    return [(r * math.cos(math.radians(phase + 360 * k / n)), r * math.sin(math.radians(phase + 360 * k / n)))
            for k in range(n)]


# ---------------------------------------------------------------- weapon (local frame: origin on the axis, x = world x)
def drum():
    f = 3.0
    prof = [(0, P.RING_X1), (P.NECK_R, P.RING_X1), (P.NECK_R, P.DRUM_X0 - 1.0), (P.DRUM_R, P.DRUM_X0), (P.DRUM_R, P.DRUM_X1 - f)]
    prof += [(P.DRUM_R - f + f * math.cos(math.radians(a)), P.DRUM_X1 - f + f * math.sin(math.radians(a)))
             for a in (18, 36, 54, 72, 90)] + [(0, P.DRUM_X1)]
    body = place({"type": "revolve", "profile": [[r4(r), r4(x)] for r, x in prof]}, (0, 0, 0), (0, 90, 0))
    cuts = [cyl_x(P.BELL_R + 0.6, P.RING_X1 - P.EPS, P.BELL_TOP, 0, 0), cyl_x(2.5, P.BELL_TOP - P.EPS, P.DRUM_X1 + P.EPS, 0, 0)]
    for y, z in bell_screws():
        cuts.append(cyl_x(1.1, P.BELL_TOP - P.EPS, P.DRUM_X1 + P.EPS, y, z))
    for y, z in ring_screws():
        cuts.append(cyl_x(P.M2_PILOT, P.RING_X1 - P.EPS, P.RING_X1 + 8.4, y, z))
    return cut(body, *cuts)


SCREW_SEAT = P.DRUM_X1                        # the four long bell screws sit on the open face (aws72)


def bell_screws():
    """The GR1507 bell's own four M2 taps on 9 mm, in the drum frame (see MOTOR_ROT)."""
    out = []
    for k in range(4):
        a = math.radians(P.BELL_PHASE + 90 * k)
        y, z = P.BELL_SCREW_R * math.cos(a), P.BELL_SCREW_R * math.sin(a)
        out.append((z, -y))                 # rotation by -90 deg about x
    return out


def ring_screws():
    return polar(4, P.RING_SCREW_R, 45)


def ring():
    """Laser-cut gold ring with two teeth."""
    tooth = [(-3.2, P.RING_R - 1.5), (-3.2, P.RING_R + 0.3), (1.6, P.RING_R + P.TOOTH), (3.0, P.RING_R + P.TOOTH), (3.0, P.RING_R - 1.5)]
    teeth = [[(y, z) for y, z in tooth], [(-y, -z) for y, z in tooth]]
    disc = union(cyl_x(P.RING_R, P.RING_X0, P.RING_X1, 0, 0), *[prism_yz(t, P.RING_X0, P.RING_X1) for t in teeth])
    return cut({"type": "round_inside", "shape": disc, "radius": 0.3, "axis": "x"},
               cyl_x(P.RING_BORE, P.RING_X0 - P.EPS, P.RING_X1 + P.EPS, 0, 0),
               *[cyl_x(P.RING_HOLE, P.RING_X0 - P.EPS, P.RING_X1 + P.EPS, y, z) for y, z in ring_screws()])


def motor_plate():
    """Clear plate: 4-arm motor cross at the front, root let into the tub and two M2 screws into its lug, one lead hole."""
    outline = arc(P.DRUM_Y, P.DRUM_Z, 10.5, 100, -92, 24) + [(P.PLATE_Y0 + 8.0, P.ZB + P.ROOT_LIFT), (P.PLATE_Y0 + P.ROOT_C, P.ZB + P.ROOT_LIFT),
                                                             (P.PLATE_Y0, P.ZB + P.ROOT_LIFT + P.ROOT_C), (P.PLATE_Y0, P.PLATE_TOP)]
    holes = [cyl_x(1.15, P.PLATE_X0 - P.EPS, P.PLATE_X1 + P.EPS, P.DRUM_Y + y, P.DRUM_Z + z) for y, z in stator_screws()]
    holes += [cyl_x(1.15, P.PLATE_X0 - P.EPS, P.PLATE_X1 + P.EPS, y, z) for y, z in P.PLATE_BOLTS]
    return cut(prism_yz(outline, P.PLATE_X0, P.PLATE_X1), *holes, cyl_x(P.LEAD_R, P.PLATE_X0 - P.EPS, P.PLATE_X1 + P.EPS, P.LEAD_Y, P.DRUM_Z))


def motor_shaft():
    """The GR1507's 5 mm shaft with its M5 x 0.8 thread over the last 8 mm."""
    r, root, pitch, tip = 2.5, 2.1, 0.8, P.SHAFT_TIP
    prof = [(0, P.MOTOR_X - 8.4), (r, P.MOTOR_X - 8.4)]
    for k in range(10):
        x = tip - 8.0 + pitch * k
        prof += [(r, x - 0.2), (root, x), (r, x + 0.2)]
    prof += [(r, tip), (0, tip)]
    return place({"type": "revolve", "profile": [[r4(a), r4(b)] for a, b in prof]}, (0, 0, 0), (0, 90, 0))


def stator_screws():
    return [(6.0, 0.0), (0.0, 6.0), (0.0, -6.0)]      # the fourth arm (toward the tub) carries the leads


# ---------------------------------------------------------------- wheels, uprights, forks
def hub():
    r = P.WHEEL_R - P.TYRE_T
    body = cut(cyl_x(r, -4, 4, 0, 0), cyl_x(r - 2.2, -4 - P.EPS, -1.2, 0, 0), cyl_x(r - 2.2, 1.2, 4 + P.EPS, 0, 0))
    body = union(body, cyl_x(3.6, -4, 4, 0, 0))
    spokes = [cyl_x(3.3, -2, 2, y, z) for y, z in polar(5, 8.4, 18)]
    bore = {"type": "intersect", "items": [cyl_x(1.5, -4 - P.EPS, 2.9, 0, 0), block(-9, 9, -1.0, 9, -9, 9)]}
    return cut(body, *spokes, bore)


def tyre():
    r = P.WHEEL_R - P.TYRE_T
    grooves = [cyl_x(0.45, -P.WHEEL_W, P.WHEEL_W, y, z) for y, z in polar(36, P.WHEEL_R + 0.05)]
    return cut(cyl_x(P.WHEEL_R, -P.WHEEL_W / 2, P.WHEEL_W / 2, 0, 0), cyl_x(r - 0.15, -P.WHEEL_W, P.WHEEL_W, 0, 0), *grooves)


def upright():
    c = 1.5
    y0, y1 = P.UP_Y - P.UP_W / 2, P.UP_Y + P.UP_W / 2
    pts = [(y0 + c, P.UP_BOT), (y1 - c, P.UP_BOT), (y1, P.UP_BOT + c), (y1, P.UP_TOP - c), (y1 - c, P.UP_TOP), (y0 + c, P.UP_TOP),
           (y0, P.UP_TOP - c), (y0, P.UP_BOT + c)]
    return cut(prism_yz(pts, P.UP_X0, P.UP_X0 + P.UP_T),
               *[cyl_x(P.BOLT_HOLE, P.UP_X0 - P.EPS, P.UP_X0 + P.UP_T + P.EPS, P.UP_Y, z) for z in (-P.BOLT_Z, P.BOLT_Z)])


def fork():
    """Steel blade: a two-bolt tab, a slim straight arm to the floor, and a head with two points: the tip and, behind it,
    a barb over a rounded notch."""
    run, drop = math.sqrt(P.FORK_LEN ** 2 - (P.FORK_TIP_Z - P.FORK_Z) ** 2), P.FORK_TIP_Z - P.FORK_Z
    ux, uz = run / P.FORK_LEN, drop / P.FORK_LEN

    def on(s, h):
        """Point s along the lower edge from the root and h above it."""
        return P.UP_Y + ux * s - uz * h, P.FORK_Z + uz * s + ux * h
    arm = [(P.UP_Y - P.UP_W / 2, P.ZB + 0.9), on(0, 0), on(P.FORK_LEN, 0), on(P.FORK_LEN, P.FORK_TIP_H), on(P.FORK_LEN - P.BARB_BACK, P.BARB_H),
           on(P.FORK_LEN - P.NOTCH_BACK, P.FORK_W), on(0, P.FORK_W)]
    tab = [(P.UP_Y - P.UP_W / 2, P.ZB + 0.9), (P.UP_Y + P.UP_W / 2, P.ZB + 0.9), (P.UP_Y + P.UP_W / 2, P.ZT - 0.2), (P.UP_Y - P.UP_W / 2, P.ZT - 0.2)]
    strip = union(prism_yz(tab, P.FORK_X0, P.LUG_IN), prism_yz(arm, P.FORK_X0, P.LUG_IN))
    return cut({"type": "round_inside", "shape": strip, "radius": P.NOTCH_R, "axis": "x"},
               *[cyl_x(P.BOLT_HOLE, P.FORK_X0 - P.EPS, P.LUG_IN + P.EPS, P.UP_Y, z) for z in (-P.BOLT_Z, P.BOLT_Z)])


# ---------------------------------------------------------------- spec
def spec():
    pivot = [0, P.DRUM_Y, P.DRUM_Z]
    spin = {"parent": "weapon", "rotates_with": "weapon"}
    fasteners, conns, overlap, wires = [], [], [], []
    cots = buyer("at", "rot", order="id kind role catalog at rot *", at_as=list, rot_as=list)
    model = modeller("src/build_grandmaster.py")
    join = connector(order="a b method interference_mm mechanical_key reason", into=conns)
    allow = overlapper(into=overlap)
    screw = screwer("reason", order="id designation head at dir through threads_into tool removable reason access_before", into=fasteners, at_as=tidy,
                    dir_as=list, material=None, head="button", tool="hex1.3")
    wire = wirer("awg", "kind", order="id from to awg kind count slack_mm * via", into=wires, via_as=list, slack=8)
    parts = [
        {"id": "chassis", "kind": "structure", "material": "petg", "process": "fdm", "shape": model("chassis"), "at": [0, 0, 0],
         "color": P.GREEN, "print_orientation": "+z"},
        {"id": "lid", "kind": "cover", "material": "petg", "process": "fdm", "shape": model("lid"), "at": [0, 0, 0],
         "color": "#35dd42", "print_orientation": "-z"},
        {"id": "motor_plate", "kind": "structure", "material": "pc", "process": "laser", "shape": motor_plate(),
         "at": [0, 0, 0], "color": P.CLEAR, "stock": "3 mm clear polycarbonate"},
        {"id": "weapon", "kind": "weapon", "material": "petg", "process": "fdm", "shape": drum(), "at": pivot,
         "color": P.GREEN, "print_orientation": "-x", "rotates_with": "weapon", "solid_fraction": 0.85,
         "weapon": {"kind": "drum", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": 1.0,
                    "motor": "weapon_motor_stator"},
         "joint": revolute(pivot, pivot_as=list)},
        {"id": "ring", "kind": "other", "material": "hardox", "process": "laser", "shape": ring(), "at": [0, 0, 0],
         "color": P.GOLD, "stock": "hardened wear plate, painted gold", "secondary_ops": ["drilled"], **spin},
        cots("weapon_motor_stator", "weapon_motor", "gr1507", [P.MOTOR_X, P.DRUM_Y, P.DRUM_Z], [-90, 0, 0], exposed=True, exposed_reason="direct-drive drum: the motor's back stands in the open between ring and plate on the real "
             "robot (aws69, aws73)"),
        cots("weapon_motor_can", "other", "gr1507_can", [P.MOTOR_X, 0, 0], [-90, 0, 0], role="rotor", **spin),
        {"id": "weapon_shaft", "kind": "shaft", "material": "steel", "process": "cots", "solid_fraction": 0.05,
         "stock": "GR1507 5 mm shaft (part of the motor)", "label": "GR1507's own 5 mm shaft (its mass is in the motor)",
         "shape": motor_shaft(), "at": [0, 0, 0], "shaft_of": "weapon_motor_stator",
         "color": "#777777", **spin},
        cots("el_battery", "battery", P.BATTERY, P.BAT_AT, retained="press_fit"),
        cots("el_rx", "esc", P.RECEIVER, P.RX_AT, retained="tape"),
        cots("el_wesc", "esc", P.WEAPON_ESC, P.ESC_AT, retained="snap"),
        cots("el_switch", "switch", "switch_slide_12x4", P.SWITCH_AT, rot=None, retained="snap", tool_free=True, marked=True, off_dir=[-1, 0, 0]),
    ]
    module = ["motor_plate", "weapon_motor_stator", "weapon_motor_can", "weapon", "ring"]

    def insert(i, at, rot, host):
        parts.append(cots(i, "insert", "heatset_m2", tidy(at), rot, **(spin if host == "weapon" else {})))
        join(i, host, "press_fit", "knurled brass insert melted into its printed bore", interference_mm=0.05, mechanical_key=True)
        allow(i, host, 0.2, "heat-set insert: 3.2 OD melted into a 3.1 bore")

    # Build order: uprights, motor plate, motor, then the drum with its ring already on.
    rotor = ["weapon", "ring", "weapon_motor_can", "weapon_shaft"]
    motor = ["weapon_motor_stator", *rotor]
    for k, (x, y) in enumerate(P.REAR_POSTS + P.FRONT_POSTS):
        insert(f"ins_lid{k}", (x, y, P.LID_Z - P.INSERT_L / 2), ORIGIN, "chassis")
        screw(f"fs_lid{k}", "M2x6", (x, y, P.ZT), DOWN, ["lid"], f"ins_lid{k}", "lid and battery cover to the tub")
    for k, (y, z) in enumerate(P.PLATE_BOLTS):
        insert(f"ins_plate{k}", (P.PLATE_X0 - P.INSERT_L / 2, y, z), [0, 90, 0], "chassis")
        screw(f"fs_plate{k}", "M2x6", (P.PLATE_X1, y, z), [-1, 0, 0], ["motor_plate"], f"ins_plate{k}",
              "motor plate on the tub lug: carries the weapon reaction", access_before=motor)
    for k, (y, z) in enumerate(stator_screws()):
        screw(f"fs_wm{k}", "M2x5", (P.PLATE_X0, P.DRUM_Y + y, P.DRUM_Z + z), [1, 0, 0], ["motor_plate"], "weapon_motor_stator",
              "stator cross to the motor plate")
    for k, (y, z) in enumerate(bell_screws()):
        screw(f"fs_drum{k}", "M2x16", (SCREW_SEAT, P.DRUM_Y + y, P.DRUM_Z + z), [-1, 0, 0], ["weapon"], "weapon_motor_can",
              "drum to the bell: the four screws in the photo's drum face")
    for k, (y, z) in enumerate(ring_screws()):
        screw(f"fs_ring{k}", "M2x8", (P.RING_X0, P.DRUM_Y + y, P.DRUM_Z + z), [1, 0, 0], ["ring"], "weapon",
              "tooth ring to the drum neck",
              access_before=["motor_plate", "chassis", "weapon_motor_stator"])
    for n, s in (("r", 1), ("l", -1)):
        flip = (lambda q: q) if s > 0 else mirror_x
        parts += [
            cots(f"motor_{n}", "motor", P.MOTOR, [r4(s * P.MOTOR_X0), P.WHEEL_Y, 0], P.MOT.spec_rot(s)),
            {"id": f"hub_{n}", "kind": "pulley", "material": "petg", "process": "fdm", "color": P.YELLOW, "shape": flip(hub()),
             "at": [s * P.WHEEL_X, P.WHEEL_Y, 0], "print_orientation": "+x" if s > 0 else "-x", "parent": "chassis",
             "rotates_with": f"wheel_{n}",
             "joint": revolute([s * P.WHEEL_X, P.WHEEL_Y, 0], pivot_as=list)},
            {"id": f"wheel_{n}", "kind": "wheel", "material": "tpu", "process": "fdm", "color": P.BLACK, "shape": tyre(),
             "at": [0, 0, 0], "print_orientation": "+x", "parent": f"hub_{n}", "tyre_of": f"hub_{n}",
             "rotates_with": f"wheel_{n}"},
            {"id": f"upright_{n}", "kind": "plate", "material": "pc", "process": "laser", "color": P.CLEAR,
             "min_web_mm": 2.0, "min_web_reason": "photo solve: the real 7.6 mm (scaled) strip carries M3 bolts, 2.1 mm each side",
             "shape": flip(upright()), "at": [0, 0, 0], "stock": "3 mm clear polycarbonate"},
            {"id": f"fork_{n}", "kind": "fork", "material": "steel", "process": "laser", "color": P.STEEL,
             "shape": flip(fork()), "at": [0, 0, 0], "stock": "1.5 mm sheet"},
        ]
        for k, z in enumerate((-P.BOLT_Z, P.BOLT_Z)):
            screw(f"fs_up_{n}{k}", "M3x12", (s * P.UP_X0, P.UP_Y, z), [s, 0, 0], [f"upright_{n}", f"fork_{n}"],
                  "chassis", "fork and upright to the front lug", tool="hex2",
                  access_before=motor if s > 0 else None)
        join(f"motor_{n}", "chassis", "interlock", "gearbox boss sits in the side wall keyhole, cradle rib and the lid tongue behind the can hold it, lid pad closes the top")
        join(f"hub_{n}", f"motor_{n}", "press_fit", "D-bore pressed on the 3 mm D-shaft of the gearmotor, the flat carries the torque",
             interference_mm=0.05, mechanical_key=True)
        join(f"wheel_{n}", f"hub_{n}", "press_fit", "TPU tyre stretched over the printed hub rim, 0.3 mm on the diameter", interference_mm=0.3)
        join(f"upright_{n}", "chassis", "screw", "two M3 bolts threaded 7.5 mm into the lug, its back edge bears on the lug rib", mechanical_key=True)
        join(f"fork_{n}", "chassis", "screw", "clamped by the same two M3 bolts, its tab bears on the lug rib", mechanical_key=True)
        allow(f"wheel_{n}", f"hub_{n}", 0.3, "stretched TPU tyre on its hub")
        allow(f"motor_{n}", f"hub_{n}", 0.4, "the hub's D-flat sits pressed on the shaft's flat")
    join("lid", "ins_lid0", "screw", "four M2 screws into heat-set inserts in the tub")
    join("motor_plate", "ins_plate0", "screw", "root slotted into the tub front and two M2 screws into heat-set inserts in the lug",
         mechanical_key=True)
    join("weapon_motor_stator", "motor_plate", "screw", "three M2 screws into the stator cross")
    join("weapon", "weapon_motor_can", "screw", "four M2 screws into the bell's own taps, bore centred on the motor shaft", mechanical_key=True)
    join("ring", "weapon", "screw", "four M2 screws threaded 5 mm into the drum neck", mechanical_key=True)
    join("weapon_motor_can", "weapon_motor_stator", "shaft", "the motor's own shaft runs in its two ball bearings, held by the factory circlip at the base")
    join("weapon_shaft", "weapon_motor_can", "press_fit", "the GR1507's own shaft, pressed into its bell at the factory",
         interference_mm=0.02, mechanical_key=True)
    join("el_battery", "chassis", "interlock", "pack boxed in by the tub ribs, lid pads close the top")
    join("el_rx", "chassis", "tape", "foam-taped to the tub floor, 23 x 16 mm of contact")
    join("el_wesc", "lid", "snap", "pushed up into the printed cradle under the lid, a lip snaps under each long edge")
    join("el_switch", "lid", "snap", "pushed up into the printed collar under the deck window, two lips snap under its body")
    zc = 3.8
    wire("w_bat_sw", "el_battery.xt30", "el_switch.in", 22, "power")
    wire("w_sw_rx", "el_switch.out", "el_rx.bat", 22, "power")
    wire("w_sw_wesc", "el_switch.out", "el_wesc.bat", 22, "power")
    wire("w_rx_wesc", "el_rx.wpn", "el_wesc.rx", 30, "signal")
    wire("w_rx_ml", "el_rx.m2", "motor_l.terminals", 28, "motor")
    wire("w_rx_mr", "el_rx.m1", "motor_r.terminals", 28, "motor")
    wire("w_wesc_m", "el_wesc.motor", "weapon_motor_stator.phases", 24, "motor", slack=10, count=3, external=True, connector="bullet2",
         exposed_reason="the last 8 mm runs in the motor plate's slot from the tub lug to the stator, as on the real robot",
         via=[[-14.0, -4.0, zc], [P.LEAD_X, 6.0, 3.0], [P.LEAD_X, P.FRONT_BAY + 1.0, P.LEAD_Z], [-13.0, P.LEAD_Y, P.DRUM_Z], [P.PLATE_X0, P.LEAD_Y, P.DRUM_Z]])
    return {
        "name": "Grandmaster Smash", "generator": "make_spec.py", "profile": "aws2025", "robot_type": "drum",
        "locomotion": "roller", "can_run_inverted": False,
        "reference_copy": {"robot": "Grandmaster Smash", "source": "AWS wiki photos aws69, aws72, aws73 (reference/)"},
        "proven_design": {"robot": "Grandmaster Smash", "source": "https://aws.fandom.com/wiki/Grandmaster_Smash"},
        "weapon_lock": {"type": "external_pin", "note": "pit pin through ring and motor plate, pulled before a fight"},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2, "indicator": "el_rx"},
        "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150},
                   {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150}],
        "reference": [{"image": "reference/grandmaster_smash.aws72.webp", "mask": "reference/grandmaster_smash.aws72_mask.png",
                       "view": "iso", "approximate": True}],
        "modules": [{"id": "weapon_module", "root": "motor_plate", "parts": module}],
        "teardown": [{"parts": module, "dir": [0, 0, 1], "why": "two plate screws free the bench-built weapon module"},
                     {"parts": module[1:], "dir": [0, 1, 0], "why": "motor and rotor leave together once the plate is off"},
                     {"parts": ["lid", "el_wesc"], "dir": [0, 0, 1], "why": "the lid lifts with the weapon ESC snapped under it, on its own wires"},
                     *[{"parts": [f"motor_{n}", f"hub_{n}"], "dir": [0, 0, 1],
                        "why": "hub is pressed on the motor on the bench, the pair drops into the open-topped slot"} for n in "rl"]],
        "parts": parts, "fasteners": fasteners, "connections": conns, "allow_overlap": overlap, "wires": wires}


if __name__ == "__main__":
    write_spec(HERE, spec(), holes=True)
