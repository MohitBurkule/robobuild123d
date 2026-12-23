"""Part list, joints, wiring and declarations -> spec.json."""

import json
from math import cos, pi, radians, sin, tan

import build123d as b

from . import body, front, hardware, params as P, weapon
from .fasteners import drill, records
from .shapes import cut, flip, one

MODEL = "src/build_ablation.py"
SIDES = {"r": 1, "l": -1}
ROTOR = ("disc", "cup")            # modelled about the weapon axis, placed at P.WPN


def build(part):
    """Solid of one made part, holes drilled. `x_r` / `x_l` pairs are mirror images."""
    side = SIDES.get(part.split("_")[-1][:1], 1) if "_" in part else 1
    makers = {
        "tub": body.tub, "hub_plate": body.hub_plate, "lid_r": lambda: body.lid(1), "lid_l": lambda: body.lid(-1),
        "arm": weapon.arm, "head_plate": weapon.head_plate, "pinion": weapon.pinion, "disc": weapon.disc, "cup": weapon.cup,
    }
    if part in makers:
        s = one(drill(part, makers[part]()))
        return s.moved(b.Location([-v for v in P.WPN])) if part in ROTOR else s
    kind = part.split("_")[0]
    if kind == "wedge":
        return one(cut(drill(part, flip(front.wedge(), side)), front.eye(side, P.EYE_T)))
    if kind == "fork":
        return one(drill(part, flip(front.fork("oi".index(part[-1])), side)))
    if kind == "eye":
        return one(front.eye(side))
    turned = {"tyre": hardware.tyre, "belt": hardware.belt, "star": hardware.star,
              "pulleyf": lambda: hardware.pulley(False), "pulleyr": lambda: hardware.pulley(True)}
    if kind in turned:
        return one(flip(turned[kind](), side))
    raise ValueError(f"unknown part {part}")


PIVOT_X = P.HUB_IN + 4.0           # joint origin, inside the pulley sleeve
ALLOW = [
    {"a": "arm", "b": "pinion", "max_depth_mm": 1.3,
     "reason": "Meshing 1:1 gears: the joint sweep turns the arm but leaves the pinion still, so passing teeth cross"},
    {"a": "cup", "b": "wmotor", "max_depth_mm": 2.0,
     "reason": "The cup is screwed on the motor's own spinning bell; the catalogue draws bell and stator as one body"},
]


def _made(pid, kind, material, process, color, label, model=None, **kw):
    d = {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label,
         "shape": {"type": "model", "file": MODEL, "params": {"part": model or pid}}}
    d.update(kw)
    return d


def _bought(pid, kind, cat, at, rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "catalog": cat, "at": [round(float(v), 4) for v in at], "rot": list(rot), **kw}


def _spin(pivot, **kw):
    return {"kind": "revolute", "axis": [1, 0, 0], "pivot": [float(v) for v in pivot], "min": 0, "max": 360, "default": 0, **kw}


def _printed(pid, kind, up, color, label, model=None, material="nylon", **kw):
    return _made(pid, kind, material, "fdm", color, label, model, print_orientation=up, **kw)


