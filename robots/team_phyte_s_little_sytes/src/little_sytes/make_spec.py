"""Writes spec.json from the masters in params.py and serves the printed parts to it."""

import json
from functools import lru_cache
from pathlib import Path

from build123d import Cylinder, Plane, mirror

from robot.cad.holes import hole

from . import chassis as ch, params as P, wedge as we, wheel as wh

FOLDER = Path(__file__).resolve().parents[2]
SLUG = FOLDER.name
SIDES = {"r": 1, "l": -1}

FRONT = {"fastener": "M2x5", "head": "button", "grip": P.PLATE_T + ch.SEAT_GAP}
SW_SCREW = {"fastener": "M2x6", "head": "button", "into": "tapped"}
STRAP = {"fastener": "M2x8", "head": "button", "into": "tapped", "grip": ch.STRAP_T}


def _screw_at(side):
    (x, y, z), d = ch.boss_frame()
    return (SIDES[side] * x, y, z), d


def _threaded(part, at, d, into, fastener, head, grip):
    """The hole on the thread side, starting at the joint face. The bore runs right through, one diameter all the way: no
    blind corner to crack from, and swarf or molten plastic can leave."""
    joint = tuple(a + grip * v for a, v in zip(at, d))
    part, rec = hole(part, joint, d, side="thread", fastener=fastener, head=head, into=into)
    bore = rec.hole["insert_d" if into == "insert" else "tap_d"] / 2
    return part - Plane(origin=joint, z_dir=d).location * Cylinder(bore, ch.FAR, align=ch.UP)


@lru_cache
def _screwed():
    """Wedge and chassis with their screw holes cut, plus the fastener records."""
    w, c = we.wedge(), ch.chassis()
    recs = {}
    for side in SIDES:
        at, d = _screw_at(side)
        w, recs[side] = hole(w, at, d, into="insert", **FRONT)
        c = _threaded(c, at, d, "insert", **FRONT)
    for name, at in we.switch_screws().items():
        w, recs[name] = hole(w, at, (0, 0, -1), grip=we.SW_EAR_T, **SW_SCREW)
    sr = ch.strap()
    for side, s in SIDES.items():
        x, y, z = ch.strap_screw()
        cut, recs[f"strap_{side}"] = hole(sr, (s * x, y, z), (0, 0, -1), **STRAP)
        sr = cut if s > 0 else sr
        c = _threaded(c, (s * x, y, z), (0, 0, -1), **STRAP)
    return {"wedge": we.PRINT_POSE.inverse() * w, "chassis": c, "strap_r": sr, "strap_l": mirror(sr, Plane.YZ)}, recs


def build(part):
    return {"tyre": wh.tyre, "hub": wh.hub}[part]() if part in ("tyre", "hub") else _screwed()[0][part]


def _printed(id_, kind, part, material, color, orient, **kw):
    return {"id": id_, "kind": kind, "material": material, "process": "fdm", "print_orientation": orient,
            "shape": {"type": "model", "file": "src/build.py", "params": {"part": part}}, "color": color,
            "at": kw.pop("at", [0, 0, 0]), "rot": kw.pop("rot", [0, 0, 0]), **kw}


def _bought(id_, kind, catalog, at, rot=(0, 0, 0), **kw):
    return {"id": id_, "kind": kind, "catalog": catalog, "at": [round(v, 3) for v in at], "rot": list(rot), **kw}


def _parts(recs):
    out = [
        _printed("chassis", "structure", "chassis", "petg", "#1f5a38", "+z", label="Green tub with side guards"),
        _printed("wedge", "wedge", "wedge", "abs", "#1c2422", "+z", label="Scoop wedge with V wall and switch deck",
                 at=list(we.PRINT_POSE.position), rot=list(we.PRINT_POSE.orientation)),
    ]
    for side, s in SIDES.items():
        turn = [0, 0, 0 if s > 0 else 180]
        out += [
            _bought(f"motor_{side}", "motor", "bbb_n10_1000rpm", (s * P.MOTOR_X, 0, P.AXLE_Z), turn, exposed=True,
                    exposed_reason="The real robot's bay is open over the gearmotors (photos aws74, aws76, aws77): brass gears "
                                   "and cans are visible from above, level with the wall that shields them from the front"),
            _printed(f"hub_{side}", "other", "hub", "pla", "#17181a", "+x", parent=f"tyre_{side}"),
            _printed(f"tyre_{side}", "wheel", "tyre", "tpu", "#3a3c40", "+x", at=[P.WHEEL_X - P.MOTOR_X, 0, 0], parent=f"motor_{side}"),
            _printed(f"strap_{side}", "other", f"strap_{side}", "petg", "#1f5a38", "+z", label="Motor strap"),
            _bought(f"insert_{side}", "insert", "heatset_m2", _insert_at(side), [round(P.SLOPE, 3) * -1, 0, 0], retained="press_fit"),
        ]
    out += [
        _bought("battery", "battery", "lipo_2s_180", (0, ch.BAT_Y, P.FLOOR_Z + ch.BAT[2] / 2), retained="velcro"),
        _bought("esc", "esc", "bbb_malenki_nano", (0, ch.ESC_Y, P.FLOOR_Z + ch.ESC[2] / 2), retained="tape"),
        _bought("switch", "switch", "switch_bbb_ant_rvrn2", we.switch_at(), retained="screws", tool_free=True, marked=True, off_dir=[1, 0, 0],
                label="ON / OFF"),
    ]
    return out


