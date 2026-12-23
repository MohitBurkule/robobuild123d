"""Write spec.json for Relativity from src/relativity/params.py: `python3 robots/relativity/make_spec.py`."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))

from relativity import lid as L, params as P  # noqa: E402
from robot.cad.holes import hole_tool  # noqa: E402

BLACK, DARK, STEEL, WHITE = "#2a2c30", "#3a3d43", "#8d9196", "#f2f2f0"
SIDES = (("r", 1), ("l", -1))
ROTOR = "blade"


def r3(v):
    return [round(float(c), 4) for c in v]


def model(part):
    return {"type": "model", "file": "src/build_relativity.py", "params": {"part": part}}


def printed(pid, kind, material="nylon", color=BLACK, orient="+z", **kw):
    return {"id": pid, "kind": kind, "material": material, "process": "fdm", "print_orientation": orient,
            "shape": model(kw.pop("part", pid)), "at": [0, 0, 0], "rot": [0, 0, 0], "color": color, **kw}


# ------------------------------------------------------------------ parts
def body_parts():
    return [
        printed("tub", "structure", solid_fraction=1.0,
                label="one-piece printed tub: nose, electronics bay, foot wells and guards"),
        printed("lid", "structure", material="petg", solid_fraction=1.0, color=DARK, label="screwed lid with the switch window"),
    ] + stickers()


def stickers():
    """Googly eyes on the lid."""
    out = []
    for s, _ in SIDES:
        for part, color in (("eye", WHITE), ("pupil", BLACK)):
            out.append({"id": f"{part}_{s}", "kind": "other", "material": "tape", "process": "laser", "retained_reason": "printed vinyl sticker on the lid",
                        "shape": model(f"{part}_{s}"), "at": [0, 0, 0], "rot": [0, 0, 0], "color": color, "parent": "lid",
                        "label": "googly eye sticker"})
    return out


def weapon_parts():
    spin = {"rotates_with": "weapon", "parent": ROTOR}
    return [
        {"id": ROTOR, "kind": "weapon", "material": "steel", "process": "laser", "secondary_ops": ["drilled"],
         "shape": model("blade"), "at": [0, 0, P.BLADE_Z], "rot": [0, 0, P.BLADE_YAW], "color": STEEL,
         "rotates_with": "weapon",
         "joint": {"kind": "revolute", "axis": [0, 0, 1], "pivot": [0, 0, P.BLADE_Z], "min": 0, "max": 360, "default": 0},
         "weapon": {"kind": "bar", "motor": "weapon_motor_stator", "cells": 2, "reduction": 1.0, "spin_axis": [0, 0, 1],
                    "teeth": 2},
         "label": "3 mm hardened steel bar: long fishtail arm, short crescent counterweight end"},
        {"id": "hub", "kind": "hub", "material": "aluminium", "process": "turned", "secondary_ops": ["drilled"],
         "shape": model("hub"), "at": [0, 0, 0], "rot": [0, 0, 0], "color": BLACK, **spin,
         "label": "black anodised clamp disc, also the front skid"},
        {"id": "weapon_shaft", "kind": "shaft", "material": "steel", "process": "turned", "shape": model("weapon_shaft"),
         "at": [0, 0, -P.BLADE_Z], "rot": [0, 0, 0], "shaft_of": "weapon_motor_stator", **spin,
         "label": "the 1806's 2 mm shaft, long version up to the nose bearing"},
        {"id": "weapon_motor_can", "kind": "other", "role": "rotor", "catalog": P.WEAPON_BELL, **spin,
         "at": [0, 0, round(P.MOTOR_Z - P.BLADE_Z, 4)], "rot": [0, 90, 0]},
        {"id": "weapon_motor_stator", "kind": "weapon_motor", "catalog": P.WEAPON_MOTOR, "at": [0, 0, P.MOTOR_Z],
         "rot": motor_rot(), "motor_shaft_extended": True},
        {"id": "nose_bearing", "kind": "bearing", "material": "steel", "process": "cots",
         "stock": "MR52ZZ 2 x 5 x 2.5", "designation": "MR52ZZ", "shape": model("nose_bearing"), "at": [0, 0, 0], "rot": [0, 0, 0],
         "rotates_with": "fixed", "label": "upper shaft bearing pressed into the nose plate"},
    ]


def motor_rot():
    """Shaft down (local x to -z) with the phase leads (local -y) pointing along P.motor_port_deg()."""
    return [0, 90, round(P.motor_port_deg() + 90.0, 3)]


def drive_parts():
    out = []
    for s, sd in SIDES:
        out.append({"id": f"drive_{s}", "kind": "motor", "catalog": P.DRIVE_MOTOR, "at": r3((sd * P.MOTOR_X, P.CAM_Y, P.CAM_Z)),
                    "rot": [0, 0, 0 if sd > 0 else 180], "exposed": True,
                    "exposed_reason": "gearbox nose and shaft stick through the bay wall into the open foot well behind the guard, as in the photos",
                    "label": "N10 gearmotor, drops into the wall slot, held by the lid"})
        for i in range(P.FOOT_N):
            out.append(printed(f"cam_{s}{i}", "other", orient="+x", rotates_with=f"cam_{s}",
                               label="eccentric keyed on the motor's D-shaft, 120 degrees from its neighbours"))
            if i:
                out[-1]["parent"] = f"cam_{s}0"
            else:
                out[-1]["joint"] = {"kind": "revolute", "axis": [1, 0, 0], "pivot": [sd * P.CAM_X0, P.CAM_Y, P.CAM_Z],
                                    "min": 0, "max": 360, "default": 0}
            dy, dz, tilt = P.foot_pose(i)
            x = P.foot_x(i) if sd > 0 else -P.foot_x(i) - P.FOOT_T
            out.append(printed(f"foot_{s}{i}", "other", part="foot", orient="+x", role="foot",
                               label="shuffle foot: ring on the eccentric, slot on the guide screw, rocker sole"))
            out[-1].update(at=r3((x, P.CAM_Y + dy, P.CAM_Z + dz)), rot=r3((tilt, 0, 0)),
                           joint={"kind": "prismatic", "axis": [0, 0, 1], "pivot": [0, 0, 0],
                                  "min": round(-P.ECC - dz, 3), "max": round(P.ECC - dz, 3), "default": 0})
    return out


def arm_parts():
    y, z = P.ARM_PIVOT
    joint = {"kind": "revolute", "axis": [1, 0, 0], "pivot": [P.ARM_X[1], y, z], "min": 0, "max": P.ARM_MAX_DEG, "default": 0}
    return [
        printed("arm", "other", orient="-x", joint=joint, actuated_by="servo", rotates_with="arm",
                label="self-righting arm, stowed over the lid"),
        printed("horn", "other", orient="-x", rotates_with="arm", color=WHITE,
                label="servo horn, splined on the output; its square end drives the arm"),
        {"id": "servo", "kind": "servo", "catalog": P.SERVO, "at": r3((P.SERVO_X, P.SERVO_Y, P.SERVO_Z)),
         "rot": servo_rot(), "label": "srimech servo, output through the left wall"},
    ]


def servo_rot():
    """Ears across the robot's length (local x to -y), output face to the left (local z to -x)."""
    return [90, 0, -90]


