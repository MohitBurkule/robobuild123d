"""Writes spec.json from the masters in vls.py: `python3 robots/verty_little_secret/make_spec.py`."""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vls as V  # noqa: E402
sys.path.append(str(HERE.parents[1]))
from robot.specgen import connector, maker, overlapper, shifted, tidy, write_spec  # noqa: E402

BLACK, GREY, STEEL, RED, ANODISED = "#17191b", "#2b2e31", "#a9adb2", "#b3202a", "#b3202a"


def Z(z):
    return round(z - V.AXLE_Z, 4)


at = shifted((0, 0, -V.AXLE_Z))
made = maker("vls.py", "part", "material", "process", "color", "at", "rot", order="id kind material process color shape at rot *",
             at_as=at, rot_as=tidy, at=(0.0, 0.0, 0.0))


def child(pid, kind, part, material, process, color, x, **kw):
    """A part turning with the weapon: placed along the axle, x in robot coordinates."""
    p = made(pid, kind, part, material, process, color, parent="weapon", rotates_with="weapon", **kw)
    p["at"] = [round(x - V.DISC_X, 4), 0, 0]
    return p


def parts(tub, drive=None):
    """`drive` adds keys to both drive motors."""
    # stressed roots are modelled round or chamfered: pod pockets, fork roots, the uprights' feet
    sharp = "sharp_corners_ok"
    nylon = {"material": "nylon", "process": "fdm", "color": BLACK,
             sharp: "tough FDM nylon that yields before it cracks; the corners left square are screw boss and rib joints off the load path"}
    abs_ = {"material": "abs", "process": "fdm", "color": BLACK,
            sharp: "the corners left square are slot, boss and cradle joints that carry no weapon load: the uprights' screws clamp "
                   "onto rounded pads and the pod pockets have 1.2 mm radii"}
    axle_yz = (V.WPN_Y, V.WPN_Z)
    out = [
        made("tub", "structure", tub, print_orientation="+z", **abs_,
             label="One-piece tub: two pods, centre battery bay, corner blocks and wheel guards"),
        made("lid_r", "structure", "lid_r", print_orientation="+x", **nylon,
             label="Right lid with the motor upright and horn"),
        made("lid_l", "structure", "lid_l", print_orientation="-x", **nylon,
             label="Left lid with the bearing upright and horn"),
        made("fork_r", "fork", "fork", print_orientation="+x", pos=(V.FORK_X, 0, 0), **nylon),
        made("fork_l", "fork", "fork", print_orientation="+x", pos=(-V.FORK_X, 0, 0), **nylon),
        made("battery_clamp", "plate", "cover", print_orientation="-z", **nylon,
             label="Battery cover: a plate between the uprights on two ribs, their ends trapped under the lids"),
        made("weapon", "weapon", "disc", "steel", "waterjet", STEEL, pos=(V.DISC_X, *axle_yz),
             secondary_ops=["drilled"], min_web_mm=1.8,
             min_web_reason="BE1806 bell pattern: four M2 on 9 mm around the 2 mm shaft",
             weapon={"kind": "disc", "spin_axis": [1, 0, 0], "teeth": V.TEETH, "cells": 2, "reduction": 1.0, "motor": "weapon_motor_stator",
                     "locking_bar": "lock_pin"},
             joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": at(V.DISC_X, *axle_yz), "min": 0, "max": 360, "default": 0},
             rotates_with="weapon"),
        {"id": "weapon_motor_stator", "kind": "weapon_motor", "catalog": "bbb_be1806_2300kv__fixed", "at": at(V.WM_X, *axle_yz), "color": ANODISED,
         "rot": [180, 0, 180], "stator_face": "-x", "exposed": True,
         "exposed_reason": "as on the real robot: the BE1806 sits in the open slot between the two uprights"},
        {"id": "weapon_motor_can", "kind": "other", "catalog": "bbb_be1806_2300kv__bell", "parent": "weapon", "rotates_with": "weapon",
         "color": BLACK, "at": [round(V.WM_X - V.DISC_X, 4), 0, 0], "rot": [180, 0, 180], "role": "rotor", "exposed": True,
         "exposed_reason": "outrunner bell carrying the hook plate"},
        {"id": "motor_shaft", "kind": "shaft", "material": "steel", "process": "cots", "stock": "BE1806 2 mm rotor shaft",
         "color": GREY, "shape": {"type": "cylinder", "radius": 1.0, "height": MSH[1] - MSH[0]}, "parent": "weapon",
         "rotates_with": "weapon", "shaft_of": "weapon_motor_can", "at": [round(sum(MSH) / 2 - V.DISC_X, 4), 0, 0], "rot": [0, 90, 0]},
        child("weapon_axle", "shaft", "axle", "steel", "turned", GREY, V.AXLE_FL_X, secondary_ops=["drilled"],
              label="Turned flange + 5 mm journal, M5 end thread"),
        {"id": "axle_nut", "kind": "nut", "catalog": "nut_m5_nyloc", "parent": "weapon", "rotates_with": "weapon", "rot": [0, 90, 0],
         "at": [round(V.BEAR_X0 - V.SHIM_T - V.NUT_T / 2 - V.DISC_X, 4), 0, 0], "label": "M5 nyloc nut"},
        child("shim", "other", "shim", "steel", "laser", GREY, V.BEAR_X0 - V.SHIM_T, label="5 x 6 x 0.5 shim washer, cut from 0.5 mm sheet"),
        made("weapon_bearing", "bearing", "bearing", "steel", "cots", GREY, pos=(V.BEAR_X0, *axle_yz),
             designation=V.BEAR["code"], stock="MF85ZZ 5 x 8 x 2.5, 9.2 flange", rotates_with="fixed"),
        {"id": "lock_pin", "kind": "locking_bar", "material": "steel", "process": "cots", "color": RED, "tethered": True,
         "stock": "3 mm steel dowel", "shape": {"type": "cylinder", "radius": 1.5, "height": V.PIN_X[1] - V.PIN_X[0]}, "rot": [0, 90, 0],
         "at": at(sum(V.PIN_X) / 2, V.WPN_Y + V.PIN_AT[0], V.WPN_Z + V.PIN_AT[1])},
    ]
    for side, s in (("r", 1), ("l", -1)):
        out += [
            {"id": f"drive_{side}", "kind": "motor", "catalog": "bbb_n10_1000rpm", "at": at(s * V.MOTOR_X, V.AXLE_Y, V.AXLE_Z),
             "rot": [0, 0, 0 if s > 0 else 180], **(drive or {})},
            made(f"wheel_{side}", "wheel", "wheel", "tpu", "fdm", GREY, pos=(s * V.WHEEL_X, V.AXLE_Y, V.AXLE_Z),
                 rot=(0, 0, 0 if s > 0 else 180), print_orientation="+x", retained="press_fit",
                 retained_reason="bore printed undersize, pressed on the 3 mm gearbox shaft"),
            *(made(washer_id(side, i), "other", "washer", "steel", "laser", BLACK, pos=(s * x, y, V.ZT + V.LID_T), stock="0.5 mm sheet",
                   label="wide washer under the lid screw, as in every photo") for i, (x, y) in enumerate(V.LID_SCREWS)),
        ]
    out += [
        {"id": "battery", "kind": "battery", "catalog": "lipo_2s_180_turnabot", "at": at(*V.BATTERY_AT), "retained": "pocket"},
        {"id": "rx", "kind": "esc", "catalog": "bbb_malenki_nano", "at": at(*RX), "rot": [0, 0, 90], "retained": "tape"},
        {"id": "wesc", "kind": "esc", "catalog": "bbb_ant_esc", "at": at(*WESC), "rot": [0, 0, 90], "retained": "tape"},
        {"id": "switch", "kind": "switch", "catalog": "switch_bbb_ant_rvrn2", "at": at(-V.SWITCH_AT[0], V.SWITCH_AT[1], V.ZT + V.LID_T - 1.75),
         "rot": [0, 0, 90], "tool_free": True, "marked": True, "label": "ON/OFF slide switch", "off_dir": [0, -1, 0]},
    ]
    return out


