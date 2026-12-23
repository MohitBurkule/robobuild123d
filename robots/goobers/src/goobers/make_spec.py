"""Writes spec.json from the masters in params.py and serves the made parts to it."""

import json
from functools import lru_cache
from pathlib import Path

from build123d import Axis, Cylinder, Plane, fillet

from robot.cad.holes import hole, hole_tool

from . import lid as ld
from . import params as P
from . import tub as tb
from . import wheel as wh
from .base import UP

FOLDER = Path(__file__).resolve().parents[2]
SLUG = FOLDER.name
SIDES = {"r": 1, "l": -1}
RED, GREEN, TYRE, WHITE, BLACK = "#d8283a", "#14553a", "#8c4238", "#f4f6f8", "#1c1c1e"

DECK = {"fastener": "M2x8", "head": "button", "into": "insert", "grip": P.DECK_Z - P.RIM_Z}
TOE_SEAT = tb.TOE_POST_Z - tb.TOE_GRIP
TOE = {"fastener": "M2x5", "head": "button", "into": "insert", "grip": tb.TOE_POST_Z - P.CLEAR, "cbore": TOE_SEAT - P.CLEAR}
INSERT_L = 3.0
CLUSTER, MASS_LIMIT, FOOTPRINT = 2, 150.0, 150.0
SLACK, POWER_AWG, MOTOR_AWG = 8, 24, 28
PRESS_FIT, D_FLAT_DEPTH = 0.1, 0.6


def _deck_at(side):
    return (SIDES[side] * P.SCREW_X, P.SCREW_Y, P.DECK_Z), (0, 0, -1)


def _toe_at(side):
    return (SIDES[side] * P.TOE_SCREW_X, P.TOE_SCREW_Y, P.CLEAR), (0, 0, 1)


def _joint(head_part, thread_part, at, d, **kw):
    """Clearance hole in one part, insert bore in the other, starting where the two meet."""
    _, rec = hole_tool(at, d, **kw)
    head_part, _ = hole(head_part, at, d, side="head", **kw)
    joint = tuple(a + kw["grip"] * v for a, v in zip(at, d))
    bore = Cylinder(rec.hole["insert_d"] / 2, rec.hole["insert_depth"] + P.FILLET, align=UP)
    bore = fillet(bore.edges().group_by(Axis.Z)[-1], P.FILLET)  # round bottom: no notch for a crack to start from
    thread_part -= Plane(origin=joint, z_dir=d).location * bore
    return head_part, thread_part, rec


@lru_cache
def _screwed():
    """Tub and lid with their screw holes cut, plus the fastener records."""
    tub, lid = tb.tub(), ld.lid()
    recs = {}
    for side in SIDES:
        at, d = _deck_at(side)
        lid, tub, recs[f"deck_{side}"] = _joint(lid, tub, at, d, **DECK)
        at, d = _toe_at(side)
        tub, lid, recs[f"toe_{side}"] = _joint(tub, lid, at, d, **TOE)
    return {"tub": tub, "lid": lid}, recs


def build(part):
    simple = {"tyre": wh.tyre, "hub": wh.hub, "label": ld.label, "label_text": ld.label_text}
    return simple[part]() if part in simple else _screwed()[0][part]


def _printed(id_, kind, part, material, color, orient="+z", **kw):
    return {"id": id_, "kind": kind, "material": material, "process": "fdm", "print_orientation": orient,
            "shape": {"type": "model", "file": "src/build.py", "params": {"part": part}}, "color": color,
            "at": kw.pop("at", [0, 0, 0]), "rot": kw.pop("rot", [0, 0, 0]), **kw}


def _sticker(id_, color, label, **kw):
    part = _printed(id_, "other", id_, "tape", color, retained="adhesive", label=label, **kw)
    part["process"] = "laser"
    part["volume_mm3"] = round(build(id_).volume, 1)
    return part


def _bought(id_, kind, catalog, at, rot=(0, 0, 0), **kw):
    return {"id": id_, "kind": kind, "catalog": catalog, "at": [round(v, 3) for v in at], "rot": list(rot), **kw}


def _insert(name, at, d, grip):
    s = grip + INSERT_L / 2
    return _bought(f"insert_{name}", "insert", "heatset_m2", [a + s * b for a, b in zip(at, d)], retained="press_fit")


