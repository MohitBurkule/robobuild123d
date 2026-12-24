"""Write spec.json from the parameters: parts, screws, wires, joins, photo comparison."""

from __future__ import annotations

import json
from pathlib import Path

from . import chassis, fasteners as F, front, params as P, wheels

SPEC = Path(__file__).resolve().parents[2] / "spec.json"
MODEL = "src/build_ambulance.py"
PHOTO = "do_you_dream_of_being_an_ambulance.aws71"
SIDES = (("r", 1), ("l", -1))

BUILDERS = {
    "tub": chassis.build_tub,
    "lid": chassis.build_lid,
    "tape": chassis.build_tape,
    "module": front.build,
    **{f"tyre_{a}": (lambda y=y: wheels.build_tyre(y)) for a, y in P.AXLES.items()},
    **{f"hub_{a}": (lambda y=y: wheels.build_hub(y)) for a, y in P.AXLES.items()},
}


def build(part: str, mirror: bool = False):
    solid = BUILDERS[part]()
    if mirror:
        import build123d as bd

        solid = bd.mirror(solid, about=bd.Plane.YZ)
    return solid


def _made(pid, part, kind, material, color, up="+z", mirror=False, process="fdm", **extra):
    params = {"part": part, **({"mirror": True} if mirror else {})}
    d = {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "at": [0, 0, 0], "rot": [0, 0, 0]}
    if process == "fdm":
        d["print_orientation"] = up
    return {**d, "shape": {"type": "model", "file": MODEL, "params": params}, **extra}


def _bought(pid, kind, catalog, at, rot=(0, 0, 0), **extra):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": [round(v, 4) for v in at], "rot": list(rot), **extra}


def parts():
    out = [
        _made(
            "tub",
            "tub",
            "structure",
            "petg",
            P.COL_PURPLE,
            sharp_corners_ok="outer corners are rounded; what is left are square pockets round square bought parts and rib roots "
            "that the motors, pack and screws load in compression",
            label="Purple printed tub: motor saddles, battery and receiver rails, plug cradle",
        ),
        _made(
            "lid",
            "lid",
            "structure",
            "petg",
            P.COL_LID,
            up="-z",
            sharp_corners_ok="rib roots on a flat plate: the ribs press on motors, pack and receiver, so the roots are in compression",
            label="Dark lid printed face down; its ribs hold the motors, battery and receiver",
        ),
        _made(
            "module",
            "module",
            "wedge",
            "nylon",
            P.COL_PURPLE,
            solid_fraction=P.MOD_FILL,
            label="Purple front module: nylon beam and two prongs, 5 perimeters, 2.2 mm solid top and bottom, 20 % infill",
        ),
        _made(
            "tape",
            "tape",
            "other",
            "tape",
            P.COL_TAPE,
            process="laser",
            parent="lid",
            retained_reason="clear adhesive tape stuck on the lid, as on the real robot",
            label="torn clear tape",
        ),
    ]
    for a, y in P.AXLES.items():
        for side, s in SIDES:
            m = s < 0
            up = "+x" if m else "-x"  # outer face down on the bed
            out += [
                _made(
                    f"hub_{a}{side}", f"hub_{a}", "other", "nylon", P.COL_BLACK, up, m, label="Hub, three lens windows, D-bore"
                ),
                _made(
                    f"wheel_{a}{side}",
                    f"tyre_{a}",
                    "wheel",
                    "tpu",
                    P.COL_TYRE,
                    up,
                    m,
                    tyre_of=f"hub_{a}{side}",
                    label=f"Ribbed tyre, {2 * P.WHEEL_R:g} mm, {P.TEETH} teeth",
                ),
                _bought(
                    f"motor_{a}{side}",
                    "motor",
                    P.MOTOR,
                    (s * P.MOT_X, y, P.WHEEL_R),
                    (0, 0, 180 if m else 0),
                    exposed=True,
                    exposed_reason="only the 3 mm output shaft leaves the tub, and it sits inside the wheel hub",
                ),
            ]
    out += [
        _bought(
            "battery",
            "battery",
            P.BATTERY,
            (P.BAT_X, P.BAT_Y, P.FLOOR_Z + P.BAT[2] / 2 + P.SLIP / 2),
            (0, 0, 90),
            retained="pocket",
            retained_reason="printed rails on four sides, tub floor below, two lid ribs above [expires 2027-12-31]",
        ),
        _bought(
            "esc",
            "esc",
            P.ESC_ID,
            (P.ESC_X, P.ESC_Y, P.FLOOR_Z + P.ESC[2] / 2 + P.SLIP / 2),
            (0, 0, 90),
            retained="pocket",
            retained_reason="printed rails on four sides, tub floor below, two lid ribs above [expires 2027-12-31]",
        ),
        _bought(
            "link",
            "switch",
            P.LINK_ID,
            (P.LINK_X, P.LINK_Y, P.LINK_TOP - P.LINK[2] / 2),
            (0, 0, 90),
            ratings={"current_a": 3.0},
            tool_free=True,
            marked=True,
            color=P.COL_RED,
            label="POWER: red plug pair in the lid window, plugged = ON, pulled apart = OFF",
            off_dir=[0, 0, 1],
        ),
    ]
    return out