def washer_id(side, i):
    return f"washer_{side}{i}"


MSH = (V.AXLE_FL_X - 1.9, V.SLOT_X - 1.0)
RX = (-32.6, 36.6, V.FLOOR_T + 1.45)
WESC = (30.0, 36.0, V.FLOOR_T + 2.1)


TOOL = {("button", "M2"): "hex1.3", ("csk", "M2"): "hex1.3", ("cap", "M2"): "hex1.5", ("button", "M3"): "hex2"}


def screw(fid, key, pos, d, through, into, reason, **kw):
    """`pos` is the bearing point of the head; sizes and the hole record come from vls.SCREWS."""
    c = V.SCREWS[key]
    des = c["fastener"]
    return {"id": fid, "designation": des, "at": at(*pos), "dir": d, "through": through, "threads_into": into,
            "head": V.FC.SPEC_HEAD[c["head"]] or "socket", "tool": TOOL[c["head"], des.split("x")[0]], "removable": True,
            "hole": V.record(key), "reason": reason, **kw}


def fasteners():
    f = []
    top = V.ZT + V.LID_T + V.WASHER_T
    for side, s in (("r", 1), ("l", -1)):
        for i, (x, y) in enumerate(V.LID_SCREWS):
            f.append(screw(f"fs_lid_{side}{i}", "lid", (s * x, y, top), [0, 0, -1], [washer_id(side, i), f"lid_{side}"], "tub",
                           "lid screw with a wide washer, as on the real robot; the lid drops on along z", washer=True))
        for i, (y, z) in enumerate(V.SKIRT_SCREWS):
            f.append(screw(f"fs_skirt_{side}{i}", f"skirt_{side}", (s * V.SLOT_X, y, z), [s, 0, 0], [f"lid_{side}"], "tub",
                           "ties the upright's skirt to the tub's slot wall, square to the face it sits on"))
        for i, x in enumerate(V.FORK_BOLTS):
            f.append(screw(f"fs_fork_{side}{i}", "fork", (s * x, V.Y_NOSE - V.FORK_TAB_T - V.WALL, V.FORK_BOLT_Z), [0, 1, 0],
                           ["tub", f"fork_{side}"], f"nut_fork_{side}{i}",
                           "fork bolt from inside the pod with the nut on the nose, as in the photos"))
    for i, (dy, dz) in enumerate(V.STATOR_HOLES):
        f.append(screw(f"fs_stator_{i}", "stator", (V.SLOT_X + V.UP_T - V.SCREWS["stator"]["cbore"], V.WPN_Y + dy, V.WPN_Z + dz), [-1, 0, 0],
                       ["lid_r"], "weapon_motor_stator", "BE1806 base screws on its 12/16 mm pattern"))
    for i, (y, z) in enumerate(V.HUB_SCREWS):
        f.append(screw(f"fs_hub_{i}", "hub", (V.AXLE_FL_X - V.AXLE_FL_T, V.WPN_Y + y, V.WPN_Z + z), [1, 0, 0], ["weapon_axle", "weapon"],
                       "weapon_motor_can", "clamps axle flange and hook plate on the bell's M2 taps; driven before the left lid goes on",
                       access_before=["weapon_bearing", "lid_l", "axle_nut"]))
    return f