def _parts():
    out = [
        _printed("tub", "structure", "tub", "petg", RED, label="Red tub with front band and rims"),
        _printed("lid", "structure", "lid", "petg", RED, label="Red ribbed lid with deck and pads"),
        _sticker("label", WHITE, "White name label"),
        _sticker("label_text", BLACK, "Name printed on the label", solids=len(P.TEXT), solids_reason="separate printed letters of one sticker"),
    ]
    for side, s in SIDES.items():
        out += [
            _bought(f"motor_{side}", "motor", "bbb_n10_1000rpm", (s * P.MOTOR_X, 0, P.AXLE_Z), [90, 0, 0 if s > 0 else 180], exposed=True,
                    exposed_reason="Only the output shaft leaves the tub, through its slot and straight into the wheel hub, as on the real robot"),
            _printed(f"tyre_{side}", "wheel", "tyre", "tpu", TYRE, "+x", at=[round(P.WHEEL_X - P.MOTOR_X, 3), 0, 0], parent=f"motor_{side}"),
            _printed(f"hub_{side}", "other", "hub", "pla", GREEN, "+x", parent=f"tyre_{side}"),
            _insert(f"deck_{side}", *_deck_at(side), DECK["grip"]),
            _insert(f"toe_{side}", *_toe_at(side), TOE["grip"]),
        ]
    return out + [
        _bought("battery", "battery", "lipo_2s_180", (0, tb.BAT_Y, P.FLOOR_Z + tb.BAT[2] / 2), retained="velcro"),
        _bought("esc", "esc", "bbb_malenki_nano", (0, tb.ESC_Y, P.FLOOR_Z + tb.ESC[2] / 2), retained="tape"),
        _bought("switch", "switch", "switch_slide_12x4", (P.SWITCH_X, P.SWITCH_Y, ld.SWITCH_TOP - P.SWITCH[2] / 2), retained="adhesive",
                tool_free=True, marked=True, off_dir=[1, 0, 0], label="ON / OFF"),
    ]


def _connections():
    con = [
        ("battery", "tub", "velcro", "Velcro holds the pack in its printed fence; the fence takes side loads and feet under the lid stop it lifting"),
        ("esc", "tub", "tape", "2.3 g board on foam tape inside a printed fence that takes the side loads in a hit"),
        ("label", "lid", "tape", "paper sticker on the deck, as in the photos; decoration, carries no load"),
        ("label_text", "label", "tape", "ink of the paper sticker; decoration, carries no load"),
        ("switch", "lid", "glue", "0.5 g slide switch bonded in a close printed pocket in the deck, as the glued switch in the photos"),
    ]
    con = [dict(zip(("a", "b", "method", "reason"), c)) for c in con]
    overlap = []
    for s in SIDES:
        con += [
            {"a": f"motor_{s}", "b": "tub", "method": "interlock",
             "reason": "Gearmotor drops into two printed U ribs between the tub wall and an end stop; a peg under the lid keeps it down"},
            {"a": f"motor_{s}", "b": f"hub_{s}", "method": "press_fit", "interference_mm": PRESS_FIT, "mechanical_key": True,
             "reason": "Printed D bore on the gearmotor's 3 mm D shaft: the flat carries torque, the interference holds it axially"},
            {"a": f"hub_{s}", "b": f"tyre_{s}", "method": "press_fit", "interference_mm": PRESS_FIT, "mechanical_key": True,
             "reason": "TPU tyre stretched over the printed hub rim; grip on the full 8.6 mm width carries the drive torque"},
        ]
        overlap.append({"a": f"motor_{s}", "b": f"hub_{s}", "max_depth_mm": D_FLAT_DEPTH,
                        "reason": "The catalogue shaft is modelled round; the real shaft has a D flat that the hub's flat keys onto"})
    return con, overlap


def _wires():
    def wire(i, a, b, kind, awg):
        return {"id": i, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": SLACK, "via": []}
    return [
        wire("w_bat_sw", "battery.xt30", "switch.in", "power", POWER_AWG),
        wire("w_sw_esc", "switch.out", "esc.bat", "power", POWER_AWG),
        wire("w_ml", "esc.m2", "motor_l.terminals", "motor", MOTOR_AWG),
        wire("w_mr", "esc.m1", "motor_r.terminals", "motor", MOTOR_AWG),
    ]


def spec():
    recs = _screwed()[1]
    why = {"deck": "Button head sits on the deck, as on the real robot", "toe": "Hidden screw from below: the photos show no screws at the lid's front"}
    fasteners = []
    for name, rec in recs.items():
        head, thread = ("lid", "tub") if name.startswith("deck") else ("tub", "lid")
        fasteners.append(rec.to_spec(f"screw_{name}", through=[head], threads_into=f"insert_{name}", tool="hex1.3", removable=True,
                                     reason=why[name.split("_")[0]]))
    connections, overlap = _connections()
    photos = [{"image": f"reference/{SLUG}.{n}.webp", "mask": f"reference/{SLUG}.{n}_mask.png", "view": "iso", "approximate": True}
              for n in ("aws71", "aws72")]
    return {
        "name": "Goobers", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "cluster": CLUSTER, "generator": "src/build.py",
        "reference_copy": {"robot": "Goobers", "source": "https://aws.fandom.com/wiki/Goobers, photos AWS 71 and AWS 72"},
        "reference": photos, "parts": _parts(), "fasteners": fasteners, "wires": _wires(), "connections": connections,
        "allow_overlap": overlap,
        "electronics": {"failsafe": True, "weapon_remote_disable": False, "radio": "2.4 GHz (Malenki-Nano built in)", "cells": 2},
        "claims": [{"id": "c_mass", "text": "75 g or less per robot (two robots share 150 g)", "metric": "mass_total_g", "op": "<=",
                    "value": MASS_LIMIT / CLUSTER},
                   {"id": "c_fit", "text": "Fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": FOOTPRINT}],
    }


def main():
    (FOLDER / "spec.json").write_text(json.dumps(spec(), indent=1) + "\n")
