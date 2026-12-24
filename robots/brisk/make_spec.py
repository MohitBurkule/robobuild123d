"""Write spec.json for Brisk from src/brisk/params.py: `python3 robots/brisk/make_spec.py`."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))

from brisk import drive, params as P, screws  # noqa: E402

ORANGE, GREY, LIME, BLACK, DARK, STEEL = "#e8872e", "#4d6f8f", "#b9e34a", "#202226", "#3b3f46", "#9a9da1"
SIDES = (("r", 1), ("l", -1))
THREAD, LOOP_DEPTH = 0.2, 6.0
SW_ESC = [[-4.5, -22.5, 11.5], [-5.5, -10.0, 11.5], [-11.0, -4.5, 8.0], [-12.5, 6.0, 7.0]]     # over the low fin bars, past the arm
SERVO_LEAD = [[21.5, 11.0, 6.5], [21.5, 5.0, 6.5], [18.0, 1.0, 7.5], [14.3, 1.0, 11.0], [14.2, 0.9, 18.5]]        # away from the plate's slot, then up behind the servo post


def r3(v):
    return [round(float(c), 4) for c in v]


def made(pid, kind, material, color, label, process="fdm", up="+z", part=None, **kw):
    d = {"id": pid, "kind": kind, "material": material, "process": process, "at": [0, 0, 0], "rot": [0, 0, 0], "color": color, "label": label,
         "shape": {"type": "model", "file": "src/build_brisk.py", "params": {"part": part or pid}}}
    if process == "fdm":
        d |= {"print_orientation": up, "solid_fraction": 1.0}
    return d | kw


def hinge(yz, lo, hi, x=0.0, axis=(1, 0, 0)):
    return {"kind": "revolute", "axis": list(axis), "pivot": r3((x, *yz)), "min": lo, "max": round(hi, 2), "default": 0}


def lift_parts():
    servo_turn = P.ARM_RANGE
    return [
        made("flipper", "weapon", "petg", ORANGE, "full-width flipper plate, slotted for the lime link", up="-z", joint=hinge(P.pole(), 0, P.plate_turn()),
             rotates_with="flipper", actuated_by="servo",
             weapon={"kind": "flipper", "motor": "servo", "reduction": round(servo_turn / P.plate_turn(), 2)}),
        made("bracket", "other", "petg", DARK, "four-bar coupler bolted under the plate", parent="flipper", up="-z"),
        made("arm", "other", "nylon", LIME, "servo arm: lower link of the four-bar", up="+x", joint=hinge(P.C, 0, servo_turn), rotates_with="arm", actuated_by="servo"),
        made("link", "other", "nylon", LIME, "upper link of the four-bar, from the lid clevis to the bracket", up="+x", joint=hinge(P.A, 0, P.link_turn()),
             rotates_with="link"),
        {"id": "servo", "kind": "servo", "catalog": P.SERVO, "at": r3((P.SERVO_X, P.SERVO_Y, P.C[1])), "rot": [90, 0, -90], "retained": "clamp", "exposed": True,
         "exposed_reason": "the photo shows the blue servo through the open slot round the lime link; the plate and the lid leave it open",
         "retained_reason": "both ears sit in slotted posts, two ribs under the lid hold the case down"},
    ]


def body_parts():
    return [
        made("tub", "structure", "petg", ORANGE, "one-piece printed tub with a wheel tray on each side"),
        made("lid", "structure", "petg", GREY, "screwed lid with the link's fixed clevis", up="+z"),
        made("tray", "structure", "petg", DARK, "battery shelf; its fin keeps the two motors apart", retained="captive",
             retained_reason="stands on the tub floor between the motors, held down by the battery and the lid ribs"),
    ]


def pivots():
    """The three M2 button screws the linkage turns on. Each rides with the part it is threaded into, so it is a part, not a clamping fastener."""
    out = []
    for k, (*_, host) in P.PIVOTS.items():
        out.append(made(f"pivot_{k}", "other", "steel", BLACK, f"M2x{P.PIVOTS[k][1]:g} pan head screw used as hinge pin", process="cots", parent=host)
                   | ({"rotates_with": "flipper"} if host == "bracket" else {}))
    return out


def drive_parts():
    out = []
    for n, s in SIDES:
        out.append({"id": f"motor_{n}", "kind": "motor", "catalog": P.MOTOR, "at": r3((s * P.motor_x(), P.REAR_Y, P.AXLE_Z)), "rot": [90, 0, 0 if s > 0 else 180],
                    "retained": "pocket", "retained_reason": "cradle ribs, bay wall, fin between the motors, and the servo or battery shelf on top"})
        for end, y, up in (("rear", P.REAR_Y, "-x"), ("front", P.FRONT_Y, "-x")):
            hid = f"hub_{end}_{n}"
            at = r3((s * P.WHEEL_X, y, P.AXLE_Z))
            out.append(made(hid, "pulley", "petg", GREY, "wheel hub with the belt pulley", up=up if s > 0 else "+x", at=at, rotates_with=hid,
                            joint=hinge((y, P.AXLE_Z), 0, 360, x=s * P.WHEEL_X, axis=(s, 0, 0))))
            out.append(made(f"wheel_{end}_{n}", "wheel", "rubber", BLACK, "moulded rubber tyre", process="molded", part="tyre", tyre_of=hid, parent=hid, rotates_with=hid))
        out.append(made(f"axle_{n}", "pin", "steel", STEEL, "2 mm axle pin of the front wheel", process="cots", stock="2 mm rod"))
        out.append(made(f"belt_{n}", "belt", "rubber", BLACK, "O-ring from the driven rear wheel to the front wheel", process="cots",
                        belt={"pulleys": [f"hub_rear_{n}", f"hub_front_{n}"], "kind": "o_ring", "stock": {"id_mm": P.BELT_ID, "cs_mm": P.BELT_CS},
                              "length_mm": round(math.pi * P.BELT_ID, 2), "width_mm": P.BELT_CS}))
    return out


def electronics():
    return [
        {"id": "battery", "kind": "battery", "catalog": P.BATTERY, "at": r3(P.BATTERY_AT), "rot": [0, 0, -90], "retained": "pocket",
         "retained_reason": "lipped shelf below, two ribs under the lid above"},
        {"id": "rx_esc", "kind": "esc", "catalog": P.ESC, "at": r3(P.ESC_AT), "rot": [0, 0, 0], "retained": "adhesive",
         "retained_reason": "foam pad under the 3.5 g board inside a printed rail frame"},
        {"id": "switch", "kind": "switch", "catalog": P.SWITCH, "at": r3(P.SWITCH_AT), "rot": [90, 0, 0], "tool_free": True, "marked": True, "label": "POWER ON/OFF",
         "off_dir": [0, -1, 0], "retained": "press_fit", "retained_reason": "body pressed into the rear wall window, glue fillet behind it"},
    ]


def fasteners():
    recs, out = screws.cutters(), []
    why = {"horn_screw": "centre screw supplied with the servo, into its own output shaft: the catalogue solid has no bore there",
           "lid_side_r": "side screw as in the photo: a shear pin that locks the lid against lifting; two upright screws clamp the lid's seam"}
    for k, (*_, through, into, _) in screws.table().items():
        f = recs[k][1].to_spec(k, through=through, threads_into=into, tool="hex1.3", removable=True, material="steel")
        if k == "horn_screw":                                    # driven on the bench, before the linkage goes on the servo
            f["access_before"] = ["tub", "battery", "tray", "flipper", "lid", "bracket"]
        if k in why:
            f["reason"] = why[k]
        out.append(f)
    return out


def join(a, b, method, reason, **kw):
    return {"a": a, "b": b, "method": method, "reason": reason, **kw}


def connections():
    out = [
        join("servo", "tub", "interlock", "ears drop into two slotted posts that take the lift reaction; the screwed lid holds the servo down", mechanical_key=True),
        join("arm", "servo", "shaft", "splined hub on the servo output, held by the servo's centre screw", mechanical_key=True),
        join("arm", "pivot_arm", "shaft", "arm turns on the plain part of the M2 pivot screw between the bracket's two rear lugs"),
        join("link", "pivot_link", "shaft", "link turns on the M2 pivot screw between the bracket's two front lugs"),
        join("link", "pivot_lid", "shaft", "link turns on the M2 screw through the lid clevis, as in the photo"),
        *(join(f"pivot_{k}", host, "press_fit", "M2 thread cut into the 1.6 mm bore of the far lug, head against the near lug", interference_mm=THREAD)
          for k, (*_, host) in P.PIVOTS.items()),
        join("tray", "tub", "interlock", "shelf stands on its fin between the motors, over the left motor; battery and lid ribs hold it down"),
        join("battery", "tray", "interlock", "lipped shelf round the pack, lid ribs above it"),
        join("rx_esc", "tub", "tape", "foam pad on the tub floor inside a printed rail frame; 3.5 g board", mechanical_key=True),
        join("switch", "tub", "press_fit", "switch body pressed into the rear wall window with a glue fillet behind it"),
    ]
    for n, _ in SIDES:
        out += [
            join(f"motor_{n}", "tub", "interlock", "gearbox sits between two cradle ribs with its face on the bay wall and its shaft through it", mechanical_key=True),
            join(f"hub_rear_{n}", f"motor_{n}", "press_fit", "hub D bore pressed on the 3 mm D shaft; the flat carries the torque", mechanical_key=True, interference_mm=P.PRESS),
            join(f"hub_front_{n}", f"axle_{n}", "shaft", "front hub turns on the 2 mm steel pin with 0.1 mm radial clearance"),
            join(f"axle_{n}", "tub", "press_fit", "2 mm pin pressed through both tray walls, so the wheel is carried on both sides", interference_mm=P.PRESS),
        ]
        for end in ("rear", "front"):
            out += [join(f"wheel_{end}_{n}", f"hub_{end}_{n}", "press_fit", "rubber tyre stretched over the hub", interference_mm=drive.SEAT),
                    join(f"belt_{n}", f"hub_{end}_{n}", "interlock", "stretched O-ring sits in the pulley groove")]
    return out


def allow_overlap():
    loop = "four-bar joint: link, arm and plate move together about this shared screw; the sweep turns one with the others held still. " \
           "check_linkage.py moves all of it together and measures the real clearances"
    pairs = [("flipper", "link"), ("bracket", "link"), ("bracket", "arm"), ("flipper", "arm"), ("pivot_link", "link"), ("pivot_arm", "arm"), ("pivot_arm", "link")]
    out = [{"a": a, "b": b, "max_depth_mm": LOOP_DEPTH, "reason": loop} for a, b in pairs]
    out += [{"a": f"pivot_{k}", "b": host, "max_depth_mm": THREAD + 0.1, "reason": "thread cut into a smaller bore"} for k, (*_, host) in P.PIVOTS.items()]
    out += [{"a": f"hub_rear_{n}", "b": f"motor_{n}", "max_depth_mm": 0.3, "reason": "the D shaft turns with the hub; the catalogue motor's shaft stands still in the sweep"}
            for n, _ in SIDES]
    return out


def wires():
    return [
        {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": "power", "slack_mm": 10},
        {"id": "w_sw_esc", "from": "switch.out", "to": "rx_esc.bat", "awg": 22, "kind": "power", "slack_mm": 10, "via": SW_ESC},
        {"id": "w_m_l", "from": "rx_esc.m2", "to": "motor_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 8,
         "via": [[-13.5, 2.0, 5.5], [-10.5, -5.5, 5.5]]},
        {"id": "w_m_r", "from": "rx_esc.m1", "to": "motor_r.terminals", "awg": 26, "kind": "motor", "slack_mm": 8},
        {"id": "w_servo", "from": "rx_esc.wpn", "to": "servo.signal", "awg": 28, "kind": "signal", "slack_mm": 10, "connector": "3-pin servo plug",
         "via": SERVO_LEAD},
    ]


def teardown():
    """Order of taking it apart after the screws: lid, battery, the whole lift, tray, motors inwards and up."""
    out_x = P.motor_x() + P.SHAFT_END - (P.LID_SCREW[0] - P.BOSS_IN) + P.ROOM       # shaft end clear of the lid screw boss
    moves = [{"parts": ["servo", "arm", "flipper", "link"], "dir": [0, 0, 1]}]
    moves += [{"parts": [f"motor_{n}"], "path": [[-s * out_x, 0, 0], [0, 0, 1]]} for n, s in SIDES]
    return moves


def build():
    return {
        "name": "Brisk", "generator": "make_spec.py", "profile": "aws2025", "robot_type": "flipper", "locomotion": "roller", "ground_z": 0.0,
        "proven_design": {"robot": "Brisk (AWS 76, AWS 78)", "source": "https://aws.fandom.com/wiki/Brisk"},
        "reference_copy": {"robot": "Brisk", "source": "AWS wiki photos aws76 and aws78"},
        "parts": body_parts() + lift_parts() + drive_parts() + electronics() + pivots(),
        "fasteners": fasteners(), "connections": connections(), "allow_overlap": allow_overlap(), "wires": wires(),
        "teardown": teardown(), "modules": [{"id": "lift", "root": "servo", "parts": ["arm", "flipper", "link"]}],
        "weapon_lock": {"type": "external_pin", "note": "plate rests shut under gravity and stores no energy; the switch isolates the servo"},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "reference": [{"image": f"reference/brisk.{n}.webp", "mask": f"reference/brisk.{n}_mask.png", "view": "iso", "approximate": True} for n in ("aws76", "aws78")],
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
                   {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
        "notes": "Generated by make_spec.py from src/brisk/params.py. The plate is the coupler of a four-bar, so it slides forward as it rises; a spec joint "
                 "can only be a plain hinge, so its joint is the pole that carries the plate from shut to full lift exactly (at most 2 mm off in between). "
                 "check_linkage.py moves all three links together and checks the real path.",
    }


if __name__ == "__main__":
    with open(os.path.join(HERE, "spec.json"), "w") as fh:
        json.dump(build(), fh, indent=1)
        fh.write("\n")
    print("spec.json written; belt plane x", round(P.WHEEL_X + drive.BELT_X, 2))
