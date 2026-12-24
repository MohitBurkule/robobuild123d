"""Writes robots/surprisefuthermucker/spec.json from src/sfm: python3 robots/surprisefuthermucker/make_spec.py"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE / "src")]
from sfm import params as P  # noqa: E402
from sfm.screws import table, tool  # noqa: E402

ORANGE, CLEAR, BLACK, STEEL, BLUE, RED = "#f58212", "#d9d6d2", "#1b1b1d", "#55534f", "#1d3fae", "#a5121f"
PETG = {"material": "petg", "process": "fdm", "solid_fraction": 1.0}
# printed with 3 walls, 4-5 closed layers and 40 % infill: share of each part's volume that is plastic, from a 0.25 mm voxel count
SOLID = {"chassis": 0.89, "arm": 0.71, "hub": 0.90}
WMOTOR = "emax_rs1106_4500kv"
parts, conns, overlaps, wires = [], [], [], []


def r4(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, label, model=None, at=(0, 0, 0), rot=(0, 0, 0), **kw):
    parts.append({"id": pid, "kind": kind, "shape": {"type": "model", "file": "src/build_sfm.py", "params": {"part": model or pid}},
                  "at": r4(at), "rot": list(rot), "rotates_with": "fixed", "label": label, **kw})


def cots(pid, kind, catalog, at, rot=(0, 0, 0), **kw):
    parts.append({"id": pid, "kind": kind, "catalog": catalog, "at": r4(at), "rot": list(rot), "rotates_with": "fixed", **kw})


def connect(a, b, method, reason, **kw):
    conns.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def spin(pivot):
    return {"kind": "revolute", "axis": [1, 0, 0], "pivot": r4(pivot), "min": 0, "max": 360, "default": 0}


made("chassis", "structure", "one-piece printed H chassis: two pods and the spine", **{**PETG, "solid_fraction": SOLID["chassis"]}, print_orientation="+z", color=ORANGE)
made("arm_r", "structure", "weapon motor arm, printed flat so hits load its layers in plane", **{**PETG, "solid_fraction": SOLID["arm"]}, print_orientation="-x", color=ORANGE)
made("arm_l", "structure", "rod support arm, printed flat so hits load its layers in plane", **{**PETG, "solid_fraction": SOLID["arm"]}, print_orientation="+x", color=ORANGE)
TWO_LIDS = "the real robot has two separate pod lids, kept apart by the weapon arms and the spine (reference photo)"
for n, name in (("r", "right"), ("l", "left")):
    made(f"lid_{n}", "armor", f"{name} pod lid, natural PETG", **PETG, print_orientation="-z", color=CLEAR, split_cover_deviation=TWO_LIDS)

# ---- weapon: four laser-cut laminations bolted to the bell of a direct-drive outrunner
axle = (0, P.AXIS_Y, P.AXIS_Z)
ROTOR = {"rotates_with": "weapon", "parent": "plate_0"}
CUT = {"min_web_mm": 0.6, "min_web_reason": "the bell's own 5 mm screw circle leaves 0.6 mm to the rod bore; four clamped plates share the load",
       "material": "steel", "process": "laser", "color": STEEL}
base = (P.DISC_X1 - P.PLATE_T, P.AXIS_Y, P.AXIS_Z)
made("plate_0", "weapon", "disc lamination next to the motor bell", "plate", base, **CUT,
     weapon={"kind": "disc", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": 1.0, "motor": "wmotor_stator", "supported_both_ends": True},
     joint=spin(axle))
parts[-1]["rotates_with"] = "weapon"
for i in range(1, P.PLATES):
    made(f"plate_{i}", "other", "disc lamination", "plate_outer" if i == P.PLATES - 1 else "plate", (-i * P.PLATE_T, 0, 0), **CUT, role="blade")
    if i == P.PLATES - 1:
        parts[-1]["secondary_ops"] = ["pocket"]
    parts[-1].update(ROTOR)
made("rod", "shaft", "1.5 mm steel rod in place of the stock motor shaft, runs on into the bearing of the left arm", "rod", (-base[0], 0, 0), material="steel",
     process="cots", stock="1.5 mm ground steel rod", color="#9aa3a8")
parts[-1].update(ROTOR)
made("collar", "spacer", "steel tube collar bonded on the rod against the bearing", "collar", (-base[0], 0, 0), material="steel",
     process="cots", stock="2.2 x 1.5 mm steel tube", color="#9aa3a8")
parts[-1].update(ROTOR)
cots("bearing", "bearing", "bearing_681xzz", (P.BEARING_X - P.BEARING_W / 2, P.AXIS_Y, P.AXIS_Z), retained="press_fit")
WMOTOR_ROT = (P.LEAD_ROT, 0, 180)
mid = P.MOTOR_BASE_X - P.MOTOR_BODY_L / 2
EXPOSED = dict(color=BLUE, exposed=True, exposed_reason="replica: the real robot's weapon motor sits open in the notch (reference/surprisefuthermucker.aws63.webp)")
cots("wmotor_stator", "weapon_motor", WMOTOR + "__fixed", (mid, P.AXIS_Y, P.AXIS_Z), WMOTOR_ROT, **EXPOSED)
cots("wmotor_can", "other", WMOTOR + "__bell", (mid - base[0], 0, 0), WMOTOR_ROT, role="rotor", **EXPOSED)
parts[-1].update(ROTOR)
connect("rod", "wmotor_can", "press_fit", "rod pressed through the bell in place of the stock 1.5 mm shaft, retained with Loctite 638", interference_mm=0.05)
connect("rod", "wmotor_stator", "shaft", "rod runs in the stator's own two bearings")
connect("rod", "bearing", "shaft", "rod end runs in the bearing of the left arm, which takes the side load of a hit")
connect("bearing", "arm_l", "press_fit", "681X pressed into the left arm against its lip", interference_mm=0.05)
connect("collar", "rod", "press_fit", "collar pressed on the rod and bonded with Loctite 638; it stops at the bearing, so the bell cannot pull off the stator", interference_mm=0.02)

# ---- drive
for s, n in ((1, "r"), (-1, "l")):
    for y, e in ((P.WHEEL_YF, "f"), (P.WHEEL_YR, "b")):
        m, h, w = f"motor_{n}{e}", f"hub_{n}{e}", f"wheel_{n}{e}"
        cots(m, "motor", "n10_2200rpm_6v", (s * P.MOTOR_X, y, 0), (90, 0, 0 if s > 0 else 180), retained="clamp", exposed=True,
             exposed_reason="only the 3 mm steel output shaft leaves the pod, straight into its wheel hub, as on the real robot",
             retained_reason="lies in its pocket between the pod wall, the bay rib and the heel; the screwed lid sits 0.15 mm above it and a rib under it stops the front motors")
        at = (s * P.WHEEL_X0, y, 0)
        made(h, "pulley", "printed hub with three holes, D bore", f"hub_{n}", at, **{**PETG, "solid_fraction": SOLID["hub"]}, print_orientation="+x", color=ORANGE, joint=spin(at))
        made(w, "wheel", "ribbed TPU tyre", f"tyre_{n}", material="tpu", process="fdm", print_orientation="+x", color=BLACK, tyre_of=h, parent=h)
        for p in parts[-2:]:
            p["rotates_with"] = h
        connect(m, "chassis", "interlock", "gearmotor drops into a close pocket: pod wall, bay rib, end wall and heel take the drive torque", mechanical_key=True)
        connect(m, f"lid_{n}", "interlock", "the screwed lid sits 0.15 mm above the gearbox, so the motor cannot lift out", mechanical_key=True)
        connect(h, m, "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.05, mechanical_key=True)
        connect(w, h, "press_fit", "TPU tyre stretched into the groove between the hub's two discs and glued", interference_mm=0.2, mechanical_key=True)
        overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                         "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})

# ---- electronics
low, rx_low = P.Z_FLOOR + P.POWER_LOW, P.Z_FLOOR + P.FIT / 2
cots("battery", "battery", "lipo_2s_350", (*P.BAT_AT, low + P.BAT_SIZE[2] / 2), (0, 0, -90), retained="pocket",
     retained_reason="between the bay ribs, the pod wall bosses and the arm; the screwed lid sits on top")
connect("battery", "chassis", "interlock", "pack drops between the two bay ribs, the screw bosses and the arm base")
connect("battery", "lid_l", "interlock", "the screwed lid sits just above the pack and keeps it down")
cots("rx", "esc", "bbb_malenki_nano", (*P.RX_AT, rx_low + P.RX_SIZE[2] / 2), (0, 0, 90), retained="adhesive",
     retained_reason="bonded flat to the pod floor with neutral-cure silicone")
connect("rx", "chassis", "glue", "receiver and drive ESC bonded flat to the PETG floor with neutral-cure silicone; it carries only its own 2.3 g")
cots("wesc", "esc", "bbb_ant_esc", (*P.WESC_AT, rx_low + P.RX_SIZE[2] + P.FIT + P.WESC_SIZE[2] / 2), (0, 0, 90), retained="adhesive",
     retained_reason="stuck on top of the receiver with thin foam tape, under the wires and the lid")
connect("wesc", "rx", "tape", "weapon ESC stuck flat on the receiver, which is bonded to the pod floor; it carries only its own 3 g")
cots("switch", "switch", "switch_bbb_ant_rvrn2", (*P.SWITCH_AT, P.SWITCH_SEAT_Z + P.SWITCH_EAR_T - 2.25), retained="clamp",
     retained_reason="its two ears lie in slots on two posts and the screwed right lid holds them down", color=RED, marked=True,
     tool_free=True, off_dir=[1, 0, 0], label="ON / OFF slide switch in the window of the right lid")

overlaps.append({"a": "rod", "b": "bearing", "max_depth_mm": 0.1, "reason": "the rod runs in the bearing's 1.5 mm inner ring (nominal size on size)"})
connect("switch", "chassis", "interlock", "body between two posts, ears in slots on top of them")
connect("switch", "lid_r", "interlock", "the screwed lid lies on the ears; only the lever passes its window")
fasteners = []
for fid, f in table().items():
    rec = tool(f)[1]
    fasteners.append(rec.to_spec(fid, through=f["through"], threads_into=f["thread"], tool="hex1.3", **{"removable": True, **f["extra"]}))
    if str(f["thread"]).startswith("ins_"):
        L = rec.hole["insert_len"]
        cots(f["thread"], "insert", "heatset_m2", [a + v * (f["grip"] + L / 2) for a, v in zip(f["at"], f["axis"])], retained="press_fit")


def wire(wid, a, b, awg, kind, **kw):
    wires.append({"id": wid, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": 8, **kw})


wire("w_bat_sw", "battery.xt30", "switch.in", 22, "power")
wire("w_sw_rx", "switch.out", "rx.bat", 24, "power")
wire("w_sw_wesc", "switch.out", "wesc.bat", 22, "power")
wire("w_sig", "rx.wpn", "wesc.rx", 30, "signal")
for n, ch in (("r", "m1"), ("l", "m2")):
    for e in "fb":
        wire(f"w_m_{n}{e}", f"rx.{ch}", f"motor_{n}{e}.terminals", 28, "motor")
wire("w_phase", "wesc.motor", "wmotor_stator.phases", 26, "motor", count=3)

WEAPON_UNIT = [*[f"ins_arm_{n}{k}" for n in "rl" for k in range(len(P.ARM_SCREW_Y))], "arm_r", "arm_l", "wmotor_stator", "wmotor_can", "collar", "bearing", *[f"plate_{i}" for i in range(P.PLATES)]]
PHOTO = "reference/surprisefuthermucker.aws63"
spec = {
    "name": "SurpriseFutherMucker", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller", "generator": "make_spec.py",
    "can_run_inverted": False,
    "reference_copy": {"robot": "SurpriseFutherMucker", "source": "AWS fan wiki photo aws63"},
    "teardown": [{"parts": WEAPON_UNIT, "dir": [0, 0, 1], "reason": "the two arms with the motor and disc between them are put together on the bench and drop onto the chassis strip"}],
    "proven_design": {"robot": "SurpriseFutherMucker", "source": "https://aws.fandom.com/wiki/SurpriseFutherMucker"},
    "reference": [{"image": PHOTO + ".webp", "mask": PHOTO + "_mask.png", "view": "iso", "approximate": True}],
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2,
                    "indicator": "status LED of the Malenki Nano receiver, seen through the translucent right lid"},
    "weapon_lock": {"type": "external_pin", "note": "pit lock bar pushed through a disc window across both arms; pulled before the fight"},
    "sim": {"forward": [0, 1], "strategy": "spinner", "drive": {"max_rad_s": 230, "torque_Nm": 0.015},
            "weapon": {"rpm": 24000, "torque_Nm": 0.02, "spin": 1}, "danger": [{"deg": 0, "half_deg": 40, "reach_mm": 70}],
            "battery": {"cells": 2, "mAh": 350, "r_int_ohm": 0.1}},
    "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": conns, "allow_overlap": overlaps,
}
(HERE / "spec.json").write_text(json.dumps(spec, indent=1) + "\n")
print(len(parts), "parts,", len(fasteners), "screws")
