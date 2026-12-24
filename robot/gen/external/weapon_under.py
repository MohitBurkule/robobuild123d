"""Undercutter: horizontal bar spinning UNDER the belly at the front, with a centre caster on the spin axis.

Spin axis vertical at (0, y_a). The 1806 outrunner hangs bell-down: its stator is bolted under the roof with 2 M2, the
bell turns in the body and comes out flush through a round hole in the belly, and the steel bar is clamped on the bell
face. The motor's shaft is lengthened down through the bar into one MR83 in a nylon caster puck that rides on the floor.
Motor bearings + one coaxial extra bearing (kin.double_bearing), the bar held on both sides (motor above, puck below).
The puck does not spin, so the nose rests on the spin axis, never on the bar (ground.pitch_rest). Two roof screws free
the whole weapon: it drops out through the belly.
"""

from __future__ import annotations

import math

from ..intent import I
from . import fasteners, sh, spinner
from .weapon import module

BAR_R = 34.0
BAR_W = 9.0
BAR_T = 3.0
AXIS_BACK = 16.0
BELLY_CLEAR = 1.6  # bar top below the belly
RUN_GAP = 1.2  # around the spinning bell and shaft (>= 1 mm left after runout)
PUCK_GAP = 1.5  # puck top below the bar (>= 1 mm left after runout)
PUCK_R = 6.0
PUCK_RELIEF = 0.5  # under the bearing, so its inner race and the shaft end run free
SHAFT_UP = RUN_GAP - 0.1 - PUCK_RELIEF  # shaft end above the bearing's lower face: clear of the puck floor
PUCK_BASE = PUCK_RELIEF + 1.0  # puck floor under the bearing
PUCK_BRG = dict(stock="MR83ZZ", r_out=4.0, r_in=1.5, w=3.0)
FLOOR_CLEAR = PUCK_BASE + PUCK_BRG["w"] + PUCK_GAP  # bar underside above the floor
CAVITY_R = spinner.MOTOR_R + RUN_GAP
PIN_R = 17.5  # the lock plate stays clear of the bell hole
LOCK_T = 0.8
SEAT_R = 1.45  # the 3 mm shaft is turned down to the bell's core bore (bl_1806_can), drawn at nominal like every press fit
MOTOR = "weapon_motor_stator"
STATOR_SCREW = 6  # M2x6: the roof pad is the grip, the rest goes into the stator's 3.5 mm tapped holes
SCREW_ENG = 3.25
PAD_T = STATOR_SCREW - SCREW_ENG  # roof thickness over the stator (countersunk heads flush with the roof)
LEAD_W = 3.0  # chase for the 3 phase leads
LEAD_GAP = 2.5  # leads drop this far behind the spinning bell


def belly_z(floor_z):
    """Belly height the module needs (frame_params uses it)."""
    return floor_z + FLOOR_CLEAR + BAR_T + BELLY_CLEAR


def roof_z(floor_z):
    """Roof height that carries the hanging motor (frame_params uses it)."""
    return belly_z(floor_z) - BELLY_CLEAR + spinner.MOTOR_L + PAD_T


