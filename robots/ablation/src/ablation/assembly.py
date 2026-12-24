"""Part list, joints, wiring and declarations -> spec.json."""

import json
from math import cos, pi, sin
from pathlib import Path

import build123d as b

from . import body, front, hardware, params as P, weapon
from .fasteners import drill, raised, records
from .shapes import cut, flip, one

MODEL = "src/build_ablation.py"
SIDES = {"r": 1, "l": -1}
EYE_PIECES = {"eye": "White of the eye sticker, inlaid in the wedge face", "rim": "White rim of the eye sticker, inlaid in the wedge face"}
ROTOR = ("disc", "cup")            # modelled about the weapon axis, placed at P.WPN


def build(part, build="main"):
    """Solid of one made part, holes drilled. `x_r` / `x_l` pairs are mirror images."""
    n = P.BUILDS[build]
    side = SIDES.get(part.split("_")[-1][:1], 1) if "_" in part else 1
    makers = {
        "tub": body.tub, "hub_plate": body.hub_plate, "lid_r": lambda: body.lid(1), "lid_l": lambda: body.lid(-1),
        "arm": lambda: weapon.arm(n.wrap), "arm_gear": weapon.arm_gear, "head_plate": lambda: weapon.head_plate(n.foot), "pinion": weapon.pinion, "disc": weapon.disc, "cup": weapon.cup,
    }
    if part in makers:
        s = one(drill(part, makers[part](), n))
        return s.moved(b.Location([-v for v in P.WPN])) if part in ROTOR else s
    kind = part.split("_")[0]
    if kind == "wedge":
        return one(cut(drill(part, flip(front.wedge(n), side), n), *[front.eye(side, piece, P.EYE_T) for piece in EYE_PIECES]))
    if kind == "fork":
        return one(drill(part, flip(front.fork(n, "oi".index(part[-1])), side), n))
    if kind in EYE_PIECES:
        return one(front.eye(side, kind))
    turned = {"tyre": hardware.tyre, "belt": hardware.belt, "star": hardware.star,
              "pulleyf": lambda: hardware.pulley(False), "pulleyr": lambda: hardware.pulley(True)}
    if kind in turned:
        return one(flip(turned[kind](), side))
    raise ValueError(f"unknown part {part}")


PRESS, CAST = 0.05, 0.2            # press fits, tyre cast on its hub
LIMIT_G, LIMIT_MM = 150.0, 150.0
PHOTOS = (72, 74, 76)
PIVOT_X = P.HUB_IN + 1           # joint origin, inside the pulley sleeve
SHARP = {
    "tub": "Corners sit where ribs and posts meet the walls; walls are loaded in plane and the lids close the box",
    "lid": "Switch recess corners carry no load, the flange bears on the ledge below",
    "hub_plate": "Pivot blocks stand on a sloped foot; the remaining corners are the gear slot and nut pocket, in compression",
    "arm": "Corners are the tongue pocket and the gear flanks; the carbon tongue carries the bending past them",
    "pulley": "Groove and screw head seat of a turning sleeve, loaded in compression only",
    "wedge": "Fork slot corners: the steel tine bears on the flat slot faces, the block is swapped when hit",
    "cup": "Ear roots lie flat under the steel disc, which carries the hit between the bolts",
}
ALLOW = [
    {"a": "cup", "b": "wmotor", "max_depth_mm": 2.0,
     "reason": "The cup is screwed on the motor's own spinning bell; the catalogue draws bell and stator as one body"},
] + [
    {"a": f"s_cup{k}", "b": f"s_cup{(k + 1) % 4}", "max_depth_mm": 0.15,
     "reason": "ISO 7380 M2 button heads are 3.5 mm wide and clear each other at 3.6 mm pitch; the checker draws 3.8 mm heads"}
    for k in range(4)
]


def _made(pid, kind, material, process, color, label, model=None, **kw):
    d = {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label,
         "shape": {"type": "model", "file": MODEL, "params": {"part": model or pid}}}
    d.update(kw)
    return d


def _bought(pid, kind, cat, at, rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "catalog": cat, "at": [round(float(v), 4) for v in at], "rot": list(rot), **kw}


def _spin(pivot, **kw):
    return {"kind": "revolute", "axis": [1, 0, 0], "pivot": [float(v) for v in pivot], "min": 0, "max": 360, "default": 0} | kw


