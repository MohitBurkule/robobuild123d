"""Regenerates spec.json from src/io_bot/params.py. Run from the repo root: python3 robots/io/make_spec.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from io_bot import params as P  # noqa: E402

PRINT = {"material": "petg", "process": "fdm", "solid_fraction": 1.0}
CHUNKY = {**PRINT, "solid_fraction": 0.8}                 # thick bumper: solid skin, 40 % infill core
UP, DOWN = [0, 0, 1], [0, 0, -1]
SIDES = (("r", 1), ("l", -1))


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], **kw,
            "shape": {"type": "model", "file": "src/build_io.py", "params": {"part": model or pid}}}


def cots(pid, kind, cid, at, rot, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw}


def joint(y, z, top):
    return {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3([0, y, z]), "min": 0.0, "max": top, "default": 0.0}


FLIP = {"parent": "arm", "rotates_with": "arm"}
parts = [
    made("tub", "structure", **CHUNKY, print_orientation="+z", color=P.YELLOW, label="yellow tub: floor, cradles and wrap-round bumper in one print"),
    made("rear_cap", "structure", **PRINT, print_orientation="-z", color=P.WHITE, label="white beam over the rear motors, carries the hinge"),
    made("front_cap", "structure", **PRINT, print_orientation="-z", color=P.WHITE, label="cap over the front motors and the servo"),
    made("lid_right", "structure", **PRINT, print_orientation="-z", color=P.WHITE, serviceable=True, label="right lid over the battery, 2 x M3"),
    made("lid_left", "structure", **PRINT, print_orientation="-z", color=P.WHITE, serviceable=True, label="left lid over the electronics, 2 x M3"),
    made("strap", "structure", **PRINT, print_orientation="-z", color=P.WHITE, label="strap that closes the hinge slot, 1 x M3"),
    made("hinge_pin", "pin", material="steel", process="cots", stock="2 mm steel rod", color=P.STEEL, label="hinge pin", **FLIP),
    made("arm", "weapon", **PRINT, print_orientation="-z", color=P.WHITE, joint=joint(P.HINGE_Y, P.HINGE_Z, P.FLIP_TRAVEL),
         rotates_with="arm", weapon={"kind": "flipper", "motor": "servo"}, actuated_by="servo", label="white flipper arm"),
    made("plate", "wedge", material="titanium", process="sheet_bent", color=P.GREY, **FLIP, label="1 mm titanium flipper plate, ends folded down"),
    made("horn", "other", **PRINT, print_orientation="+x", color=P.WHITE, rotates_with="horn",
         joint=joint(P.SERVO_OUT_Y, P.SERVO_Z, P.HORN_TRAVEL), label="servo horn, its round end slides under the arm"),
]
fasteners, connections, wires, overlaps = [], [], [], []


def link(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason})


def screw(sid, size, length, at, direction, through, into, grip, pilot=None, kind="through"):
    d = float(size[1:])
    dk, k, tool, clear = {"M2": (3.5, 1.3, "hex1.3", P.M2_CLEAR), "M3": (5.7, 1.65, "hex2", P.M3_CLEAR)}[size]
    hole = {"d": d, "clearance_d": clear, "into": kind, "side": "head", "length": float(length), "head": "button",
            "head_std": "ISO 7380-1", "head_dk": dk, "head_k": k, "grip": round(grip, 3)}
    f = {"id": sid, "designation": f"{size}x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction), "through": through,
         "threads_into": into, "tool": tool, "removable": True, "head": "button", "hole": hole}
    if pilot:
        hole["pilot_d"] = pilot
        f["reason"] = "thread-forming screw into the print, as on the real robot; engagement is over 2 diameters"
    if kind == "insert":
        hole.update(insert_d=2 * P.INSERT_R, insert_len=P.INSERT_L)
    if kind == "nut":
        hole.update(nut_af=P.NUT_AF, nut_m=P.NUT_T, nut_z=grip, nut_fit="surface")
    fasteners.append(f)


def insert(pid, host, at):
    parts.append(cots(pid, "insert", "heatset_m2", at, [0, 0, 0], retained="press_fit"))
    link(pid, host, "press_fit", "M2 brass heat-set insert melted into a 2.9 mm bore; the knurl holds it against pull-out", interference_mm=0.15)
    overlap(pid, host, 0.2, "3.2 mm insert melted into its 2.9 mm bore")


def cap_screws(host, spots):
    """M2 screws from below through a floor pad into a heat-set insert in the cap's boss."""
    seat = P.BELLY_Z + P.HEAD2_H + P.FIT
    for i, (x, y) in enumerate(spots):
        ins = f"ins_{host}_{i}"
        insert(ins, host, [x, y, P.CAP_BOSS_Z + P.INSERT_L / 2 + 0.05])
        screw(f"scr_{host}_{i}", "M2", P.M2_LID, [x, y, seat], UP, ["tub"], ins, P.CAP_BOSS_Z - seat, kind="insert")


