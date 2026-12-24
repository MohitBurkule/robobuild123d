"""Emit spec.json (AWS 71 / 72 blade) and spec_aws69.json (drum) from src/unstoppable/params.py. Run: python robots/unstoppable_force/make_spec.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..")), os.path.join(HERE, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from unstoppable import params as P, rotor  # noqa: E402
from unstoppable.screws import SIDES, host, table, tool  # noqa: E402

BLACK, LID_BLACK, STEEL, ALU, RED, HUB = "#26292c", "#303437", "#a9b0b2", "#b9b9b4", "#c22536", "#1b1c1e"
EXPIRES = " [expires 2027-12-24]"
SEEN = "replica: the real Unstoppable Force's weapon motor sits open beside the arm (reference/unstoppable_force.aws69.webp shows its red windings)"
FILES = {"aws71": "spec.json", "aws69": "spec_aws69.json"}


def r4(v):
    return [round(float(x), 4) for x in v]


def spin(at):
    return {"kind": "revolute", "axis": [1, 0, 0], "pivot": r4(at), "min": 0, "max": 360, "default": 0}


def make(build):
    P.use(build)
    parts, conns, overlaps = [], [], []

    def made(id, kind, material, process, color, label, **kw):
        parts.append({"id": id, "kind": kind, "material": material, "process": process, "color": color, "label": label,
                      "shape": {"type": "model", "file": "src/build_unstoppable.py", "params": {"part": id, "build": build}},
                      "at": [0, 0, 0], "rot": [0, 0, 0], "rotates_with": "fixed", **kw})

    def cots(id, kind, catalog, at, rot=(0, 0, 0), **kw):
        parts.append({"id": id, "kind": kind, "catalog": catalog, "at": r4(at), "rot": r4(rot), "rotates_with": "fixed", **kw})

    def connect(a, b, method, reason, **kw):
        conns.append({"a": a, "b": b, "method": method, "reason": reason, **kw})

    def overlap(a, b, depth, reason):
        overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason + EXPIRES})

    hang = (0, P.AXIS_Y, P.AXIS_Z)
    turning = {"rotates_with": "rotor", "parent": "rotor"}      # rotor parts are drawn in the rotor's own frame

    # ---- body
    made("body", "structure", "asa", "fdm", BLACK, "black eight-sided tub with wheel wells inside the side walls", print_orientation="+z")
    for s, n in SIDES:
        made(f"arm_{n}", "structure", "asa", "fdm", BLACK, "upright weapon arm, printed flat; its tongue fills the tub's front corner",
             print_orientation="+x" if s < 0 else "-x", solid_fraction=1.0)
        connect(f"arm_{n}", "body", "interlock", "tongue lies in the front corner between floor, slanted wall and lid; two screws through the wall pull it tight")
    made("lid", "structure", "asa", "fdm", LID_BLACK, "black lid sunk into the tub's rim, slots for both wheels", print_orientation="-z", solid_fraction=1.0)

    # ---- weapon
    label = {"blade": "S-shaped blade milled from an aluminium bar, window round the axle",
             "drum": "aluminium drum with two tangent tails, one web on the motor bell"}[P.ROTOR]
    made("rotor", "weapon", "aluminium", "cnc", ALU, label, at=r4(hang), rot=[P.PARK, 0, 0], rotates_with="rotor", joint=spin(hang),
         weapon={"kind": "drum", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": 1.0, "motor": "wmotor_stator",
                 "supported_both_ends": True})
    made("axle", "shaft", "titanium", "turned", "#3a3c40", "5 mm axle bar through both webs, on through the bearing to the lock nut", **turning)
    made("collar", "other", "asa", "fdm", P.COLLAR, "grooved collar between the rotor and the bearing's inner race", print_orientation="+x", solid_fraction=1.0, **turning)
    made("washer", "other", "steel", "turned", STEEL, "washer that bears on the inner race only", **turning)
    made("bearing", "bearing", "steel", "cots", STEEL, "MR105 ball bearing pressed into the arm", stock="MR105 5 x 10 x 4", designation="MR105")
    x_nut = (rotor.bearing_x()[1] - P.WASHER_T - 2 * P.GAP - P.NUT_H / 2)
    cots("nut", "nut", "nut_m5_nyloc", (x_nut, 0, 0), (0, 90, 0), **turning)
    flip = (0, 180, 0)
    cots("wmotor_stator", "weapon_motor", "bbb_be1806_2300kv__fixed", (P.WMOTOR_X, *hang[1:]), flip, color=RED, exposed=True, exposed_reason=SEEN)
    cots("wmotor_bell", "other", "bbb_be1806_2300kv__bell", (P.WMOTOR_X, 0, 0), flip, color=HUB, role="rotor", exposed=True, exposed_reason=SEEN, **turning)
    connect("rotor", "wmotor_bell", "screw", "two M2 screws clamp the web flat on the bell's end face")
    connect("axle", "rotor", "press_fit", "bar pressed through both webs and locked with Loctite 638", interference_mm=0.05)
    connect("axle", "collar", "press_fit", "collar clamped between the far web and the bearing's inner race by the lock nut", interference_mm=0.05)
    connect("axle", "bearing", "shaft", "5 mm journal in the inner race, clamped between the collar's boss and the washer")
    connect("axle", "washer", "press_fit", "washer clamped by the lock nut", interference_mm=0.05)
    connect("nut", "axle", "press_fit", "M5 nyloc run up the threaded end of the axle bar, its nylon ring grips the thread", interference_mm=0.05)
    connect("bearing", "arm_l", "press_fit", "outer race pressed into the arm from outside against a lip", interference_mm=0.05)

    # ---- drive
    for s, n in SIDES:
        at = (s * P.MOTOR_X, P.WHEEL_Y, P.WHEEL_R)
        cots(f"drive_{n}", "motor", "bbb_n10_1000rpm", at, (0, 0, 0 if s > 0 else 180), retained="pocket",
             retained_reason="lies in a printed cradle; the bulkhead stops it outwards, two tabs under the screwed lid hold it down and stop it inwards" + EXPIRES)
        connect(f"drive_{n}", "body", "interlock", "gearbox sits between the cradle's cheeks with its nose in the bulkhead; the lid's tabs close the slot above it")
        made(f"hub_{n}", "other", "asa", "fdm", HUB, "black disc hub, D-bore", print_orientation="+x", rotates_with=f"hub_{n}", role="hub",
             joint=spin((0, P.WHEEL_Y, P.WHEEL_R)))
        made(f"wheel_{n}", "wheel", "silicone", "cast", P.TYRE, "cast silicone tyre bonded to the hub", tyre_of=f"hub_{n}", parent=f"hub_{n}", solid_fraction=1.0)
        parts[-1]["rotates_with"] = f"hub_{n}"
        connect(f"hub_{n}", f"drive_{n}", "press_fit", "D-bore pushed on the gearbox D-shaft, the flat carries the torque, a drop of Loctite keeps it on",
                interference_mm=0.05, mechanical_key=True)
        connect(f"wheel_{n}", f"hub_{n}", "press_fit", "tyre cast 1 mm undersize and stretched over the rim, bonded with silicone adhesive", interference_mm=0.3)
        overlap(f"drive_{n}", f"hub_{n}", 0.6, "the catalogue draws the motor's D-shaft fixed; it turns with the hub")

    # ---- electronics
    cots("battery", "battery", "c_typical_2s_300mah_lipo_lihv_betafpv_tbs_", (*P.BAT["at"], P.IN_Z + P.PAD + P.BAT["size"][2] / 2), retained="strap",
         retained_reason="hook-and-loop strap round the pack through the floor ribs" + EXPIRES)
    connect("battery", "body", "velcro", "hook-and-loop patch under the pack, printed ribs and the rear wall take the side loads", mechanical_key=True)
    cots("rx", "esc", "bbb_malenki_nano", (*P.RX["at"], P.IN_Z + P.PAD + P.RX["size"][2] / 2), retained="adhesive",
         retained_reason="bonded flat to the floor with neutral-cure silicone" + EXPIRES)
    connect("rx", "body", "tape", "foam pad on the floor between the motor cradles; the board weighs 2.3 g", mechanical_key=True)
    x, y = P.WESC["at"]
    cots("wesc", "esc", "bbb_ant_esc", (x, y, P.IN_Z + P.PAD + P.RX["size"][2] + P.STACK + P.WESC["size"][2] / 2), retained="tape",
         retained_reason="double-sided foam tape on the receiver below, between the two motor cradles" + EXPIRES)
    connect("wesc", "rx", "tape", "1 mm foam tape between the two boards; the ESC weighs 3 g", mechanical_key=True)
    cots("switch", "switch", "switch_slide_12x4", (*P.SWITCH_AT, P.TOP - P.SWITCH["size"][2] / 2 + P.SWITCH["proud"]), tool_free=True, marked=True, off_dir=[1, 0, 0],
         retained="adhesive", label="POWER ON / OFF slide switch, marks beside the lever")
    connect("switch", "lid", "glue", "bonded all round into its slot in the lid; the slot's collar takes the sideways push")

    fasteners = []
    for fid, f in table().items():
        rec = tool(f)[1]
        fasteners.append(rec.to_spec(fid, through=f["through"], threads_into=f["thread"], tool=f["tool"], removable=True, **f["extra"]))
        if f["into"] == "insert":
            d = f["axis"]
            at = [a + v * (f["grip"] + rec.hole["insert_len"] / 2) for a, v in zip(f["at"], d)]
            cots(f["thread"], "insert", "heatset_m2", at, (-math.degrees(math.asin(d[1])), math.degrees(math.atan2(d[0], d[2])), 0), retained="press_fit")
            connect(f["thread"], host(f["thread"]), "press_fit", "brass insert melted into its bore with a soldering iron, knurls bite the plastic", interference_mm=0.1)

    x_lead = (P.ARM_X0 + P.LEAD_X) / 2
    phase_ok = "the motor's own leads leave its base beside the bell, as sold, and turn at once into the channel in the arm" + EXPIRES
    wires = [
        ("w_bat_sw", "battery.xt30", "switch.in", 22, "power", {}),
        ("w_sw_rx", "switch.out", "rx.bat", 24, "power", {}),
        ("w_sw_wesc", "switch.out", "wesc.bat", 22, "power", {}),
        ("w_sig", "rx.wpn", "wesc.rx", 30, "signal", {}),
        ("w_m_r", "rx.m1", "drive_r.terminals", 28, "motor", {}),
        ("w_m_l", "rx.m2", "drive_l.terminals", 28, "motor", {}),
        ("w_phase", "wesc.motor", "wmotor_stator.phases", 24, "motor",
         {"count": 3, "connector": "bullets", "rotor_ok": phase_ok, "via": [r4((x_lead, P.LEAD_Y0 - 1, P.AXIS_Z)), r4((x_lead, P.FRONT[1] - 3, P.AXIS_Z))]}),
    ]
    wires = [{"id": i, "from": a, "to": b, "awg": g, "kind": k, "slack_mm": 10, **kw} for i, a, b, g, k, kw in wires]

    weapon = ["arm_l", "rotor", "axle", "collar", "washer", "bearing", "nut", "wmotor_stator", "wmotor_bell",
              *(f"ins_arm_{n}{k}" for _, n in SIDES for k in range(len(P.ARM_SCREW_Z)))]
    lifted = ["arm_r", *(p for p in weapon if p.startswith(("arm_", "ins_", "rotor")))]      # the rest hangs on these
    photos = ("aws71", "aws72", "aws69")
    spec = {
        "name": f"unstoppable force {build}", "profile": "aws2025", "robot_type": "drum", "locomotion": "roller", "generator": "make_spec.py",
        "can_run_inverted": True,
        "proven_design": {"robot": "Unstoppable Force (AWS 69, 71, 72)", "source": "AWS wiki photos, reference/"},
        "reference_copy": {"robot": "Unstoppable Force", "source": "AWS wiki photos aws69, aws71 and aws72"},
        "reference": [{"image": f"reference/unstoppable_force.{p}.webp", "mask": f"reference/unstoppable_force.{p}_mask.png", "view": "iso", "approximate": True} for p in photos],
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2,
                        "indicator": "status LED of the Malenki Nano receiver, seen through the wheel wells and the lid's window"},
        "sim": {"forward": [0, 1], "strategy": "spinner", "drive": {"max_rad_s": 105, "torque_Nm": 0.03},
                "weapon": {"rpm": 14000, "torque_Nm": 0.03, "spin": 1}, "danger": [{"deg": 0, "half_deg": 50, "reach_mm": 70}],
                "battery": {"cells": 2, "mAh": 300, "r_int_ohm": 0.06}},
        "weapon_lock": {"type": "external_pin", "note": "pit lock bar pushed through the rotor beside the axle, resting on both arms; pulled before the fight"},
        "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150},
                   {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150}],
        "teardown": [{"parts": [f"drive_{n}", f"hub_{n}", f"wheel_{n}"], "dir": [0, 0, 1]} for _, n in SIDES]
        + [{"parts": lifted, "dir": [0, 0, 1]}],      # both arms lift out with the rotor between them
        "modules": [{"id": "weapon", "root": "arm_r", "parts": weapon}],
        "module_teardown": [{"parts": ["arm_l", "ins_arm_l0", "ins_arm_l1"], "dir": [-1, 0, 0]}],
        "parts": parts, "fasteners": fasteners, "wires": wires, "connections": conns, "allow_overlap": overlaps,
    }
    with open(os.path.join(HERE, FILES[build]), "w") as f:
        json.dump(spec, f, indent=1)
        f.write("\n")
    print(FILES[build], len(parts), "parts", len(fasteners), "screws")


if __name__ == "__main__":
    for name in FILES:
        make(name)