INSERT_L = 3.0
CLUSTER, MASS_LIMIT, FOOTPRINT = 2, 150.0, 150.0
WIRE_DROP, WIRE_IN = 1.8, 10.0  # motor wires: below the battery top, distance from the middle where they pass the skirt
SLACK, POWER_AWG, MOTOR_AWG = 8, 24, 28
PRESS_FIT, D_FLAT_DEPTH = 0.1, 0.6


def _insert_at(side):
    at, d = _screw_at(side)
    s = FRONT["grip"] + INSERT_L / 2
    return [a + s * b for a, b in zip(at, d)]


def spec():
    recs = _screwed()[1]
    fasteners = [recs[s].to_spec(f"screw_{s}", through=["wedge"], threads_into=f"insert_{s}", tool="hex1.3", removable=True,
                                 reason="Pan head sits on the wedge face, as on the real robot") for s in SIDES]
    fasteners += [recs[n].to_spec(f"screw_{n}", through=["switch"], threads_into="wedge", tool="hex1.3", removable=True,
                                  reason="Clamps the switch ear down onto its boss in the deck") for n in we.switch_screws()]
    fasteners += [recs[f"strap_{s}"].to_spec(f"screw_strap_{s}", through=[f"strap_{s}"], threads_into="chassis", tool="hex1.3",
                                             removable=True, reason="Closes the motor strap; the other end is hooked in the rear wall")
                  for s in SIDES]
    con = [
        ("wedge", "chassis", "interlock", "Two rear tabs slide under the side-guard lugs and carry lift loads; the two front "
                                          "screws stop the wedge sliding back out"),
        ("battery", "chassis", "velcro", "Velcro strap holds the pack in its printed fence; the fence takes side loads in a hit"),
        ("esc", "chassis", "tape", "2.3 g board on foam tape inside a printed fence that takes the side loads in a hit"),
        ("switch", "wedge", "screw", "Two M2 screws through the switch ears into bosses under the deck"),
    ]
    con = [dict(zip(("a", "b", "method", "reason"), c)) for c in con]
    overlap = []
    for s in SIDES:
        con += [
            {"a": f"motor_{s}", "b": "chassis", "method": "interlock",
             "reason": "Gearmotor sits in two printed U cradles between end stops; the screwed strap closes them and the walls take drive torque"},
            {"a": f"strap_{s}", "b": "chassis", "method": "screw",
             "reason": "Strap clamps the motor can: its tongue hooks into the rear wall slot and one M2 screw pulls the front end down"},
            {"a": f"motor_{s}", "b": f"hub_{s}", "method": "press_fit", "interference_mm": PRESS_FIT, "mechanical_key": True,
             "reason": "Printed D bore on the gearmotor's 3 mm D shaft: the flat carries torque, the interference holds it axially"},
            {"a": f"hub_{s}", "b": f"tyre_{s}", "method": "press_fit", "interference_mm": PRESS_FIT, "mechanical_key": True,
             "reason": "TPU tyre stretched over the printed hub rim; grip and the rim shoulders carry the drive torque"},
        ]
        overlap.append({"a": f"motor_{s}", "b": f"hub_{s}", "max_depth_mm": D_FLAT_DEPTH,
                        "reason": "The catalogue shaft is modelled round; the real shaft has a D flat that the hub's flat keys onto"})
    def lane(side):
        """Motor wire: beside the battery, inwards under the skirt, then low behind the rear wall and up to
        the terminals, hidden from above and behind."""
        s, z = SIDES[side], ch.BAT_TOP - WIRE_DROP
        y = P.DECK_REAR + P.SKIRT_T / 2
        return [[s * (ch.BAT[0] / 2 + ch.FENCE_T + 1), y + WIRE_DROP, z], [s * WIRE_IN, y, z],
                [s * WIRE_IN, 0, P.AXLE_Z - ch.MOTOR_HALF_Z]]

    wire = lambda i, a, b, kind, awg, via: {"id": i, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": SLACK, "via": via}  # noqa: E731
    wires = [
        wire("w_bat_sw", "battery.xt30", "switch.in", "power", POWER_AWG, []),
        wire("w_sw_esc", "switch.out", "esc.bat", "power", POWER_AWG, []),
        wire("w_ml", "esc.m2", "motor_l.terminals", "motor", MOTOR_AWG, lane("l")),
        wire("w_mr", "esc.m1", "motor_r.terminals", "motor", MOTOR_AWG, lane("r")),
    ]
    photo = lambda n: {"image": f"reference/{SLUG}.{n}.webp", "mask": f"reference/{SLUG}.{n}_mask.png", "view": "iso",  # noqa: E731
                       "approximate": True}
    return {
        "name": "Team Phyte's Little Sytes", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "cluster": CLUSTER,
        "generator": "src/build.py",  "reference": [photo(n) for n in ("aws74", "aws76", "aws77")],
        "parts": _parts(recs), "fasteners": fasteners, "wires": wires, "connections": con, "allow_overlap": overlap,
        "electronics": {"failsafe": True, "weapon_remote_disable": False, "radio": "2.4 GHz (Malenki-Nano built in)", "cells": 2},
        "claims": [{"id": "c_mass", "text": "75 g or less per robot (two robots share 150 g)", "metric": "mass_total_g", "op": "<=",
                    "value": MASS_LIMIT / CLUSTER},
                   {"id": "c_fit", "text": "Fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": FOOTPRINT}],
    }


def main():
    (FOLDER / "spec.json").write_text(json.dumps(spec(), indent=1) + "\n")
