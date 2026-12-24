"""Write robots/speed_demon/spec.json from src/speed_demon/params.py. Run from the repo root: python3 robots/speed_demon/make_spec.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from speed_demon import params as P  # noqa: E402
from speed_demon import parts as G  # noqa: E402

O = [0.0, 0.0, 0.0]
WHITE, CLEAR, GREEN, FOIL, OLIVE, BLACK, LIME, PALE = "#eceee8", "#bfe8cf", "#2f8f5b", "#cfd0da", "#5f8f3a", "#1c1d20", "#b7d94c", "#d5dfda"
PLASTIC = "abs"
SIDES = (("r", 1), ("l", -1))
parts, fasteners, connections, overlaps, wires = [], [], [], [], []


def r4(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, label, color, material=PLASTIC, process="fdm", model=None, at=O, rot=O, up=None, **kw):
    if process == "fdm":
        kw["print_orientation"] = up
    parts.append({"id": pid, "kind": kind, "material": material, "process": process, "at": r4(at), "rot": r4(rot), "color": color, "label": label,
                  "shape": {"type": "model", "file": "src/build_speed_demon.py", "params": {"part": model or pid}}, **kw})


def bought(pid, kind, cid, at, rot=O, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r4(at), "rot": r4(rot), **kw})


def connect(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


HEADS = {"button": ("button", "ISO 7380-1", P.BTN_D, P.BTN_H), "csk": ("countersunk", "ISO 14581", P.CSK_D, P.CSK_H)}


def screw(sid, at, d, through, host, grip, length=P.SCREW_L, head="button", **kw):
    """M2 screw with its heat-set insert, whose open end lies `grip` behind the head's seat."""
    name, std, dk, k = HEADS[head]
    ins = sid.replace("scr", "ins")
    centre = [a + c * (grip + P.INSERT_L / 2) for a, c in zip(at, d)]
    rot = [0, 90, 0] if abs(d[0]) > 0.5 else [math.degrees(math.atan2(d[1], -d[2])), 0, 0]
    bought(ins, "insert", "heatset_m2", centre, rot, retained="press_fit", label=f"M2 heat-set insert in {host}")
    connect(ins, host, "press_fit", "M2 brass heat-set insert melted into its printed boss; the knurl keys it against pull-out", interference_mm=0.1)
    overlaps.append({"a": ins, "b": host, "max_depth_mm": 0.15, "reason": "heat-set OD 3.2 melted into the 3.0 mm printed bore"})
    hole = {"d": 2.0, "clearance_d": P.M2_CLEAR, "into": "through", "side": "head", "length": float(length), "head": head,
            "head_std": std, "head_dk": dk, "head_k": k, "grip": round(grip, 3)}
    if head == "csk":
        hole.update(csk_angle=90.0, csk_d=P.CSK_SEAT_D, csk_depth=P.CSK_H, sink=0.0)
    fasteners.append({"id": sid, "designation": f"M2x{length}", "material": "steel", "at": r4(at), "dir": r4(d), "through": through,
                      "threads_into": ins, "tool": "hex1.3", "removable": True, "head": name, "hole": hole, **kw})


# ------------------------------------------------------------------------------------------------ body
made("tub", "structure", "white printed box with the blocks that carry the side guards", WHITE, up="+z")
made("cover", "armor", "clear sheet, lip folded down at the front, window over the power link", PALE, "pc", "sheet_bent", serviceable=True)
made("face_plate", "wedge", "clear sloped front sheet", PALE, "pc", "laser", at=G.FACE_AT, rot=G.FACE_ROT)
made("face_film", "plate", "printed silver film with the demon face, clamped under the three face screws", FOIL, "pc", "laser", at=G.FACE_AT, rot=G.FACE_ROT)
made("cover_film", "plate", "printed green film, clamped under the six cover screws", GREEN, "pc", "laser")
for i, at in enumerate(G.face_screws()):
    screw(f"scr_face{i}", at, G.FACE_IN, ["face_film", "face_plate"], "tub", P.FACE_T)
for pid, host, label, color in (("face_ink", "face_film", "black print of the demon face", BLACK), ("face_iris", "face_film", "irises of the demon face", LIME),
                                ("cover_ink", "cover_film", "black tiger stripes", BLACK)):
    where = {"at": G.FACE_AT, "rot": G.FACE_ROT} if host == "face_film" else {}
    made(pid, "other", label, color, "tape", "laser", **where, retained="adhesive", solids=len(G.PARTS[pid]().solids()),
         solids_reason="separate printed areas of one film")
    connect(pid, host, "tape", "ink layer printed on the film over its whole face; decoration, carries no load")
for s, sx in SIDES:
    made(f"guard_{s}", "armor", "clear side guard over both wheels", CLEAR, "pc", "laser")
    for i, (y, z) in enumerate(G.guard_screws()):
        screw(f"scr_guard_{s}{i}", [sx * P.GUARD_X, y, z], [-sx, 0, 0], [f"guard_{s}"], "tub", P.GUARD_T + P.FIT)
    for i, (x, y) in enumerate(P.COVER_SCREWS):
        screw(f"scr_cover_{s}{i}", [sx * x, y, P.BODY_TOP + P.FILM_T], G.DOWN, ["cover_film", "cover"], "tub", P.COVER_T + P.FILM_T)

