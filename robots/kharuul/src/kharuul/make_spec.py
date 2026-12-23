"""Write spec.json from the parameters: parts, screws, wires, joins, photo comparison."""

from __future__ import annotations

import json
from pathlib import Path

import build123d as bd

from . import chassis, fasteners as F, params as P, shell, wheels

SPEC = Path(__file__).resolve().parents[2] / "spec.json"
MODEL = "src/build_kharuul.py"
PHOTO = "kharuul.aws67"
AXLES = {"r": -P.AXLE_Y, "f": P.AXLE_Y}
SIDES = {"r": 1, "l": -1}
STICKER = {"blue": P.COL_BLUE, "gear": P.COL_BLACK, "dot": "#f0f0ee", "red": P.COL_RED, "green": P.COL_GREEN}

BUILDERS = {
    "tray": chassis.build_tray,
    "lid": chassis.build_lid,
    "shell": shell.build_shell,
    "plate": shell.build_plate,
    "lip": shell.build_lip,
    "mesh": shell.build_mesh,
    **{f"sticker_{k}": getattr(shell, f"build_sticker_{k}") for k in STICKER},
    **{f"tyre_{a}": (lambda y=y: wheels.build_tyre(y)) for a, y in AXLES.items()},
    **{f"hub_{a}": (lambda y=y: wheels.build_hub(y)) for a, y in AXLES.items()},
}


def build(part: str, mirror: bool = False):
    solid = BUILDERS[part]()
    return bd.mirror(solid, about=bd.Plane.YZ) if mirror else solid


def _made(pid, part, kind, material, process, color, mirror=False, **extra):
    params = {"part": part, **({"mirror": True} if mirror else {})}
    return {
        "id": pid,
        "kind": kind,
        "material": material,
        "process": process,
        "color": color,
        "at": [0, 0, 0],
        "rot": [0, 0, 0],
        "shape": {"type": "model", "file": MODEL, "params": params},
        **extra,
    }


def _bought(pid, kind, catalog, at, rot=(0, 0, 0), **extra):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": [round(v, 4) for v in at], "rot": list(rot), **extra}


def _corners():
    return [(a, s, AXLES[a], SIDES[s]) for a in AXLES for s in SIDES]


def parts():
    fdm = dict(material="nylon", process="fdm")
    out = [
        _made(
            "tray",
            "tray",
            "structure",
            color=P.COL_TRAY,
            print_orientation="+z",
            label="Printed tray: motor saddles, battery and receiver pockets, ribbed nose",
            **fdm,
        ),
        _made(
            "lid",
            "lid",
            "structure",
            color=P.COL_TRAY,
            print_orientation="-z",
            label="Printed lid under the shell; its ribs clamp motors, battery and receiver",
            **fdm,
        ),
        _made(
            "shell",
            "shell",
            "armor",
            "cf_plate",
            "molded",
            P.COL_CARBON,
            label=f"Carbon twill shell, {P.SHELL_T:g} mm, one laminate laid up over a mould",
        ),
        _made(
            "plate", "plate", "wedge", "titanium", "laser", P.COL_TI, label=f"{P.PLATE_T:g} mm titanium wedge plate"
        ),
        _made(
            "lip",
            "lip",
            "wedge",
            "polycarbonate",
            "laser",
            P.COL_CLEAR,
            label=f"{P.LIP_T:g} mm clear polycarbonate leading edge (tinted here: the green floor shows through it)",
        ),
        _made(
            "mesh",
            "mesh",
            "other",
            "tape",
            "laser",
            P.COL_MESH,
            retained="adhesive",
            label="White fibreglass mesh tape across the plate",
        ),
    ]
    for k, col in STICKER.items():
        out.append(
            _made(
                f"sticker_{k}",
                f"sticker_{k}",
                "other",
                "tape",
                "laser",
                col,
                retained="adhesive",
                label=f"Team Siberian Warlords sticker, {k} area",
            )
        )
    for a, side, y, s in _corners():
        m = s < 0
        out += [
            _made(
                f"hub_{a}{side}",
                f"hub_{a}",
                "other",
                color=P.COL_BLACK,
                mirror=m,
                print_orientation="+x" if m else "-x",  # outer face down on the bed
                label="Black five-spoke hub, D-bore on the motor shaft",
                **fdm,
            ),
            _made(
                f"wheel_{a}{side}",
                f"tyre_{a}",
                "wheel",
                "rubber",
                "molded",
                P.COL_BLACK,
                mirror=m,
                tyre_of=f"hub_{a}{side}",
                label=f"Ribbed rubber tyre, {2 * P.WHEEL_R:g} x {P.WHEEL_W:g} mm",
            ),
            _bought(
                f"motor_{a}{side}",
                "motor",
                P.MOTOR,
                (s * P.MOT_X, y, P.WHEEL_R),
                (0, 0, 180 if m else 0),
                exposed=True,
                exposed_reason="only the 3 mm output shaft leaves the tray, and it sits inside the wheel hub",
            ),
        ]
    out += [
        _bought(
            "battery",
            "battery",
            P.BATTERY,
            (0, P.BAT_Y, P.FLOOR_Z + P.BAT[2] / 2 + P.SLIP / 2),
            retained="pocket",
            retained_reason="rails on four sides, tray floor below, two lid ribs above [expires 2027-12-31]",
        ),
        _bought(
            "esc",
            "esc",
            P.ESC_ID,
            (0, P.ESC_Y, P.FLOOR_Z + P.ESC[2] / 2 + P.SLIP / 2),
            retained="pocket",
            retained_reason="rails on four sides, tray floor below, two lid ribs above [expires 2027-12-31]",
        ),
        _bought(
            "switch",
            "switch",
            P.SWITCH,
            (0, P.SW_Y, P.SW_Z),
            (90, 0, 0),
            tool_free=True,
            marked=True,
            label="POWER ON/OFF",
            off_dir=[-1, 0, 0],
        ),
    ]
    for s in F.screws():
        if s.into == "insert":
            tilt = -P.SLOPE if s.axis[1] else 0
            out.append(
                _bought(f"ins_{s.id[2:]}", "insert", "heatset_m2", s.insert_centre(), (tilt, 0, 0), parent=s.host)
            )
    return out


