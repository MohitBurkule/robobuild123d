"""Part list, joints, wiring and declarations: `python3 robots/iceberg/make_spec.py` writes spec.json."""

import json
import sys
from math import pi
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]

from iceberg import params as P  # noqa: E402
from iceberg import screws as S  # noqa: E402

MODEL = "src/build_iceberg.py"
CARBON, BLACK, CLEAR, BLUE, ORANGE, STEEL, RUBBER, BRONZE = "#1f2322", "#17191b", "#dfe8dc", "#3a2f9c", "#f4622a", "#a9adb2", "#5d6470", "#b9692a"
SIDES = dict(S.SIDES)
PRESS, CAST = 0.05, 0.2
PHOTOS = ("aws74", "aws76", "aws77")
LIMIT_G, LIMIT_MM = 150.0, 150.0
OPEN_ROTOR = "Open vertical spinner between two uprights, as on the real robot"
SHARP = {
    "frame": "Left square are screw floors and rib ends inside the box; both carbon plates close it and carry the bending",
    "guard": "Screw floors and the step under the plate edge, clamped between both plates",
    "clip": "Nut pockets, screw seats and the fork slot: the titanium fork bears on flat faces, the clip is swapped when hit",
    "pulley": "Groove and screw head seat of a turning sleeve, loaded in compression only",
    "pod": "Short ends at the barrel and under the foot, where the wedge runs flush into the round flange",
    "cup": "Step of the flange behind the steel disc, which carries the hit between its bolts",
}


def r4(vs):
    return [round(float(v), 4) for v in vs]


def made(pid, kind, material, process, color, label, **kw):
    return {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label,
            "shape": {"type": "model", "file": MODEL, "params": {"part": pid}}, **kw}


def printed(pid, kind, up, color, label, material="nylon", **kw):
    sharp = SHARP.get(pid.split("_")[0].rstrip("fr") if pid.startswith("pulley") else pid.split("_")[0])
    return made(pid, kind, material, "fdm", color, label, print_orientation=up, **({"sharp_corners_ok": sharp} if sharp else {}), **kw)


def bought(pid, kind, cat, at, rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "catalog": cat, "at": r4(at), "rot": list(rot), **kw}


def spin(pivot, **kw):
    return {"kind": "revolute", "axis": [1, 0, 0], "pivot": r4(pivot), "min": 0, "max": 360, "default": 0, **kw}


def body_parts():
    return [
        made("floor", "plate", "cf_plate", "cnc", CARBON, "Carbon floor plate, 1 mm"),
        made("deck", "plate", "cf_plate", "cnc", CARBON, "Carbon deck plate, 1 mm"),
        printed("frame", "structure", "+z", BLACK, "Printed frame between both plates, seats for motors, pack and boards"),
        bought("battery", "battery", "lipo_2s_350", P.BATT_AT, (0, 0, 180), retained="pocket"),
        bought("rxesc", "esc", "malenki_nano", P.RX_AT, retained="tape"),
        bought("wesc", "esc", "bbb_ant_esc", P.ESC_AT, (0, 0, 90), retained="tape"),
        bought("switch", "switch", "switch_slide_12x4", P.SWITCH_AT, retained="pocket", tool_free=True, marked=True, label="ON/OFF slide switch under the deck slot",
               off_dir=[-1, 0, 0]),
    ]


