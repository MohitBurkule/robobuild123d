"""Writes robots/gyronino/spec.json from src/gyronino (run from the repo root: `python robots/gyronino/make_spec.py`).

Made parts are built in world coordinates, so they sit at the origin; every bought part is placed from params.py.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from gyronino import housing, joints  # noqa: E402
from gyronino import params as P  # noqa: E402

SHAFT_LINE = [0, P.SHAFT_Y, P.SHAFT_Z]
SPIN = {"kind": "revolute", "axis": [1, 0, 0], "pivot": SHAFT_LINE, "min": 0, "max": 360}
HOST = {"gear_ring": "ring", "gear_bar": "bar", "pinion": "motor_bell", "motor_shaft": "motor_bell"}
MOTOR_AT = [P.MOTOR_X, P.SHAFT_Y, P.MOTOR_Z]
FROM_MOTOR = [0, 90, 0]              # the catalog motor lies along x; it is turned -90 deg about y to stand up
RATIO = P.Z_GEAR / P.Z_PINION
WHITE, ORANGE, BLACK, BLUE, STEEL, PALE = "#e9ece6", "#e0713a", "#24262a", "#1f4e8c", "#b9bec4", "#bfe6cf"


def made(pid, kind, material, process, color, label, options=None, **kw):
    return {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label, "at": list(P.origin(pid)),
            "rot": kw.pop("rot", [0, 0, 0]), "shape": {"type": "model", "file": "src/build_gyronino.py", "params": {"part": pid, **(options or {})}}, **kw}


def printed(pid, kind, color, up, label, material="nylon", **kw):
    return made(pid, kind, material, "fdm", color, label, print_orientation=up, **kw)


def bought(pid, kind, catalog, at, label, rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": list(at), "rot": list(rot), "label": label, **kw}


def frame():
    still = {"rotates_with": "fixed"}
    return [
        printed("body", "structure", WHITE, "+x", "white body: two pods round an open bay with the left arm, printed on its left side", material="asa", **still),
        printed("arm_r", "structure", WHITE, "+x", "right arm: gusset from the front of the box to the shaft, hooked over its top edge", **still),
        printed("end_plate", "armor", ORANGE, "+x", "orange end plate: closes the right pod", **still),
        printed("rear_plate", "armor", ORANGE, "+z", "orange rear plate on the cut rear corner", **still),
        printed("floor", "structure", WHITE, "+z", "floor plate: carries motor, housing and right foot", **still),
        printed("housing", "structure", ORANGE, "+x", "orange bridge over the motor: holds the middle of the shaft between the two gears", **still),
        printed("horns", "other", PALE, "+z", "two horns: with the ring they carry the robot when it is upside down", material="petg", **still),
        printed("foot_r", "other", BLUE, "+z", "right foot", **still),
        printed("foot_l", "other", BLUE, "+z", "left foot", **still),
    ]


def weapon(pid, kind, label, sense, **kw):
    return made(pid, "weapon", "hardox", "laser", STEEL, label, rotates_with=pid, joint=SPIN, secondary_ops=["countersink", "drilled"],
                weapon={"kind": kind, "motor": "motor", "cells": 2, "reduction": RATIO, "spin_axis": [1, 0, 0], "spin_dir": sense,
                        "supported_both_ends": True, "teeth": 2}, **kw)


def riding(pid):
    """A part fixed to a rotor hangs from it, at that rotor's own origin."""
    return {"parent": HOST[pid], "rotates_with": HOST[pid], "at": [0, 0, 0]}


def rotors(turned):
    return [
        weapon("ring", "disc", "ring weapon: cross spokes and two tooth lugs, one 3 mm sheet", "cw" if turned else "ccw"),
        weapon("bar", "bar", "bar weapon: hook at one end, fishtail at the other, one 3 mm sheet", "ccw" if turned else "cw", options={"turned": True} if turned else {}),
        printed("gear_ring", "other", BLACK, "-x", "bevel gear 24T on the ring", **riding("gear_ring")),
        printed("gear_bar", "other", BLACK, "+x", "bevel gear 24T with the hub of the bar", **riding("gear_bar")),
        printed("pinion", "other", BLACK, "+z", "bevel pinion 14T on the motor shaft", rot=FROM_MOTOR, **riding("pinion")),
    ]


