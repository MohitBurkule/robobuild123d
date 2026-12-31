"""Write spec.json (AWS 74/76, toothed face) and spec_plain.json (AWS 72, plain face) of Corsac from src/corsac/params.py. Run from the repo root: python robots/corsac/make_spec.py

Made parts are built in the body frame (deck level); every one is placed nose down by the pitch of the real robot.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..")), os.path.join(HERE, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from corsac import foxprint  # noqa: E402
from corsac import params as P  # noqa: E402
from corsac import parts as G  # noqa: E402
from robot.specgen import connector, revolute, rounded, write_spec  # noqa: E402

BLACK, WHITE, CLEAR, SILVER, BRASS = "#1b1c20", "#f2efe4", "#8fd6a4", "#c9cdd3", "#c9a24b"
PLASTIC = "abs"
parts, fasteners, connections, overlaps = [], [], [], []
BODY_AT, BODY_ROT = P.world((0.0, 0.0, 0.0)), [-P.PITCH_DEG, 0.0, 0.0]
W, D = P.world, P.turn


def euler(x_axis, z_axis):
    """rot [rx, ry, rz] (R = Rz Ry Rx) that sends local X and Z onto the given world axes."""
    x, z = x_axis, z_axis
    y = (z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0])
    ry = -math.asin(max(-1.0, min(1.0, x[2])))
    if abs(x[2]) > 0.9999:
        return rounded([math.degrees(math.atan2(-z[1], y[1])), math.degrees(ry), 0.0])
    return rounded([math.degrees(math.atan2(y[2], z[2])), math.degrees(ry), math.degrees(math.atan2(x[1], x[0]))])


def made(pid, kind, label, orient, color, material=PLASTIC, process="fdm", part=None, at=None, rot=None, **kw):
    p = {"id": pid, "kind": kind, "material": material, "process": process,
         "shape": {"type": "model", "file": "src/build_corsac.py", "params": {"part": part or pid}},
         "at": rounded(BODY_AT if at is None else at), "rot": rounded(BODY_ROT if rot is None else rot), "color": color, "label": label, **kw}
    if process == "fdm":
        p["print_orientation"] = orient
    parts.append(p)


def bought(pid, kind, cid, at, x_axis, z_axis, label, **kw):
    """Bought part at a body frame point, its local X and Z along body frame directions."""
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": rounded(W(at)), "rot": euler(D(x_axis), D(z_axis)), "label": label, **kw})


connect = connector(into=connections)


HEADS = {"button": ("button", "button", "ISO 7380-1", P.BTN_D, P.BTN_H), "csk": ("countersunk", "csk", "ISO 14581", P.CSK_D, P.CSK_H)}


def screw(fid, at, direction, through, into, length, grip, head="button", **kw):
    spec_head, rec_head, std, dk, k = HEADS[head]
    hole = {"d": P.M2, "clearance_d": P.CLEAR_D, "into": "through", "side": "head", "length": length, "head": rec_head,
            "head_std": std, "head_dk": dk, "head_k": k, "grip": round(grip, 3)}
    if head == "csk":
        hole.update(csk_angle=90.0, csk_d=P.CSK_SEAT_D, csk_depth=P.CSK_H, sink=0.0)
    fasteners.append({"id": fid, "designation": f"M2x{length}", "material": "steel", "at": rounded(at), "dir": rounded(direction),
                      "through": through, "threads_into": into, "tool": "hex1.3", "removable": True, "head": spec_head,
                      "hole": hole, **kw})


def insert(pid, top, direction, host, **kw):
    """Heat-set insert whose open end is flush at `top` (world), bore running along `direction`."""
    at = [top[i] + direction[i] * P.INSERT_L / 2 for i in range(3)]
    d = direction
    rot = euler((0.0, 1.0, 0.0), d) if abs(d[0]) > 0.5 else euler((1.0, 0.0, 0.0), d)
    parts.append({"id": pid, "kind": "insert", "catalog": "heatset_m2", "at": rounded(at), "rot": rot, "label": f"M2 heat-set insert in {host}",
                  "retained": "press_fit", **kw})
    connect(pid, host, "press_fit", "M2 brass heat-set insert melted into its printed boss; the knurl keys it against pull-out", interference_mm=0.1)
    overlaps.append({"a": pid, "b": host, "max_depth_mm": 0.15, "reason": "heat-set OD 3.2 melted into the 3.0 mm printed bore [expires 2028-12-31]"})


def step(p, d, s):
    return [p[i] + d[i] * s for i in range(3)]


X, Z, DOWN = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 0.0, -1.0)
SIDES = ((1, "r"), (-1, "l"))


def build(plain):
    for table in (parts, fasteners, connections, overlaps):
        table.clear()
    drop = P.rest_angle() if plain else 0.0
    face_screws, variant = (P.FACE_SCREWS_PLAIN, "_plain") if plain else (P.FACE_SCREWS, "")

    pivot = W((0.0, P.HINGE_Y, P.HINGE_Z))

    def aw(p):              # body frame point and direction carried by the arm, in the world
        return W(P.swing(p, drop))

    def ad(d):
        a, b = aw(d), aw((0.0, 0.0, 0.0))
        return tuple(a[i] - b[i] for i in range(3))

    arm_at = aw(P.unworld((0.0, 0.0, 0.0)))

    # -------------------------------------------------------------------------------------------- made parts
    made("tub", "structure", "black printed tub with paws, claws, rear beam and motor brackets", "+z", BLACK)
    made("lid", "armor", "black deck lid, its tongue holds the servo down", "-z", BLACK)
    made("arm", "weapon", "lifter arm: two legs, rails and the notched cross plate", "-z", BLACK, part=f"arm{variant}", at=arm_at, rot=(drop, 0, 0),
         actuated_by="servo", weapon={"kind": "lifter", "motor": "servo"},
         joint=revolute(pivot, [1.0, 0.0, 0.0], low=0.0, high=P.LIFT_MAX_DEG, default=0.0))
    on_arm = {"parent": "arm", "rotates_with": "arm"}
    face_label = "black printed face plate, plain chin (AWS 72)" if plain else "black printed face plate, saw teeth along the chin in one print with it (AWS 74, AWS 76)"
    on_face = {"at": W(P.face_pt(0, 0)), "rot": [-P.PITCH_DEG - P.FACE_DEG, 0.0, 0.0], **on_arm}
    made("face", "armor", face_label, "-z", BLACK, "pc", part=f"face{variant}", **on_face)
    for name, color in foxprint.COLORS.items():
        pieces = len(foxprint.areas(face_screws)[name])
        several = {"solids": pieces, "solids_reason": "separate colour areas of one printed sheet"} if pieces > 1 else {}
        made(f"print_{name}", "other", f"fox face print on paper, {name}", None, color, "tape", "laser", part=f"print_{name}{variant}", retained="adhesive", **several, **on_face)
        connect(f"print_{name}", "face", "tape", "paper print glued flat on the face plate over its whole area; decoration, carries no load")
    made("hinge_pin", "pin", "3 mm steel dowel, idler side of the arm hinge", None, SILVER, "steel", "cots", stock="3 mm dowel pin",
         retained="press_fit", at=(0, 0, 0), rot=(0, 0, 0), parent="arm")
    length = math.dist(P.ROD_AT, P.ROD_TIP)
    rod = D(tuple(v / length for v in G.rod_dir()))
    cross = (0.0, -rod[2] / math.hypot(*rod[1:]), rod[1] / math.hypot(*rod[1:]))
    rod_at = [a - (P.ROD_IN - P.FUSE) * (b - a) / length for a, b in zip(P.ROD_AT, P.ROD_TIP)]
    made("side_rod", "other", "copper-coated steel filler rod out of the right leg: keeps the robot from resting on its side", None, BRASS, "steel", "cots",
         stock="1.5 mm steel rod", retained="press_fit", at=W(rod_at), rot=euler(cross, rod), **on_arm)
    for side, tag in SIDES:
        made(f"cap_{tag}", "structure", "white block that clamps the gearbox down", "+z", WHITE, retained="adhesive")
        made(f"guard_{tag}", "armor", "clear green-edged side guard, laser cut", None, CLEAR, "pc", "laser")
        bought(f"motor_{tag}", "motor", P.MOTOR_ID, (side * P.MOTOR_X, P.WHEEL_Y, P.WHEEL_Z), (float(side), 0.0, 0.0), Z,
               "N10 1000 rpm gearmotor, clamped between bracket and white cap", exposed=True,
               exposed_reason="all three photos show the motor bay open behind the deck: the brass gearbox pins stand bare beside the white block")
        made(f"wheel_{tag}", "wheel", "printed TPU wheel with ribbed tread", "+x" if side < 0 else "-x", BLACK, "tpu",
             joint=revolute(W((side * P.WHEEL_X, P.WHEEL_Y, P.WHEEL_Z)), [1.0, 0.0, 0.0], low=0.0, high=360.0, default=0.0))
        connect(f"motor_{tag}", f"wheel_{tag}", "press_fit", "D-bore in the TPU hub grips the flat of the 3 mm motor shaft and carries the "
                "drive torque", interference_mm=0.1, mechanical_key=True)
        overlaps.append({"a": f"motor_{tag}", "b": f"wheel_{tag}", "max_depth_mm": 0.6, "reason": "D-shaft pressed into the TPU D-bore [expires 2028-12-31]"})
        connect(f"motor_{tag}", "tub", "interlock", "gearmotor drops between divider, bracket, rear rib and back stop; the white block under the lid closes "
                "the top", mechanical_key=True)
        connect(f"cap_{tag}", f"motor_{tag}", "glue", "white block bonded on the gearbox with silicone")
        connect(f"cap_{tag}", "lid", "interlock", "its flange is trapped between the divider wall and the screwed lid", mechanical_key=True)

    # ------------------------------------------------------------------------------------------ bought parts
    bought("servo", "servo", P.SERVO_ID, (P.SERVO_X, P.SERVO_Y, P.HINGE_Z), (0.0, -1.0, 0.0), X, "9 g metal servo, output axis is the arm hinge",
           exposed=True, exposed_reason="the photos show servo horn, wires and link in the open gap between deck and arm")
    bought("battery", "battery", P.BATTERY_ID, (P.BAT_X, P.BAT_Y, P.FLOOR_FRONT_Z + P.BAT_H / 2), X, Z, "2S 180 mAh LiPo", retained="pocket")
    bought("esc", "esc", P.ESC_ID, (P.ESC_X, P.ESC_Y, P.FLOOR_FRONT_Z + P.ESC_H / 2), X, Z, "Malenki Nano receiver + ESC", retained="adhesive")
    bought("switch", "switch", P.SWITCH_ID, (P.SW_X, P.SW_Y, P.FLOOR_FRONT_Z + P.SW_H / 2 + P.SW_LIFT), X, DOWN,
           "slide switch, worked through the belly", tool_free=True, marked=True, off_dir=[-1, 0, 0], actuation=[1, 0, 0], retained="adhesive")

    # --------------------------------------------------------------------------------------- screws and inserts
    down = D(DOWN)
    for side, tag in SIDES:
        for i, (x, y) in enumerate(P.LID_SCREWS):
            screw(f"bolt_lid_{tag}{i}", W((side * x, y, P.DECK_Z)), down, ["lid"], f"insert_lid_{tag}{i}", 5, P.LID_T)
            insert(f"insert_lid_{tag}{i}", W((side * x, y, P.LID_Z)), down, "tub")
        for i, (y, z) in enumerate(P.GUARD_SCREWS):
            inward = (-float(side), 0.0, 0.0)
            screw(f"bolt_guard_{tag}{i}", W((side * P.GUARD_X1, y, z)), inward, [f"guard_{tag}"], f"insert_guard_{tag}{i}", 5, P.GUARD_T)
            insert(f"insert_guard_{tag}{i}", W((side * (P.GUARD_X1 - P.GUARD_T), y, z)), inward, "tub")
        for i, (x, s) in enumerate(face_screws):
            screw(f"bolt_face_{tag}{i}", aw(P.face_pt(side * x, s)), ad(P.FACE_IN), ["face"], f"insert_face_{tag}{i}", 6, P.FACE_T)
            insert(f"insert_face_{tag}{i}", W(P.face_pt(side * x, s, P.FACE_T)), D(P.FACE_IN), "arm", **on_arm)
    x, y = P.TAIL_SCREW
    screw("bolt_tail", W((x, y, P.TAIL_Z + P.LID_T)), down, ["lid"], "insert_tail", 5, P.LID_T)
    insert("insert_tail", W((x, y, P.TAIL_Z)), down, "tub")

    # ---------------------------------------------------------------------------------------------- connections
    connect("arm", "servo", "shaft", "the hinge boss is moulded over the servo spline horn: servo output axis is the arm hinge and carries the "
            "lift torque", clearance_mm=0.05, mechanical_key=True)
    connect("servo", "tub", "interlock", "servo body lies in its bay, its ears between two ribs take the reaction torque; the screwed lid tongue "
            "holds it down", mechanical_key=True)
    connect("arm", "hinge_pin", "press_fit", "3 mm steel dowel pressed into the left leg; it swings with the arm", interference_mm=0.1, mechanical_key=True)
    overlaps.append({"a": "hinge_pin", "b": "arm", "max_depth_mm": 0.15, "reason": "dowel pressed into its 2.9 mm bore [expires 2028-12-31]"})
    connect("hinge_pin", "tub", "shaft", "the dowel turns in the printed idler post and takes half of the lifter load; it clicks in past a 2.8 mm neck",
            clearance_mm=0.1)
    overlaps.append({"a": "hinge_pin", "b": "tub", "max_depth_mm": 0.15, "reason": "3 mm dowel snaps past the 2.8 mm neck of its open seat when the arm goes in [expires 2028-12-31]"})
    connect("side_rod", "arm", "press_fit", "rod pressed 4.5 mm into the leg and glued", interference_mm=0.1, mechanical_key=True)
    overlaps.append({"a": "side_rod", "b": "arm", "max_depth_mm": 0.15, "reason": "1.5 mm rod pressed into its 1.4 mm bore [expires 2028-12-31]"})
    connect("battery", "tub", "interlock", "four fence walls on the floor locate the pack and the screwed lid closes the bay over it", mechanical_key=True)
    connect("esc", "tub", "glue", "receiver / ESC board bonded to the floor with silicone inside its printed fence, so shocks go into the soft bond")
    connect("switch", "tub", "glue", "switch body bonded with epoxy inside its printed fence, slider through the belly slot")

    wires = [
        {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": "power", "slack_mm": 8.0},
        {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "awg": 22, "kind": "power", "slack_mm": 8.0},
        {"id": "w_esc_mr", "from": "esc.m2", "to": "motor_r.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
        {"id": "w_esc_ml", "from": "esc.m1", "to": "motor_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
        {"id": "w_esc_servo", "from": "esc.wpn", "to": "servo.signal", "awg": 26, "kind": "signal", "slack_mm": 6.0},
    ]
    photos = [("aws72", "front_right_iso"), ("aws74", "front_left_iso"), ("aws76", "front_left_iso")]
    spec = {
        "name": "corsac_plain" if plain else "corsac", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller",
        "proven_design": {"robot": "Corsac", "source": "AWS wiki photos aws72, aws74, aws76"},
        "reference_copy": {"robot": "Corsac", "source": "AWS wiki photos aws72, aws74, aws76"},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "claims": [
            {"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
            {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
        "reference": [{"image": f"reference/corsac.{n}.webp", "mask": f"reference/corsac.{n}_mask.png", "view": v, "approximate": True} for n, v in photos],
        "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
        "teardown": [{"parts": [f"motor_{t}", f"wheel_{t}"], "dir": rounded(D(Z)),
                      "reason": "wheel is pressed on the shaft on the bench, then the pair drops into the open cradle"} for t in "rl"]
        + [{"parts": ["servo", "arm", "hinge_pin", "face", "side_rod"], "dir": rounded(D(Z)),
            "reason": "arm and pin go on the servo on the bench, then the three drop into the open bay"}]
        + [{"parts": ["lid"], "path": [rounded(v * P.LID_UP for v in D(Z)), rounded(D((0.0, 1.0, 0.0)))],
            "reason": "with the arm up the lid rises off the servo and slides out to the front"}]
        + [{"parts": [pid], "dir": rounded(D(Z)), "reason": "goes in square to the deck, which stands nose down"}
           for pid in ("cap_r", "cap_l", "battery", "esc", "switch", "insert_lid_r0", "insert_lid_l0", "insert_tail")],
        "service_pose": [{"parts": ["arm", "face", "side_rod", "hinge_pin", *(p["id"] for p in parts if p["id"].startswith("insert_face")),
                                    *(f["id"] for f in fasteners if f["id"].startswith("bolt_face"))],
                          "axis_at": rounded(pivot), "axis_dir": [1.0, 0.0, 0.0], "deg": P.SERVICE_DEG,
                          "reason": "the arm is lifted by hand so that the lid comes out from under it"}],
        "notes": "Generated by robots/corsac/make_spec.py from src/corsac/params.py.",
    }
    write_spec(HERE, spec, "spec_plain.json" if plain else "spec.json")
    print(spec["name"], len(parts), "parts,", len(fasteners), "fasteners,", len(connections), "connections; arm", round(drop, 2), "deg")


if __name__ == "__main__":
    build(False)
    build(True)