@module("undercutter")
class Under:
    @staticmethod
    def geometry(plan):
        f = plan.frame
        ya = f.y1 - AXIS_BACK - f.max_inset()  # a sloped (cone) wall must not cut the motor pocket
        z_face = f.zt - PAD_T  # stator face under the roof pad
        zc = z_face - spinner.MOTOR_L / 2
        z_bar1 = z_face - spinner.MOTOR_L  # bar top on the bell face
        return ya, zc, z_face, z_bar1

    @staticmethod
    def lead_y(ya):
        """Where the phase leads drop from the stator to the floor channels, behind the bell."""
        return ya - spinner.MOTOR_R - LEAD_GAP - LEAD_W / 2

    @classmethod
    def prepare(cls, plan, h, g):
        plan.extra["weapon_motor"] = MOTOR
        plan.robot_type = "horizontal_spinner"
        plan.archetype = "horizontal_spinner"
        plan.extra["wedge_len"] = 30.0
        plan.extra["battery_side_mm"] = 7.5
        ya, zc, z_face, _ = cls.geometry(plan)
        r = CAVITY_R + 0.2
        plan.keepouts.append(("wmotor", -r, r, ya - r, ya + r))
        plan.anchors[f"{MOTOR}.phases"] = (0.0, ya - 9.0, z_face - 0.5)
        plan.extra.setdefault("approach", {})[f"{MOTOR}.phases"] = (0.0, cls.lead_y(ya))
        plan.extra.setdefault("drop_at_approach", set()).add(f"{MOTOR}.phases")  # the bell is right under the port

    @classmethod
    def add(cls, plan, h, g):
        f = plan.frame
        ya, zc, z_face, z_bar1 = cls.geometry(plan)
        cav = I("protection", "the bell turns in a round cavity inside the shell and comes out flush through the belly",
                f"bell r {spinner.MOTOR_R} + {RUN_GAP} mm", threats=["hspin_floor", "debris"])
        plan.add("top", sh.cyl_axis(CAVITY_R, z_face, f.zt, "z", 0.0, ya),
                 intent=I("load_path", "stator pad: roof thickened over the motor so its screws get their grip",
                          f"{PAD_T} mm = M2x{STATOR_SCREW} less {SCREW_ENG} mm engagement", threats=["reaction_gyro", "hspin_floor"]))
        plan.cut("top", sh.cyl_axis(CAVITY_R, f.split - 1.0, z_face, "z", 0.0, ya), intent=cav)
        plan.cut("bottom", sh.cyl_axis(CAVITY_R, f.zb - 1.0, f.split + 1.0, "z", 0.0, ya), intent=cav)
        yl = cls.lead_y(ya)
        plan.cut("top", sh.boxr(-LEAD_W / 2, LEAD_W / 2, yl - LEAD_W / 2, ya - 6.0, f.split - 1.0, z_face),
                 intent=I("wiring", "phase leads run rearward under the roof, then drop behind the bell",
                          f"{LEAD_W} mm chase", threats=["debris"]))
        for k, sgn in enumerate((1, -1)):  # along y: clear of the bar in its modelled pose (bar along x)
            cut, rec = fasteners.hole((0.0, ya + sgn * 8.0, f.zt), [0.0, 0.0, -1.0], f"M2x{STATOR_SCREW}", "countersunk", "tapped", PAD_T)
            plan.late_cut("top", cut, intent=I("assembly", "countersunk clearance hole down through the roof for the stator screw "
                                               "(robot.cad.holes)", "M2 clearance + head recess", threats=["flip_landing", "hazard_snag"]))
            plan.screw(id=f"bolt_wm{'ab'[k]}", designation=f"M2x{STATOR_SCREW}", at=list(rec.at), dir=[0.0, 0.0, -1.0], hole=rec.hole,
                       head="countersunk", tool="hex1.3", through=["chassis_top"], threads_into=MOTOR,
                       intent=I("load_path", "stator screws from the roof: weapon reaction torque into the shell; undo them and the "
                                "whole weapon drops out", f"1806 stator r 8, {SCREW_ENG} mm engagement", threats=["reaction_gyro"]))
        plan.connect(MOTOR, "chassis_top", "screw", "Stator face bolted under the roof pad with 2 M2 from the roof")
        plan.part(id=MOTOR, kind="weapon_motor", catalog="bl_1806_stator", at=[0.0, ya, zc], rot=[0.0, 90.0, 0.0],
                  rotates_with="fixed", ports={"phases": [-6.5, -9.0, 0.0]},
                  label="1806 outrunner, fixed half: hangs bell-down from the roof inside the body",
                  intent=I("load_path", "the stator takes the weapon's reaction torque into the roof", "1806 on 2S",
                           threats=["hspin_floor", "reaction_gyro"]))
        zm = z_bar1 - BAR_T / 2
        bar = sh.place(spinner.bar_shape(2 * BAR_R, BAR_W, BAR_T, spinner.SHAFT_R, [(PIN_R, 0.0, 1.6), (-PIN_R, 0.0, 1.6)]),
                       (0, 0, 0), (0, 0, 0))
        xm = zc - zm  # bar centre along the motor axis (motor local +x points down)
        plan.part(id="weapon", kind="weapon", material="steel", process="laser", shape=bar,
                  parent=MOTOR, at=[xm, 0.0, 0.0], rot=[0.0, -90.0, 0.0], rotates_with="weapon",
                  # joint axis up in the world, like spin_axis (the motor hangs upside down)
                  joint={"kind": "revolute", "axis": [-1, 0, 0], "pivot": [xm, 0.0, 0.0], "min": 0, "max": 360, "default": 0},
                  color="#d9dde2", organic=True,
                  weapon={"kind": "bar", "motor": MOTOR, "cells": 2, "reduction": 1.0, "spin_axis": [0, 0, 1],
                          "spin_dir": "ccw", "supported_both_ends": False, "teeth": 2},
                  label=f"{BAR_T:g} mm steel undercutter bar, {2 * BAR_R:g} mm tip to tip",
                  intent=I("load_path", "bar under the belly hits wheels and wedge lips low", f"{2 * BAR_R:g} x {BAR_W:g} x {BAR_T:g}",
                           threats=["hspin_floor", "vspin_side"]))
        plan.part(id="weapon_motor_bell", kind="other", catalog="bl_1806_can", parent="weapon", at=[0.0, 0.0, zc - zm],
                  rot=[0.0, 90.0, 0.0], rotates_with="weapon",
                  label="1806 bell = the bar's hub: turns in the body, its face flush under the belly",
                  intent=I("load_path", "the bell is the hub: nothing between motor and bar to fail",
                           f"bell r {spinner.MOTOR_R} + {RUN_GAP} mm", threats=["hspin_floor", "reaction_gyro"]))
        zf = plan.extra.get("_floor_z", z_bar1 - BAR_T - FLOOR_CLEAR)
        pw = PUCK_BRG["w"]
        zp1 = z_bar1 - BAR_T - PUCK_GAP
        zbb = zf + PUCK_BASE
        puck = sh.S(sh.cyl_axis(PUCK_R, zf, zp1, "z", 0.0, ya), sh.cyl_axis(PUCK_BRG["r_out"], zbb, zp1 + 0.5, "z", 0.0, ya),
                    sh.cyl_axis(PUCK_BRG["r_out"] - 0.6, zbb - PUCK_RELIEF, zbb + 0.1, "z", 0.0, ya))  # relief: the outer race sits on a shoulder
        plan.part(id="caster", kind="caster", material="nylon", process="fdm", print_orientation="-z", shape=puck,
                  rotates_with="fixed", color="#2a2c30",
                  label="nylon caster puck on the spin axis: the nose rides on it, the bar spins above the floor",
                  intent=I("load_path", "front support on the spin axis: keeps the bar off the floor when the robot "
                           "pitches forward", f"r {PUCK_R}, {zp1 - zf:.1f} mm tall", threats=["hspin_floor"]))
        bs = sh.place(sh.S(sh.cyl_axis(PUCK_BRG["r_out"], -pw / 2, pw / 2, "z", 0, 0),
                           sh.cyl_axis(PUCK_BRG["r_in"], -pw / 2 - 1, pw / 2 + 1, "z", 0, 0)), (0.0, ya, zbb + pw / 2))
        plan.part(id="wbearing", kind="bearing", material="steel", process="cots", stock=PUCK_BRG["stock"],
                  designation=PUCK_BRG["stock"], rotates_with="fixed", color="#555555", shape=bs,
                  label="MR83ZZ in the caster puck: the shaft's lower support",
                  intent=I("load_path", "lower rotor support and caster pivot (the one coaxial extra bearing)", "MR83ZZ 3 x 8 x 3",
                           threats=["hspin_floor"]))
        plan.part(id="wshaft", kind="shaft", material="titanium", process="cots", stock="3 mm Ti-6Al-4V rod",
                  shaft_of=MOTOR, rotates_with="weapon", color="#777777", parent="weapon",
                  shape=sh.U(sh.cyl_axis(spinner.SHAFT_R, zbb + SHAFT_UP - zm, z_bar1 - zm, "z", 0.0, 0.0),
                             sh.cyl_axis(SEAT_R, z_bar1 - zm - 0.5, z_face - RUN_GAP - zm, "z", 0.0, 0.0)),
                  label="motor rotor shaft replaced by a 3 mm Ti rod, lengthened down through the bar into the puck",
                  intent=I("load_path", "the bar sits between the motor bearings and the puck bearing", "3 mm Ti rod",
                           threats=["reaction_gyro", "hspin_floor"]))
        plan.connect("weapon", "weapon_motor_bell", "press_fit", "Bar seated on the bell face and clamped there by the circlip "
                     "under it, keyed through the shaft's D-flat", interference_mm=0.05, mechanical_key=True)
        plan.connect("weapon", "wshaft", "press_fit", "Bar bore pressed on the shaft's D-flat, circlip below",
                     interference_mm=0.05, mechanical_key=True)
        plan.connect("wshaft", "weapon_motor_bell", "press_fit", "The motor's own rotor shaft, lengthened: its turned seat "
                     "is pressed into the bell's core bore up to the shoulder", interference_mm=0.05, mechanical_key=True)
        plan.connect("wshaft", MOTOR, "shaft", "The rotor shaft runs in the stator's own two bearings, held by its circlip")
        plan.connect("wbearing", "caster", "press_fit", "MR83ZZ outer race pressed into the puck, on its base shoulder",
                     interference_mm=0.05, mechanical_key=True)
        plan.connect("wbearing", "wshaft", "shaft", "MR83ZZ inner race on the shaft end, circlip above: the puck stays still while the bar spins")
        # weapon lock: pin up through the bar into a steel plate lying on the floor inside
        xl = PIN_R
        z0 = f.zb + f.floor - 0.4  # sunk 0.4 in a pocket in the floor's top: captive sideways
        plan.late_cut("bottom", sh.boxr(xl - 3.1, xl + 3.1, ya - 3.1, ya + 3.1, z0, z0 + 0.5),
                      intent=I("retention", "pocket for the lock plate: the pin's side load goes into the pocket walls",
                               "6 x 6 + 0.2, 0.4 deep", threats=["reaction_gyro"]))
        plan.late_cut("bottom", sh.cyl_axis(1.6, f.zb - 0.5, z0 + 0.1, "z", xl, ya),
                      intent=I("service", "lock pin passes up through the floor", "3 mm pin + 0.2", threats=["reaction_gyro"]))
        lp = sh.S(sh.boxr(xl - 3.0, xl + 3.0, ya - 3.0, ya + 3.0, z0, z0 + LOCK_T), sh.cyl_axis(1.6, z0 - 0.5, z0 + LOCK_T + 0.5, "z", xl, ya))
        plan.part(id="lock_plate", kind="plate", material="steel", process="laser", shape=lp, rotates_with="fixed",
                  color="#c9ccd1", label="0.8 mm steel lock plate bonded on the floor inside: the weapon pin's upper seat",
                  intent=I("service", "weapon lock: the pin through the bar seats in steel, not in the printed floor",
                           "3 mm pin, 0.8 mm steel", threats=["reaction_gyro"]))
        plan.connect("lock_plate", "chassis_bottom", "press_fit", "Pressed into a 0.4 mm pocket in the floor, over the pin hole; the motor pad and pocket walls hold it",
                     interference_mm=0.05, mechanical_key=True)
        plan.extra["weapon_lock"] = {"type": "removable_pin", "dia_mm": 3.0, "axis": [0, 0, 1],
                                     "at": [xl, round(ya, 3), round(zm, 3)], "holes": ["weapon", "lock_plate"],
                                     "note": "red 3 mm REMOVE-BEFORE-FIGHT pin up through the bar into the floor lock plate"}
