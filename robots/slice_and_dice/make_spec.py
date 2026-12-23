"""Writes spec.json (AWS72 build) here and in ../slice_and_dice_aws64 (AWS64 build) from src/slicedice/params.py.
Run from anywhere: python3 robots/slice_and_dice/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))
import build_slice  # noqa: E402
from slicedice import fasteners, params as P, tub  # noqa: E402

ORIGIN = {"at": [0, 0, 0], "rot": [0, 0, 0]}
ROTOR = {"rotates_with": "weapon"}
OPEN = {"exposed": True, "exposed_reason": "the real robot's outrunner hangs under the open nose in both photos"}
FOLDER = {"aws72": HERE, "aws64": os.path.join(HERE, "..", "slice_and_dice_aws64")}
SOURCE = {"aws72": "src/build_slice.py", "aws64": "../slice_and_dice/src/build_slice.py"}      # seen from each spec's folder
LOCK = {"aws72": "the bar's end hole and past the strut", "aws64": "the plate's window, between the bar and the tub's front wall"}
WM_FIXED_MM3 = 1100                    # base, stator and leads without the bell
WHITE, INK = "#f4f4f2", "#101112"


class Bot:
    def __init__(self, build):
        self.d = P.dims(build)
        self.build = build

    def made(self, pid, kind, material, process, color, label, **extra):
        """A part we make: drawn in place, except the rotor, which is drawn round its own axis."""
        vol = build_slice.build(pid, self.build).volume
        return {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label,
                "shape": {"type": "model", "file": SOURCE[self.build], "params": {"part": pid, "version": self.build}},
                "volume_mm3": round(vol, 1), **{**ORIGIN, **extra}}

    def printed(self, pid, kind, color, up, label, material="nylon", **extra):
        return self.made(pid, kind, material, "fdm", color, label, print_orientation=up, **extra)

    @staticmethod
    def bought(pid, kind, catalog, at, rot=(0, 0, 0), **extra):
        return {"id": pid, "kind": kind, "catalog": catalog, "at": [round(v, 3) for v in at], "rot": list(rot), **extra}

    def nose_parts(self):
        d, c = self.d, self.d.col
        out = [
            self.printed("tub", "structure", c["body"], "+z", "tub: open triangle with two struts and the tongue under the bar in one print"),
            self.printed("top_plate", "structure", c["body"], "-z", "top plate: lid of the tub, two arms and the motor plate"),
        ]
        if d.cap:
            out.append(self.printed("motor_cap", "armor", c["cap"], "-z", "blue motor cap", material="tpu"))
        for side, i in (("r", 0), ("l", 1)):
            out += [self.printed(f"ink_{side}", "other", INK, "-z", "eye ring and pupil, printed into the plate", fused_with="top_plate"),
                    self.printed(f"eye_{side}", "other", WHITE, "-z", "eye white, printed into the plate", fused_with=f"ink_{side}")]
        return out

    def rotor(self):
        d, c = self.d, self.d.col
        at = [*d.axis, P.BAR_Z]
        motor = (*d.axis, P.WM_Z)
        return [
            self.made("weapon", "weapon", "titanium", "waterjet", c["bar"], "two-ended bar",
                      joint={"kind": "revolute", "axis": [0, 0, 1], "pivot": at, "min": 0, "max": 360, "default": d.bar_deg},
                      weapon={"kind": "bar", "spin_axis": [0, 0, 1], "teeth": 2, "cells": 2, "reduction": 1.0,
                              "motor": "weapon_motor_stator", "supported_both_ends": False}, **{**ROTOR, "at": at}),
            self.made("bar_hub", "other", "aluminium", "turned", "#b9bdc0", "hub under the bar, screwed into the bell", parent="weapon",
                      secondary_ops=["flat", "drilled"], **ROTOR),
            self.made("weapon_shaft", "shaft", "steel", "cots", "#c9ced2", "the outrunner's own 1.5 mm shaft",
                      stock="1.5 mm silver steel", shaft_of="weapon_motor_can", parent="weapon", **ROTOR),
            self.bought("weapon_motor_stator", "weapon_motor", P.WM_ID + "__fixed", motor, (0, 90, -45), rotates_with="fixed",
                        volume_mm3=WM_FIXED_MM3, **OPEN),
            self.bought("weapon_motor_can", "other", P.WM_ID + "__bell", (0, 0, P.WM_Z - P.BAR_Z), (0, 90, 45), parent="weapon", **OPEN, **ROTOR),
        ]

    def drive(self):
        d, c, out = self.d, self.d.col, []
        for side, s in (("r", 1), ("l", -1)):
            up = "+x" if s > 0 else "-x"
            out += [
                self.bought(f"drive_{side}", "motor", "n10_2200rpm_6v", (s * P.MOTOR_X, P.WHEEL_Y, d.axle_z), (-90 * s, 0, 0 if s > 0 else 180),
                            exposed=True, exposed_reason="only the output shaft leaves the tub, through the side wall into the wheel, as on the real robot"),
                self.printed(f"hub_{side}", "other", c["hub"], up, "wheel hub"),
                self.made(f"wheel_{side}", "wheel", "rubber", "molded", c["tyre"], "rubber tyre", tyre_of=f"hub_{side}"),
            ]
        return out

    def electronics(self):
        return [
            self.bought("battery", "battery", "lipo_2s_180", (0, P.BAT_Y, P.BAT_Z + P.BAT_H / 2), retained="pocket",
                        retained_reason="stops on every side, two posts of the screwed top plate 0.1 mm above it"),
            self.bought("rx_esc", "esc", "bbb_malenki_nano", (P.RX_X, P.RX_Y, P.RX_Z + P.RX_H / 2), (0, 0, 180), retained="clamp",
                        retained_reason="pressed on the tub's pads by the foam block when the top plate goes on"),
            self.bought("weapon_esc", "esc", "bbb_ant_esc", (P.RX_X, P.RX_Y, P.TUB_TOP - P.ESC_T / 2), (0, 0, 180), retained="clamp",
                        retained_reason="pressed against the top plate by the foam block that stands on the receiver board"),
            self.made("foam_block", "other", "foam_tape", "sheet_cut", "#3a3a3a", "foam block between the receiver board and the ESC",
                      retained="clamp", retained_reason="squeezed between the board and the ESC by the closed top plate"),
            self.bought("switch", "switch", "switch_slide_12x4", (*self.d.switch[:2], P.TUB_TOP - P.SW_H / 2), (0, 0, self.d.switch[2]), retained="pocket",
                        retained_reason="boxed by a frame under the plate, a tub post presses it up against the plate", tool_free=True,
                        marked=True, label="ON OFF", off_dir=[1, 0, 0]),
        ]

    def parts(self):
        return self.nose_parts() + self.rotor() + self.drive() + self.electronics()

    def wires(self):
        d = self.d

        def w(wid, a, b, kind, awg, *via, **extra):
            return {"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 10,
                    **({"via": [[round(c, 2) for c in p] for p in via]} if via else {}), **extra}

        arm = [tub.LEAD_X - P.POST, d.window[0][1] + P.POST, tub.LEAD_Z]
        return [
            w("w_bat_sw", "battery.xt30", "switch.in", "power", 22),
            w("w_sw_rx", "switch.out", "rx_esc.bat", "power", 26),
            w("w_sw_wesc", "switch.out", "weapon_esc.bat", "power", 22),
            w("w_drive_l", "rx_esc.m1", "drive_l.terminals", "motor", 28),
            w("w_drive_r", "rx_esc.m2", "drive_r.terminals", "motor", 28),
            w("w_signal", "rx_esc.wpn", "weapon_esc.rx", "signal", 28),
            w("w_phases", "weapon_esc.motor", "weapon_motor_stator.phases", "motor", 24, arm,
              external=True, exposed_reason="the photos show the three leads leave the tub's front wall and run bare under the left arm, taped to it",
              rotor_ok="the motor's own leads: they leave the fixed stator base above its bell and run along the arm, taped to it as in both photos"),
        ]

    def connections(self):
        def c(a, b, method, reason, **extra):
            return {"a": a, "b": b, "method": method, "reason": reason, **extra}

        out = [
            c("top_plate", "tub", "screw", "plate held by six M2 screws into bosses that stand on the tub floor; the wall tops carry it"),
            c("weapon_motor_stator", "top_plate", "screw", "motor hangs from the nose of the plate on four M2 screws on its 9 mm circle, as in both photos"),
            c("weapon_motor_stator", "weapon_motor_can", "shaft", "the outrunner's own bearings carry its bell on the 1.5 mm shaft"),
            c("bar_hub", "weapon_motor_can", "screw", "two M2 screws pull the hub up against the bell face"),
            c("weapon", "bar_hub", "interlock", "two flats on the hub's pilot drive the bar, the flange clamps it against the bell"),
            c("weapon_shaft", "weapon_motor_can", "press_fit", "the motor's own shaft, supplied pressed in the bell", interference_mm=0.05),
            c("switch", "top_plate", "interlock", "printed frame under the plate boxes the switch, the tub post closes it from below"),
            c("weapon_esc", "top_plate", "interlock", "the closed plate squeezes a foam block that presses the 3 g ESC up against it"),
            c("rx_esc", "tub", "interlock", "the same foam block presses the 2.3 g board down on the tub's pads, between walls and bosses"),
            c("foam_block", "rx_esc", "interlock", "foam squeezed between the board and the ESC, friction keeps it in place"),
        ]
        if self.d.cap:
            out.append(c("motor_cap", "top_plate", "screw", "cap clamped on the plate by the four motor screws"))
        for s in "rl":
            out += [
                c(f"drive_{s}", "tub", "interlock", "gearbox boxed in by the side wall, ribs, floor pads and the plate above"),
                c(f"hub_{s}", f"drive_{s}", "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the torque", interference_mm=0.1),
                c(f"wheel_{s}", f"hub_{s}", "press_fit", "rubber tyre stretched over the hub rim and glued", interference_mm=0.1),
            ]
        return out

    def spec(self):
        photo = f"slice_and_dice.{self.build}"
        return {
            "name": f"Slice and Dice, triangular spinner ({self.build.upper()})", "profile": "aws2025", "robot_type": "horizontal_spinner",
            "locomotion": "roller", "cluster": 2, "generator": "make_spec.py",
            "reference_copy": {"robot": "Slice and Dice", "source": f"AWS wiki photo, {self.build.upper()} build"},
            "proven_design": {"robot": "Slice and Dice", "source": "AWS fan wiki photos aws64, aws72"},
            "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
            "reference": [{"image": f"reference/{photo}.webp", "mask": f"reference/{photo}_mask.png", "view": "iso", "approximate": True}],
            "parts": self.parts(), "fasteners": fasteners.spec_entries(self.d), "wires": self.wires(), "connections": self.connections(),
            "weapon_lock": {"type": "external_pin", "note": f"3 mm pit pin down through {LOCK[self.build]}; pulled before the fight"},
        }


if __name__ == "__main__":
    for name in sys.argv[1:] or [b for b, f in FOLDER.items() if os.path.isdir(f)]:
        with open(os.path.join(FOLDER[name], "spec.json"), "w") as f:
            json.dump(Bot(name).spec(), f, indent=1)
            f.write("\n")
