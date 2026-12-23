"""Write spec.json (AWS74 build, long forks) and spec_aws72.json (AWS72 build, short pods and a longer steel-edged blade)
from the masters in src/elevron_red/params.py. Never hand-edit the coordinates in the JSON."""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src" / "elevron_red"))
import params as P  # noqa: E402

MODEL = "src/elevron_red/parts.py"
RED, BLACK, GREY, WHITE, STEEL = "#e8322f", "#202226", "#3a3b3e", "#f2f2f2", "#6b5444"
PHOTOS = {"forks": "elevron_red.aws74", "short": "elevron_red.aws72"}


def r(v):
    return [round(float(x), 3) for x in v]


def made(pid, kind, part, color, material="nylon", process="fdm", orient="+z", args=None, **kw):
    d = {"id": pid, "kind": kind, "material": material, "process": process,
         "shape": {"type": "model", "file": MODEL, "params": {"part": part, **(args or {})}},
         "at": [0, 0, 0], "rot": [0, 0, 0], "color": color}
    if orient:
        d["print_orientation"] = orient
    d.update(kw)
    return d


def bought(pid, kind, cat, at, rot, retained, reason, **kw):
    return {"id": pid, "kind": kind, "catalog": cat, "at": r(at), "rot": rot, "retained": retained, "retained_reason": reason, **kw}


def screw(pid, what, at, d, through, into, head, tool, reason, **kw):
    return {"id": pid, "designation": what, "at": r(at), "dir": d, "through": through, "threads_into": into, "head": head, "tool": tool,
            "removable": True, "reason": reason, **kw}


def link(a, b, method, reason, **kw):
    return {"a": a, "b": b, "method": method, "reason": reason, **kw}