def nuts():
    return [{"id": f"nut_fork_{side}{i}", "kind": "nut", "catalog": "nut_m3_alu", "rot": [90, 0, 0],
             "at": at(s * x, V.Y_NOSE + NUT_M3_T / 2, V.FORK_BOLT_Z)}
            for side, s in (("r", 1), ("l", -1)) for i, x in enumerate(V.FORK_BOLTS)]


NUT_M3_T = 2.4


con = connector()


def connections():
    c = [
        con("weapon_motor_stator", "lid_r", "screw", "four M2 screws clamp the BE1806 base on the right upright"),
        con("weapon", "weapon_motor_can", "screw", "four M2 screws through axle flange and plate into the bell"),
        con("weapon_axle", "weapon", "screw", "axle flange bolted flat on the plate, carries the bearing-side load"),
        con("motor_shaft", "weapon_motor_can", "press_fit", "the motor's own rotor shaft, pressed in the bell at the factory",
            interference_mm=0.05, mechanical_key=True),
        con("motor_shaft", "weapon_axle", "press_fit", "shaft end pilots the axle flange so the plate runs true", interference_mm=0.05,
            mechanical_key=True),
        con("weapon_axle", "weapon_bearing", "shaft", "5 mm journal runs in the MF85ZZ inner race: second support of the weapon"),
        con("weapon_bearing", "lid_l", "press_fit", "MF85ZZ pressed in the left upright from outside, its flange seats on the outer face",
            interference_mm=0.05, mechanical_key=True),
        con("axle_nut", "weapon_axle", "press_fit", "M5 thread on the axle end; the nyloc collar grips it and pulls the inner race against the axle shoulder",
            interference_mm=0.05, mechanical_key=True),
        con("shim", "weapon_axle", "press_fit", "shim washer clamped between the inner race and the M5 nut on the journal", interference_mm=0.02,
            mechanical_key=True),
        con("lock_pin", "lid_l", "pin", "3 mm pin through the left upright into a window of the plate, tethered, removed to fight"),
        con("battery", "tub", "interlock", "pack sits in the centre bay between front, rear and end walls, cover on top"),
        con("battery_clamp", "lid_r", "interlock", "the cover is trapped between the pack and the two bolted lids"),
        con("rx", "tub", "tape", "foam tape on the pod floor, boxed in by the slot wall bosses and the side wall"),
        con("wesc", "tub", "tape", "foam tape on the pod floor beside the phase lead port"),
        con("switch", "lid_l", "screw", "two M2 screws through the switch's steel ears into the lid"),
    ]
    for side in "rl":
        c += [con(f"lid_{side}", "tub", "screw", "two washer screws on top, two countersunk screws through the skirt"),
              *(con(washer_id(side, i), f"lid_{side}", "screw", "clamped under the head of the lid screw, spreads its load on the printed lid",
                    mechanical_key=True) for i in range(len(V.LID_SCREWS))),
              con(f"fork_{side}", "tub", "screw", "two M3 bolts through the tab, the tab let into the nose"),
              con(f"drive_{side}", "tub", "interlock", "gearbox drops into a cradle: ribs both sides, rails under, side wall and end stops, bolted lid on top"),
              con(f"wheel_{side}", f"drive_{side}", "press_fit", "TPU bore printed undersize and pushed on the 3 mm gearbox D-shaft", interference_mm=0.05,
                  mechanical_key=True)]
    return c


