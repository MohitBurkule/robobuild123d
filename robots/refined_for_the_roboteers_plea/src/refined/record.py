"""The spec: parts, bought parts, screws, wires and why each joint holds. One tub, two builds (saw, axe)."""

from . import params as P
from . import parts as shapes
from .csg import num, rod_x

BLACK, RED, WHITE = "#1b1c1f", "#d8261c", "#f1f1ec"


def place(at, part):
    """Into the spec's frame; what is placed on a parent stays in the drawing's."""
    x, y, z = at
    return [num(x), num(y), num(z + (0 if part.get("parent") else P.G))]


def via(*pts):
    return [place(p, {}) for p in pts]


# leads soldered on the pads of the saw controller's top face
PAD_X, PAD_Y, PAD_Z = P.WESC.size[0] / 2 - 1, 3, P.WESC.size[2] / 2
WESC_PADS = {"bat": [-PAD_X, -PAD_Y, PAD_Z], "rx": [-PAD_X, PAD_Y, PAD_Z], "motor": [PAD_X, 0, PAD_Z]}
# signal and motor wires cross from right to left behind the gear, between the two drive motors
CROSS = ((11.0, -28.4, 17.0), (10.5, -38.5, 13), (-9.5, -38.5, 13))
ROUND = ((31.2, 2, 17.2), (31.2, -28.2, 17.2))
WIRE_KW = {"w_saw": {"slack_mm": 60, "external": True, "slip_ring": True,
                     "via": via((-10.8, -14.5, 17), (-10.8, -18, 26), (P.LEAD_X - 3, -26, 38), (P.LEAD_X, -20, 50), (P.LEAD_X, -20, 75), (P.LEAD_X, -15, 90)),
                     "exposed_reason": "the real robot runs the three motor leads down the outside of the arm under a heat-shrink sleeve (photo aws74)",
                     "rotor_ok": "the leads are tied to the arm and swing with it through 85 degrees; the free loop behind the gear takes the travel",
                     "strain_relief": "heat-shrink sleeve round the arm and leads"},
           "w_bat_sw": {"via": via((30, -29.5, 15.9), (18, -29.5, 15.9), (9.5, -31.5, 9))},
           "w_sw_rx": {"via": via((8, -34, 14), (18, -28.4, 17.8))},
           "w_dl": {"via": via(CROSS[1], CROSS[2])},
           "w_servo": {"via": via(*ROUND, *CROSS, (-9.5, -28, 12), (-15, -14.8, 12))},
           "w_sig": {"via": via(*ROUND, *CROSS, (-22, -28.2, 12))}}


# id, from, to, wire gauge, kind
WIRES = [("w_bat_sw", "battery.xt30", "switch.in", 22, "power"), ("w_sw_rx", "switch.out", "rx_esc.bat", 24, "power"),
         ("w_sw_saw", "switch.out", "saw_esc.bat", 22, "power"), ("w_dr", "rx_esc.m1", "drive_r.terminals", 26, "motor"),
         ("w_dl", "rx_esc.m2", "drive_l.terminals", 26, "motor"), ("w_servo", "rx_esc.wpn", "servo.signal", 26, "signal"),
         ("w_sig", "rx_esc.wpn", "saw_esc.rx", 30, "signal"), ("w_saw", "saw_esc.motor", "saw_motor.phases", 22, "motor")]
SLACK = 15
PHOTOS = 74, 76                         # events

# the loaded inside corners (screw posts to wall, wall to floor) are blended in the geometry; these are what is left
SHARP_OK = {
    "chassis": "screw posts and the wall-to-floor corners carry blends; the corners left are the roots of bay ribs, gear cheeks and shelves, which stand on the floor and are pressed between floor and top plate, so they load in compression, not in peel",
    "lid": "hold-down ribs meet the flat plate under compression only: they push down on the battery, board, servo and motors",
    "plough": "the tab is clamped flat between the top plate and the tub post by the screw, so its root cannot bend",
    "arm": "0.3 mm high thrust face round the axle and the counterbore floors under the motor screws; both are pressed flat, never pulled open",
    "pinion": "step between hub and teeth and the counterbore floor of the M2 screw; the screw keeps the step in compression",
}