def fasteners():
    out = []
    for s in F.screws():
        _, rec = s.tool_and_record()
        host = f"ins_{s.id[2:]}" if s.into == "insert" else s.host
        why = {"reason": s.reason} if s.reason else {}
        out.append(rec.to_spec(s.id, through=list(s.through), threads_into=host, tool=s.tool, removable=True, **why))
    return out


def connections():
    def c(a, b, method, reason, **kw):
        return {"a": a, "b": b, "method": method, "reason": reason, **kw}

    boxed = "boxed by floor rails on four sides and held down by two lid ribs"
    out = [
        c("switch", "tray", "screw", "two M2 screws through the ear holes into bosses on the rear wall"),
        c("battery", "tray", "interlock", f"pack {boxed}"),
        c("esc", "tray", "interlock", f"2.3 g board {boxed}"),
        c("mesh", "plate", "tape", "self-adhesive mesh tape on the bare metal plate, carries no load"),
    ]
    out += [
        c(f"sticker_{k}", "shell", "tape", "adhesive vinyl on the carbon deck; decoration, carries no load")
        for k in STICKER
    ]
    for a, side, _, _ in _corners():
        w = a + side
        out += [
            c(
                f"motor_{w}",
                "tray",
                "interlock",
                "gearmotor sits in two printed saddles, clamped down and pushed outboard by the lid rib",
            ),
            c(
                f"hub_{w}",
                f"motor_{w}",
                "press_fit",
                "D-bore pressed on the 3 mm D-shaft; the flat carries drive torque",
                interference_mm=P.PRESS,
            ),
            c(
                f"wheel_{w}",
                f"hub_{w}",
                "press_fit",
                "rubber tyre stretched over the hub rim; the squeeze carries drive torque",
                interference_mm=P.SLIP,
            ),
        ]
    for s in F.screws():
        if s.into != "insert":
            continue
        ins = f"ins_{s.id[2:]}"
        out += [
            c(p, ins, "screw", "M2 screw clamps it to the tray; rib tops and walls take the side load")
            for p in s.through
        ]
        out.append(
            c(
                ins,
                s.host,
                "press_fit",
                "brass insert melted into its printed boss, takes the screw tension",
                interference_mm=P.SLIP,
            )
        )
    return out


def wires():
    def w(i, a, b, kind, awg):
        return {"id": i, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 10}

    out = [w("w_bat_sw", "battery.xt30", "switch.in", "power", 22), w("w_sw_esc", "switch.out", "esc.bat", "power", 22)]
    for side, port in (("l", "m1"), ("r", "m2")):
        out += [w(f"w_{a}{side}", f"esc.{port}", f"motor_{a}{side}.terminals", "motor", 26) for a in AXLES]
    return out


def make_spec():
    source = "AWS 67 competitor photo (reference/), AWS fandom wiki"
    return {
        "name": "Kharuul",
        "profile": "aws2025",
        "robot_type": "wedge",
        "locomotion": "roller",
        "generator": MODEL,
        "proven_design": {"robot": "Kharuul", "source": source},
        "reference_copy": {"robot": "Kharuul", "source": source},
        "parts": parts(),
        "fasteners": fasteners(),
        "wires": wires(),
        "connections": connections(),
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz AFHDS 2A", "cells": 2},
        "claims": [
            {"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
            {"id": "c_foot", "text": "Fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0},
        ],
        "reference": [
            {
                "image": f"reference/{PHOTO}.webp",
                "mask": f"reference/{PHOTO}_mask.png",
                "view": "iso",
                "approximate": True,
            }
        ],
    }


def main():
    SPEC.write_text(json.dumps(make_spec(), indent=1) + "\n")
    print("wrote", SPEC)