def wires():
    """Every lead with its route. They cross between the pods in the gap between the pack and the bay's front wall,
    where V.LEAD_Z, V.LEAD_DY and V.LEAD_MID_Z say."""
    gap = V.BAY_Y1 - V.WALL - V.LEAD_GAP / 2    # y of that gap
    over = 18.0                                 # x where a lead leaves the gap into a pod
    slot = V.SLOT_X + V.UP_T / 2

    def w(wid, a, b, awg, kind, via, **kw):
        return {"id": wid, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": 8, "via": [at(*v) for v in via], **kw}
    out = [
        w("w_bat_sw", "battery.jst_rcy", "switch.in", 20, "power", [(-5, gap, 0), (-over, gap, 0), (-22, 23.5, 9.0)], connector="2 mm bullet"),
        w("w_sw_rx", "switch.out", "rx.bat", 24, "power", [(-29.2, 27.5, 8.2), (-29.2, 22.5, 6.0)], connector="2 mm bullet"),
        w("w_sw_wesc", "switch.out", "wesc.bat", 20, "power",
          [(-21.5, 27, 8.8), (-over, gap, 0), (over, gap, 0), (24, 21.5, 8.5), (32, 21.8, 6.0)], connector="2 mm bullet"),
        w("w_rx_l", "rx.m2", "drive_l.terminals", 26, "motor", [(-35, 19.9, 5.5), (-26, 20.2, 8.0), (-21.4, 19.8, 9.5), (-21.2, 14.5, 11.0)], connector="2 mm bullet"),
        w("w_rx_r", "rx.m1", "drive_r.terminals", 26, "motor",
          [(-38.0, 49, 5.8), (-35, 26, 6.2), (-over - 2, gap, 0), (over, gap, 0), (21.4, 17.5, 11.2)], connector="2 mm bullet"),
        w("w_rx_wesc", "rx.wpn", "wesc.rx", 30, "signal",
          [(-26.5, 49, 5.4), (-26.5, 25, 5.6), (-over - 2, gap, 0), (over, gap, 0), (25, 22.5, 5.0)]),
        w("w_wesc_wm", "wesc.motor", "weapon_motor_stator.phases", 20, "motor",
          [(29, 49.0, 6.0), (24, 42, 9.5), (slot + 4.5, 33.6, 16.5), (slot, 33.6, 20.0), (slot - 2.6, 32.6, 24.5)], external=True, connector="2 mm bullet",
          exposed_reason="the motor stands in the open slot as on the real robot; only the last 12 mm shows, between the motor's own lead "
                         "exit and the port through the right upright, tucked behind the bell and tied at the port",
          rotor_ok="the exposed part runs along the upright's face outboard of the bell's open end, in the motor's own lead position"),
    ]
    for lead in out:
        in_gap = [p for p in lead["via"] if p[1] == at(0, gap, 0)[1]]
        for p in in_gap:
            p[1] = round(p[1] + V.LEAD_DY.get(lead["id"], 0), 4)
            p[2] = Z(V.LEAD_Z[lead["id"]])
        if len(in_gap) == 2 and in_gap[0][0] * in_gap[1][0] < 0:      # crosses the whole bay: hold it down in the middle too
            lead["via"].insert(lead["via"].index(in_gap[1]), [0.0, in_gap[0][1], Z(V.LEAD_MID_Z.get(lead["id"], V.LEAD_Z[lead["id"]]))])
    return out


def build(tub, photos, drive=None):
    sw = [screw(f"fs_switch_{i}", "switch", (-V.SWITCH_AT[0], V.SWITCH_AT[1] + d, V.ZT + V.LID_T + 0.5), [0, 0, -1], ["switch"], "lid_l",
                "switch ear screw into a boss under the lid") for i, d in enumerate((-V.SWITCH_PITCH / 2, V.SWITCH_PITCH / 2))]
    return {
        "name": "verty little secret", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller",
        "generator": "make_spec.py",
        "proven_design": {"robot": "Verty Little Secret", "source": "AWS 72, 74 and 76 event photos in reference/"},
        "reference_copy": {"robot": "Verty Little Secret", "source": "AWS 72, 74 and 76 event photos in reference/"},
        "parts": parts(tub, drive) + nuts(), "fasteners": fasteners() + sw, "wires": wires(), "connections": connections(),
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "AFHDS 2A (Malenki-Nano)", "cells": 2, "indicator": "rx"},
        "allow_overlap": OVERLAP,
        # the weapon and both uprights are built up on the bench and lift out as one unit; so does each motor with its wheel
        "modules": [{"id": "weapon_module", "root": "lid_r", "parts": MODULE, "note": "two uprights with the weapon between them"}]
        + [{"id": f"drive_unit_{k}", "root": f"drive_{k}", "parts": [f"wheel_{k}"], "note": "gearmotor with its wheel pushed on"} for k in "rl"],
        "teardown": [{"parts": ["lid_l", "weapon"], "dir": [0, 0, 1], "reason": "lifts out of the slot once the lid and skirt screws are out"}]
        + [{"parts": [f"drive_{k}", f"wheel_{k}"], "dir": [0, 0, 1], "reason": "drops in from the top, shaft in the open slot"} for k in "rl"],
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
                   {"id": "c_footprint", "text": "Fits 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
        "reference": [{"image": f"reference/{p}.webp", "mask": f"reference/{p}_mask.png", "view": "iso", "approximate": True} for p in (f"verty_little_secret.aws{n}" for n in photos)],
    }


overlap = overlapper()
# without the guards only the gearbox shaft is outside the tub, and the wheel sits on it
OPEN_SHAFT = {"exposed": True, "exposed_reason": "as in the AWS 72 photo, where the robot has no wheel guards: the gearmotor stays inside the pod, "
              "only its output shaft leaves the side wall, inside the wheel"}


# The padded sweep grid cannot resolve fits under about 1 mm. The real gaps are measured by the exact interference group.
MODULE = ["lid_l", "weapon", "weapon_motor_stator", "weapon_bearing", "switch"]

OVERLAP = [
    overlap("weapon_axle", "weapon_bearing", 1.2, "the 5 mm journal runs in the 5 mm bearing bore: a running fit, no solid overlap"),
    overlap("weapon_axle", "lid_l", 1.2, "the axle shoulder turns in the upright's 7.4 mm bore with 0.6 mm radial gap"),
] + [overlap(f"fs_hub_{i}", "weapon_motor_stator", 1.0, "the screw tip ends inside the bell cap, 0.3 mm ahead of the stator, as on the real "
             "motor with its specified screw length") for i in range(4)]

if __name__ == "__main__":
    # AWS 72 shows an earlier nose without wheel guards; both specs list all photos, REFERENCE.json says which build each shows
    for name, tub, drive in (("spec.json", "tub", None), ("spec_aws72.json", "tub_aws72", OPEN_SHAFT)):
        write_spec(HERE, build(tub, (72, 74, 76), drive), name, end="\n")
