"""Writes spec.json. Run from the repo root: python3 robots/bzwroink/make_spec.py"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from bzwroink import params as P  # noqa: E402
from bzwroink.fasteners import screws  # noqa: E402
from robot.cad.fastener_catalog import spec_records  # noqa: E402

PHOTOS = ("bzwroink.aws68", "bzwroink..._and_li_llest_stoink_.aws65")
WHEELS = [("fr", 1, 1), ("rr", 1, -1), ("fl", -1, 1), ("rl", -1, -1)]
AWG_POWER, AWG_MOTOR, WIRE_SLACK = 22, 26, 10


def r(*v):
    return [round(float(x), 4) for x in v]


def part(pid, kind, model, material, process, color, label, at=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "material": material, "process": process, "at": r(*at), "rot": r(0, 0, 0), "color": color, "label": label,
            "shape": {"type": "model", "file": "src/build_bzwroink.py", "params": {"part": model}}, **kw}


def bought(pid, kind, catalog, at, rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": r(*at), "rot": r(*rot), **kw}


def insert_seats():
    """An insert sits flush under the joint face of its screw, its axis along the screw."""
    for s in screws():
        depth = s.grip + P.INSERT_L / 2
        tilt = 0.0 if s.axis[1] == 0 else -P.RAMP_A
        yield s.into, tuple(a + depth * d for a, d in zip(s.at, s.axis)), (tilt, 0, 0)


parts = [
    part("body", "structure", "body", P.PRINT, "fdm", P.PINK, "one-piece shell: deck, sides, ramp, motor cells", print_orientation="-z"),
    part("belly", "armor", "belly", P.PRINT, "fdm", P.PINK, "belly plate: closes the axle slots and holds motors, battery and radio", print_orientation="+z"),
    part("plate", "wedge", "plate", P.SHEET, "laser", P.PALE, "clear polycarbonate sheet over the pink ramp", secondary_ops=["countersink"]),
    part("lip", "other", "lip", P.PRINT, "fdm", P.CLEAR, "clear hinged lip, its edge drags on the floor", print_orientation="+z", parent="body",
         joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": r(P.HINGE_X, P.HINGE_Y, P.HINGE_Z), "min": P.LIP_DOWN, "max": P.LIP_UP, "default": 0}),
    part("hinge_pin", "pin", "hinge_pin", "steel", "bought", P.STEEL, "1.5 mm steel wire", at=(0, P.HINGE_Y, P.HINGE_Z), stock="1.5 mm steel rod"),
    bought("battery", "battery", P.BATTERY, (P.BAT_X, 0, P.BAT_Z), retained="pocket"),
    bought("esc", "esc", P.ESC, (0, P.ESC_Y, P.ESC_Z), label="receiver and drive ESC"),
    bought("switch", "switch", P.SWITCH, (P.SW_X, 0, P.SW_Z), (0, 0, 90), retained="screws", tool_free=True, marked=True, actuation=[0, 1, 0],
           off_dir=[0, -1, 0], label="ON / OFF, lever in the deck slot"),
]
parts += [bought(pid, "insert", P.INSERT, at, rot) for pid, at, rot in insert_seats()]
joints = [
    ("hinge_pin", "body", "press_fit", "pin pressed in the blind left knuckle carries the lip loads in double shear"),
    ("lip", "hinge_pin", "shaft", "two lip knuckles turn on the pin between the three knuckles of the body, so the edge follows the floor"),
    ("battery", "body", "interlock", "pack sits between the motor cells and side ribs, hold-down ribs above and the screwed belly below"),
    ("esc", "body", "interlock", "radio lies between fence ribs under the ramp, the screwed belly closes the pocket from below"),
    ("switch", "ins_sw_0", "screw", "flange clamped to the block under the deck by two M2 screws from inside, against the thumb load"),
    ("switch", "ins_sw_1", "screw", "flange clamped to the block under the deck by two M2 screws from inside, against the thumb load"),
]
clamped = {"belly": "sits on the rim of the body, located by four tongues in the axle slots, clamped by five M2 screws",
           "plate": "lies flat on the ramp against the step of the deck, clamped by four countersunk M2 screws"}
joints += [(s.through[0], s.into, "screw", clamped[s.through[0]]) for s in screws() if s.through[0] in clamped]
joints += [(s.into, "body", "press_fit", "knurled brass insert melted into the printed boss takes the pull of its screw") for s in screws()]
wires = [("w_bat_sw", "battery.jst_rcy", "switch.in", AWG_POWER, "power"), ("w_sw_esc", "switch.out", "esc.bat", AWG_POWER, "power")]
teardown = []
for n, sx, sy in WHEELS:
    y = sy * P.AXLE_Y
    parts += [
        bought(f"motor_{n}", "motor", P.MOTOR, (sx * P.MOTOR_X, y, 0), (90, 0, 0 if sx > 0 else 180)),
        part(f"hub_{n}", "pulley", "hub", P.PRINT, "fdm", P.HUB, "deep-dish printed hub, D bore", at=(P.WHEEL_X - P.MOTOR_X, 0, 0), print_orientation="+x",
             parent=f"motor_{n}", rotates_with=f"hub_{n}"),
        part(f"tyre_{n}", "wheel", "tyre", "silicone", "molded", P.TYRE, "cast silicone tyre", at=(sx * P.WHEEL_X, y, 0), tyre_of=f"hub_{n}",
             rotates_with=f"hub_{n}"),
    ]
    joints += [
        (f"motor_{n}", "body", "interlock", "gearbox and can sit between two ribs, the side wall and a stop; pads of the screwed belly close the cell"),
        (f"hub_{n}", f"motor_{n}", "press_fit", "D bore pressed on the 3 mm output shaft carries drive torque and side load"),
        (f"tyre_{n}", f"hub_{n}", "glue", "silicone tyre cast and bonded on the hub rim, carries traction only"),
    ]
    wires.append((f"w_{n}", "esc.m2" if sx > 0 else "esc.m1", f"motor_{n}.terminals", AWG_MOTOR, "motor"))
    teardown.append({"parts": [f"motor_{n}", f"hub_{n}", f"tyre_{n}"], "dir": [0, 0, -1]})


def connection(a, b, method, reason):
    press = P.HUB_PRESS if a.startswith("hub") else P.PIN_D - P.PIN_BORE
    fit = {"press_fit": {"interference_mm": round(press, 4)}, "shaft": {"clearance_mm": round(P.PIN_FREE - P.PIN_D, 4)}}
    return {"a": a, "b": b, "method": method, "reason": reason, **fit.get(method, {})}


spec = {
    "name": "Bzwroink", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "generator": "make_spec.py", "can_run_inverted": True,
    "reference_copy": {"robot": "Bzwroink...", "source": "AWS fan wiki photos aws61, aws65, aws68"},
    "parts": parts, "fasteners": spec_records(screws()), "connections": [connection(*j) for j in joints], "teardown": teardown,
    "wires": [{"id": i, "from": a, "to": b, "awg": g, "kind": k, "slack_mm": WIRE_SLACK} for i, a, b, g, k in wires],
    "electronics": {"failsafe": True, "weapon_remote_disable": False, "radio": "Malenki Nano, 2.4 GHz AFHDS 2A", "cells": 2},
    "reference": [{"image": f"reference/{p}.webp", "mask": f"reference/{p}_mask.png", "view": "iso", "approximate": True} for p in PHOTOS],
    "renders": {"dir": "renders", "views": ["iso.png", "top.png"]},
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150}],
}

if __name__ == "__main__":
    (HERE / "spec.json").write_text(json.dumps(spec, indent=1) + "\n")
    print("wrote spec.json,", len(parts), "parts")
