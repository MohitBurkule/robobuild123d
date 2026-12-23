"""Write spec.json from the parameters: parts, screws, wires, joins, photo comparison."""

from __future__ import annotations

import json
from pathlib import Path

from . import chassis, fasteners as F, forks, params as P, plough, wheels

HERE = Path(__file__).resolve()
SPEC = HERE.parents[2] / "spec.json"
MODEL = "src/build_immovable.py"
AXLES = {"r": (P.REAR_R, P.REAR_Y), "f": (P.FRONT_R, P.FRONT_Y)}

BUILDERS = {
    "tub": chassis.build_tub,
    "lid": chassis.build_lid,
    "switch_pad": chassis.build_pad,
    "plough": plough.build,
    "fork": forks.build_fork,
    "fork_pin": forks.build_pin,
    **{f"tyre_{a}": (lambda r=r, y=y: wheels.build_tyre(r, y)) for a, (r, y) in AXLES.items()},
    **{f"hub_{a}": (lambda r=r, y=y: wheels.build_hub(r, y)) for a, (r, y) in AXLES.items()},
}


def build(part: str, mirror: bool = False):
    solid = BUILDERS[part]()
    if mirror:
        import build123d as bd

        solid = bd.mirror(solid, about=bd.Plane.YZ)
    return solid


def _made(pid, part, kind, material, process, color, at=(0, 0, 0), mirror=False, **extra):
    params = {"part": part, **({"mirror": True} if mirror else {})}
    return {
        "id": pid,
        "kind": kind,
        "material": material,
        "process": process,
        "color": color,
        "at": list(at),
        "rot": [0, 0, 0],
        "shape": {"type": "model", "file": MODEL, "params": params},
        **extra,
    }


def _bought(pid, kind, catalog, at, rot=(0, 0, 0), **extra):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": [round(v, 4) for v in at], "rot": list(rot), **extra}


def parts():
    out = [
        _made(
            "tub",
            "tub",
            "structure",
            "nylon",
            "fdm",
            P.COL_BLACK,
            print_orientation="+z",
            sharp_corners_ok="wall corners are r 1; what is left are square pockets round square bought parts and rib roots "
            "that the motors, pack and screws load in compression",
            label="Black printed tub: motor saddles, battery rails, plough bosses",
        ),
        _made(
            "lid",
            "lid",
            "structure",
            "nylon",
            "fdm",
            P.COL_LID,
            print_orientation="-z",
            sharp_corners_ok="rib and tab roots on a flat plate: the ribs press on the motors and pack, so the roots are in compression",
            label="Black lid printed face down on a textured bed; its ribs clamp the motors and battery",
        ),
        _made(
            "switch_pad",
            "switch_pad",
            "structure",
            "nylon",
            "fdm",
            P.COL_BLACK,
            print_orientation="+z",
            sharp_corners_ok="r 0.7 window round the square switch body, squeezed flat between ears and lid by two screws",
            label="Raised pad under the slide switch",
        ),
        _made(
            "plough",
            "plough",
            "armor",
            "nylon",
            "fdm",
            P.COL_RED,
            print_orientation="+z",
            sharp_corners_ok="hidden web-to-skin roots behind a 2 mm skin; face hits push the webs onto the tub wall in compression",
            label="Red printed plough: arched scoop shell with fork slots",
        ),
    ]
    for i, x in enumerate(P.FORK_X):
        out.append(
            _made(
                f"fork_{i}",
                "fork",
                "fork",
                "steel",
                "laser",
                P.COL_STEEL,
                at=(round(x, 4), 0, 0),
                label=f"{P.FORK_T:g} mm laser-cut steel fork with a barbed tip",
            )
        )
        out.append(
            _made(
                f"fork_pin_{i}",
                "fork_pin",
                "pin",
                "steel",
                "cots",
                P.COL_STEEL,
                at=(round(x, 4), 0, 0),
                label=f"{P.ROD_D:g} mm silver steel pin through the fork tail",
            )
        )
    for a, (r, y) in AXLES.items():
        for side, s in (("r", 1), ("l", -1)):
            m = s < 0
            up = "+x" if m else "-x"  # outer face down on the bed
            out.append(
                _made(
                    f"hub_{a}{side}",
                    f"hub_{a}",
                    "other",
                    "nylon",
                    "fdm",
                    P.COL_BLACK,
                    mirror=m,
                    print_orientation=up,
                    label="Black six-arm star hub, D-bore on the motor shaft",
                )
            )
            out.append(
                _made(
                    f"wheel_{a}{side}",
                    f"tyre_{a}",
                    "wheel",
                    "tpu",
                    "fdm",
                    P.COL_TYRE,
                    mirror=m,
                    print_orientation=up,
                    tyre_of=f"hub_{a}{side}",
                    label=f"Red TPU tyre, {2 * r:g} mm, printed round the star hub",
                )
            )
            out.append(
                _bought(
                    f"motor_{a}{side}",
                    "motor",
                    P.MOTOR,
                    (s * P.MOT_X, y, r),
                    (0, 0, 180 if m else 0),
                    exposed=True,
                    exposed_reason="only the 3 mm output shaft leaves the tub, and it sits inside the wheel hub",
                )
            )
    out += [
        _bought(
            "battery",
            "battery",
            P.BATTERY,
            (0, P.BAT_Y, P.FLOOR_Z + P.BAT[2] / 2 + P.SLIP / 2),
            retained="pocket",
            retained_reason="printed rails on four sides, tub floor below, two lid ribs above [expires 2027-12-31]",
        ),
        _bought(
            "esc",
            "esc",
            P.ESC_ID,
            (0, P.ESC_Y, P.ESC_Z + P.ESC[2] / 2 + P.SLIP / 2),
            retained="pocket",
            retained_reason="boxed by the motor saddles and end stops, front motors close above it [expires 2027-12-31]",
        ),
        _bought(
            "switch",
            "switch",
            P.SWITCH,
            (*P.SW_XY, P.SW_Z),
            tool_free=True,
            marked=True,
            label="POWER ON/OFF",
            off_dir=[-1, 0, 0],
        ),
    ]
    for s in F.screws():
        if s.into == "insert":
            upright = s.axis[2] != 0
            out.append(
                _bought(
                    f"ins_{s.id[2:]}",
                    "insert",
                    "heatset_m2",
                    s.insert_centre(),
                    (0, 0, 0) if upright else (90, 0, 0),
                    parent=s.host,
                )
            )
    return out