def side_parts(n, s):
    up_in, up_out = ("+x", "-x") if s > 0 else ("-x", "+x")
    turn = [0, 0, 0 if s > 0 else 180]
    out = [
        printed(f"pod_{n}", "structure", up_in, CLEAR, "Upright, buttress and fork barrel in one print"),
        printed(f"guard_{n}", "bumper", up_out, BLUE, "Blue side guard outside the wheels"),
        printed(f"clip_{n}", "structure", up_in, ORANGE, "Orange fork clip, folds on the barrel", parent=f"pod_{n}",
                joint=spin((s * P.FORK_X, P.FRONT_Y, P.AXLE_Z), max=P.FORK_LIFT)),
        made(f"fork_{n}", "fork", "titanium", "waterjet", STEEL, "Fork, 2 mm titanium", parent=f"clip_{n}"),
        bought(f"motor_{n}", "motor", "bbb_n10_1000rpm", (s * P.MOTOR_X, P.REAR_Y, P.AXLE_Z), turn),
        made(f"belt_{n}", "belt", "rubber", "cots", BLACK, "O-ring from the driven rear wheel to the front wheel",
             belt={"pulleys": [f"pulleyr_{n}", f"pulleyf_{n}"], "kind": "o_ring", "stock": {"id_mm": P.BELT_ID, "cs_mm": P.BELT_CS},
                   "length_mm": round(pi * P.BELT_ID, 1), "width_mm": P.BELT_CS}),
    ]
    pivot_x = P.HUB_X0 + P.RIB
    mounts = {"r": dict(parent=f"motor_{n}", at=r4((-P.MOTOR_X, 0, 0)), rot=turn, joint=spin((pivot_x - P.MOTOR_X, 0, 0))),
              "f": dict(parent=f"pod_{n}", at=r4((0, P.FRONT_Y, P.AXLE_Z)), joint=spin((s * pivot_x, P.FRONT_Y, P.AXLE_Z)))}
    for e, mount in mounts.items():
        hub, star = f"pulley{e}_{n}", f"star_{e}{n}"
        out.append(printed(hub, "pulley", up_out, BLACK, "Hub sleeve with the O-ring groove", **mount, rotates_with=hub))
        out.append(printed(star, "other", up_out, BLACK, "Six-lobe hub, one print with its sleeve", parent=hub, rotates_with=hub, fused_with=hub))
        out.append(made(f"wheel_{e}{n}", "wheel", "rubber", "cast", RUBBER, "Cast tyre keyed on the hub lobes", parent=hub, rotates_with=hub, tyre_of=star))
        for p, model in ((out[-2], f"star_{n}"), (out[-1], f"tyre_{n}")):
            p["shape"]["params"]["part"] = model
    nut = P.NUT_M2_T / 2
    for k, yz in enumerate(P.FORK_BOLTS):
        out.append(bought(f"nut_fork_{n}{k}", "nut", "nut_m2", (s * (P.CLIP_X1 - S.NUT_SUNK + nut if k else P.CLIP_X0 + S.NUT_SUNK - nut), *yz), (0, 90, 0), parent=f"clip_{n}"))
    return out


def weapon_parts():
    nut = P.NUT_M2_T / 2
    turning = dict(parent="cup", rotates_with="disc", exposed=True, exposed_reason=OPEN_ROTOR)
    return [
        bought("weapon_motor_stator", "weapon_motor", "gr1507", (P.WM_X, *P.WPN[1:]), S.wm_rot(), exposed=True, exposed_reason=OPEN_ROTOR),
        printed("cup", "hub", "+x", STEEL, "Cup over the motor bell; its three ears carry the disc", material="nylon", at=r4(P.WPN), joint=spin(P.WPN), rotates_with="disc",
                exposed=True, exposed_reason=OPEN_ROTOR),
        made("disc", "weapon", "steel", "waterjet", BRONZE, "One-tooth claw disc, bored to sit over the bell", secondary_ops=["drilled"],
             weapon={"kind": "disc", "motor": "weapon_motor_stator", "cells": 2, "reduction": 1.0, "spin_axis": [1, 0, 0], "teeth": 1}, **turning),
        made("ring", "other", "pc", "laser", CLEAR, "Clear eared ring under the disc screws", **turning),
        bought("weapon_motor_can", "other", "gr1507_can", (P.WM_X, 0, 0), S.wm_rot(), role="rotor", **turning),
        made("weapon_shaft", "shaft", "steel", "cots", STEEL, "GR1507's own 5 mm shaft (its mass is in the motor)", stock="GR1507 5 mm shaft, part of the motor", solid_fraction=0.05,
             shaft_of="weapon_motor_can", **turning),
        made("bearing", "bearing", "steel", "cots", STEEL, "MF85ZZ flanged bearing in the left upright", designation="MF85ZZ", stock="MF85ZZ 5 x 8 x 2.5, 9.2 flange",
             at=r4(P.WPN), rotates_with="fixed"),
        made("rod", "other", "aluminium", "turned", STEEL, "Spacer tube over the tie screw on top of the uprights"),
        bought("nut_rod", "nut", "nut_m2", (-(P.GAP_X + P.UP_T + nut), *P.KNOB), (0, 90, 0)),
        *[bought(f"nut_disc{k}", "nut", "nut_m2", (P.DISC_X0 + P.DISC_T + P.RING_T + nut, *q), (0, 90, 0), parent="cup", rotates_with="disc")
          for k, q in enumerate(S.ear_spots())],
    ]