REAL = {"robot": "Refined for the Roboteers Pleasure", "source": "AWS 73, 74 and 76 event photos in reference/"}
SEEN = "photos aws73 and aws74 show the electronics through the slots of the real top plate; the plate still covers them against direct hits"


def modelled(part):
    """A part drawn by build() of src/build_refined.py, in this drawing's frame."""
    return {"type": "model", "file": "src/build_refined.py", "params": {"part": part}}


def con(a, b, method, reason, **kw):
    return {"a": a, "b": b, "method": method, "reason": reason, **kw}


def connections(axe):
    """What holds what, and why it holds."""
    out = [con("servo", "chassis", "interlock", "servo lies in a printed cradle that traps its ears front, rear and sideways; the plate's rib holds it down, so arm torque goes into the tub"),
           con("pinion", "servo", "shaft" if axe else "press_fit", "pinion hub on the servo spline with its M2 centre screw; carries the arm torque", mechanical_key=True, interference_mm=P.PRESS),
           con("arm", "chassis", "shaft" if axe else "pin", "arm root turns on an M3 bolt in a slot between two cheeks; its thrust boss bears on both, so side loads go into the cheeks and the bolt takes the rest", mechanical_key=True),
           con("saw_motor", "arm", "screw", "TC1404 base bolted to the arm head with 4 x M2; carries the saw's reaction torque"),
           con("saw", "saw_motor", "screw", "saw clamped to the bell by 4 x M2 on the 5 mm bell pattern, centred on the motor shaft"),
           con("lock_pin", "arm", "pin", "2 mm pin through the beak's hole into the arm head stops the saw while handling; tied to the arm by a lanyard"),
           con("lid", "plough", "screw", "the two middle plate screws pass through the plough tabs into the tub posts, so a hit on the plough goes into the tub"),
           con("sleeve", "arm", "press_fit", "heat-shrink shrunk round the waist of the arm between the fin and the root, so it grips and cannot slide either way", interference_mm=P.SHRINK_GRIP),
           con("fork", "chassis", "interlock", "the fork's flange is clamped between the top plate and two shelves in the tub; its prongs stand through slots in the plate"),
           con("battery", "chassis", "interlock", "pack sits in a ribbed bay beside the gear; the receiver board and the plate's rib hold it down in a flip"),
           con("rx_esc", "lid", "interlock", "receiver board is clamped between the battery top and the rib under the top plate"),
           con("rx_esc", "battery", "tape", "double-sided foam tape under the board keeps it from sliding on the pack"),
           con("saw_esc", "chassis", "velcro", "saw ESC on a velcro pad between two ribs on the tub floor behind the servo"),
           con("switch", "chassis", "interlock", "switch body sits in a printed pocket, the fork's post holds it down, slider through the floor slot")]
    for n in "rl":
        out += [con(f"drive_{n}", "chassis", "interlock", "gearbox sits between two ribs with its output boss in the side wall hole and the top plate over it, so drive torque goes into the ribs"),
              con(f"drive_{n}", f"wheel_{n}", "press_fit", "D-bore on the 3 mm gearmotor shaft; the flat carries torque and the light interference holds it axially", interference_mm=P.PRESS, mechanical_key=True)]
    return out