# ------------------------------------------------------------------------------------------------ drive
for e, y in P.WHEEL_Y.items():
    for s, sx in SIDES:
        k = e + s
        m, h, w = f"motor_{k}", f"hub_{k}", f"wheel_{k}"
        bought(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, y, P.AXLE_Z], [0, 0, 0 if sx > 0 else 180], rotates_with="fixed")
        connect(m, "tub", "screw", "two M1.6 screws through the box wall into the taps of the gearbox face, the usual face mount of a micro metal gearmotor")
        for i, v in enumerate((1, -1)):
            fasteners.append({
                "id": f"scr_motor_{k}{i}", "designation": "M1.6x4", "material": "steel", "at": r4([sx * P.BODY_X, y + v * P.FACE_SCREW, P.AXLE_Z]),
                "dir": [-float(sx), 0.0, 0.0], "through": ["tub"], "threads_into": m, "tool": "hex0.9", "removable": True, "head": "countersunk",
                "access_before": [h, w, f"guard_{s}"], "reason": "face mount: the screws clamp the gearbox face to the box wall",
                "hole": {"d": 1.6, "length": 4.0, "head": "csk", "head_std": "ISO 14581", "head_dk": 3.0, "head_k": 0.96, "clearance_d": P.M16_CLEAR,
                         "into": "tapped", "side": "both", "csk_angle": 90.0, "csk_d": P.M16_CSK_D, "csk_depth": P.M16_CSK_DEPTH, "sink": 0.0,
                         "grip": P.WALL, "tap_d": 1.25, "thread_depth": 2.9}})
        at = [sx * P.WHEEL_X, y, P.AXLE_Z]
        made(h, "pulley", "white printed hub, blind D bore", WHITE, "petg", model=f"hub_{s}", at=at, up="-x" if sx > 0 else "+x", solid_fraction=1.0,
             rotates_with=h, joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4(at), "min": 0, "max": 360, "default": 0})
        made(w, "wheel", "three olive O-rings bonded side by side", OLIVE, "rubber", "molded", "tyre", tyre_of=h, parent=h, rotates_with=h)
        connect(h, m, "press_fit", "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
        connect(w, h, "press_fit", "O-rings stretched over the hub rim and bonded with contact glue", interference_mm=0.2, mechanical_key=True)
        overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                         "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})

# ------------------------------------------------------------------------------------------------ electronics
made("cradle", "structure", "printed cover over battery and receiver with the socket of the power link", WHITE, "petg", up="-z", solid_fraction=1.0)
for i, (x, y) in enumerate(G.posts()):
    screw(f"scr_cradle{i}", [x, y, P.BELLY], G.UP, ["tub"], "cradle", P.FLOOR_T + P.CR_FOOT, head="csk")
bought("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAY_Y, P.FLOOR_Z + P.BAT[2] / 2], retained="pocket",
       retained_reason="cradle walls on four sides and its deck above, floor below")
connect("battery", "cradle", "interlock", "pocket walls locate it in X and Y, the deck 0.15 mm above stops it lifting", mechanical_key=True)
connect("battery", "tub", "interlock", "lies flat on the floor, which carries its weight and every landing load", mechanical_key=True)
bought("rx_esc", "esc", P.RX_ID, [P.RX_X, P.BAY_Y, P.FLOOR_Z + P.RX[2] / 2], retained="adhesive")
connect("rx_esc", "tub", "glue", "receiver and speed controller bonded to the floor with silicone, two cradle ribs 0.15 mm above it")
bought("link", "switch", P.LINK_ID, [0, P.LINK_Y, P.LINK_BOTTOM + P.LINK_HALF], [0, 0, -90], tool_free=True, marked=True, off_dir=[0, 0, 1],
       retained="press_fit", label="red removable power link: pull to switch off")
connect("link", "cradle", "press_fit", "socket half pushed into the chimney and sealed with hot glue; only the plug half pulls out", interference_mm=0.05)


def wire(wid, a, b, kind, awg, **kw):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **kw})


wire("w_bat_link", "battery.xt30", "link.in", "power", 22)
wire("w_link_rx", "link.out", "rx_esc.bat", "power", 22)
for s, port in (("r", "m1"), ("l", "m2")):
    for e in P.WHEEL_Y:
        wire(f"w_{e}{s}", f"rx_esc.{port}", f"motor_{e}{s}.terminals", "motor", 26)

PHOTOS = {"speed_demon.aws.71": "front_left_iso", "speed_demon.aws72": "front_right_iso", "speed_demon.aws74": "front_right_iso"}
spec = {
    "name": "Speed Demon", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Speed Demon", "source": "AWS fan wiki photos AWS 71, AWS 72 and AWS 74"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "reference": [{"image": f"reference/{n}.webp", "mask": f"reference/{n}_mask.png", "view": v, "approximate": True} for n, v in PHOTOS.items()],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "teardown": [{"parts": [f"motor_{e}{s}"], "path": [[-sx * P.MOTOR_OUT, 0, 0]] + ([[0, -P.MOTOR_BACK, 0]] if e == "f" else []) + [[0, 0, 1]],
                  "reason": "slides inwards until its shaft is out of the wall, the front ones back from under the roof's step, then lifts out"}
                 for e in P.WHEEL_Y for s, sx in SIDES],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
