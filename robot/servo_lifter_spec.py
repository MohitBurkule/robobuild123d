"""Spec records of the works drawn by robot/cad/servo_lifter.py: drive, servo, electronics, lid screws, wires.

    rig = Rig(CORE, "src/build_alpha.py")
    rig.drive("tub", "lid"); rig.lifter_servo("frame", "tub", "lid", pin_x1=2.0); rig.electronics("tub", "lid", switch=(14, 14))
    rig.made("tub", "structure", ...)            the robot's own parts
    write_spec(HERE, rig.spec("Alpha", ...))
"""

from __future__ import annotations

import math

from robot.cad import servo_lifter as G
from robot.catalog import find
from robot.specgen import DOWN, buyer, connector, inserter, maker, overlapper, revolute, rounded, wirer

KEYED = {"mechanical_key": True}
SIDES = (("r", 1), ("l", -1))
PLASTIC = {"material": "abs", "process": "fdm", "solid_fraction": 1.0}
BLACK, STEEL, RUBBER = "#1d2023", "#c9cdd3", "#22262a"
SWITCH_ID, SWITCH_FLANGE_Z, SWITCH_FLANGE_T, SWITCH_HOLE = "switch_bbb_ant_rvrn2", 1.75, 0.5, 7.5     # CAT
SWITCH_SCREW_L, TAP_D = 6.0, 1.6
DRIVE_RPM, DRIVE_NM = 1000, 0.02           # vendor speed; the stall torque is not published, 0.02 N m is a guess
SERVO_NM = 0.176                           # CAT: 1.8 kg cm stall
CAM = "the pin runs in the lever's slot: horn and weapon move together, the sweep turns one with the other held still"