def build(front):
    short = front == "short"
    fr = {"front": front}
    parts = [
        made("chassis", "structure", "chassis", BLACK),
        made("lid", "structure", "lid", BLACK),
        made("cover_r", "structure", "cover_r", RED),
        made("cover_l", "structure", "cover_l", RED),
        made("arm", "weapon", "arm", BLACK, orient="+x", weapon={"kind": "lifter", "motor": "servo"}, actuated_by="servo",
             joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, P.PIVOT_Y, P.PIVOT_Z], "min": 0, "max": P.ARM_LIFT_DEG, "default": 0}),
        made("arm_rail", "other", "arm_rail", RED, orient="+x", args=fr, parent="arm", fused_with="arm"),
        *(made(f"mark_{c}", "other", f"mark_{c}", BLACK, orient="+z", fused_with="cover_r") for c in ("" if short else "01")),
        made("horn", "other", "horn", WHITE, orient="+x"),
        made("pushrod", "other", "pushrod", "#c9ccd0", orient="-x"),
        made("pivot_cap", "other", "pivot_cap", RED, orient="+x"),
        made("side_l", "armor" if short else "wedge", "side_l", RED, material="tpu", orient="-z", args=fr),
        made("side_r", "armor" if short else "wedge", "side_r", RED, material="tpu", orient="-z", args=fr),
    ]
    conns, wires = [], []
    for sx, tag in ((1, "r"), (-1, "l")):
        for sy, i in ((-1, 0), (1, 1)):
            w, h, m = f"wheel_{tag}{i}", f"hub_{tag}{i}", f"motor_{tag}{i}"
            o = "+x" if sx > 0 else "-x"
            parts += [made(w, "wheel", "tyre", BLACK, material="tpu", orient=o, args={"sx": sx, "sy": sy}, tyre_of=h),
                      made(h, "other", "hub", GREY, orient=o, args={"sx": sx, "sy": sy}),
                      bought(m, "motor", P.MOTOR, (sx * P.motor_x(), sy * P.AXLE_Y, 0), [0, 0, 0 if sx > 0 else 180], "press_fit",
                             "drops into an open-top cradle in the tub, 0.33 mm per side; a pad under the screwed lid clamps it")]
            conns += [link(m, "chassis", "press_fit", "N10 gearbox in its open-top cradle; the screwed lid's pad clamps it down", interference_mm=0.1),
                      link(h, m, "press_fit", "hub bore pressed on the 3 mm D-shaft", interference_mm=0.1),
                      link(w, h, "press_fit", "tyre stretched over the hub, 0.1 mm interference", interference_mm=0.1)]
            wires.append({"id": f"w_{m}", "from": f"el_rx_esc.{'m1' if sy > 0 else 'm2'}", "to": f"{m}.terminals", "kind": "motor", "awg": 28, "slack_mm": 8})
    sx, sy, sz = P.servo_center()
    parts += [
        bought("servo", "servo", P.SERVO, (sx, sy, sz), [90, 0, 90], "pocket",
               "body and ear plate drop between posts in the tub, 0.33 mm per side; the screwed lid closes it"),
        bought("el_battery", "battery", P.BATTERY, P.bat_center(), [0, 0, 90], "pocket", "ribs round the pack, 0.33 mm per side; two lid posts hold it down"),
        bought("el_rx_esc", "esc", P.ESC, P.esc_center(), [0, 0, 90], "pocket", "corner stops, 0.33 mm per side; two lid posts hold it down"),
        bought("el_switch", "switch", P.SWITCH, P.sw_center(), [0, 0, 90], "pocket",
               "hangs in two hooks under the lid, 0.33 mm play; it slides in from the outside and the tub wall stops it there; the lever stands in the lid slot",
               tool_free=True, marked=True, label="POWER ON/OFF", off_dir=[0, -1, 0]),
        bought("pivot_nut", "nut", P.NUT, (-P.lug_x()[1] - P.NUT_T / 2, P.PIVOT_Y, P.PIVOT_Z), [0, 90, 0], "fastener", "on the pivot screw, outside the left lug"),
        bought("stud_nut", "nut", P.NUT, (P.COV_X0 + P.SKIN + P.NUT_T / 2, P.STUD_Y, P.STUD_Z), [0, 90, 0], "fastener", "on the stud, against the cover's inner wall"),
    ]
    fast = [
        screw("fs_pivot", P.PIVOT_SCREW, (P.lug_x()[1] + P.CAP_T, P.PIVOT_Y, P.PIVOT_Z), [-1, 0, 0], ["pivot_cap", "lid", "arm"], "pivot_nut", "button", "hex2",
              "photo: red M3 button head at the rear of the arm; the arm turns on it between two lugs"),
        screw("fs_stud", P.STUD, (P.lug_x()[0], P.STUD_Y, P.STUD_Z), [1, 0, 0], ["lid", "cover_r"], "stud_nut", "countersunk", "hex2",
              "photo: threaded end and nut at the rear of the cover; ties the right lug to the cover wall; done up before the arm goes in", access_before=["arm"]),
    ]
    for i, (y, z) in enumerate(P.ARM_BOLTS):
        parts.append(bought(f"arm_nut{i}", "nut", P.NUT, (-P.ARM_X + P.ARM_NUT_SINK[i] - P.NUT_T / 2, y, z), [0, 90, 0], "fastener", "on the arm's cross bolt, against the left cheek", parent="arm"))
        fast.append(screw(f"fs_arm{i}", P.ARM_BOLT[i], (P.ARM_X, y, z), [-1, 0, 0], ["arm"], f"arm_nut{i}", "button", "hex2",
                          "photo: red button heads low on the arm; they tie the two cheeks together against side hits", access_before=["side_r", "side_l"]))
    for tag, k in (("r", 1), ("l", -1)):
        for i, (x, y) in enumerate(P.COV_SCREWS):
            fast.append(screw(f"fs_cover_{tag}{i}", P.COV_SCREW, (k * x, y, P.COV_SEAT_Z), [0, 0, -1], [f"cover_{tag}", "lid"], "chassis", "button", "hex1.3",
                              "photo: button head on the cover's outer edge; clamps cover and lid to the tub"))
        for i, y in enumerate(P.SIDE_SCREWS):
            fast.append(screw(f"fs_side_{tag}{i}", P.SIDE_SCREW, (k * P.side_screw_x(), y, P.SIDE_SCREW_Z), [-k, 0, 0], [f"side_{tag}"], "chassis", "button", "hex1.3",
                              "photo: button head in the waist of the side panel, into the tub flank"))
        conns += [link(f"cover_{tag}", "lid", "screw", "2 M2 screws through cover and lid into the tub"),
                  link(f"side_{tag}", "chassis", "screw", "2 M2 screws through the waist into the tub flank; the waist wraps the flank and the tongue hooks over the tub front",
                       mechanical_key=True)]
    conns += [
        link("lid", "chassis", "screw", "4 M2 screws through covers and lid into columns in the tub"),
        link("servo", "chassis", "interlock", "ear plate between posts, closed by the lid"),
        link("el_battery", "chassis", "interlock", "ribs, 0.33 mm per side; lid posts on top"),
        link("el_rx_esc", "chassis", "interlock", "corner stops, 0.33 mm per side; lid posts on top"),
        link("el_switch", "lid", "interlock", "two hooks under the lid; the tub wall closes their open side"),
        link("horn", "servo", "press_fit", "the printed nylon hub is pressed on the servo spline and carries only the rod push of about 10 N; a nylon horn on a splined brass output is the normal servo joint and goes on by hand before the lid closes", interference_mm=0.1),
        link("pushrod", "horn", "pin", "moulded pin through the horn's hole; the cover's wall stands 0.2 mm beside it"),
        link("pushrod", "arm", "shaft", "pin in the notch of the arm's hook; the rod pushes, the arm's weight brings it back"),
        link("arm", "lid", "shaft", "turns on the M3 pivot screw between the two lugs"),
        link("pivot_cap", "lid", "screw", "washer under the pivot screw head"),
    ]
    if short:
        parts.append(made("blade", "other", "blade", STEEL, material="steel", process="laser", orient=None, parent="arm"))
        conns.append(link("blade", "arm_rail", "interlock", "laid into the paused print: plastic above, below and through its two holes"))
    wires += [
        {"id": "w_bat_sw", "from": "el_battery.xt30", "to": "el_switch.in", "kind": "power", "awg": 24, "slack_mm": 8},
        {"id": "w_sw_esc", "from": "el_switch.out", "to": "el_rx_esc.bat", "kind": "power", "awg": 24, "slack_mm": 8},
        {"id": "w_servo", "from": "el_rx_esc.wpn", "to": "servo.signal", "kind": "signal", "awg": 28, "slack_mm": 8},
    ]
    ph = [PHOTOS[front]] if short else [PHOTOS["short"], PHOTOS["forks"]]
    return {"name": "elevron red" + (" aws72" if short else ""), "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller",
            "reference_copy": {"robot": "Elevron Red", "source": "AWS wiki photos aws72, aws74"},
            "proven_design": {"robot": "Elevron Red", "source": "https://aws.fandom.com/wiki/Elevron_Red"},
            "teardown": [{"parts": ["lid", "el_switch"], "dir": [0, 0, 1], "reason": "the switch hangs in hooks under the lid and comes off with it"}],
            "parts": parts, "fasteners": fast, "wires": wires, "connections": conns,
            "reference": [{"image": f"reference/{n}.webp", "mask": f"reference/{n}_mask.png", "view": "iso", "approximate": True}
                          for n in ("elevron_red.aws72", "elevron_red.aws74")] if ph else [],
            "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2}}


def main():
    for front, name in (("forks", "spec.json"), ("short", "spec_aws72.json")):
        path = HERE / name
        path.write_text(json.dumps(build(front), indent=1) + "\n")
        subprocess.run([sys.executable, "-m", "robot", "fasteners", str(path), "--fill"], cwd=HERE.parents[1], check=True, stdout=subprocess.DEVNULL)
        spec = json.loads(path.read_text())
        for f in spec["fasteners"]:
            if "nut" in f["threads_into"]:
                f["hole"].update(nut_fit="surface", nut_m=P.NUT_T)     # loose thin nuts against a wall, not pressed into a deep pocket
        path.write_text(json.dumps(spec, indent=1) + "\n")


if __name__ == "__main__":
    main()