cap_screws("rear_cap", P.CAP_SCREWS)
cap_screws("front_cap", P.FCAP_SCREWS)
for (s, sx), lid in zip(SIDES, ("lid_right", "lid_left")):
    for i, (x, y) in enumerate(P.LID_SCREWS):
        screw(f"scr_lid_{s}{i}", "M3", P.M3_LEN, [sx * x, y, P.LID_TOP], DOWN, [lid], "tub", P.LID_T, P.M3_TAP)
screw("scr_strap", "M3", P.M3_LEN, [P.TAB_X, P.TAB_SCREW_Y, P.BEAM_TOP + P.STRAP_T], DOWN, ["strap"], "rear_cap", P.STRAP_T, P.M3_TAP)

# plate screws with nuts under the arm's flange
outer, centre = P.SCREW_BACK
down = [0.0, *P.DOWN]
for i, (x, back) in enumerate(((P.SCREW_OUT, outer), (-P.SCREW_OUT, outer), (0.0, centre))):
    y, z = P.on_plate(back, P.PLATE_T)
    ny, nz = P.on_plate(back, -P.NUT_WEB - P.NUT_T / 2)
    nut = f"nut_{i}"
    parts.append(cots(nut, "nut", "nut_m3_thin", [x, ny, nz], [-P.TILT, 0, 0], **FLIP))
    screw(f"scr_plate_{i}", "M3", P.M3_PLATE, [x, y, z], down, ["plate", "arm"], nut, P.PLATE_T + P.NUT_WEB, kind="nut")
    fasteners[-1]["access_before"] = ["tub", "front_cap", "motor_rf", "motor_lf"]     # arm and plate are bolted together on the bench

# drive
for s, sx in SIDES:
    for e, y in (("f", P.AXLE_F), ("b", P.AXLE_R)):
        w, h, m = f"wheel_{s}{e}", f"hub_{s}{e}", f"motor_{s}{e}"
        cap = "front_cap" if e == "f" else "rear_cap"
        at = [sx * P.WHEEL_X, y, P.AXLE_Z]
        parts.append(made(h, "pulley", f"hub_{s}", at, **PRINT, print_orientation="+x", color=P.RED, rotates_with=h,
                          joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0},
                          label="red flanged hub, D bore"))
        parts.append(made(w, "wheel", "tyre", material="rubber", process="molded", color=P.BLACK, tyre_of=h, parent=h, rotates_with=h,
                          label="black foam rubber tyre"))
        parts.append(cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, y, P.AXLE_Z], [90, 0, 0] if sx > 0 else [90, 0, 180], retained="clamp",
                          retained_reason="drops between ribs and stops; the screwed cap presses on it from above", rotates_with="fixed"))
        link(m, "tub", "interlock", "gearbox sits between the gearbox plate, ribs and a rear stop, so the tub takes the drive torque", mechanical_key=True)
        link(m, cap, "interlock", "the cap sits 0.15 mm above the motor and is held by three M2 screws, so the motor cannot lift out", mechanical_key=True)
        link(h, m, "press_fit", "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
        link(w, h, "press_fit", "foam rubber tyre stretched over the hub between its two flanges and glued, as on the real wheels", interference_mm=0.2, mechanical_key=True)
        overlap(h, m, 2.0, "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep")

parts += [
    cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], [90, 0, -90], retained="clamp",
         retained_reason="ears sit in slotted posts, both caps close them from above", exposed=True,
         exposed_reason="the photo shows the servo through the open middle bay between the two lids; the shut flipper covers it"),
    cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], [0, 0, 0], retained="pocket",
         retained_reason="corner posts on four sides, two ribs under the lid hold it down"),
    cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, 0], retained="pocket",
         retained_reason="corner posts on four sides, two ribs under the lid hold it down"),
    cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 0], tool_free=True, marked=True,
         label="POWER ON/OFF", off_dir=[-1, 0, 0], retained="screws"),
]
for i, sx in enumerate((1, -1)):
    x = P.SW_X + sx * P.SW_HOLE
    insert(f"ins_switch_{i}", "tub", [x, P.SW_Y, P.SW_SEAT - P.INSERT_L / 2 - 0.05])
    screw(f"scr_switch_{i}", "M2", P.M2_SWITCH, [x, P.SW_Y, P.SW_SEAT + P.SW_FLANGE_T], DOWN, ["switch"], f"ins_switch_{i}", P.SW_FLANGE_T, kind="insert")
    fasteners[-1]["access_before"] = ["lid_left"]                                                    # the lid goes on after the electronics

