"""Spec entries shared by both builds: drive, battery, radio, switch, lid inserts, wires."""
from __future__ import annotations


AWG_POWER, AWG_MOTOR = 22, 26
WIRE_SLACK = 10            # mm, enough to lift the lid with the radio on it


def r(*v):
    return [round(float(x), 4) for x in v]


class Kit:
    """Bound to one build's params module and model shim."""

    def __init__(self, P, shim):
        self.P, self.shim = P, shim
        self.wheels = [("fr", 1, P.WHEEL_YF), ("rr", 1, P.WHEEL_YR), ("fl", -1, P.WHEEL_YF), ("rl", -1, P.WHEEL_YR)]

    def model(self, part):
        return {"type": "model", "file": self.shim, "params": {"part": part}}

    def printed(self, pid, part, kind, color, label, up="+z", **kw):
        return {"id": pid, "kind": kind, "material": self.P.PRINT, "process": "fdm", "print_orientation": up, "shape": self.model(part),
                "at": r(0, 0, 0), "rot": r(0, 0, 0), "color": color, "label": label, **kw}

    def bought(self):
        P = self.P
        out = []
        seats = [(f"ins_{i}", x, y, P.LID_Z) for i, (x, y) in enumerate(P.POSTS)]
        seats += [(f"ins_sw_{i}", P.SW_X, P.MID_Y + s * P.SW_HOLE, P.SW_Z - P.SW_FACE) for i, s in enumerate((-1, 1))]
        for pid, x, y, top in seats:
            out.append({"id": pid, "kind": "insert", "catalog": P.INSERT, "at": r(x, y, top - P.INSERT_L / 2), "rot": r(0, 0, 0)})
        for n, sx, y in self.wheels:
            turn = r(90, 0, 0 if sx > 0 else 180)
            out.append({"id": f"motor_{n}", "kind": "motor", "catalog": P.MOTOR, "at": r(sx * P.MOTOR_X, y, 0), "rot": turn})
            out.append(self.printed(f"hub_{n}", "wheel_hub", "other", P.HUB, "printed hub, D bore", "+x", at=r(P.WHEEL_X - P.MOTOR_X, 0, 0),
                                    parent=f"motor_{n}", rotates_with=f"hub_{n}"))
            out.append({"id": f"tyre_{n}", "kind": "wheel", "material": "silicone", "process": "molded", "shape": self.model("tyre"),
                        "tyre_of": f"hub_{n}", "at": r(sx * P.WHEEL_X, y, 0), "rot": r(0, 0, 0), "color": P.TYRE, "rotates_with": f"hub_{n}",
                        "label": "cast silicone tyre bonded on the hub"})
        out += [{"id": "battery", "kind": "battery", "catalog": P.BATTERY, "retained": "pocket", "at": r(0, P.MID_Y, P.BAT_Z), "rot": r(0, 0, 0)},
                {"id": "esc", "kind": "esc", "catalog": P.ESC, "at": r(0, P.MID_Y, P.ESC_Z), "rot": r(0, 0, 180), "label": "receiver and drive ESC"},
                {"id": "switch", "kind": "switch", "catalog": P.SWITCH, "at": r(P.SW_X, P.MID_Y, P.SW_Z), "rot": r(180, 0, 90),
                 "retained": "screws", "tool_free": True, "marked": True, "actuation": [0, 1, 0], "off_dir": [0, 1, 0],
                 "label": "ON / OFF, lever through the belly slot"}]
        return out

    def connections(self, extra):
        c = list(extra)
        c += [("battery", "tub", "interlock", "pack sits between four ribs on two rails; the radio under the lid closes the pocket from above"),
              ("esc", "lid", "interlock", "radio sits between ribs of the lid with the battery closing the pocket from below"),
              *(("switch", f"ins_sw_{i}", "screw", "flange clamped flat on two belly pads by two M2 screws from inside into brass inserts against the thumb load") for i in range(2))]
        for i in range(len(self.P.POSTS)):
            c.append((f"ins_{i}", "tub", "press_fit", "knurled brass insert melted into a printed post, takes the lid screw's pull"))
        for i in range(2):
            c.append((f"ins_sw_{i}", "tub", "press_fit", "knurled brass insert melted into the belly pad, holds the switch ear"))
        for n, _, _ in self.wheels:
            c += [(f"motor_{n}", "tub", "interlock", "gearbox between wall, ribs and end stop; ribs of the screwed lid close the pocket from above"),
                  (f"hub_{n}", f"motor_{n}", "press_fit", "D bore pressed on the 3 mm output shaft carries drive torque and side load"),
                  (f"tyre_{n}", f"hub_{n}", "glue", "silicone tyre cast and bonded on the hub rim, carries traction only")]
        out = [{"a": a, "b": b, "method": m, "reason": why} for a, b, m, why, *_ in c]
        for d, row in zip(out, c):
            if len(row) > 4:
                d["mechanical_key"] = True
        for d in out:
            if d["method"] == "press_fit":
                d["interference_mm"] = 0.05
            if d["method"] == "shaft":
                d["clearance_mm"] = 0.3
        return out

    def wires(self):
        w = [("w_bat_sw", f"battery.{self.P.PACK.port}", "switch.in", AWG_POWER, "power"), ("w_sw_esc", "switch.out", "esc.bat", AWG_POWER, "power")]
        for n, sx, _ in self.wheels:
            w.append((f"w_{n}", "esc.m2" if sx > 0 else "esc.m1", f"motor_{n}.terminals", AWG_MOTOR, "motor"))
        return [{"id": i, "from": a, "to": b, "awg": g, "kind": k, "slack_mm": WIRE_SLACK} for i, a, b, g, k in w]

    def spec(self, name, photo, parts, fasteners, connections, source):
        return {
            "name": name, "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "generator": "make_spec.py",
            "reference_copy": {"robot": "Diplomatic Embargo", "source": source},
            "parts": parts, "fasteners": fasteners, "connections": connections, "wires": self.wires(),
            "electronics": {"failsafe": True, "weapon_remote_disable": False, "radio": "Malenki Nano, 2.4 GHz AFHDS 2A", "cells": 2},
            "reference": [{"image": f"reference/{photo}.webp", "mask": f"reference/{photo}_mask.png", "view": "iso", "approximate": True}],
            "renders": {"dir": "renders", "views": ["iso.png", "top.png"]},
            "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150}],
        }