def shaft_parts():
    out = [made("shaft", "shaft", "steel", "turned", STEEL, "5 mm silver steel cross shaft, stands still, M3 tapped in both ends", rotates_with="fixed",
                stock="5 mm silver steel rod", secondary_ops=["drilled", "tapped"])]
    out += [made(k, "bearing", "steel", "cots", "#777777", P.BRG, stock=P.BRG, rotates_with="fixed") for k in housing.bearings()]
    return out + [made(k, "spacer", "aluminium", "turned", STEEL, "spacer tube 5 x 6.4 on the shaft", rotates_with="fixed") for k in housing.spacers()]


def bought_parts():
    sx, sy = P.SWITCH_AT
    up = (0, -90, 0)
    return [
        bought("motor", "weapon_motor", "bbb_be1806_2300kv__fixed", MOTOR_AT, "BE1806 stator, base on the floor plate, shaft up", up, rotates_with="fixed",
               exposed=True, exposed_reason="the real robot shows its weapon motor open under the ring, between housing and floor"),
        bought("motor_bell", "other", "bbb_be1806_2300kv__bell", MOTOR_AT, "BE1806 bell: carries the pinion", up, rotates_with="motor_bell",
               exposed=True, exposed_reason="open under the ring on the real robot",
               joint={"kind": "revolute", "axis": [0, 0, 1], "pivot": MOTOR_AT, "min": 0, "max": 360}),
        made("motor_shaft", "shaft", "steel", "cots", STEEL, "the motor's own 2 mm shaft, long version with a flat", stock="2 mm silver steel rod",
             shaft_of="motor", secondary_ops=["flat"], **riding("motor_shaft"), rot=FROM_MOTOR),
        bought("battery", "battery", "lipo_2s_350", P.BATTERY_AT, "2S 350 mAh pack, lengthwise in the bottom of the box", retained="strap"),
        bought("weapon_esc", "esc", "bbb_brushless_esc_20a", P.ESC_AT, "20 A brushless ESC on foam tape", (90, 0, 0), retained="adhesive"),
        bought("rx", "receiver", "bbb_malenki_nano", rx_at(), "Malenki Nano, used as the receiver", rx_turn(), retained="adhesive"),
        bought("switch", "switch", "switch_bbb_ant_rvrn2", (sx, sy, P.Z1 - P.SWITCH_FLANGE_Z), "power switch in the top of the right pod",
               retained="screws", marked=True, tool_free=True),
    ]


def rx_turn():
    ny, nz = joints.chamfer_normal()
    return turn_to((0, ny, nz))


def rx_at():
    ny, nz = joints.chamfer_normal()
    drop = P.WALL + P.RX_HALF + P.SLIDE
    return (P.RX_X, P.CHAMFER_Y / 2 - ny * drop, (P.CHAMFER_Z + P.Z1) / 2 - nz * drop)


def turn_to(axis):
    """rot (deg) that turns local +z onto `axis`."""
    x, y, z = axis
    return [round(-math.degrees(math.asin(max(-1.0, min(1.0, y)))), 4), round(math.degrees(math.atan2(x, z)), 4) if abs(x) + abs(z) > 1e-9 else 0, 0]


def insert(pid, host, at, axis):
    """Heat-set insert; in a rotor it hangs from that rotor, so its place is given from the rotor's origin."""
    if host not in HOST:
        return bought(pid, "insert", "heatset_m2_4", at, "M2 insert", turn_to(axis), rotates_with="fixed")
    return bought(pid, "insert", "heatset_m2_4", [a - o for a, o in zip(at, P.origin(host))], "M2 insert", turn_to(axis), rotates_with=HOST[host],
                  parent=HOST[host])