def parts():
    ps = [
        _printed("tub", "structure", "+z", P.BLACK, "Printed tub: motor, servo and battery seats, rear slot for the arm", solid_fraction=1.0),
        _printed("lid_r", "plate", "-z", P.BLACK, "Right lid with the power switch"),
        _printed("lid_l", "plate", "-z", P.BLACK, "Left lid"),
        _printed("hub_plate", "structure", "+z", P.BLACK, "Centre plate with both arm pivot blocks and the gear slot"),
        _printed("arm", "structure", "+x", P.GREY, "Hammer arm printed in one piece with its 10-tooth gear", material="nylon",
                 parent="hub_plate", actuated_by="servo",
                 joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, P.ARM_Y, P.ARM_Z], "min": -172, "max": 0, "default": 0}),
        _printed("pinion", "other", "+x", P.GREY, "Servo gear, 10 teeth", material="nylon"),
        _bought("servo", "servo", "servo_cs07", P.SERVO_AT, P.SERVO_ROT, retained="pocket"),
        _bought("battery", "battery", "lipo_2s_350", P.BATT_AT, (0, 0, -90), retained="pocket"),
        _bought("wesc", "esc", "bbb_ant_esc", P.WESC_AT, (0, 0, 0), retained="pocket"),
        _bought("rxesc", "esc", "malenki_nano", P.RXESC_AT, (90, 0, 0), retained="pocket"),
        _bought("switch", "switch", "switch_bbb_ant_rvrn2", P.SWITCH_AT, (0, 0, 90), tool_free=True, marked=True,
                label="POWER ON/OFF", off_dir=[0, -1, 0]),
    ]
    for side, s in SIDES.items():
        ps.append(_bought(f"motor_{side}", "motor", "bbb_n10_1000rpm", (s * P.MOTOR_X, -P.AXLE_Y, P.AXLE_Z), (0, 0, 0 if s > 0 else 180)))
        for end, y in (("f", P.AXLE_Y), ("r", -P.AXLE_Y)):
            at = [0, y, P.AXLE_Z]
            grp, hub, up = f"pulley_{end}{side}", f"hub_{end}{side}", "+x" if s < 0 else "-x"
            ps.append(_printed(grp, "pulley", up, P.GREEN, "Hub sleeve with the O-ring groove", f"pulley{end}_{side}",
                               parent="tub", rotates_with=grp, at=at, joint=_spin([s * PIVOT_X, y, P.AXLE_Z])))
            ps.append(_printed(hub, "other", up, P.GREEN, "Six-lobe wheel hub, one print with its sleeve", f"star_{side}",
                               parent=grp, rotates_with=grp, fused_with=grp))
            ps.append(_made(f"wheel_{end}{side}", "wheel", "rubber", "cast", P.YELLOW, "Cast yellow polyurethane tyre keyed on the hub lobes",
                            f"tyre_{side}", parent=grp, rotates_with=grp, tyre_of=hub))
        ps.append(_made(f"belt_{side}", "belt", "rubber", "cots", "#2f8f4a", "O-ring drive to the front wheel", f"belt_{side}",
                        belt={"pulleys": [f"pulley_r{side}", f"pulley_f{side}"], "kind": "o_ring",
                              "stock": {"id_mm": P.BELT_ID, "cs_mm": P.BELT_CS}, "length_mm": round(pi * P.BELT_ID, 1), "width_mm": P.BELT_CS}))
        turn = (0, 90, 0)
        ps.append(_bought(f"jam_{side}", "nut", "nut_m3_thin", (s * (P.BODY_HW + 0.9), P.AXLE_Y, P.AXLE_Z), turn))
        ps.append(_printed(f"wedge_{side}", "wedge", "-y", P.BLACK, "Bolt-on wedge block, clamps two forks", sharp=False))
        ps.append(_printed(f"eye_{side}", "other", "-y", P.WHITE, "Eye badge inlaid in the wedge face", fused_with=f"wedge_{side}"))
        for k in "oi":
            ps.append(_made(f"fork_{side}{k}", "fork", "steel", "laser", P.STEEL, "2 mm sheet fork with barbed ground tip"))
        for k, (x, z) in enumerate(P.FACE_SCREWS):
            ps.append(_bought(f"ins_{side}{k}", "insert", "heatset_m2", (s * x, P.BODY_Y1 - 1.5, z), (90, 0, 0), retained="press_fit"))
    w = [round(v, 4) for v in P.WPN]
    rot = dict(rotates_with="disc", exposed=True, exposed_reason="Open hammer-saw head, as on the real robot")
    ps += [
        _bought("wmotor", "weapon_motor", "brotherhobby_tc1404_3800kv", w, (0, 0, 180), parent="head_plate", exposed=True,
                exposed_reason="Open hammer-saw head, as on the real robot"),
        _printed("cup", "other", "+x", "#151716", "Printed cup: bolts to the bell cap, its four ears carry the disc", material="nylon", parent="head_plate",
                 at=w, joint=_spin([P.CUP_END - P.CUP_CAP / 2, *w[1:]], min=-180, max=180), **rot),
        _made("disc", "weapon", "steel", "laser", P.YELLOW, "One-hook disc, ring set off-centre to balance the hook", parent="cup",
              rotates_with="disc",
              weapon={"kind": "disc", "motor": "wmotor", "cells": 2, "reduction": 1.0, "spin_axis": [1, 0, 0], "teeth": 1}),
        _made("head_plate", "structure", "cf_plate", "cnc", "#2b2e2f", "Carbon motor plate, bolted in the arm notch", parent="arm"),
        *[_bought(f"nut_head{k}", "nut", "nut_m2", (P.ARM_X0 - 0.8, *P.on_arm(d)), (0, 90, 0), parent="arm")
          for k, d in enumerate(P.TONGUE_SCREWS)],
        _bought("nut_pivot", "nut", "nut_m3_alu", (P.BEAR_X1 - 1.2, P.ARM_Y, P.ARM_Z), (0, 90, 0)),
    ]
    for k in range(4):
        a = pi / 4 + k * pi / 2
        ps.append(_bought(f"nut_disc{k}", "nut", "nut_m2", (P.FLANGE_X0 - P.DISC_T - 0.8 - w[0], P.EAR_R * cos(a), P.EAR_R * sin(a)),
                          (0, 90, 0), parent="cup", rotates_with="disc"))
    return ps