def fasteners():
    out = []
    for s in F.screws():
        _, rec = s.tool_and_record()
        host = f"ins_{s.id[2:]}" if s.into == "insert" else s.host
        out.append(
            rec.to_spec(
                s.id,
                through=list(s.through),
                threads_into=host,
                tool=s.tool,
                removable=True,
                **({"reason": s.reason} if s.reason else {}),
            )
        )
    return out


def connections():
    def c(a, b, method, reason, **kw):
        return {"a": a, "b": b, "method": method, "reason": reason, **kw}

    out = [
        c("switch_pad", "lid", "screw", "clamped between the switch ears and the lid by the two switch screws"),
        c("switch", "lid", "screw", "two M2 screws through the ear holes and the pad into bosses under the lid"),
        c("battery", "tub", "interlock", "pack boxed by printed rails, held down by two lid ribs"),
        c(
            "esc",
            "tub",
            "interlock",
            "2.3 g board on two floor bars, trapped between the saddles, end stops and front motors",
        ),
    ]
    for i in range(P.FORK_N):
        out.append(
            c(
                f"fork_pin_{i}",
                "plough",
                "pin",
                "steel pin lies in blind slots in the two plough webs and carries the fork pull",
                clearance_mm=P.SLIP / 2,
            )
        )
        out.append(
            c(
                f"fork_{i}",
                f"fork_pin_{i}",
                "pin",
                "pin passes through the fork tail; the tail end bears on the tub wall so it cannot swing",
                clearance_mm=P.SLIP / 2,
            )
        )
    for a in AXLES:
        for side in "rl":
            w = a + side
            out += [
                c(
                    f"motor_{w}",
                    "tub",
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
                    "TPU tyre stretched over the six flared star arms: the flares lock it against torque, the squeeze stops axial walk",
                    interference_mm=P.SLIP,
                ),
            ]
    for s in F.screws():
        if s.into == "insert":
            out.append(
                c(
                    s.through[0],
                    f"ins_{s.id[2:]}",
                    "screw",
                    "M2 screw clamps it to the tub; tabs or spigots take the side load",
                )
            )
            out.append(
                c(
                    f"ins_{s.id[2:]}",
                    s.host,
                    "press_fit",
                    "brass insert melted into its printed boss, takes the screw tension",
                    interference_mm=P.SLIP,
                )
            )
    return out


def wires():
    def w(i, a, b, kind, awg, via=()):
        return {
            "id": i,
            "from": a,
            "to": b,
            "kind": kind,
            "awg": awg,
            "slack_mm": 10,
            **({"via": [list(v) for v in via]} if via else {}),
        }

    out = [w("w_bat_sw", "battery.xt30", "switch.in", "power", 22), w("w_sw_esc", "switch.out", "esc.bat", "power", 22)]
    for side, port in (("l", "m1"), ("r", "m2")):
        for a in AXLES:
            out.append(w(f"w_{a}{side}", f"esc.{port}", f"motor_{a}{side}.terminals", "motor", 26))
    return out


def make_spec():
    photo = [
        {"image": f"reference/{n}.webp", "mask": f"reference/{n}_mask.png", "view": "iso", "approximate": True}
        for n in ("immovable_object.aws69", "immovable_object.aws71", "immovable_object.aws72")
    ]
    return {
        "name": "Immovable Object",
        "profile": "aws2025",
        "robot_type": "wedge",
        "locomotion": "roller",
        "generator": MODEL,
        "proven_design": {"robot": "Immovable Object", "source": "AWS 69, 71 and 72 competitor photos (reference/)"},
        "parts": parts(),
        "fasteners": fasteners(),
        "wires": wires(),
        "connections": connections(),
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz AFHDS 2A", "cells": 2},
        "claims": [
            {"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
            {
                "id": "c_footprint",
                "text": "Fits the 150 mm square",
                "metric": "footprint_mm",
                "op": "<=",
                "value": 150.0,
            },
        ],
        "reference": photo,
    }


def main():
    SPEC.write_text(json.dumps(make_spec(), indent=1) + "\n")
    print("wrote", SPEC)
