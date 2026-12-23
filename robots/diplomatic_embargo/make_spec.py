"""Writes spec.json from src/embargo/params.py. Run from the repo root: python3 robots/diplomatic_embargo/make_spec.py"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))
from embargo import fasteners as F  # noqa: E402
from embargo import params as P  # noqa: E402


def model(part):
    return {"type": "model", "file": "src/build_embargo.py", "params": {"part": part}}


def r(*v):
    return [round(float(x), 4) for x in v]


def printed(pid, part, kind, color, label, up="+z", **kw):
    return {"id": pid, "kind": kind, "material": P.PRINT, "process": "fdm", "print_orientation": up, "shape": model(part),
            "at": r(0, 0, 0), "rot": r(0, 0, 0), "color": color, "label": label, **kw}


def parts():
    out = [printed("tub", "tub", "structure", P.BLACK, "one-piece tub: wheel pods, three fork cradles, motor and battery ribs"),
           printed("lid", "lid", "armor", P.SPARKLE, "flat inset lid, tongues close the axle slots", "-z")]
    for i, x in enumerate(P.FORK_XS):
        out.append(printed(f"fork_{i}", "fork", "fork", P.BLACK, "free-hinged printed fork", "+x", at=r(x, 0, 0), joint={
            "kind": "revolute", "axis": [1, 0, 0], "pivot": r(x, P.HINGE_Y, P.HINGE_Z), "min": P.FORK_DOWN, "max": P.FORK_UP, "default": 0}))
        out.append({"id": f"tip_{i}", "kind": "fork", "material": "aluminium", "process": "cnc", "shape": model("fork_tip"),
                    "parent": f"fork_{i}", "at": r(0, 0, 0), "rot": r(0, 0, 0), "color": P.ALU,
                    "label": "chisel tip, milled from 5 mm aluminium bar, replaceable with one screw"})
    out.append({"id": "hinge_pin", "kind": "pin", "material": "steel", "process": "bought", "stock": "2 mm steel rod", "shape": model("hinge_pin"),
                "at": r(0, P.HINGE_Y, P.HINGE_Z), "rot": r(0, 0, 0), "color": P.ALU, "label": "one pin through all three fork cradles"})
    for i, (x, y) in enumerate(P.POSTS):
        out.append({"id": f"ins_{i}", "kind": "insert", "catalog": P.INSERT, "at": r(x, y, P.LID_Z - P.INSERT_L / 2), "rot": r(0, 0, 0)})
    for n, sx, y in WHEELS:
        out.append({"id": f"motor_{n}", "kind": "motor", "catalog": P.MOTOR, "at": r(sx * P.MOTOR_X, y, 0),
                    "rot": r(90, 0, 0 if sx > 0 else 180)})
        out.append(printed(f"hub_{n}", "wheel_hub", "other", P.HUB, "printed hub, D bore", "+x", at=r(sx * P.WHEEL_X, y, 0),
                           rot=r(90, 0, 0 if sx > 0 else 180), rotates_with=f"hub_{n}"))
        out.append({"id": f"tyre_{n}", "kind": "wheel", "material": "silicone", "process": "molded", "shape": model("tyre"), "tyre_of": f"hub_{n}",
                    "at": r(sx * P.WHEEL_X, y, 0), "rot": r(0, 0, 0), "color": P.TYRE, "rotates_with": f"hub_{n}",
                    "label": "cast silicone tyre bonded on the hub"})
    out += [{"id": "battery", "kind": "battery", "catalog": P.BATTERY, "retained": "pocket", "at": r(0, P.MID_Y, P.BAT_Z), "rot": r(0, 0, 0)},
            {"id": "esc", "kind": "esc", "catalog": P.ESC, "at": r(0, P.MID_Y, P.ESC_Z), "rot": r(0, 0, 180), "label": "receiver and drive ESC"},
            {"id": "switch", "kind": "switch", "catalog": P.SWITCH, "at": r(P.SW_X, P.MID_Y, P.SW_Z), "rot": r(180, 0, 90), "retained": "screws",
             "tool_free": True, "marked": True, "actuation": [0, 1, 0], "off_dir": [0, 1, 0], "label": "ON / OFF, lever through the belly slot"}]
    for i, s in enumerate((-1, 1)):
        out.append({"id": f"nut_{i}", "kind": "nut", "catalog": P.NUT, "rot": r(0, 0, 0),
                    "at": r(P.SW_X, P.MID_Y + s * P.SW_HOLE, P.BOTTOM + P.SKIN + P.SW_FLANGE + P.NUT_H / 2)})
    return out


WHEELS = [("fr", 1, P.WHEEL_YF), ("rr", 1, P.WHEEL_YR), ("fl", -1, P.WHEEL_YF), ("rl", -1, P.WHEEL_YR)]


def connections():
    c = [("hinge_pin", "tub", "press_fit", "pin pressed through six cheeks carries the fork loads in double shear; pod nose stops it"),
         ("battery", "tub", "interlock", "pack sits between four ribs on two rails; the radio under the lid closes the pocket from above"),
         ("esc", "lid", "interlock", "radio sits between ribs of the lid with the battery closing the pocket from below"),
         ("switch", "tub", "screw", "flange clamped on the belly skin by two countersunk M2 screws and nuts against the thumb load")]
    for i in range(len(P.FORK_XS)):
        c += [(f"fork_{i}", "hinge_pin", "shaft", "knuckle turns on the steel pin between two cheeks so the tip follows the floor"),
              (f"tip_{i}", f"fork_{i}", "screw", "tang fills the slot of the fork, one cross screw stops it sliding out")]
    for i in range(len(P.POSTS)):
        c.append((f"ins_{i}", "tub", "press_fit", "knurled brass insert melted into a printed post, takes the lid screw's pull"))
    for n, _, _ in WHEELS:
        c += [(f"motor_{n}", "tub", "interlock", "gearbox between wall, ribs and end stop; ribs of the screwed lid close the pocket from above"),
              (f"hub_{n}", f"motor_{n}", "press_fit", "D bore pressed on the 3 mm output shaft carries drive torque and side load"),
              (f"tyre_{n}", f"hub_{n}", "glue", "silicone tyre cast and bonded on the hub rim, carries traction only")]
    out = [{"a": a, "b": b, "method": m, "reason": why} for a, b, m, why in c]
    for d in out:
        if d["method"] == "press_fit":
            d["interference_mm"] = 0.05
        if d["method"] == "shaft":
            d["clearance_mm"] = 0.3
    return out


def wires():
    up, y = P.ESC_Z, P.MID_Y
    lead_y = P.BAY_YF - 7
    w = [("w_bat_sw", "battery.jst_rcy", "switch.in", [], 22, "power"), ("w_sw_esc", "switch.out", "esc.bat", [], 22, "power")]
    for n, sx, _ in WHEELS:
        w.append((f"w_{n}", "esc.m2" if sx > 0 else "esc.m1", f"motor_{n}.terminals", [], 26, "motor"))
    return [{"id": i, "from": a, "to": b, "awg": g, "kind": k, "slack_mm": 10, **({"via": v} if v else {})} for i, a, b, v, g, k in w]


spec = {
    "name": "Diplomatic Embargo", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Diplomatic Embargo", "source": "AWS wiki photo, AWS 76 build"},
    "parts": parts(), "fasteners": F.records(), "connections": connections(), "wires": wires(),
    "electronics": {"failsafe": True, "weapon_remote_disable": False, "radio": "Malenki Nano, 2.4 GHz AFHDS 2A", "cells": 2},
    "reference": [{"image": "reference/diplomatic_embargo.aws76.webp", "mask": "reference/diplomatic_embargo.aws76_mask.png",
                   "view": "iso", "approximate": True}],
    "renders": {"dir": "renders", "views": ["iso.png", "top.png"]},
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150}],
}

if __name__ == "__main__":
    (HERE / "spec.json").write_text(json.dumps(spec, indent=1) + "\n")
    print("wrote spec.json,", len(spec["parts"]), "parts")