def connections():
    c = lambda a, b, m, why, **kw: {"a": a, "b": b, "method": m, "reason": why, **kw}
    out = [
        c("hub_plate", "tub", "screw", "Four M2 screws carry the hammer reaction from the pivot blocks into the tub posts"),
        c("lid_r", "tub", "screw", "Lid closes the bay and traps battery and motor from above"),
        c("lid_l", "tub", "screw", "Lid closes the bay and traps servo and receiver from above"),
        c("switch", "lid_r", "screw", "Two M2 screws hold the switch flange in its recess"),
        c("arm", "hub_plate", "shaft", "Arm turns on the M3 pivot screw between the two printed blocks"),
        c("pinion", "servo", "press_fit", "Gear pressed on the servo output spline and held by the horn screw", interference_mm=0.05, mechanical_key=True),
        c("servo", "tub", "interlock", "Case sits on two ribs, both ears drop into slotted cheeks, lid holds it down"),
        c("wmotor", "head_plate", "screw", "Four M2 screws through the head plate into the motor base"),
        c("head_plate", "arm", "screw", "Two M2 bolts clamp the plate tongue in the notch of the printed arm"),
        c("cup", "wmotor", "screw", "Two M2 screws into the bell cap drive the cup, which is centred on the bell"),
        c("disc", "cup", "screw", "Four M2 bolts with nuts clamp the disc ring on the cup ears"),
        c("battery", "tub", "snap", "Pack sits between four corner fences, lid boss stops it lifting"),
        c("wesc", "tub", "snap", "Board lies in the space under the servo case"),
        c("rxesc", "tub", "snap", "Board stands on edge between guide ribs under the lid"),
    ]
    for side in SIDES:
        out += [
            c(f"motor_{side}", "tub", "snap", "Gearbox drops into its cradle, the shaft boss locates in the side wall, tail stop and lid rib trap it"),
            *[c(f"wedge_{side}", f"ins_{side}{k}", "screw", "M2 screw into a brass insert in the front wall; a hit wedge swaps in a minute") for k in range(2)],
            c(f"pulley_r{side}", f"motor_{side}", "press_fit", "Sleeve pressed on the 3 mm gearmotor shaft", interference_mm=0.05, mechanical_key=True),
            c(f"pulley_f{side}", f"jam_{side}", "shaft", "Idler hub turns on the plain part of the M3 axle screw"),
            c(f"jam_{side}", "tub", "screw", "Jam nut locks the axle screw to the side wall from outside"),
        ]
        for e in "fr":
            out += [c(f"wheel_{e}{side}", f"hub_{e}{side}", "press_fit", "Tyre is cast round the six hub lobes, so it cannot turn on the hub", interference_mm=0.2, mechanical_key=True),
                    c(f"belt_{side}", f"pulley_{e}{side}", "interlock", "Stretched O-ring sits in the hub groove and carries drive to the front wheel")]
        for k in "oi":
            out.append(c(f"fork_{side}{k}", f"wedge_{side}", "screw", "Fork root is keyed in a slot of the wedge and pinned by an M2 cross screw"))
        for k in range(2):
            out.append(c(f"ins_{side}{k}", "tub", "press_fit", "Brass insert melted into the front wall boss", interference_mm=0.05))
    return out


