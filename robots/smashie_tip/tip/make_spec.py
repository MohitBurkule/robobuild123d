"""Writes spec.json from src/tip/params.py. Run from anywhere: python3 robots/smashie_tip/tip/make_spec.py"""
import os
import sys
from functools import partial

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", "..", ".."))]
import build_tip  # noqa: E402
from robot.specgen import buyer, connector, modeller, overlapper, revolute, tidy, wirer, write_spec  # noqa: E402
from tip import fasteners, params as P  # noqa: E402

ORIGIN = {"at": [0, 0, 0], "rot": [0, 0, 0]}
SLACK = 10                # mm of spare wire
PHOTOS = ("tip.aws74", "tip.aws76")
SEEN = {"exposed": True, "exposed_reason": "the real Tip shows its parts through the opening whenever the plate is tipped up, as in all three photos"}


def printed(pid, kind, color, up, label, material="nylon", process="fdm", **extra):
    return {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label, "print_orientation": up,
            "shape": model(pid),
            "volume_mm3": round(build_tip.build(pid).volume, 1), **{**ORIGIN, **extra}}


bought = buyer("at", "rot", at_as=partial(tidy, digits=3), rot_as=list)
join = connector()
wire = wirer("kind", "awg", order="* id from to kind awg slack_mm via", via_as=lambda path: [tidy(p, 2) for p in path], slack=SLACK)
model = modeller("src/build_tip.py")
allow = overlapper()


def parts():
    rest = round(P.ANGLE_REST - P.ANGLE, 2)
    swing = round(P.arm_angle(P.ANGLE) - P.arm_angle(P.ANGLE_REST) + P.HORN_IDLE, 2)
    foam = printed("foam_block", "other", "#3a3a3a", "+z", "foam block between the receiver board and the gearmotors", "foam_tape", "sheet_cut",
                   retained="clamp", retained_reason="squeezed between the board and the gearmotors by the closed floor")
    foam.pop("print_orientation")
    out = [
        printed("shell", "structure", P.COL_SHELL, "-z", "shell: cheeks, deck, prongs, hooks and wheel wells in one print"),
        printed("floor", "structure", P.COL_SHELL, "+z", "floor with the posts that carry servo, battery and gearmotors"),
        printed("strap", "structure", P.COL_PLATE, "+z", "black strap across the back"),
        printed("label", "other", "#f4f4f2", "+z", "white ON sticker on the cover, as in AWS73 and AWS74", "tape", "laser"),
        printed("plate", "weapon", P.COL_PLATE, "-z", "tipping plate, hinged at its front edge",
                joint=revolute([0, P.HINGE_Y, P.HINGE_Z], [-1, 0, 0], low=rest, high=0, pivot_as=list),
                rotates_with="plate", weapon={"kind": "lifter", "motor": "servo"}, actuated_by="servo"),
        printed("horn", "other", P.COL_PLATE, "+y", "servo horn, pushes the plate up from below",
                joint=revolute([P.HORN_X, P.SERVO_FRONT, P.SERVO_Z], [0, 1, 0], high=swing, pivot_as=list),
                rotates_with="horn"),
        bought("servo", "servo", "servo_cs07", (P.SERVO_X, P.SERVO_Y, P.SERVO_Z), (-90, 0, 0), retained="clamp",
               retained_reason="both ears stand between posts on the floor, a beam of the shell holds the case down", rotates_with="fixed", **SEEN),
    ]
    for side, s in (("r", 1), ("l", -1)):
        up, turn = ("-x", 0) if s > 0 else ("+x", 180)
        on_shaft = {"parent": f"drive_{side}", "at": [round(-P.MOTOR_X, 3), round(-s * P.HOUSE_Y, 3), -P.AXLE_Z], "rot": [0, 0, turn], "rotates_with": f"hub_{side}"}
        out += [
            {**printed(f"hinge_{side}", "pin", "#c9ced2", None, "M2 x 27 button head screw, the plate turns on its plain end", "steel", "cots"),
             "stock": "M2 screw, plain shank"},
            bought(f"drive_{side}", "motor", "n10_2200rpm_6v", (s * P.MOTOR_X, P.HOUSE_Y, P.AXLE_Z), (0, 0, turn),
                   exposed=True, exposed_reason="only the output shaft leaves the shell, through the inner wall into the wheel behind the cheek"),
            printed(f"hub_{side}", "other", P.COL_TYRE, up, "spoked wheel hub", **on_shaft),
            printed(f"wheel_{side}", "wheel", P.COL_TYRE, up, "peach tyre", "tpu", tyre_of=f"hub_{side}"),
        ]
    return out + [
        bought("battery", "battery", "lipo_2s_180", (P.BAT_X, P.BAT_Y, P.BAT_Z), retained="pocket",
               retained_reason="boxed by floor ribs, the cheek and the deck above", **SEEN),
        bought("rx_esc", "esc", "bbb_malenki_nano", (0, P.RX_Y, P.RX_Z), (0, 0, 180), retained="clamp",
               retained_reason="pressed on the floor by the foam block under the gearmotors"),
        foam,
        bought("switch", "switch", "switch_slide_12x4", (P.SW_X, P.SW_Y, P.FLOOR_TOP + P.SW_H / 2), (180, 0, 0), retained="pocket",
               retained_reason="in a frame of floor ribs under a rib of the deck, its slider shows through the floor", tool_free=True, marked=True, label="ON OFF",
               off_dir=[1, 0, 0]),
    ]