def _printed(pid, kind, up, color, label, model=None, material="nylon", **kw):
    return _made(pid, kind, material, "fdm", color, label, model, print_orientation=up, **kw)


def parts(name="main"):
    n = P.BUILDS[name]
    ps = [
        _printed("tub", "structure", "+z", P.BLACK, "Printed tub: motor, servo and battery seats, rear slot for the arm", solid_fraction=1.0, sharp_corners_ok=SHARP["tub"]),
        _printed("lid_r", "plate", "-z", P.BLACK, "Right lid with the power switch", sharp_corners_ok=SHARP["lid"]),
        _printed("lid_l", "plate", "-z", P.BLACK, "Left lid"),
        _printed("hub_plate", "structure", "+z", P.BLACK, "Centre plate with both arm pivot blocks and the gear slot", sharp_corners_ok=SHARP["hub_plate"]),
        _printed("arm", "structure", "+x", P.GREY, "Hammer arm printed in one piece with its 10-tooth gear", material="nylon",
                 parent="hub_plate", actuated_by="servo",
                 joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, P.ARM_Y, P.ARM_Z], "min": P.ARM_SWING, "max": 0, "default": n.arm_pose},
                 sharp_corners_ok=SHARP["arm"]),
        _printed("arm_gear", "other", "+x", P.GREY, "Ten-tooth gear of the arm, same print", material="nylon", parent="arm", rotates_with="arm",
                 fused_with="arm"),
        _printed("pinion", "other", "+x", P.GREY, "Servo gear, 10 teeth", material="nylon", actuated_by="servo",
                 joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, P.PIN_Y, round(P.PIN_Z, 4)], "min": 0, "max": -P.ARM_SWING, "default": -n.arm_pose}),
        _bought("servo", "servo", "servo_cs07", P.SERVO_AT, P.SERVO_ROT, retained="pocket", exposed=True,
                exposed_reason="Only seen through the gear slot in the lid, below the arm gear, as on the real robot"),
        _bought("battery", "battery", "lipo_2s_350", P.BATT_AT, (0, 0, -90), retained="pocket"),
        _bought("wesc", "esc", "bbb_ant_esc", P.WESC_AT, (0, 0, 0), retained="pocket"),
        _bought("rxesc", "esc", "malenki_nano", P.RXESC_AT, (90, 0, 180), retained="pocket"),
        _bought("switch", "switch", "switch_bbb_ant_rvrn2", P.SWITCH_AT, (0, 0, 90), tool_free=True, marked=True,
                label="POWER ON/OFF", off_dir=[0, -1, 0]),
    ]
    for side, s in SIDES.items():
        ps.append(_bought(f"motor_{side}", "motor", "bbb_n10_1000rpm", (s * P.MOTOR_X, -P.AXLE_Y, P.AXLE_Z), (0, 0, 0 if s > 0 else 180), exposed=True,
                          exposed_reason="Only the output shaft leaves the tub, inside the wheel hub"))
        for end, y in (("f", P.AXLE_Y), ("r", -P.AXLE_Y)):
            at = [0, y, P.AXLE_Z]
            if end == "r":   # rides on the gearmotor, so placed in its frame
                mount = dict(parent=f"motor_{side}", at=[-P.MOTOR_X, 0, 0], rot=[0, 0, 0 if s > 0 else 180],
                             joint=_spin([PIVOT_X - P.MOTOR_X, 0, 0]))
            else:
                mount = dict(parent="tub", at=at, joint=_spin([s * PIVOT_X, y, P.AXLE_Z]))
            grp, hub, up = f"pulley_{end}{side}", f"hub_{end}{side}", "+x" if s < 0 else "-x"
            ps.append(_printed(grp, "pulley", up, P.GREEN, "Hub sleeve with the O-ring groove", f"pulley{end}_{side}", sharp_corners_ok=SHARP["pulley"],
                               **mount, rotates_with=grp))
            ps.append(_printed(hub, "other", up, P.GREEN, "Six-lobe wheel hub, one print with its sleeve", f"star_{side}",
                               parent=grp, rotates_with=grp, fused_with=grp))
            ps.append(_made(f"wheel_{end}{side}", "wheel", "rubber", "cast", P.YELLOW, "Cast yellow polyurethane tyre keyed on the hub lobes",
                            f"tyre_{side}", parent=grp, rotates_with=grp, tyre_of=hub))
        ps.append(_made(f"belt_{side}", "belt", "rubber", "cots", P.BLACK, "O-ring drive to the front wheel", f"belt_{side}",
                        belt={"pulleys": [f"pulley_r{side}", f"pulley_f{side}"], "kind": "o_ring",
                              "stock": {"id_mm": P.BELT_ID, "cs_mm": P.BELT_CS}, "length_mm": round(pi * P.BELT_ID, 1), "width_mm": P.BELT_CS}))
        ps.append(_printed(f"wedge_{side}", "wedge", "-y", P.BLACK, "Bolt-on wedge block, clamps two forks", sharp=False, sharp_corners_ok=SHARP["wedge"]))
        for piece, label in EYE_PIECES.items():
            ps.append(_printed(f"{piece}_{side}", "other", "-y", P.WHITE, label, fused_with=f"wedge_{side}",
                               volume_mm3=round(front.eye(1, piece).volume, 1)))
        for k in "oi":
            ps.append(_made(f"fork_{side}{k}", "fork", *(n.outer_fork if k == "o" else ("steel", "laser", P.STEEL)), "Fork with barbed ground tip",
                            **({"print_orientation": "+x"} if k == "o" and n.outer_fork[1] == "fdm" else {})))
        for k, (x, z) in enumerate(P.FACE_SCREWS):
            ps.append(_bought(f"ins_{side}{k}", "insert", "heatset_m2", (s * x, P.BODY_Y1 - P.INSERT_L / 2, z), (90, 0, 0), retained="press_fit"))
    w = [round(v, 4) for v in P.WPN]
    rot = dict(rotates_with="disc", exposed=True, exposed_reason="Open hammer-saw head, as on the real robot")
    ps += [
        _bought("wmotor", "weapon_motor", "brotherhobby_tc1404_3800kv", w, (0, 0, 180), parent="head_plate", exposed=True,
                exposed_reason="Open hammer-saw head, as on the real robot"),
        _printed("cup", "hub", "+x", "#151716", "Printed cup: bolts to the bell cap, its four ears carry the disc", sharp_corners_ok=SHARP["cup"], parent="head_plate",
                 at=w, joint=_spin([P.CUP_END - P.CUP_CAP / 2, *w[1:]], min=-180, max=180), **rot),
        _made("disc", "weapon", "steel", "laser", P.YELLOW, "One-hook disc, ring set off-centre to balance the hook", parent="cup",
              rotates_with="disc",
              weapon={"kind": "disc", "motor": "wmotor", "cells": 2, "reduction": 1.0, "spin_axis": [1, 0, 0], "teeth": 1}),
        _made("head_plate", "structure", "cf_plate", "cnc", "#2b2e2f", "Carbon motor plate, bolted in the arm notch", parent="arm"),
        *[_bought(f"ins_head{k}", "insert", "heatset_m2", (P.HEAD_X0 - P.INSERT_L / 2, *P.on_arm(d)), (0, 90, 0), parent="arm", retained="press_fit")
          for k, d in enumerate(P.TONGUE_SCREWS)],
        _bought("nut_pivot", "nut", "nut_m3_alu", (P.BEAR_X1 - P.PIVOT_NUT_T / 2, P.ARM_Y, P.ARM_Z), (0, 90, 0)),
    ]
    for k in range(weapon.EARS):
        a = pi / 4 + 2 * pi * k / weapon.EARS
        ps.append(_bought(f"nut_disc{k}", "nut", "nut_m2", (P.FLANGE_X0 - P.DISC_T - P.NUT_M2 - w[0], P.EAR_R * cos(a), P.EAR_R * sin(a)),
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
        c("pinion", "servo", "shaft", "Gear keyed on the servo output spline, held by the horn screw; it turns against the servo case", mechanical_key=True),
        c("servo", "tub", "interlock", "Case sits on two ribs, both ears drop into slotted cheeks, lid holds it down"),
        c("wmotor", "head_plate", "screw", "Four M2 screws through the head plate into the motor base"),
        c("head_plate", "arm", "interlock", "The tongue sits in a closed pocket of the printed arm, which takes the bending; two screws hold it in", mechanical_key=True),
        *[c("head_plate", f"ins_head{k}", "screw", "M2 screw clamps the plate tongue on a brass insert in the pocket floor") for k in range(2)],
        *[c(f"ins_head{k}", "arm", "press_fit", "Brass insert melted into the floor of the arm's pocket", interference_mm=PRESS) for k in range(2)],
        c("cup", "wmotor", "screw", "Four M2 screws into the bell cap drive the cup, which is centred on the bell"),
        c("disc", "cup", "screw", "Four M2 bolts with nuts clamp the disc ring on the cup ears"),
        c("battery", "tub", "snap", "Pack sits between four corner fences, lid boss stops it lifting"),
        c("wesc", "tub", "snap", "Board lies in the space under the servo case"),
        c("rxesc", "tub", "snap", "Board stands on edge between guide ribs under the lid"),
    ]
    for side in SIDES:
        out += [
            c(f"motor_{side}", "tub", "snap", "Gearbox drops into its cradle, the shaft boss locates in the side wall, tail stop and lid rib trap it"),
            *[c(f"wedge_{side}", f"ins_{side}{k}", "screw", "M2 screw into a brass insert in the front wall; a hit wedge swaps in a minute") for k in range(2)],
            c(f"pulley_r{side}", f"motor_{side}", "press_fit", "Sleeve pressed on the 3 mm gearmotor shaft", interference_mm=PRESS, mechanical_key=True),
            c(f"pulley_f{side}", "tub", "shaft", "Idler hub turns on the M3 axle screw, which is threaded into the side wall boss"),
        ]
        for e in "fr":
            out += [c(f"wheel_{e}{side}", f"hub_{e}{side}", "press_fit", "Tyre is cast round the six hub lobes, so it cannot turn on the hub", interference_mm=CAST, mechanical_key=True),
                    c(f"belt_{side}", f"pulley_{e}{side}", "interlock", "Stretched O-ring sits in the hub groove and carries drive to the front wheel")]
        for k in "oi":
            out.append(c(f"fork_{side}{k}", f"wedge_{side}", "screw", "Fork root is keyed in a slot of the wedge and pinned by an M2 cross screw", mechanical_key=True))
        for k in range(2):
            out.append(c(f"ins_{side}{k}", "tub", "press_fit", "Brass insert melted into the front wall boss", interference_mm=PRESS))
    return out


PHASE_X = P.HEAD_X0 - 1.0          # phase leads run between disc and motor plate
LEAD_UP = P.ARM_H / 2 + 1.4        # and on top of the arm (or of its tape)
# (forward from the weapon axis, above the arm centreline, on the tape)
LEAD_ON_ARM = ((10.6, 2.6, 0), (9.5, 5.5, 0), (18.0, LEAD_UP, 1), (28.0, LEAD_UP, 1), (38.0, LEAD_UP, 1))
LEAD_LOOP = ((-3.0, P.LID_Z + 5.0), (0.0, P.LID_Z + 2.0), (0.0, P.DECK_Z - 4.0))   # (y from the lead hole, z)
OVER_MOTOR = [[-32.0, 19.5, P.DECK_Z - 2.5], [-26.0, 12.0, P.DECK_Z - 2.5], [-20.0, -P.AXLE_Y + 3.0, P.DECK_Z - 2.5], [-11.5, -P.AXLE_Y - 2.0, P.DECK_Z - 2.5]]   # left motor leads, under the lid
UNDER_AXLE = [[-25.2, 20.5, P.FLOOR_Z + 2.8], [-25.2, 8.0, P.FLOOR_Z + 2.8]]   # servo lead stays clear of the idler axle
PAST_GEAR = [[-1.0, 17.5, 16.5], [5.2, 17.5, 16.5]]   # leads that cross the robot pass in front of the servo gear
LANE_Y = 20.25                     # between the receiver board and the web under the axle boss
PAST_BOARD = {k: [[x, LANE_Y, P.FLOOR_Z + z] for x in (-32.7, -27.5)] for k, z in (("servo", 2.8), ("wesc", 4.2))}   # one lead over the other
TO_TERMINALS = [[10.4, -9.9, P.DECK_Z - 7.0], [10.4, -11.4, P.DECK_Z - 9.0]]   # over the pack's end, down behind the right motor
BOARD_END = [-24.8, 14.0, P.FLOOR_Z + 2.6]    # beside the weapon ESC
POWER, MOTOR, PHASE, SIGNAL = 20, 24, 22, 26   # AWG
SLACK, ARM_SLACK = 8, 15


def wires(n):
    on_arm = [[PHASE_X, *raised(y, z + up, n.arm_pose)] for (y, z), up in ((P.on_arm(d), up + n.wrap * taped) for d, up, taped in LEAD_ON_ARM)]
    hx, hy = P.LEAD_HOLE
    lead = on_arm + [list(q) for q in reversed(n.lead_up)] + [[hx, hy + dy, z] for dy, z in LEAD_LOOP]
    w = lambda i, a, c, awg, kind, slack=SLACK, **kw: {"id": i, "from": a, "to": c, "awg": awg, "kind": kind, "slack_mm": slack, **kw}
    return [
        w("w_bat_sw", "battery.xt30", "switch.in", POWER, "power"),
        w("w_sw_rx", "switch.out", "rxesc.bat", POWER, "power"),
        w("w_sw_wesc", "switch.out", "wesc.bat", POWER, "power", via=PAST_GEAR[::-1] + [BOARD_END]),
        w("w_rx_mr", "rxesc.m2", "motor_r.terminals", MOTOR, "motor", via=PAST_GEAR + TO_TERMINALS),
        w("w_rx_ml", "rxesc.m1", "motor_l.terminals", MOTOR, "motor", via=OVER_MOTOR),
        w("w_rx_servo", "rxesc.wpn", "servo.signal", SIGNAL, "signal", via=PAST_BOARD["servo"] + UNDER_AXLE),
        w("w_rx_wesc", "rxesc.wpn", "wesc.rx", SIGNAL, "signal", via=PAST_BOARD["wesc"] + [UNDER_AXLE[0], BOARD_END]),
        w("w_wesc_wm", "wesc.motor", "wmotor.phases", PHASE, "motor", ARM_SLACK, external=True, via=lead[::-1],
          rotor_ok="Taped along the arm with a service loop at the pivot; passes behind the disc, on the motor-plate side",
          exposed_reason="Phase leads run along the swinging arm under tape, as on the real robot"),
    ]


def _tagged(ps, name):
    """Parts of a later build ask the model for that build's geometry."""
    for p in ps if name != "main" else ():
        if p.get("shape", {}).get("type") == "model":
            p["shape"]["params"]["build"] = name
    return ps


def spec(name="main"):
    return {
        "name": "ablation" if name == "main" else f"ablation_{name}", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller",
        "generator": MODEL,
        "reference": [{"image": f"reference/ablation.aws{n}.webp", "mask": f"reference/ablation.aws{n}_mask.png",
                       "view": "iso", "approximate": True} for n in PHOTOS],
        "proven_design": {"robot": "Ablation", "source": "AWS 72, 74 and 76 photos (REFERENCE.md)"},
        "reference_copy": {"robot": "Ablation", "source": "AWS wiki photos aws72, aws74, aws76"},
        "weapon_lock": {"type": "removable_pin", "holes": ["head_plate", "disc"], "note": "2 mm steel pin with a red flag, pulled in the arena"},
        "parts": _tagged(parts(name), name), "fasteners": records(P.BUILDS[name]), "connections": connections(), "wires": wires(P.BUILDS[name]),
        "allow_overlap": ALLOW,
        "gears": [{"a": "pinion", "b": "arm_gear", "teeth_a": P.GEAR_N, "teeth_b": P.GEAR_N, "module": P.GEAR_M}],
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "AFHDS 2A (Malenki-Nano)", "cells": 2},
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": LIMIT_G},
                   {"id": "c_square", "text": "Fits 150 mm square", "metric": "footprint_mm", "op": "<=", "value": LIMIT_MM}],
    }


def write_poses(path):
    """Joint angles of each build in its own photo: REFERENCE.json `pose` turns them for that photo only."""
    ref = json.loads(path.read_text())
    ref["pose"] = {photo: P.BUILDS[Path(b["spec"]).stem.removeprefix("spec_")].photo for photo, b in ref["build"].items()}
    path.write_text(json.dumps(ref, indent=1) + "\n")


def write_spec(path, name="main"):
    path.write_text(json.dumps(spec(name), indent=1) + "\n")
    print("wrote", path)