def write(name, turned):
    """One spec file; `turned` = bar on the shaft the other way round, motor reversed (AWS 72)."""
    fasteners, inserts, links = joints.spec()
    parts = frame() + rotors(turned) + shaft_parts() + bought_parts()
    parts += [insert(*i) for i in inserts]
    link = lambda a, b, method, reason, **kw: {"a": a, "b": b, "method": method, "reason": reason, **kw}  # noqa: E731
    connections = [link(a, b, "screw", f"{len(s)}x {s[0].size} {s[0].head} screws clamp {a} to {b}") for (a, b), s in links.items()]
    connections += [link(i, host, "press_fit", "heat-set insert melted into its boss in the print", interference_mm=0.15) for i, host, _, _ in inserts]
    seats = {"brg_ring": "ring", "brg_gear_ring": "gear_ring", "brg_gear_bar": "gear_bar", "brg_bar": "bar"}
    for b, host in seats.items():
        connections.append(link(b, host, "press_fit", "outer race pressed in its seat and turning with the weapon, shoulder on the relief side", interference_mm=0.05))
        connections.append(link(b, "shaft", "shaft", "inner race slides on the still shaft and is clamped axially between the spacer tubes"))
    for s in housing.spacers():
        connections.append(link(s, "shaft", "shaft", "tube on the shaft, clamped by the two M3 end screws: axial shoulder for the bearing beside it"))
    connections += [
        link("shaft", "body", "press_fit", "shaft end pushed in the left arm and clamped by its axial M3 screw, carries half the weapon load", interference_mm=0.05),
        link("shaft", "arm_r", "press_fit", "shaft end pushed in the right arm and clamped by its axial M3 screw, carries half the weapon load", interference_mm=0.05),
        link("housing", "shaft", "shaft", "sliding bore in the bridge: middle support of the shaft against the gear separating force"),
        link("motor_shaft", "motor_bell", "press_fit", "the motor's own shaft, pressed in its bell with a circlip below the base", interference_mm=0.05, mechanical_key=True),
        link("motor_shaft", "motor", "shaft", "the motor's own shaft in its two internal bearings, circlip at the base"),
        link("pinion", "motor_shaft", "press_fit", "pinion pressed on the flat of the motor shaft, down on the bell: the flat carries the torque",
             interference_mm=0.05, mechanical_key=True),
        link("battery", "body", "velcro", "the pack lies on a velcro strip on the box floor, foam above and the end plate beside it stop it sliding"),
        link("weapon_esc", "body", "tape", "ESC on foam tape on the front wall of the box, no load but its own weight"),
        link("rx", "body", "tape", "receiver on foam tape above the battery, no load but its own weight"),
    ]
    wire = lambda i, a, b, awg, kind, **kw: {"id": i, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": 10, **kw}  # noqa: E731
    spec = {
        "name": "gyronino", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "walker",
        "locomotion_note": "Inferred from the photos (no wheels, no other actuator): the motor turns ring and bar in opposite senses through "
                           "one bevel pinion; speed changes and gyro torque rock the body over its feet.",
        "proven_design": {"robot": "GYROniNO", "source": "Antweight World Series 72, 74 and 76 photos in reference/"},
        "reference_copy": {"robot": "GYROniNO", "source": "Antweight World Series 72, 74 and 76 photos in reference/"},
        "weapon_lock": {"type": "external_pin", "note": "pit pin through the right arm window between two ring spokes; the gears then hold the bar too"},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "parts": parts, "fasteners": fasteners, "connections": connections,
        "gears": [{"a": "pinion", "b": g, "teeth_a": P.Z_PINION, "teeth_b": P.Z_GEAR, "module": P.MODULE} for g in ("gear_ring", "gear_bar")],
        "wires": [wire("w_bat_sw", "battery.xt30", "switch.in", 22, "power"), wire("w_sw_esc", "switch.out", "weapon_esc.bat", 22, "power"),
                  wire("w_sw_rx", "switch.out", "rx.bat", 26, "power"), wire("w_sig", "rx.wpn", "weapon_esc.rx", 28, "signal"),
                  wire("w_motor", "weapon_esc.motor", "motor.phases", 22, "motor",
                       rotor_ok="the last mm are the motor's own leads: they leave its base 1.75 mm under the bell, as on every BE1806")],
        "reference": [{"image": f"reference/gyronino.aws{n}.webp", "mask": f"reference/gyronino.aws{n}_mask.png", "view": "iso", "approximate": True}
                      for n in (72, 74, 76)],
    }
    (HERE / name).write_text(json.dumps(spec, indent=1) + "\n")
    print(name, len(parts), "parts", len(fasteners), "screws")


if __name__ == "__main__":
    write("spec.json", False)
    write("spec_aws72.json", True)