def fasteners():
    return [
        s.tool_and_record()[1].to_spec(s.id, through=list(s.through), threads_into=s.host, tool=s.tool, removable=True)
        for s in F.screws()
    ]


def connections():
    def c(a, b, method, reason, **kw):
        return {"a": a, "b": b, "method": method, "reason": reason, **kw}

    out = [
        c("battery", "tub", "interlock", "pack boxed by printed rails, held down by two lid ribs"),
        c("esc", "tub", "interlock", "receiver board boxed by printed rails, held down by two lid ribs"),
        c(
            "link",
            "tub",
            "press_fit",
            "plug pair pushed between two pairs of springy printed walls that grip its flat sides; it lifts out by hand",
            interference_mm=P.PRESS,
        ),
        c("tape", "lid", "tape", "self-adhesive clear tape on the lid, carries no load"),
    ]
    for a in P.AXLES:
        for side, _ in SIDES:
            w = a + side
            out += [
                c(
                    f"motor_{w}",
                    "tub",
                    "interlock",
                    "gearmotor sits in two printed saddles against the wall lip, lid above it and a lid finger behind it",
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
                    "tyre stretched over the rim; the rim bead stops it walking off, the squeeze carries torque",
                    interference_mm=P.SLIP,
                ),
            ]
    return out


def wires():
    def w(i, a, b, kind, awg):
        return {"id": i, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 10}

    out = [w("w_bat_link", "battery.jst_rcy", "link.in", "power", 22), w("w_link_esc", "link.out", "esc.bat", "power", 22)]
    for side, port in (("l", "m1"), ("r", "m2")):
        out += [w(f"w_{a}{side}", f"esc.{port}", f"motor_{a}{side}.terminals", "motor", 26) for a in P.AXLES]
    return out


def make_spec():
    source = "AWS 71 competitor photo (reference/)"
    name = "Do you dream of being an ambulance?"
    return {
        "name": name,
        "profile": "aws2025",
        "robot_type": "wedge",
        "locomotion": "roller",
        "generator": MODEL,
        "reference_copy": {"robot": name, "source": source},
        "proven_design": {"robot": name, "source": source},
        "can_run_inverted": True,
        "parts": parts(),
        "fasteners": fasteners(),
        "wires": wires(),
        "connections": connections(),
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz AFHDS 2A", "cells": 2},
        "claims": [
            {"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
            {"id": "c_footprint", "text": "Fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0},
        ],
        "reference": [
            {"image": f"reference/{PHOTO}.webp", "mask": f"reference/{PHOTO}_mask.png", "view": "iso", "approximate": True}
        ],
    }


def main():
    SPEC.write_text(json.dumps(make_spec(), indent=1) + "\n")
    print("wrote", SPEC)
