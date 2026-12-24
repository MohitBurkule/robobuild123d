"""The spec record of either robot of the pair, from its own params `P` and parts `Q`."""
from robot.specgen import buyer, connector, maker, revolute, rounded, wirer


def record(P, Q, robot):
    """`robot`: name, model file and reference photos."""
    PRINT = {"material": "petg", "process": "fdm", "solid_fraction": P.PRINT_FILL}   # thin walls, printed solid

    made = maker(robot["model"])
    cots = buyer("at", "rot")

    def turning(pid, x=0.0, y=0.0, z=0.0, lo=0.0, hi=360.0):
        return {"rotates_with": pid, "joint": revolute([x, y, z], [1.0, 0.0, 0.0], low=lo, high=hi, default=0.0)}

    fasteners, connections, wires, overlaps = [], [], [], []

    join = connector(into=connections)

    # ------------------------------------------------------------------------------------------------ body and flap
    parts = [
        made("tub", "structure", **PRINT, print_orientation="+z", color=P.WHITE, label="printed tub with hinge lugs"),
        made("lid", "structure", **PRINT, print_orientation="-y", color=P.WHITE, serviceable=True,
             label="lid and upper back in one print, 4 x M2 countersunk"),
        made("flap", "other", material=P.FLAP_MATERIAL, process="sheet_bent", color=P.FLAP_COLOR,
             **turning("flap", 0, P.HINGE_Y, P.HINGE_Z, 0.0, P.FLAP_UP),
             label=f"{P.SHEET:g} mm {P.FLAP_MATERIAL} flap rolled round the hinge pin; falls to the floor either way up"),
        made("hinge_pin", "pin", material="steel", process="cots", stock="1.5 mm steel rod", retained="press_fit", color=P.STEEL, label="hinge pin"),
    ]
    inks = {**{pid: "lid" for pid in ("ink_field", "ink_p", "ink_i", "ink_t")}, **{pid: spot[0] for pid, spot in P.INK_BACK.items()},
            **({"ink_end": "tub"} if P.INK_END else {})}
    for pid, host in inks.items():
        parts.append(made(pid, "other", **PRINT, print_orientation="-y" if host == "lid" else "+z", color=P.INK, fused_with=host,
                          label=f"black marker pattern, second colour of the {host} print"))
    join("hinge_pin", "tub", "press_fit", "1.5 mm steel pin pressed through the three printed lugs; the wheels stop it walking out",
         interference_mm=P.PIN_PRESS, mechanical_key=True)
    join("flap", "hinge_pin", "shaft", "the flap's rolled eyes turn freely on the pin between the lugs", clearance_mm=round(P.EYE_RI - P.PIN_R, 2))

    for s, sx in (("r", 1), ("l", -1)):
        for e, y in (("f", P.SCREW_YF), ("b", P.SCREW_YR)):
            iid = f"ins_{s}{e}"
            parts.append(cots(iid, "insert", "heatset_m2", [sx * P.SCREW_X, y, P.INSERT_Z], retained="press_fit"))
            join("lid", iid, "screw", "M2 countersunk screw through the lid into the insert clamps the lid on the tub walls")
            join(iid, "tub", "press_fit", "M2 brass heat-set insert melted into its bore; the knurl holds it against pull-out",
                 interference_mm=P.INSERT_PRESS)
            overlaps.append({"a": iid, "b": "tub", "max_depth_mm": P.INSERT_BITE, "reason": "3.2 mm insert melted into its 2.9 mm bore"})
            fasteners.append({"id": f"scr_{s}{e}", "designation": f"M2x{P.M2_LEN:g}", "material": "steel",
                              "at": rounded([sx * P.SCREW_X, y, P.HALF_H]), "dir": [0.0, 0.0, -1.0], "through": ["lid"],
                              "threads_into": iid, "tool": "hex1.3", "removable": True, "head": "countersunk",
                              "hole": {"d": P.M2, "clearance_d": P.M2_CLEAR, "into": "through", "side": "head", "length": P.M2_LEN,
                                       "head": "csk", "head_std": "ISO 10642", "head_dk": P.CSK_DK, "head_k": P.CSK_K, "grip": P.LID_T}})

    # ------------------------------------------------------------------------------------------------ drive
    for s, sx in (("r", 1), ("l", -1)):
        m, h, w = f"motor_{s}", f"hub_{s}", f"tyre_{s}"
        parts.append(cots(m, "motor", P.MOTOR, [sx * P.MOTOR_X, 0, 0], list(P.MOT.spec_rot(sx)), retained="clamp", exposed=True,
                          exposed_reason="only the shaft leaves the body, inside the hub that is pressed on it",
                          retained_reason="lies on two saddles between ribs; the screwed lid presses on it from above", rotates_with="fixed"))
        up = "-x" if sx > 0 else "+x"
        parts.append(made(h, "other", **PRINT, print_orientation=up, color=P.HUB_WHITE,
                          label="printed cup hub, D bore, boss reaching through the end wall"))
        for ink, what in ((f"ring_{s}", "thin dark ring"), (f"mark_{s}", "dark three-armed mark")):
            parts.append(made(ink, "other", **PRINT, print_orientation=up, color=P.INK, fused_with=h,
                              label=f"{what} on the wheel face, second colour of the hub print"))
        parts.append(made(w, "wheel", material="tpu", process="fdm", solid_fraction=P.TYRE_FILL, print_orientation="+x", color=P.WHEEL_WHITE,
                          tyre_of=h, label="white 29 mm drum tyre"))
        join(m, "tub", "interlock", "gearbox bears on the end plate and sits between ribs, so the tub takes the drive torque", mechanical_key=True)
        join(m, "lid", "interlock", "two lid ribs sit 0.15 mm above the gearbox, so the motor cannot lift out", mechanical_key=True)
        join(h, m, "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=P.SHAFT_PRESS, mechanical_key=True)
        join(w, h, "press_fit", "TPU tyre stretched over the hub rim and glued", interference_mm=P.TYRE_FIT, mechanical_key=True)

    # ------------------------------------------------------------------------------------------------ electronics
    parts += [
        cots("battery", "battery", P.BATTERY, rounded(Q.PACK.center), list(P.BAT_PACK.spec_rot), retained="pocket",
             retained_reason="ribbed on four sides, the board above it is held down by the lid"),
        cots("rx_esc", "esc", P.RECEIVER, rounded(Q.BOARD.center), retained="pocket",
             retained_reason="lies on the pack's end ribs between four stops; the lid ribs close it from above"),
        cots("switch", "switch", P.SWITCH, rounded(Q.SWITCH.center), [180, 0, 90], tool_free=True, marked=True, label="POWER ON/OFF",
             off_dir=[0, -1, 0], retained="pocket", retained_reason="boxed on the floor, a post under the lid holds it down"),
    ]
    join("battery", "tub", "interlock", "pack sits between printed ribs on the tub floor", mechanical_key=True)
    join("rx_esc", "tub", "interlock", "board rests on the end ribs of the pack bay between printed stops", mechanical_key=True)
    join("rx_esc", "lid", "interlock", "lid ribs sit 0.15 mm above the board and keep it on its ribs", mechanical_key=True)
    join("switch", "tub", "interlock", "slide switch boxed on four sides on the tub floor, its slider reached through the belly slot", mechanical_key=True)
    join("switch", "lid", "interlock", "post under the lid sits 0.15 mm above the switch case", mechanical_key=True)

    wire = wirer(into=wires, via=None)

    wire("w_bat_sw", f"battery.{P.BAT_PACK.port}", "switch.in", "power", P.AWG_POWER)
    wire("w_sw_esc", "switch.out", f"rx_esc.{P.BOARD.port}", "power", P.AWG_POWER)
    wire("w_m_r", "rx_esc.m1", "motor_r.terminals", "motor", P.AWG_MOTOR)
    wire("w_m_l", "rx_esc.m2", "motor_l.terminals", "motor", P.AWG_MOTOR)

    # A motor slides towards the middle until its shaft is clear of the lid-screw column, then lifts out.
    teardown = [{"parts": [f"motor_{s}"], "path": [[-sx * (P.MOTOR_GAP - P.FIT), 0, 0], [0, 0, 1]]} for s, sx in (("r", 1), ("l", -1))]

    # The lid and its black pattern are one two-colour print: the ink fills the pocket, so the printed lid has no corner there.
    sharp_ok = [{"part": "lid", "near": rounded(p), "r_mm": P.INK_NOTE / 2 + P.FIT,
                 "reason": f"corner {k} of the colour pocket: filled by ink_field in the same print, so the finished lid is solid here"}
                for k, p in enumerate(Q.ink_corner_points())]

    return {
        "name": robot["name"], "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "cluster": P.PAIR,
        "generator": "make_spec.py",
        "reference_copy": {"robot": "Tip and Pit", "source": "AWS fan wiki photos aws62, aws63"},
        "proven_design": {"robot": "Tip and Pit", "source": "AWS 62 to AWS 64, https://aws.fandom.com/wiki/Tip_and_Pit"},
        "electronics": {"failsafe": True, "radio": "2.4 GHz", "cells": P.CELLS},
        "can_run_inverted": True,
        "reference": robot["reference"],
        "claims": [{"id": "c_mass", "text": "75 g or less: half of the 150 g cluster", "metric": "mass_total_g", "op": "<=", "value": P.MASS_MAX / P.PAIR},
                   {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": P.SQUARE_MAX}],
        "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps, "teardown": teardown, "sharp_ok": sharp_ok,
    }
