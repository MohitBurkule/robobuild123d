"""Every screw once: used to cut the holes in all parts it passes and to write spec `fasteners`."""
import math

from robot.cad.holes import hole_tool

from . import params as P


PINNED = "shear pin on purpose: the tooth screw is tapped through the drum wall into the plug, so it carries the weapon torque across the joint"
CHAMFER = "the screw sits square on its own lug behind the shell's rear chamfer, where the real robot has it (reference/valkyrie.aws71.webp)"
MOTOR_PHASE, QUARTER = 45, 90
BOSS_BACK = 3.0            # clip screw behind the tray's front edge


def table():
    """id -> dict(at, axis, size, head, into, grip, parts=[head-side ... thread part], tool, reason)."""
    t = {}

    def add(id, at, axis, size, head, into, grip, through, thread, tool, fit="normal", **kw):
        t[id] = dict(at=at, axis=axis, size=size, head=head, into=into, grip=grip, through=through, thread=thread,
                     tool=tool, fit=fit, extra=kw)

    for s, n in ((1, "r"), (-1, "l")):
        inw = (-s, 0, 0)
        for k, (y, z) in enumerate(P.ARM_SCREWS):
            add(f"s_arm_{n}{k}", (s * (P.HALF_W + P.ARM_T), y, z), inw, "M2x6", "button", "tapped",
                P.ARM_T + P.SHELL_T, [f"armour_{n}", "shell"], f"block_{n}", "hex1.3")
        for k, z in enumerate(P.EAR_SCREWS_Z):
            add(f"s_ear_{n}{k}", (s * P.BLOCK_X1, (P.EAR_Y0 + P.EAR_Y1) / 2, z), inw, "M2x8", "csk", "insert",
                P.BLOCK_T, [f"block_{n}"], f"ins_ear_{n}{k}", "hex1.3",
                access_before=["shell", f"armour_{n}"], lock="threadlock")
        for k in (1, 2, 3):                        # the fourth hole (front, top) would break out of the block's edge
            a = P.rad(MOTOR_PHASE + QUARTER * k)
            r = P.MOTOR_BC / 2
            add(f"s_mot_{n}{k}", (s * P.BLOCK_X1, P.AXIS_Y + r * math.cos(a), P.AXIS_Z + r * math.sin(a)), inw,
                "M2x6", "csk", "tapped", P.BLOCK_T, [f"block_{n}"], f"wmotor_{n}_stator", "hex1.3",
                access_before=["shell", f"armour_{n}"], lock="threadlock")
        x0 = P.DRUM_HALF_L - P.CAP_SPIGOT_L
        for k, a in enumerate((1, -1)):
            add(f"s_bell_{n}{k}", P.drum_point(s * x0, a * P.BELL_BC / 2, 0), (s, 0, 0), "M2x8", "button", "tapped",
                P.CAP_FLANGE_T + P.CAP_SPIGOT_L, [f"cap_{n}"], f"wmotor_{n}_bell", "hex1.3",
                access_before=["drum"], lock="threadlock", fit="close")   # keeps a wall to the tooth threads
        for j, x in enumerate(P.TOOTH_X):
            for k, b in enumerate((1, -1)):
                outer = j == len(P.TOOTH_X) - 1         # tapped on through the plug: these also pin drum and plug
                y, z = P.drum_dir(0, -b)
                kw = dict(reason=PINNED) if outer else {}
                add(f"s_tooth_{n}{j}{k}", P.drum_point(s * x, 0, b * P.DRUM_B / 2), (0, y, z), "M3x6", "button", "tapped",
                    0.0, ["drum"], "drum", "hex2", lock="threadlock", **kw)
        px, py = P.LID_POST
        add(f"s_lid_{n}", (s * px, py, P.LID_TOP), (0, 0, -1), "M2x5", "button", "insert", P.LID_T, ["lid"],
            f"ins_lid_{n}", "hex1.3")
        (cx, cy), (nx, ny), _ = P.chamfer_frame(s)
        add(f"s_rear_{n}", (cx, cy, -4.0), (nx, ny, 0), "M2x5", "button", "insert", P.SHELL_T + P.FIT, ["shell"],
            f"ins_rear_{n}", "hex1.3", reason=CHAMFER)
        add(f"s_clip_{n}", (s * P.CLIP_SCREW_X, clip_screw_y(), P.CLIP_SHELF_Z + P.CLIP_T), (0, 0, -1), "M2x5",
            "button", "insert", P.CLIP_T, ["clip"], f"ins_clip_{n}", "hex1.3")
        add(f"s_sw_{n}", (P.SWITCH_AT[0] + s * 7.5, P.SWITCH_AT[1], P.SWITCH_SEAT_Z + P.SWITCH_EAR_T), (0, 0, -1), "M2x4", "button",
            "insert", P.SWITCH_EAR_T, ["switch"], f"ins_sw_{n}", "hex1.3", access_before=["lid"])
    return t


def clip_screw_y():
    return P.TRAY_FRONT_Y - BOSS_BACK


def tool(f):
    return hole_tool(f["at"], f["axis"], f["size"], f["head"], f["into"], grip=f["grip"], fit=f["fit"])


def drill(solid, pid, host_inserts=()):
    """Cut every hole that belongs to part `pid` (its screws, and the bores of the inserts it hosts)."""
    for f in table().values():
        if pid in f["through"] or pid == f["thread"] or f["thread"] in host_inserts:
            solid = solid - tool(f)[0]
    return solid