def electronics():
    return [
        {"id": "battery", "kind": "battery", "catalog": P.BATTERY, "at": r3(P.BATTERY_AT), "rot": [0, 0, 0], "retained": "strap",
         "retained_reason": "hook-and-loop patch between pack and floor, inside the printed rib frame"},
        {"id": "weapon_esc", "kind": "esc", "catalog": P.WEAPON_ESC, "at": r3(P.ESC_AT), "rot": [0, 0, 0], "retained": "adhesive",
         "retained_reason": "foam pad under the board, between the nose ring and the battery stop"},
        {"id": "drive_rx", "kind": "esc", "catalog": P.DRIVE_RX, "at": r3(P.RX_AT), "rot": [0, 0, 90], "retained": "adhesive",
         "retained_reason": "foam pad under the 2.3 g board on the tub floor below the gearmotors"},
        {"id": "switch", "kind": "switch", "catalog": P.SWITCH, "tool_free": True, "marked": True, "off_dir": [-1, 0, 0],
         "at": r3((0, P.SWITCH_Y, P.lid_top(P.SWITCH_Y) - 1.2)), "rot": r3((P.lid_slope(P.SWITCH_Y), 0, 0)),
         "retained": "press_fit", "retained_reason": "body pressed into the lid window and hot-glued behind"},
    ]