def wires():
    x, y, z = P.WPN
    top = P.ARM_H / 2 + 1.4
    along = lambda d, up: (y + d, z - d * tan(radians(P.ARM_DEG)) + up)
    lead = [[P.ARM_X0 + 1.6, *along(9.5, 5.5)], [P.ARM_X0 + 1.6, *along(18.0, top)], [P.ARM_X0 + 1.6, *along(38.0, top)],
            [P.LEAD_HOLE[0], P.LEAD_HOLE[1] - 3, P.LID_Z + 5.0], [*P.LEAD_HOLE, P.LID_Z + 2.0], [*P.LEAD_HOLE, P.DECK_Z - 4.0]]
    w = lambda i, a, c, awg, kind, slack=8, **kw: {"id": i, "from": a, "to": c, "awg": awg, "kind": kind, "slack_mm": slack, **kw}
    return [
        w("w_bat_sw", "battery.xt30", "switch.in", 20, "power"),
        w("w_sw_rx", "switch.out", "rxesc.bat", 20, "power"),
        w("w_sw_wesc", "switch.out", "wesc.bat", 20, "power"),
        w("w_rx_mr", "rxesc.m1", "motor_r.terminals", 24, "motor"),
        w("w_rx_ml", "rxesc.m2", "motor_l.terminals", 24, "motor"),
        w("w_rx_servo", "rxesc.wpn", "servo.signal", 26, "signal"),
        w("w_rx_wesc", "rxesc.wpn", "wesc.rx", 26, "signal"),
        w("w_wesc_wm", "wesc.motor", "wmotor.phases", 22, "motor", 15, external=True, via=lead[::-1],
          rotor_ok="Taped along the arm with a service loop at the pivot; passes behind the disc, on the motor-plate side",
          exposed_reason="Phase leads run along the swinging arm under tape, as on the real robot"),
    ]


def spec():
    return {
        "name": "ablation", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller",
        "generator": MODEL,
        "reference": [{"image": f"reference/ablation.aws{n}.webp", "mask": f"reference/ablation.aws{n}_mask.png",
                       "view": "iso", "approximate": True} for n in (72, 74, 76)],
        "proven_design": {"robot": "Ablation", "source": "AWS 72, 74 and 76 photos (REFERENCE.md)"},
        "weapon_lock": {"type": "removable_pin", "holes": ["head_plate", "disc"], "note": "2 mm steel pin with a red flag, pulled in the arena"},
        "parts": parts(), "fasteners": records(), "connections": connections(), "wires": wires(),
        "allow_overlap": ALLOW,
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "AFHDS 2A (Malenki-Nano)", "cells": 2},
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
                   {"id": "c_square", "text": "Fits 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    }


def write_spec(path):
    path.write_text(json.dumps(spec(), indent=1) + "\n")
    print("wrote", path)
