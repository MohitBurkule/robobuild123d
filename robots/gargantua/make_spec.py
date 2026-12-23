"""Writes robots/gargantua/spec.json from src/build_gargantua.py: `python3 robots/gargantua/make_spec.py`."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]

import build_gargantua as g  # noqa: E402

SOURCE = "AWS wiki photos aws65, aws66, aws67 (https://aws.fandom.com/wiki/Gargantua)"
BLACK, TEAL, STEEL = "#1f2226", "#3fa8b8", "#c9cdd3"


def model(part, **kw):
    return {"type": "model", "file": "src/build_gargantua.py", "params": {"part": part, **kw}}


def made(id, kind, material, process, label, shape=None, at=(0, 0, 0), **kw):
    if process == "fdm":
        kw.setdefault("print_orientation", "+z")
    return {"id": id, "kind": kind, "material": material, "process": process, "shape": shape or model(id),
            "at": list(at), "rot": [0, 0, 0], "label": label, **kw}


def bought(id, kind, catalog, at, rot=(0, 0, 0), **kw):
    return {"id": id, "kind": kind, "catalog": catalog, "at": [round(v, 4) for v in at], "rot": list(rot), **kw}


def spin(axis, pivot):
    return {"kind": "revolute", "axis": axis, "pivot": list(pivot), "min": 0, "max": 360, "default": 0}


PIVOT = (0, 0, g.RING_Z)
parts = [
    made("tub", "structure", "nylon", "fdm", "printed body and nose lobe, open below; printed top face down",
         color=BLACK, print_orientation="-z"),
    made("base_plate", "structure", "nylon", "fdm", "belly plate; clamps the gearmotors, closes the battery and ESC bays", color=BLACK),
    made("hatch", "structure", "nylon", "fdm", "raised hatch over the receiver, three screws", color=BLACK, print_orientation="-z"),
    made("ring", "weapon", "steel", "laser", "1.5 mm hardened steel ring: three spokes, one tooth, flat-sided counterweight window",
         color=STEEL, rotates_with="weapon", joint=spin([0, 0, 1], PIVOT),
         weapon={"kind": "ring", "spin_axis": [0, 0, 1], "teeth": 1, "cells": 2, "reduction": 1.0, "motor": "wm"}),
    made("shaft", "shaft", "steel", "turned", "turned spindle: 5 mm in the motor bell, 3 mm journal in the roof bearing, "
         "domed skid button that carries the nose", color=STEEL, parent="ring", rotates_with="weapon", shaft_of="wm"),
    made("bearing", "bearing", "steel", "bought", "MR63ZZ 3 x 6 x 2.5 bearing in the lobe roof", color=STEEL, stock="MR63ZZ"),
    bought("wm", "weapon_motor", "be1806_bbb", (0, 0, g.WM_Z), (0, 90, 0), retained="screws",
           exposed=True, exposed_reason="copy of the real robot: the outrunner bell faces down through the belly, covered by the steel ring hub bolted to it",
           solids=2, solids_reason="catalogue BE1806 model draws the phase-lead block apart from the can",
           retained_reason="stator base bolted to the lobe roof with 4 M2 screws on its 16 x 12 mm pattern"),
    bought("battery", "battery", "lipo_2s_350", (0, g.BAT_Y, g.BAT_Z), retained="velcro",
           retained_reason="velcro pad on the belly plate; ribs on all four sides and above, belly plate below"),
    bought("rx_esc", "esc", "malenki_nano", (0, g.RX_Y, g.RX_Z), retained="pocket",
           retained_reason="sits in the hatch opening on the motor shelf, hatch closes it from above"),
    bought("wesc", "esc", "bbb_brushless_esc_20a", g.WESC_AT, (90, 0, 90), retained="pocket",
           retained_reason="stands on edge between the side wall and two ribs, belly plate below, rib above"),
    bought("switch", "switch", "switch_slide_12x4", g.SW_AT, tool_free=True, marked=True, off_dir=[-1, 0, 0],
           label="POWER ON/OFF", retained="press_fit",
           retained_reason="pressed up from inside into a line-to-line pocket through the deck, slider in a finger recess"),
]
fasteners, connections = [], []


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


for side, sx in (("l", 1), ("r", -1)):
    c = (sx * g.WHEEL_X, g.AXLE_Y, g.AXLE_Z)
    parts += [
        bought(f"dm_{side}", "motor", "bbb_n20_600rpm", (sx * g.N20_X, g.AXLE_Y, g.AXLE_Z), (0, 0, 0 if sx > 0 else 180), retained="clamp",
               ratings={"stall_current_a": 1.6}, exposed=True,
               exposed_reason="only the 3 mm output shaft leaves the body, across a 0.6 mm gap into the blind boss of the wheel hub; can and gearbox are inside",
               retained_reason="clamped between the tub shelf above and the screwed belly plate below, ribs fore and aft"),
        made(f"wheel_{side}", "wheel", "tpu", "fdm", "grooved TPU tyre", model("tyre"), c, color=TEAL, tyre_of=f"hub_{side}",
             print_orientation="+x"),
        made(f"hub_{side}", "other", "nylon", "fdm", "printed hub, D bore, five lightening holes",
             model("hub", **({} if sx > 0 else {"mirror": True})), c, color=BLACK,
             print_orientation="+x" if sx > 0 else "-x", parent=None),
    ]
    join(f"dm_{side}", "tub", "interlock", "N20 gearbox and can sit between the shelf, partition and rear ribs of the tub, which take the drive torque")
    join(f"dm_{side}", "base_plate", "interlock", "belly plate, held by four M2 screws, clamps the N20 up against the tub shelf")
    join(f"wheel_{side}", f"hub_{side}", "press_fit", "TPU tyre stretched over the printed hub rim, 0.1 mm interference grips it all round", interference_mm=0.1)
    join(f"hub_{side}", f"dm_{side}", "press_fit", "hub D-bore pressed on the 3 mm N20 D-shaft; the flat carries the torque, 0.1 mm interference holds it axially", interference_mm=0.1)

for i, rec, _, through, into in g.fasteners():
    fasteners.append(rec.to_spec(i, through=through, threads_into=into, tool="hex1.3" , removable=True, material="steel"))
    if into.startswith("ins_"):
        up = -1 if rec.dir[2] > 0 else 1
        face = g.Z_TOP if up > 0 else g.Z_FLOOR
        parts.append(bought(into, "insert", "heatset_m2", (rec.at[0], rec.at[1], face - up * g.INSERT_L / 2)))
        join(into, "tub", "press_fit", "heat-set brass insert melted into the printed boss; the knurl keys it against pull and twist", interference_mm=0.1)

join("ring", "wm", "screw", "ring hub bolted flat to the motor bell face with four M2 screws; they carry the weapon torque")
join("shaft", "wm", "press_fit", "5 mm spindle pressed through the motor bell's shaft bore, turns with the bell; its skid flange seats on the bell collar", interference_mm=0.02)
join("shaft", "bearing", "shaft", "3 mm journal of the spindle runs in the roof bearing bore and holds the bell square in a side hit")
join("bearing", "tub", "press_fit", "bearing pressed into its seat in the lobe roof ; the spindle shoulder below stops it dropping out", interference_mm=0.02)
join("battery", "base_plate", "velcro", "velcro pad on the belly plate; the tub ribs stop the pack sideways and upwards")
join("rx_esc", "tub", "interlock", "board drops into the hatch opening on the shelf; the screwed hatch closes it from above")
join("wesc", "tub", "interlock", "board on edge between side wall, ribs and end stops; the belly plate closes the bay")
join("switch", "tub", "press_fit", "switch body pressed line-to-line into its printed pocket under the roof", interference_mm=0.05)


def wire(id, a, b, kind, awg, slack=10, **kw):
    return {"id": id, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": slack, **kw}


# the receiver's supply lead lies along the outer side of the bay, so the right motor's lead has the gap beside the receiver
SUPPLY_LANE = [[round(-g.OPEN_X / 2 - g.RX_NOTCH[0], 2), round(y, 2), round(g.Z_ROOF - 1.6, 2)] for y in (g.PART_Y, g.AXLE_Y - g.SHELF_REAR / 2)]


spec = {
    "name": "gargantua", "profile": "aws2025", "robot_type": "horizontal_spinner", "locomotion": "roller",
    "can_run_inverted": True,
    "reference_copy": {"robot": "Gargantua", "source": SOURCE},
    "proven_design": {"robot": "Gargantua", "source": SOURCE},
    "weapon_lock": {"type": "removable_pin", "holes": ["ring", "tub"],
                    "note": "2 mm pit pin down through the lobe deck, the ring window beside the tooth spoke and the belly plate"},
    "parts": [{k: v for k, v in p.items() if v is not None} for p in parts], "fasteners": fasteners,
    "wires": [
        wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22), wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22, via=SUPPLY_LANE),
        wire("w_m1", "rx_esc.m1", "dm_l.terminals", "motor", 26), wire("w_m2", "rx_esc.m2", "dm_r.terminals", "motor", 26),
        wire("w_sw_wesc", "switch.out", "wesc.bat", "power", 20), wire("w_wesc_sig", "rx_esc.wpn", "wesc.rx", "signal", 28),
        wire("w_wesc_wm", "wesc.motor", "wm.phases", "motor", 22, 15)],
    "connections": connections,
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "reference": [{"image": "reference/gargantua.aws67.webp", "mask": "reference/gargantua.aws67_mask.png", "view": "iso", "approximate": True}],
}
(HERE / "spec.json").write_text(json.dumps(spec, indent=1) + "\n")
