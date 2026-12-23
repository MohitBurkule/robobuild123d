"""Writes spec.json from queen.py (run from the repo root): python3 robots/queen_sarah_denning/make_spec.py"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import queen as Q  # noqa: E402

RED, CLEAR = "#c8322a", "#b9cfc6"
EYE_COLOUR = {"white": "#f4f4f2", "black": "#16181a", "sclera": "#c9ced2", "iris": "#35c26b", "pupil": "#101214", "glint": "#ffffff"}


def w(x, y, z):
    """Design frame to spec frame."""
    return [round(a + b, 4) for a, b in zip((x, y, z), Q.SHIFT)]


def made(pid, kind, material, process, color, label, **kw):
    d = {"id": pid, "volume_mm3": round(sum(x.volume for x in Q.build(pid).solids()), 1), "kind": kind, "material": material, "process": process, "at": [0, 0, 0], "rot": [0, 0, 0],
         "model": "queen.py", "params": {"part": pid}, "color": color, "label": label}
    if process == "fdm":
        d["print_orientation"] = kw.pop("up", "+z")
    return d | kw


def bought(pid, kind, cat, at, rot, retained, why, **kw):
    return {"id": pid, "kind": kind, "catalog": cat, "at": w(*at), "rot": rot, "retained": retained, "retained_reason": why} | kw


flip_joint = {"kind": "revolute", "axis": [1, 0, 0], "pivot": w(0, Q.HINGE_Y, Q.HINGE_Z), "min": 0, "max": Q.FLIP_RANGE, "default": 0}
parts = [
    made("tub", "structure", "petg", "fdm", RED, "printed tub: floor, walls, bulkheads, wheel bays, scoop ramp"),
    made("flipper", "weapon", "petg", "fdm", RED, "printed flipper strip, hinged at the rear, driven at its hinge by the servo",
         weapon={"kind": "flipper", "motor": "servo"}, joint=flip_joint, up="-z"),
    made("servo_horn", "other", "nylon", "fdm", "#e8e8e8", "square-drive servo horn keyed into the flipper hub", parent="flipper", up="+x"),
    made("hinge_pin", "pin", "steel", "cots", "#9a9b9d", "3 mm steel hinge pin", stock="3 mm rod"),
    made("scoop", "wedge", "pc", "laser", "#dfa9a4", "1 mm polycarbonate scoop sheet over the red ramp"),
    made("battery_bar", "other", "pc", "laser", CLEAR, "1 mm polycarbonate hold-down bar over the battery"),
    made("esc_bar", "other", "pc", "laser", CLEAR, "1 mm polycarbonate hold-down bar over the receiver/ESC"),
]
conns = [
    dict(a="flipper", b="hinge_pin", method="shaft", reason="flipper left hub turns on the 3 mm steel pin with 0.1 mm running clearance"),
    dict(a="hinge_pin", b="tub", method="press_fit", interference_mm=0.05, reason="3 mm pin pressed into the 2.9 mm bore of the left bulkhead boss, takes the flip load in shear"),
    dict(a="servo_horn", b="flipper", method="interlock", reason="6.1 mm square drive sits in a matching square socket in the flipper hub and carries the lift torque"),
    dict(a="servo_horn", b="servo", method="shaft", reason="horn is screwed on the servo output spline, which carries the right end of the flipper hinge"),
    dict(a="servo", b="tub", method="interlock", reason="servo drops into a printed cradle: ears key in two slots, cradle walls take the torque, the bolted pod holds it down"),
    dict(a="battery", b="tub", method="interlock", reason="battery sits between printed tray walls under a 1 mm polycarbonate bar with two M2 screws"),
    dict(a="rx_esc", b="tub", method="interlock", reason="receiver/ESC sits between printed tray walls under a 1 mm polycarbonate bar with two M2 screws"),
    dict(a="switch", b="tub", method="press_fit", interference_mm=0.05, reason="slide switch pressed into its printed collar over the floor slot, knob reached from below"),
]
wheel_pose = {}
for s, n in ((1, "r"), (-1, "l")):
    parts += [
        made(f"pod_{n}", "structure", "petg", "fdm", RED, "printed pod lid: flat deck and sloped front", up="-z"),
        made(f"side_{n}", "armor", "pc", "sheet_bent", CLEAR, "1 mm clear polycarbonate side plate, two folds"),
        made(f"tyre_{n}", "wheel", "tpu", "fdm", "#b3241e", "printed TPU tyre", tyre_of=f"hub_{n}", up="+x"),
        made(f"hub_{n}", "other", "petg", "fdm", "#8f1f1a", "printed wheel hub with D bore", up="+x"),
        bought(f"motor_{n}", "motor", "bbb_hpn20_1000rpm", (s * (Q.MOTOR_FACE_X - Q.MOTOR_FRONT), Q.WHEEL_Y, Q.WHEEL_R),
               [0, 0, 0 if s > 0 else 180], "screws", "two M1.6 screws through the wheel bay wall into the gearbox face",
               exposed=True, exposed_reason="only the output shaft leaves the tub: it sits inside the closed wheel hub; the gearbox and can are walled in"),
    ]
    host = f"pod_{n}"
    for e, col in EYE_COLOUR.items():
        parts.append(made(f"eye_{e}_{n}", "other", "petg", "fdm", col, "eye graphic, printed into the pod face", fused_with=host, up="-z"))
        if e == "sclera":                            # the iris cuts the eye white into separate colour areas
            parts[-1] |= {"solids": len(Q.build(f"eye_{e}_{n}").solids()), "solids_reason": "eye white is split into separate colour areas by the iris; every area is printed into the pod face"}
    conns += [dict(a=f"tyre_{n}", b=f"hub_{n}", method="press_fit", interference_mm=0.1, reason="TPU tyre stretched over the printed hub, 0.1 mm interference per side"),
              dict(a=f"hub_{n}", b=f"motor_{n}", method="press_fit", interference_mm=0.05, reason="hub D bore pressed on the 3 mm N20 D shaft; the flat carries the torque")]
parts += [
    bought("servo", "servo", "servo_cs07", (Q.SERVO_X, Q.SERVO_Y, Q.HINGE_Z), [-90, 0, 90], "pocket", "cradle walls, ear slots and the bolted pod above hold it"),
    bought("battery", "battery", "lipo_2s_180", (0, Q.BATTERY_Y, Q.FLOOR_TOP + Q.BATTERY[2] / 2 + 0.1), [0, 0, 90], "clamp", "tray walls all round, screwed bar on top"),
    bought("rx_esc", "esc", "malenki_nano", (*Q.ESC_AT, Q.FLOOR_TOP + 2.55), [0, 0, 90], "clamp", "tray walls all round, screwed bar on top"),
    bought("switch", "switch", "switch_slide_12x4", (0, Q.SWITCH_Y, Q.FLOOR_TOP + Q.SWITCH[2] / 2 + 0.02), [180, 0, 0], "press_fit", "pressed into its printed collar",
           tool_free=True, marked=True, label="POWER ON/OFF", off_dir=[-1, 0, 0]),
]
fasteners = []
for k, (_, _, des, _, thru, into) in Q.screws().items():
    rec = Q.cutters()[k][1]
    f = rec.to_spec(k, through=thru, threads_into=into, tool="hex1.3" if des.startswith("M2") else "hex0.9", removable=True)
    f["at"] = w(*f["at"])
    if "motor" in k:
        f["reason"] = "the gearbox maker's own M1.6 face holes: the face is the mounting face, the side walls only locate the box"
    fasteners.append(f)

old = json.loads((HERE / "spec.json").read_text())
spec = {"name": "queen sarah denning", "profile": "aws2025", "robot_type": "flipper", "locomotion": "roller",
        "generator": "make_spec.py", "parts": parts, "fasteners": fasteners,
        "wires": [
            {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "kind": "power", "awg": 24, "slack_mm": 10},
            {"id": "w_sw_esc", "from": "switch.out", "to": "rx_esc.bat", "kind": "power", "awg": 24, "slack_mm": 10},
            {"id": "w_m1", "from": "rx_esc.m1", "to": "motor_l.terminals", "kind": "motor", "awg": 28, "slack_mm": 10,
             "via": [w(-36, 53, 9), w(-41.5, 47, 9), w(-41.5, 27, 9), w(-24, 21, 8), w(-14, 21, 15.5), w(-14, 16.5, 15.5), w(-14, 12, 13)]},
            {"id": "w_m2", "from": "rx_esc.m2", "to": "motor_r.terminals", "kind": "motor", "awg": 28, "slack_mm": 10},
            {"id": "w_servo", "from": "rx_esc.wpn", "to": "servo.signal", "kind": "signal", "awg": 28, "slack_mm": 10,
             "via": [w(-14, 54, 9), w(8, 52, 16), w(16, 21, 8), w(24, 21, 9), w(32, 17.5, 22), w(32, 12, 22), w(32, 4, 24)]}],
        "connections": conns,
        "allow_overlap": [
            {"a": "hinge_pin", "b": "tub", "max_depth_mm": 0.15, "reason": "3 mm pin pressed in a 2.9 mm bore"}],
        "sharp_ok": [
            {"part": f"pod_{n}", "near": w(k * x, y, z), "r_mm": 15,
             "reason": "rim of the eye inlay pocket: the colour inlay fills it in the same print, so there is no open notch"}
            for k, n in ((1, "r"), (-1, "l")) for x, y, z in Q.eye_rim()],
        "reference": old["reference"], "electronics": old["electronics"]}
(HERE / "spec.json").write_text(json.dumps(spec, indent=1) + "\n")
print("parts", len(parts), "screws", len(fasteners))