def wires():
    low, y = P.CEILING_Z - P.RUN, (P.CEILING_Y0 + P.CEILING_Y1) / 2
    beside = -(P.WELL_X - P.RIB + P.SERVO_L / 2 - P.SERVO_X) / 2                       # between servo and wheel well
    behind = (P.SERVO_Y - P.SERVO_H / 2 + P.HOUSE_Y + P.MOTOR_W / 2) / 2               # between servo and gearmotors
    return [
        wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22, via=[[0, y, low], [-P.OPEN_X - 2 * P.RIB, P.CEILING_Y0, low]]),
        wire("w_sw_rx", "switch.out", "rx_esc.bat", "power", 26, via=[[beside, P.WELL_Y, P.SERVO_Z], [beside, behind, P.SERVO_Z], [P.RX_L / 4, behind, P.SERVO_Z]]),
        wire("w_drive_r", "rx_esc.m2", "drive_r.terminals", "motor", 28, connector="JST-PH inline plug"),
        wire("w_drive_l", "rx_esc.m1", "drive_l.terminals", "motor", 28, connector="JST-PH inline plug"),
        wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 28, via=[[beside, P.WELL_Y, P.SERVO_Z]]),
    ]


def connections():
    out = [
        join("floor", "shell", "screw", "floor held by six M2 screws from below into bosses that hang from the deck and the cover"),
        join("strap", "shell", "screw", "strap ties the two rear towers together with two M2 screws driven forward from the back"),
        join("label", "shell", "tape", "sticker on the flat cover over the right gearmotor, it carries no load"),
        join("servo", "floor", "interlock", "both servo ears stand between posts that take the push of the horn", mechanical_key=True),
        join("servo", "shell", "interlock", "a beam of the shell lies on the servo case and stops it lifting", mechanical_key=True),
        join("horn", "servo", "shaft", "horn on the servo's splined output with its centre screw; the spline carries the torque", mechanical_key=True),
        join("rx_esc", "floor", "interlock", "the foam block presses the 2.3 g board down on the floor between the motor posts"),
        join("foam_block", "rx_esc", "interlock", "foam squeezed between the board and the gearmotors, friction keeps it in place"),
        join("battery", "floor", "interlock", "the servo posts, a floor rib, the cheek and the wheel well wall on the sides, ribs of the deck above it"),
        join("switch", "floor", "interlock", "switch body boxed by four floor ribs, a rib of the deck stops it rising", mechanical_key=True),
    ]
    for s in "rl":
        out += [
            join(f"hinge_{s}", "shell", "press_fit", "hinge screw cuts its thread along 17 mm of cheek and boss, its head stops on the cheek", interference_mm=0.1),
            join("plate", f"hinge_{s}", "shaft", "the plate's barrel turns on the plain end of the hinge screw", clearance_mm=0.1),
            join(f"drive_{s}", "shell", "interlock", "gearbox boxed by the inner wall, the cover and ribs; the floor posts push it up"),
            join(f"hub_{s}", f"drive_{s}", "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the torque", interference_mm=0.1),
            join(f"wheel_{s}", f"hub_{s}", "press_fit", "TPU tyre stretched over the hub rim and glued", interference_mm=0.1),
        ]
    return out


def spec():
    return {
        "name": "Tip (Smashie & Tip)", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller", "cluster": 2,
        "generator": "make_spec.py",
        "reference_copy": {"robot": "Tip", "source": "AWS wiki photos aws73, aws74, aws76"},
        "proven_design": {"robot": "Smashie & Tip", "source": "https://aws.fandom.com/wiki/Smashie_&_Tip"},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "reference": [{"image": f"reference/{p}.webp", "mask": f"reference/{p}_mask.png", "view": "iso", "approximate": True} for p in PHOTOS],
        "parts": parts(), "fasteners": fasteners.spec_entries(), "wires": wires(), "connections": connections(),
        "allow_overlap": [
            *(allow("shell", f"hinge_{s}", 0.15, "the hinge screw cuts its own thread 0.05 mm deep in the nylon boss") for s in "rl"),
            allow("horn", "plate", 14.0,
                  "the horn pushes the plate from below: it only turns while it lifts the plate, but the sweep turns one with the other held still")],
        "modules": [{"id": f"wheel_unit_{s}", "root": f"drive_{s}", "parts": [f"hub_{s}", f"wheel_{s}"],
                     "note": "with the floor off, gearmotor and wheel drop out together through the open shaft slot"} for s in "rl"],
        "weapon_lock": {"type": "external_pin", "note": "the plate rests down under gravity and stores no energy; the switch isolates the servo"},
    }


if __name__ == "__main__":
    write_spec(HERE, spec(), end="\n")