class Rig:
    """The growing lists of one spec."""

    def __init__(self, core: G.Core, file: str):
        self.core = core
        self.parts, self.fasteners, self.connections, self.wires, self.overlaps, self.teardown = [], [], [], [], [], []
        self.made = maker(file, into=self.parts)
        self.cots = buyer("at", "rot", into=self.parts)
        self.join = connector(into=self.connections)
        self.allow = overlapper(into=self.overlaps)
        self.wire = wirer(into=self.wires)
        self.insert = inserter(self.cots, self.join, self.allow)

    def screw(self, sid, length, at, through, into, grip, direction=DOWN, tapped=False, nut=False, **kw):
        """M2 button-head screw into a heat-set insert, `tapped` into the plastic or into a `nut` outside the last part."""
        if tapped:
            thread = {"into": "tapped", "side": "both", "tap_d": TAP_D, "thread_depth": length - grip}
        elif nut:
            thread = {"into": "nut", "side": "both", "nut_fit": "surface"}
        else:
            thread = {"into": "through", "side": "head"}
        self.fasteners.append({
            "id": sid, "designation": f"M2x{length:g}", "material": "steel", "at": rounded(at), "dir": rounded(direction), "through": through,
            "threads_into": into, "tool": "hex1.3", "removable": True, "head": "button",
            "hole": {"d": 2.0, "clearance_d": G.M2_CLEAR, **thread, "length": length, "head": "button", "head_std": "ISO 7380-1",
                     "head_dk": 2 * G.M2_HEAD_R, "head_k": G.M2_HEAD_H, "grip": round(grip, 3)}, **kw})

    def insert_screw(self, name, host, seat, direction, through, length, grip, access_before=None, **moving):
        """A screw whose head sits at `seat`, and the insert flush in `host` under the clamped parts, `grip` thick."""
        d = direction
        mid = [seat[i] + d[i] * (grip + G.INSERT_L / 2) for i in range(3)]
        self.insert(f"ins_{name}", host, mid, [math.degrees(math.atan2(d[1], -d[2])), 0, 0], **moving)
        self.screw(f"scr_{name}", length, seat, through, f"ins_{name}", grip, d, **({"access_before": access_before} if access_before else {}))

    def lid_screws(self, lid, host, **more):
        c = self.core
        for i, (x, y, *z) in enumerate(c.screws):
            z = z[0] if z else c.lid_z
            self.insert_screw(f"lid{i}", host, [x, y, z + c.lid_t], DOWN, [lid], c.screw_l, c.lid_t, **more)

    def drive(self, tub, lid, hub_color=BLACK, tyre_color=RUBBER, lid_reason="ribs of the screwed lid stand 0.15 mm above the gearbox"):
        c = self.core
        for s, sx in SIDES:
            m, h, w = f"motor_{s}", f"hub_{s}", f"wheel_{s}"
            at = [sx * c.wheel_x, 0, c.axle_z]
            self.cots(m, "motor", c.motor_id, [sx * c.motor_x, 0, c.axle_z], [0, 0, 0 if sx > 0 else 180], retained="clamp", rotates_with="fixed",
                      retained_reason="lies in two notched stands against the wheel wall, the screwed lid closes it from above")
            self.made(h, "pulley", at=at, **PLASTIC, orient="-x" if sx < 0 else "+x", color=hub_color, rotates_with=h, joint=revolute(at),
                      label="wheel hub with a D bore")
            self.made(w, "wheel", part="tyre", material="rubber", process="molded", color=tyre_color, tyre_of=h, parent=h, rotates_with=h,
                      label="ribbed soft tyre")
            self.join(m, tub, "interlock", "gearbox lies in two notched stands between the wheel wall and a stop", **KEYED)
            self.join(m, lid, "interlock", lid_reason, **KEYED)
            self.join(h, m, "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the torque", interference_mm=0.1, **KEYED)
            self.join(w, h, "press_fit", "tyre stretched over the rim and bonded", interference_mm=0.2, **KEYED)
            self.allow(h, m, 2.0, "D bore on the D shaft: the turning flat passes the round side of the shaft in the sweep")
            self.teardown.append({"parts": [m, h, w], "dir": [0, 0, 1], "reason": "gearmotor lifts out with its wheel on"})

    def lifter_servo(self, lever, tub, lid, near=(), open_why=None):
        """Servo and horn. `lever` is the part with the slot; `near` other moving parts that the horn passes in the sweep.
        `open_why`: what the photo shows, when the original leaves the servo open to view."""
        c = self.core
        x, y, z = c.servo_at
        travel = c.horn_travel
        axis = [1.0 if travel > 0 else -1.0, 0, 0]
        self.made("horn", "other", material="aluminium", process="cnc", color=STEEL, rotates_with="horn", actuated_by="servo",
                  joint=revolute([c.horn_x[0], *c.servo[1:]], axis, high=round(abs(travel), 2)),
                  label="aluminium horn with its drive pin, milled in one piece, on the servo's splined hub")
        self.cots("servo", "servo", c.servo_id, [x, y, z], c.servo_rot, retained="clamp",
                  retained_reason="both ears stand in printed forks, a rib of the screwed lid keeps the case down",
                  **({"exposed": True, "exposed_reason": open_why} if open_why else {}))
        self.join("horn", "servo", "shaft", "horn plate riveted to the servo's own splined hub, held by its centre screw", fit="press", **KEYED)
        self.join("servo", tub, "interlock", "both ears stand in printed forks that take the reaction", **KEYED)
        self.join("servo", lid, "interlock", "a rib of the lid stands 0.15 mm above the case", **KEYED)
        self.join(lever, "horn", "shaft", "the horn's 2 mm pin runs in the lever's slot, 0.2 mm clearance", clearance_mm=0.2)
        for part in (lever, *near):
            self.allow("horn", part, 14.0, CAM)
        self.teardown.append({"parts": ["servo", "horn"], "dir": [0, 0, 1], "reason": "lifts out of its forks with the horn on"})

    def weapon(self, **extra):
        """Fields of the part that carries the weapon joint."""
        c = self.core
        return {"joint": revolute([0, *c.hinge], [1.0 if c.lift > 0 else -1.0, 0, 0], high=abs(c.lift)), "actuated_by": "servo",
                "weapon": {"kind": "lifter", "motor": "servo", "reduction": round(c.ratio, 2)}, **extra}

    def electronics(self, tub, lid, switch, top=None, battery_turn=-90, board_turn=90, roof=None):
        """Pack, board and switch; `switch` is (x, y) in the lid or in a `roof` over it, whose top is at `top`; None: the robot adds its own."""
        c = self.core
        top = c.lid_z + c.lid_t if top is None else top
        _, _, bh = G.catalog_size(c.battery_id)
        _, _, eh = G.catalog_size(c.esc_id)
        floor = c.deck + c.pad
        self.cots("battery", "battery", c.battery_id, [*c.battery, floor + bh / 2], [0, 0, battery_turn], retained="pocket",
                  retained_reason="printed stops on four sides, a rib of the screwed lid above")
        self.cots("rx_esc", "esc", c.esc_id, [*c.esc[:2], c.esc_floor + c.pad + eh / 2], [0, 0, board_turn], retained="adhesive",
                  retained_reason="2.3 g board on a foam pad inside printed stops")
        self.join("battery", tub, "interlock", "pack lies between printed stops on all four sides", **KEYED)
        self.join("battery", lid, "interlock", "a rib of the lid stands 0.15 mm above the pack", **KEYED)
        self.join("rx_esc", lid if c.esc_on_lid else tub, "tape", "foam pad on the floor inside printed stops; the board weighs 2.3 g", **KEYED)
        if switch:
            self.slide_switch(roof or lid, (*switch, top))
        self.wire("w_m_r", "rx_esc.m1", "motor_r.terminals", "motor", 26)
        self.wire("w_m_l", "rx_esc.m2", "motor_l.terminals", "motor", 26)
        self.wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 28)

    def slide_switch(self, panel, at, rear=False):
        """Slide switch on two screws, with its two leads; `at` lies on the top of `panel`, or on its upright back face with `rear`."""
        x, y, z = at
        turn = {"rot": [90, 0, 0]} if rear else {}

        def spot(dx, out):
            return [x + dx, y - out, z] if rear else [x + dx, y, z + out]
        self.cots("switch", "switch", SWITCH_ID, spot(0, -SWITCH_FLANGE_Z), **turn, tool_free=True, marked=True, label="POWER ON/OFF",
                  off_dir=[-1, 0, 0], retained="screws")
        for s, sx in SIDES:
            self.screw(f"scr_switch_{s}", SWITCH_SCREW_L, spot(sx * SWITCH_HOLE, SWITCH_FLANGE_T), ["switch"], panel, SWITCH_FLANGE_T, [0, 1, 0] if rear else DOWN,
                       tapped=True, reason="the screws pull the switch flange flat on its panel")
        self.wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22)
        self.wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22)

    def spec(self, name, robot_type, source, photos, weapon, reach, first=(), **extra):
        """The whole spec. `weapon` names the lifting group, `reach` how far ahead it works, `first` the teardown steps before the works."""
        c = self.core
        cells = find(c.battery_id)
        return {
            "name": name, "profile": "aws2025", "robot_type": robot_type, "locomotion": "roller", "generator": "make_spec.py",
            "reference_copy": {"robot": source[0], "source": source[1]}, "proven_design": {"robot": source[0], "source": source[1]},
            "reference": [{"image": f"reference/{p}.webp", "mask": f"reference/{p}_mask.png", "view": "iso", "approximate": True} for p in photos],
            "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
            "teardown": [*first, *self.teardown],
            "sim": {"forward": [0, 1], "strategy": "lifter", "drive": {"max_rad_s": round(DRIVE_RPM * math.pi / 30, 1), "torque_Nm": DRIVE_NM},
                    "lifter": {"group": weapon, "up_rad": round(math.radians(abs(c.lift)), 3), "down_rad": 0,
                               "torque_Nm": round(SERVO_NM * c.ratio, 3), "lock": ["horn"]},
                    "danger": [{"deg": 0, "half_deg": 40, "reach_mm": reach}],
                    "battery": {"cells": getattr(cells, "cells", None) or 2, "mAh": 180, "r_int_ohm": 0.1}},
            "weapon_lock": {"type": "external_pin", "note": "the lifter rests down under its own weight and stores no energy; the switch isolates the servo"},
            "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
                       {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
            "parts": self.parts, "fasteners": self.fasteners, "wires": self.wires, "connections": self.connections,
            "allow_overlap": self.overlaps, **extra}