def connections():
    def c(a, b, method, why, **kw):
        return {"a": a, "b": b, "method": method, "reason": why, **kw}
    out = [
        c("deck", "frame", "screw", "M2 screws into the frame posts from above"),
        c("floor", "frame", "screw", "M2 screws into the frame posts from below"),
        c("battery", "frame", "interlock", "Pack sits between wall, ribs and hold-down tabs, the bolted floor plate closes the bay"),
        c("rxesc", "floor", "tape", "Foam tape on the floor plate, boxed in by the frame ribs"),
        c("wesc", "deck", "tape", "Foam tape under the deck plate beside the hole for the phase leads"),
        c("switch", "frame", "interlock", "Lies in a printed trough; the bolted deck covers both its ends and leaves the lever open"),
        c("weapon_motor_stator", "pod_r", "screw", "Four M2 screws through the right upright into the motor's base cross"),
        c("cup", "weapon_motor_can", "screw", "Four M2 screws into the bell cap drive the cup, which is centred on the bell"),
        c("disc", "cup", "screw", "Three M2 bolts with nuts clamp the disc between ring and cup ears"),
        c("ring", "disc", "screw", "Sits under the nuts of the same three bolts and spreads their clamp load"),
        c("weapon_shaft", "weapon_motor_can", "press_fit", "The motor's own shaft, fixed in the bell at the factory", interference_mm=PRESS, mechanical_key=True),
        c("weapon_shaft", "bearing", "shaft", "Shaft end runs in the MF85ZZ: second support of the weapon"),
        c("bearing", "pod_l", "press_fit", "Pressed into the left upright from inside, the flange seats in its recess", interference_mm=PRESS, mechanical_key=True),
        c("rod", "pod_r", "screw", "Spacer tube clamped between both uprights by the tie screw"),
        c("rod", "pod_l", "screw", "Spacer tube clamped between both uprights by the tie screw"),
    ]
    for n in SIDES:
        out += [c(f"{p}_{n}", plate, "screw", "Two M2 screws from this plate clamp the printed foot between both carbon plates") for p in ("pod", "guard") for plate in ("deck", "floor")]
        out += [
            c(f"motor_{n}", "frame", "interlock", "Gearbox drops into its seat, the boss locates in the side wall slot, tail stop behind, deck on top"),
            c(f"clip_{n}", f"pod_{n}", "shaft", "Clip turns on the barrel neck between two shoulders; its mouth only passes the neck flats with the fork straight up"),
            c(f"fork_{n}", f"clip_{n}", "screw", "Fork root sits in a slot, two M2 bolts with nuts through it", mechanical_key=True),
            c(f"pulleyr_{n}", f"motor_{n}", "press_fit", "Sleeve pressed on the 3 mm gearmotor shaft", interference_mm=PRESS, mechanical_key=True),
            c(f"pulleyf_{n}", f"pod_{n}", "shaft", "Idler hub turns on the M3 axle screw threaded into the barrel"),
        ]
        for e in "fr":
            out += [c(f"wheel_{e}{n}", f"star_{e}{n}", "press_fit", "Tyre is cast round the six hub lobes, so it cannot turn on the hub", interference_mm=CAST, mechanical_key=True),
                    c(f"belt_{n}", f"pulley{e}_{n}", "interlock", "Stretched O-ring sits in the hub groove")]
    return out


POWER, MOTOR, PHASE, SIGNAL, SLACK = 20, 26, 20, 28, 8