def spec(swinging=False, axe=False):
    parts, bolts = [], []

    def made(i, kind, shape, color, up, label, material="nylon", process="fdm", at=(0, 0, 0), **kw):
        if i in SHARP_OK:
            kw["sharp_corners_ok"] = SHARP_OK[i]
        d = {"id": i, "kind": kind, "material": material, "process": process, "at": place(at, kw),
             "rot": kw.pop("rot", [0, 0, 0]), "color": color, "shape": shape, "label": label, **kw}
        if up:
            d["print_orientation"] = up
        parts.append(d)

    def buy(i, kind, cat, at, rot=(0, 0, 0), **kw):
        parts.append({"id": i, "kind": kind, "catalog": cat, "at": place(at, kw), "rot": list(rot), **kw})

    # The kinematics checks know one moving stage, and the saw needs it. So the shipped spec holds the arm at rest (like
    # Disector) and `--swing` writes a second spec whose arm turns 0..ARM_MAX, to sweep the arm against everything else.
    turns = lambda joint: {"joint": joint, "actuated_by": "servo"} if swinging else {}
    pivot = [0, P.AX_Y, num(P.AX_Z + P.G)]
    start = P.AXE_SWING if axe else 0.0
    swing = {"kind": "revolute", "axis": [-1, 0, 0], "pivot": pivot, "min": -start, "max": P.ARM_MAX - start, "default": 0}
    swinging = swinging or axe
    hull = "#f08a1d" if axe else RED
    made("chassis", "structure", modelled("tub"), BLACK, "+z", "black tub: motor ribs, servo cradle, battery bay, gear cheeks")
    made("lid", "structure", modelled("lid"), "#222326", "-z", "black top plate with chevron slots, 6 x M2")
    made("plough", "armor", shapes.plough(), hull, "+z", "red faceted wrap-round plough")
    made("fork", "other", shapes.fork(), hull, "+y", "U fork the arm is strapped into for transport; flange clamped under the top plate")
    if axe:
        made("arm", "weapon", shapes.axe_arm(), WHITE, "+x", "plain white arm printed in one piece with its 18 tooth gear", solid_fraction=P.ARM_FILL,
             weapon={"kind": "axe", "motor": "servo", "reduction": round(P.ZG / P.ZP, 3)}, **turns(swing))
        made("blade", "other", shapes.blade(), "#3a3d41", None, "ground steel pick, two M2 screws", material="steel", process="laser", parent="arm")
    else:
        made("arm", "structure", shapes.arm(), WHITE, "+x", "white arm printed in one piece with its 18 tooth gear",
             solid_fraction=P.ARM_FILL, **turns(swing))
    made("pinion", "other", shapes.pinion(start), "#2a2b2e", "+x", "7 tooth pinion on the servo spline", **({"rotates_with": "pinion"} if swinging else {}),
         **turns({"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, num(P.PIN_Y), num(P.PIN_Z + P.G)], "min": round(-start * P.ZG / P.ZP, 1),
                "max": round((P.ARM_MAX - start) * P.ZG / P.ZP, 1), "default": 0}))
    made("sleeve", "other", shapes.sleeve(), "#101113", "+z", "heat-shrink sleeve holding the motor leads on the arm", material="tpu", parent="arm")
    made("saw", "weapon", shapes.saw(), "#23272a", None, "1.5 mm steel saw: one long beak and five hook teeth", material="steel", process="laser",
         at=(P.SAW_X, P.SAW_Y, P.SAW_Z), rot=[0, 90, 0], parent="arm", rotates_with="saw",
         min_web_mm=P.SAW_WEB, min_web_reason="the TC1404 bell fixes the pattern: 4 x M2 on 5 mm round the 1.5 mm shaft",
         weapon={"kind": "disc", "spin_axis": [0, 0, 1], "teeth": P.SAW_TEETH, "cells": P.CELLS, "reduction": 1.0, "motor": "saw_motor", "locking_bar": "lock_pin"},
         joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [P.SAW_X, P.SAW_Y, P.SAW_Z], "min": 0, "max": 360, "default": 0})
    made("lock_pin", "locking_bar", rod_x(P.LOCK_R, (P.SAW_X - P.LOCK_OUT, P.ARM_T / 2 - P.ARM_SKIN - P.LOCK_TIP), *P.LOCK), "#ff2a1a", None,
         "2 mm steel pin through the beak's hole into the arm head, on a lanyard, removed before the fight", material="steel", process="bought", tethered=True, parent="arm")
    for s, n in ((1, "r"), (-1, "l")):
        rot = [0, 0, 0 if s > 0 else 180]
        made(f"wheel_{n}", "wheel", shapes.wheel(), "#202226", "+x", "ribbed TPU wheel, 3 window hub", material="tpu",
             at=(s * (P.WHEEL_IN + P.WHEEL_W / 2), P.WHEEL_Y, P.WHEEL_R), rot=rot)
        buy(f"drive_{n}", "motor", P.MOTOR, (s * P.DRIVE_X, P.WHEEL_Y, P.WHEEL_R), P.DRIVE.spec_rot(s))
    buy("servo", "servo", P.SERVO, P.SERVO_AT, P.SWING_SERVO.rot, retained="pocket", exposed=True, exposed_reason=SEEN)
    buy("battery", "battery", P.BATTERY, P.BAT_AT, P.PACK.spec_rot, retained="pocket", exposed=True, exposed_reason=SEEN)
    buy("rx_esc", "esc", P.RECEIVER, P.BOARD_AT, P.BOARD.spec_rot, exposed=True, exposed_reason=SEEN)
    buy("saw_esc", "esc", P.SAW_ESC, P.WESC_AT, P.WESC.spec_rot, ports=WESC_PADS, retained="velcro", exposed=True, exposed_reason=SEEN)
    buy("switch", "switch", P.SWITCH, P.SW_AT, (180, 0, 0), tool_free=True, marked=True, actuation=[1, 0, 0],
        label="ON / OFF slide switch, slider reached through a 7 x 2 mm floor slot")
    why = "the real robot carries its saw motor in the open at the arm tip (photos aws73 and aws74)"
    mx = -(P.ARM_T / 2 + P.MOTOR_L / 2)
    buy("saw_motor", "weapon_motor", "brotherhobby_tc1404_3800kv", (mx, P.SAW_Y, P.SAW_Z), (0, 0, 180), parent="arm", exposed=True, exposed_reason=why)

    def screw(i, des, at, d, through, into, grip, head="button", kind="insert", **kw):
        bolts.append({"id": i, "designation": des, "at": place(at, {}), "dir": d,
                  "through": through, "threads_into": into, "tool": kw.pop("tool", "hex1.3"), "removable": True, "head": head, **kw})

    for s, n in ((1, "r"), (-1, "l")):
        for k, p in (("s1", P.S1), ("s3", P.S3)):
            buy(f"ins_{k}{n}", "insert", "heatset_m2", (s * p[0], p[1], P.DECK - P.INS_L / 2), retained="press_fit")
            screw(f"bolt_{k}{n}", "M2x5", (s * p[0], p[1], P.TOP), [0, 0, -1], ["lid"], f"ins_{k}{n}", P.DECK_T,
                  reason="the plate drops straight down onto the tub, so its screws run down into the tub's inserts")
        buy(f"ins_s2{n}", "insert", "heatset_m2", (s * P.S2[0], P.S2[1], P.DECK - P.TAB_T - P.INS_L / 2), retained="press_fit")
        screw(f"bolt_s2{n}", "M2x8", (s * P.S2[0], P.S2[1], P.TOP), [0, 0, -1], ["lid", "plough"], f"ins_s2{n}", P.DECK_T + P.TAB_T,
              reason="one screw clamps plate and plough tab onto the tub post, as on the real robot; all three stack downward")
    screw("axle", "M3x20", (-P.CHEEK_OUT, P.AX_Y, P.AX_Z), [1, 0, 0], ["chassis", "arm"], "axle_nut", 2 * P.CHEEK_OUT - P.NUT_IN, tool="hex2")
    buy("axle_nut", "nut", "nut_m3_thin", (P.CHEEK_OUT - P.NUT_IN + P.AXLE_NUT_Z, P.AX_Y, P.AX_Z), (90, 60, 90))
    for k, (y, z) in enumerate(shapes.base_holes()):
        screw(f"bolt_m{k}", "M2x8", (P.ARM_T / 2 - P.HEAD_SEAT, y, z), [-1, 0, 0], ["arm"], "saw_motor", P.MOTOR_GRIP,
              reason="the motor base has tapped M2 holes on a 9 mm circle; screws come through the arm head from the far side")
    bell = shapes.ring(P.BELL_PCD)
    for k, (y, z) in enumerate(bell):
        screw(f"bolt_b{k}", "M2x4", (P.SAW_X - P.SAW_T / 2, y, z), [1, 0, 0], ["saw"], "saw_motor", P.SAW_T, rotates_with="saw", lock="threadlock",
              reason="the bell has tapped M2 holes on a 5 mm circle")
    for k, (y, z) in enumerate(shapes.AXE_BOLTS if axe else ()):
        buy(f"ins_axe{k}", "insert", "heatset_m2", (-P.ARM_T / 2 + P.INS_L / 2, y, z), (0, 90, 0), retained="press_fit", parent="arm")
        screw(f"bolt_axe{k}", "M2x5", (-P.ARM_T / 2 - P.AXE_T, y, z), [1, 0, 0], ["blade", "arm"], f"ins_axe{k}", P.AXE_T, lock="threadlock",
              reason="two screws clamp the pick flat on the arm's side, as in photo aws76")
    screw("bolt_pinion", "M2x16", (P.GEAR_W / 2 - P.PINION_SEAT, P.PIN_Y, P.PIN_Z), [-1, 0, 0], ["pinion"], "servo", P.PINION_GRIP, **({"rotates_with": "pinion"} if swinging else {}))

    wires = [{"id": i, "from": a, "to": b, "awg": g, "kind": k, "slack_mm": SLACK, **WIRE_KW.get(i, {})} for i, a, b, g, k in WIRES]
    joints = connections(axe)
    ov = [{"a": f"drive_{n}", "b": f"wheel_{n}", "max_depth_mm": P.OVERLAP["bore"], "reason": "the D-bore is 0.05 mm under the shaft for a press fit"} for n in "rl"]
    ov += [{"a": f"bolt_b{k}", "b": f"bolt_b{(k + 1) % len(bell)}", "max_depth_mm": P.OVERLAP["heads"],
            "reason": "drawn with a 3.8 mm head; the real M2 button head (ISO 7380) is 3.5 mm on a 3.54 mm pitch, as in photo aws74"} for k in range(len(bell))]
    ov.append({"a": "arm", "b": "sleeve", "max_depth_mm": P.OVERLAP["shrink"], "reason": "heat-shrink is stretched over the arm and grips it"})
    ov.append({"a": "arm", "b": "pinion", "max_depth_mm": P.OVERLAP["teeth"], "reason": "meshing gears: the checker turns one gear with the other held still, in reality they roll together at 7:18"})
    ref = [{"image": f"reference/refined_for_the_roboteers_pleasure.aws{n}.webp", "mask": f"reference/refined_for_the_roboteers_pleasure.aws{n}_mask.png",
            "view": "iso", "approximate": True} for n in PHOTOS]
    if axe:                                       # the servo axe has no saw, saw motor, saw controller or their screws and wires
        gone = {"saw", "saw_motor", "saw_esc", "sleeve", "lock_pin"}
        parts = [p for p in parts if p["id"] not in gone]
        bolts = [f for f in bolts if not gone & {*f["through"], f["threads_into"]}]
        wires = [w for w in wires if not gone & {w["from"].split(".")[0], w["to"].split(".")[0]}]
        joints = [c for c in joints if not gone & {c["a"], c["b"]}] + [
            con("blade", "arm", "screw", "ground pick clamped to the arm's side by two M2 screws into heat-set inserts")]
        left = {p["id"] for p in parts} | {f["id"] for f in bolts}
        ov = [o for o in ov if {o["a"], o["b"]} <= left]
    return {"name": "refined for the roboteers plea", "profile": "aws2025", "robot_type": "other", "locomotion": "roller",
            "generator": "src/build_refined.py", "reference_copy": REAL, "proven_design": REAL,
            "reference": ref, **({"renders": {"dir": "renders_axe"}} if axe else {}), "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": P.CELLS},
            **({"gears": [{"a": "pinion", "b": "arm", "teeth_a": P.ZP, "teeth_b": P.ZG, "module": P.MOD}]} if axe else {}),
            "parts": parts, "fasteners": bolts, "wires": wires, "connections": joints, "allow_overlap": ov,
            "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": P.LIMIT_G}]}