# ------------------------------------------------------------------ fasteners
def screw(fid, size, at, axis, through, into, head="button", grip=0.0, into_kind="tapped", tool="hex1.3", cbore=0.0, **kw):
    _, rec = hole_tool(at=tuple(at), axis=tuple(axis), fastener=size, head=head, into=into_kind, grip=grip, side="head", cbore=cbore) \
        if head != "csk" else hole_tool(at=tuple(at), axis=tuple(axis), fastener=size, head=head, into=into_kind, grip=grip)
    f = rec.to_spec(fid, through=through, threads_into=into, tool=tool, removable=True, material="steel")
    f.update(kw)
    return f


def fasteners():
    out = []
    for i, (x, y) in enumerate(L.screw_sites()):
        a = math.radians(P.lid_slope(y))
        out.append(screw(f"lid_{i}", P.LID_SCREW, (x, y, P.lid_top(y)), (0, math.sin(a), -math.cos(a)), ["lid"], "tub",
                         grip=P.LID_T))
    for i, (x, y) in enumerate(P.mount_holes()):
        out.append(screw(f"nose_{i}", "M2x5", (x, y, P.NOSE_TOP), (0, 0, -1), ["tub"], "weapon_motor_stator", head="cap", into_kind="through",
                         reason="threads are the 1806's own four M2 base holes; the catalogue draws its leads across one of them",
                         grip=P.NOSE_T, tool="hex1.5"))
    for i in range(4):
        a = math.radians(P.BLADE_YAW + 45 + 90 * i)
        rr = P.BELL_PCD / 2
        out.append(screw(f"blade_{i}", f"M2x{P.BLADE_SCREW_LEN:g}", (rr * math.cos(a), rr * math.sin(a), P.HUB_Z0), (0, 0, 1),
                         ["hub", ROTOR], "weapon_motor_can", head="cap", cbore=P.HUB_H - P.HUB_GRIP, grip=P.HUB_H + P.BLADE_T, tool="hex1.5"))
    face = P.guard_face_x(P.CAM_Y)
    for s, sd in SIDES:
        out.append(screw(f"axle_{s}", P.AXLE_SCREW, (sd * (face + P.AXLE_PAD), P.CAM_Y, P.CAM_Z), (-sd, 0, 0), ["tub"], "tub", head="cap", grip=P.AXLE_PAD + P.GUARD_T,
                         tool="hex2.5", reason="end-float stop: its tip sits just off the end of the eccentric stack"))
        out.append(screw(f"guide_{s}", P.GUIDE_SCREW, (sd * face, P.CAM_Y, P.GUIDE_Z), (-sd, 0, 0), ["tub"], "tub", head="csk", grip=face - P.GUIDE_SEAT_X,
                         tool="hex2", reason="guide pin the three feet slide on"))
    ear = P.servo_pad_x() + P.SERVO_EAR[1]
    for i, y in enumerate(P.servo_screw_y()):
        out.append(screw(f"servo_{i}", "M2x8", (ear, y, P.SERVO_Z), (-1, 0, 0), ["servo"],
                         "tub", grip=P.SERVO_EAR[1]))
    out.append(screw("horn_screw", "M2x12", (P.ARM_X[0], *P.ARM_PIVOT), (1, 0, 0), ["arm", "horn"], "servo", into_kind="through",
                     reason="self-tapper supplied with the servo, into its own output shaft: the catalogue solid has no bore there", grip=P.SERVO_X - P.SERVO_SIZE[2] / 2 - P.ARM_X[0]))
    return out