for cap, end in (("rear_cap", "rear"), ("front_cap", "front")):
    link("servo", cap, "interlock", f"a strap of the screwed cap lies 0.1 mm over the {end} servo ear", mechanical_key=True)
link("servo", "tub", "interlock", "both servo ears stand in slotted posts that take the push along X and Y", mechanical_key=True)
link("horn", "servo", "shaft", "horn hub on the servo's splined output with its centre screw; the spline carries the torque", mechanical_key=True)
link("arm", "hinge_pin", "press_fit", "2 mm pin pressed into both arm knuckles, it turns with the arm", interference_mm=0.03)
link("hinge_pin", "rear_cap", "shaft", "pin turns in the U slot of the cap's hinge lug", clearance_mm=0.1)
link("hinge_pin", "strap", "shaft", "the screwed strap closes the U slot over the pin and takes the upward pull", clearance_mm=0.1)
link("strap", "rear_cap", "interlock", "the strap lies flat on the beam and over the lug, so a pull on the pin bends it against plastic", mechanical_key=False)
for box, lid in (("battery", "lid_right"), ("rx_esc", "lid_left")):
    link(box, "tub", "interlock", "corner posts on all four sides with 0.15 mm clearance")
    link(box, lid, "interlock", "two ribs under the screwed lid sit just above it, so it cannot lift off the floor")
overlap("horn", "arm", 16.0, "the horn pushes the arm: it only turns while it lifts the arm, but the sweep turns the horn with the arm held shut")


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


LOW = P.DECK_Z + 1.2                                                    # under the horn's sweep
BACK = (P.SERVO_Y - P.SERVO_L / 2 + P.AXLE_R + P.MOTOR_L / 2) / 2       # lane between the servo's rear ear and the rear motors
AHEAD = (P.SERVO_Y + P.SERVO_L / 2 + P.AXLE_F - P.MOTOR_L / 2) / 2      # lane between its front ear and the front motors
TUCK = (P.HORN_X0 + P.CAP_SCREWS[2][0] + P.BOSS_R) / 2                  # between the horn and the left cap bosses
OVER = -P.LID_IN - 3.4                                                  # lane over the ESC's inner end, under the left lid
HIGH = P.LID_Z0 - 2.0
FRONT_Y, REAR_Y = -3.0, P.GUARD_Y[1] + P.GUARD_T                                    # ends of that lane
BEHIND = P.CAP_SCREWS[2][1] + P.BOSS_R + 0.8                            # behind the horn's hub, under the rear cap
EDGE = P.CAP_SCREWS[2][0] + P.BOSS_R + 1.0                              # past the left cap boss
UNDER = (P.HORN_X0 + P.HORN_X1) / 2                                     # below the horn at rest
NOSE_Y = P.FCAP_SCREWS[1][1] - P.BOSS_R - 1.0                           # just behind the front cap's left boss