def wires():
    """Routes as (x, y, z) points. Leads run through the channel behind the pack, below the cross beam, and over the receiver."""
    (bx, by, _), (rx, ry, rz), (ex, ey, _), (sx, sy, _) = P.BATT_AT, P.RX_AT, P.ESC_AT, P.SWITCH_AT
    lane, low, over = by - P.BATT_W / 2 - 2.0, P.FRAME_Z0 + 3.0, rz + P.RX_H / 2 + 1.5      # y of the channel, height near the floor, height over the receiver
    pin, tail, rx_l, rx_r = 4.0, P.REAR_Y + P.TAG_Y, rx - P.RX_L / 2, rx + P.RX_L / 2 + 1.3
    hx, hy = P.LEAD_HOLE_AT

    def w(i, a, c, awg, kind, *via, **kw):
        return {"id": i, "from": a, "to": c, "awg": awg, "kind": kind, "slack_mm": SLACK, "via": [r4(v) for v in via], **kw}
    return [
        w("w_bat_sw", "battery.xt30", "switch.in", POWER, "power", (bx, lane, low + 2), (sx - 2 * pin, lane - 1, low + 1), (sx - pin, sy, low + 1)),
        w("w_sw_rx", "switch.out", "rxesc.bat", POWER, "power", (sx + pin, sy, low), (rx_l - 1.5, lane, low), (rx_l - 2, ry - pin, low)),
        w("w_sw_wesc", "switch.out", "wesc.bat", POWER, "power", (sx + pin + 1, tail, low + 1), (rx_l, lane, over), (ex, lane, over), (ex + 3, lane, over + 1)),
        w("w_rx_mr", "rxesc.m1", "motor_r.terminals", MOTOR, "motor", (rx_r, ry, over), (rx, ry - pin, over), (rx_l, lane, over), (sx + pin + 2, tail, low + 2)),
        w("w_rx_ml", "rxesc.m2", "motor_l.terminals", MOTOR, "motor", (rx_l - 2, ry, over), (rx_l - 2, lane, over - 1), (sx, tail, low + 2), (sx - pin - 2, P.REAR_Y - 2, low + 2)),
        w("w_rx_wesc", "rxesc.wpn", "wesc.rx", SIGNAL, "signal", (rx_r, ry - 2 * pin, over), (ex - 3, lane, over)),
        w("w_wesc_wm", "wesc.motor", "weapon_motor_stator.phases", PHASE, "motor", (ex - 1, hy, over + 1), (hx, hy, over + 1), (hx, hy, P.DECK_Z + 3),
          (P.GAP_X + 1.5, hy + 2.5, P.WPN[2] - 9), (P.GAP_X - 1.5, hy + 5, P.WPN[2] - 7), external=True,
          exposed_reason="Phase leads come up through the deck behind the right upright, as in the photos",
          rotor_ok="Tied to the upright behind the motor's base cross, outboard of the bell's open end"),
    ]


ALLOW = [
    {"a": f"s_cup{k}", "b": "weapon_motor_stator", "max_depth_mm": 0.5,
     "reason": "The screw ends flush with the inner face of the bell cap (3 mm tapped depth, M2x5 through a 2 mm cup cap); the motor's own running gap is behind it"}
    for k in range(4)
]


def spec():
    source = "AWS 74, 76 and 77 wiki photos (REFERENCE.md)"
    return {
        "name": "iceberg", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller", "generator": "make_spec.py",
        "reference": [{"image": f"reference/iceberg.{n}.webp", "mask": f"reference/iceberg.{n}_mask.png", "view": "iso", "approximate": True} for n in PHOTOS],
        "proven_design": {"robot": "Iceberg", "source": source}, "reference_copy": {"robot": "Iceberg", "source": source},
        "weapon_lock": {"type": "removable_pin", "mode": "tooth_stop", "holes": ["pod_r", "pod_l"], "at": r4((0, *P.PIN_AT)),
                        "note": "bar with coloured ends through both uprights in the path of the claw (aws77); pulled in the arena"},
        "parts": body_parts() + [p for n, s in SIDES.items() for p in side_parts(n, s)] + weapon_parts(),
        "fasteners": S.records(), "connections": connections(), "wires": wires(), "allow_overlap": ALLOW,
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "AFHDS 2A (Malenki-Nano)", "cells": 2, "indicator": "rxesc"},
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": LIMIT_G},
                   {"id": "c_square", "text": "Fits 150 mm square", "metric": "footprint_mm", "op": "<=", "value": LIMIT_MM}],
    }


if __name__ == "__main__":
    (HERE / "spec.json").write_text(json.dumps(spec(), indent=1) + "\n")
    print("wrote", HERE / "spec.json")