# ------------------------------------------------------------------ joints between parts
def link(a, b, method, reason, **kw):
    return {"a": a, "b": b, "method": method, "reason": reason, **kw}


def connections():
    out = [
        link("weapon_shaft", "weapon_motor_can", "press_fit", "the 1806's own shaft, factory pressed into the bell boss, grub screw on a flat", mechanical_key=True),
        link("weapon_shaft", "nose_bearing", "press_fit", "2 mm shaft end runs in the MR52 inner race above the motor"),
        link("nose_bearing", "tub", "press_fit", "MR52 outer race pressed into the nose plate, trapped by the motor base"),
        link("switch", "lid", "press_fit", "switch body pressed into the lid window, glue fillet behind it"),
        link("battery", "tub", "velcro", "hook-and-loop patch between pack and floor"),
        link("weapon_esc", "tub", "tape", "foam pad on the tub floor inside a printed rib frame; 5 g board", mechanical_key=True),
        link("drive_rx", "tub", "tape", "foam pad on the tub floor inside a printed rib frame; 2.3 g board", mechanical_key=True),
        link("horn", "servo", "shaft", "splined horn on the servo output, horn screw through it", mechanical_key=True),
        link("arm", "horn", "interlock", "square horn end in the arm's upright slot, clamped by the horn screw"),
    ]
    for s, _ in SIDES:
        out.append(link(f"eye_{s}", "lid", "glue", "self-adhesive vinyl sticker, stuck flat on the lid over its whole face"))
        out.append(link(f"pupil_{s}", f"eye_{s}", "glue", "self-adhesive vinyl sticker, stuck flat on the white oval over its whole face"))
        out.append(link(f"drive_{s}", "tub", "interlock", "gearbox sits in the wall block's slot, sill below, lid bed above"))
        for i in range(P.FOOT_N):
            out.append(link(f"cam_{s}{i}", f"drive_{s}", "press_fit", "D-bore pressed on the N10's D-shaft; the flat carries the torque",
                            mechanical_key=True, interference_mm=0.05))
            out.append(link(f"foot_{s}{i}", f"cam_{s}{i}", "shaft", "foot ring turns on its eccentric, located between its neighbours"))
    return out


def allow_overlap():
    out = [{"a": "arm", "b": "horn", "max_depth_mm": 0.5,
            "reason": "the servo turns arm and horn together; a sweep that moves the arm alone reads their corner clearance"}]
    for s, _ in SIDES:
        for i in range(P.FOOT_N):
            out.append({"a": f"cam_{s}{i}", "b": f"drive_{s}", "max_depth_mm": 0.3,
                        "reason": "the N10's D-shaft turns with the eccentrics; the catalogue draws it fixed to the gearbox, so a sweep turns the flat past it"})
            out.append({"a": f"foot_{s}{i}", "b": f"cam_{s}{i}", "max_depth_mm": 2 * P.ECC,
                        "reason": "foot and eccentric move together (the ring rides the disc); a sweep that moves only one of them reads up to twice the 2 mm throw"})
    return out