def ahead(z):
    """Way from under the left lid past the front cap's boss, below the horn, into the lane before the servo."""
    return [[OVER, FRONT_Y, HIGH], [P.FCAP_SCREWS[2][0], NOSE_Y, LOW + z], [UNDER, 0, LOW + z]]


def behind(z):
    """Way from under the left lid along the rear cap's boss, under its strap."""
    return [[OVER, REAR_Y, HIGH], [EDGE, BEHIND, LOW + z], [EDGE, BACK, LOW + z]]


wire("w_bat_sw", "battery.xt30", "switch.in", "power", 24, [[0, AHEAD - 0.4, LOW], *ahead(1)[::-1], [OVER, REAR_Y, HIGH]])
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 24)
wire("w_m_rf", "rx_esc.m1", "motor_rf.terminals", "motor", 26, [*ahead(1.5), [0, AHEAD - 0.4, LOW + 2]])
wire("w_m_rb", "rx_esc.m1", "motor_rb.terminals", "motor", 26, [[OVER, FRONT_Y, HIGH], *behind(1), [0, BACK, LOW + 3]])
wire("w_m_lf", "rx_esc.m2", "motor_lf.terminals", "motor", 26, [[P.ESC_X, FRONT_Y, HIGH], *ahead(2)])
wire("w_m_lb", "rx_esc.m2", "motor_lb.terminals", "motor", 26, [[P.ESC_X, P.ESC_Y, HIGH], *behind(2.5)])
wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 26, [[OVER, P.ESC_Y - 1, HIGH], *ahead(2.5), [0, AHEAD - 1.6, LOW + 6.5]])

SOURCE = "AWS 63 photo on the AWS fan wiki (reference/io.aws63.webp)"
spec = {
    "name": "IO", "profile": "aws2025", "robot_type": "flipper", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "IO", "source": SOURCE}, "proven_design": {"robot": "IO", "source": SOURCE},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "note": "flipper rests shut under gravity and stores no energy; the switch isolates the servo"},
    "can_run_inverted": False,
    "reference": [{"image": "reference/io.aws63.webp", "mask": "reference/io.aws63_mask.png", "view": "iso", "approximate": True}],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
    # a drive unit lifts out of its cradle whole; hub and tyre are glued up on the bench
    "teardown": [{"parts": [f"motor_{c}", f"hub_{c}", f"wheel_{c}"], "dir": UP} for c in ("rf", "rb", "lf", "lb")],
}


def raised(angle):
    """The same robot in the pose of the photo, for private scoring only."""
    out = json.loads(json.dumps(spec))
    for p in out["parts"]:
        if p["id"] == "arm":
            p["joint"]["default"] = angle
        if p["id"] == "horn":
            y, z = P.HINGE_Y, P.HINGE_Z
            a = math.radians(angle)
            off = P.HINGE_Z - P.ARM_Z0 + P.ROLL_R + P.FIT
            sy, sz = P.SERVO_OUT_Y - y, P.SERVO_Z - z
            along, across = sy * math.cos(a) + sz * math.sin(a), -sy * math.sin(a) + sz * math.cos(a)
            t = along + math.sqrt(P.HORN_R ** 2 - (across + off) ** 2)
            ry, rz = t * math.cos(a) + off * math.sin(a), t * math.sin(a) - off * math.cos(a)
            p["joint"]["default"] = round(math.degrees(math.atan2(rz - sz, ry - sy)) - P.HORN_REST, 2)
    turn = math.radians(angle)
    for f in out["fasteners"]:
        if "arm" in f["through"]:
            for k, (oy, oz) in (("at", (P.HINGE_Y, P.HINGE_Z)), ("dir", (0, 0))):
                x, y, z = f[k][0], f[k][1] - oy, f[k][2] - oz
                f[k] = r3([x, oy + y * math.cos(turn) - z * math.sin(turn), oz + y * math.sin(turn) + z * math.cos(turn)])
    return out


if __name__ == "__main__":
    with open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=1)
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as f:
            json.dump(raised(P.PHOTO_ANGLE), f, indent=1)
    print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