# ------------------------------------------------------------------ wires
def wires():
    return [
        {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 20, "kind": "power", "slack_mm": 10},
        {"id": "w_sw_esc", "from": "switch.out", "to": "weapon_esc.bat", "awg": 20, "kind": "power", "slack_mm": 10},
        {"id": "w_sw_rx", "from": "switch.out", "to": "drive_rx.bat", "awg": 24, "kind": "power", "slack_mm": 10},
        {"id": "w_esc_wm", "from": "weapon_esc.motor", "to": "weapon_motor_stator.phases", "awg": 22, "kind": "motor", "slack_mm": 6, "rotor_ok": "leads leave the stator base sideways, 1.1 mm above the can skirt, and run in the slot through the nose ring",
         "via": [r3((q, -q, P.NOSE_TOP - P.NOSE_T - 1.7)) for q in (11.0, 13.5)] + [r3((14.5, -19.0, 22.0))]},
        {"id": "w_rx_ml", "from": "drive_rx.m1", "to": "drive_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 8, "connector": "1.5 mm bullet pair"},
        {"id": "w_rx_mr", "from": "drive_rx.m2", "to": "drive_r.terminals", "awg": 26, "kind": "motor", "slack_mm": 8, "connector": "1.5 mm bullet pair"},
        {"id": "w_rx_esc", "from": "drive_rx.wpn", "to": "weapon_esc.rx", "awg": 28, "kind": "signal", "slack_mm": 8},
        {"id": "w_rx_servo", "from": "drive_rx.wpn", "to": "servo.signal", "awg": 28, "kind": "signal", "slack_mm": 8},
    ]


def drive_module(s):
    """One side's gearmotor with its eccentrics and feet: built on the bench, dropped in from above as a unit."""
    return [f"drive_{s}"] + [f"{n}_{s}{i}" for i in range(P.FOOT_N) for n in ("cam", "foot")]


def reference():
    return [{"image": f"reference/relativity.aws{n}.webp", "mask": f"reference/relativity.aws{n}_mask.png", "view": "iso",
             "approximate": True} for n in (72, 74, 76)]


def build():
    return {
        "name": "Relativity", "generator": "make_spec.py", "profile": "aws2025", "robot_type": "hspin_bar",
        "locomotion": "shuffler", "ground_z": 0.0,
        "proven_design": {"robot": "Relativity (Jake Randell, AWS 67-76)", "source": "https://aws.fandom.com/wiki/Relativity"},
        "reference_copy": {"robot": "Relativity", "source": "AWS wiki photos of AWS 72, 74 and 76: blade and hub hang on the "
                           "outrunner's bell under the nose, with nothing below them"},
        "parts": body_parts() + weapon_parts() + drive_parts() + arm_parts() + electronics(),
        "fasteners": fasteners(), "connections": connections(), "allow_overlap": allow_overlap(), "wires": wires(),
        "teardown": [{"parts": drive_module(s), "dir": [0, 0, 1]} for s, _ in SIDES],
        "modules": [{"id": f"shuffle_{s}", "root": f"drive_{s}", "parts": drive_module(s)[1:]} for s, _ in SIDES],
        "weapon_lock": {"type": "external_pin", "note": "3 mm pit pin pushed up through the blade's crescent hole into the hole in the bay floor"},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "reference": reference(),
        "notes": "Generated by make_spec.py from src/relativity/params.py. Do not edit by hand.",
    }


def stopped_at(spec, photo, yaw):
    """The same robot with its blade stopped where `photo` shows it; only the rotor turns."""
    turn = yaw - P.BLADE_YAW
    c, k = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for p in spec["parts"]:
        if p["id"] == ROTOR:
            p["rot"] = [0, 0, yaw]
    for f in spec["fasteners"]:
        if ROTOR in (f.get("through") or []):
            for key in ("at", "dir"):
                x, y, z = f[key]
                f[key] = r3((c * x - k * y, k * x + c * y, z))
    spec["reference"] = [r for r in spec["reference"] if photo in r["image"]]
    return spec


def write(name, spec):
    with open(os.path.join(HERE, name), "w") as fh:
        json.dump(spec, fh, indent=1)
        fh.write("\n")
    print(name, "written")


if __name__ == "__main__":
    write("spec.json", build())
    for photo, yaw in P.PHOTO_YAW.items():
        write(f"spec_{photo}.json", stopped_at(build(), photo, yaw))
