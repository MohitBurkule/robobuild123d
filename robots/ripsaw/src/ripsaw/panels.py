"""Ripsaw top and base panels: printed nylon sheets on M2 screws into the tub's side-wall bosses.
The base panel carries the N10 cradle pedestals (the motors drop in from below with the panel off) and clears the
wheels; the top panel has a keyway over the switch (tool-free access, AWS), a slot clearing the weapon sweep and a
notch for the phase leads. Both are SOLID armour: contain.line_of_sight requires every ray from the electronics and
wires to hit armour, so the old lightening windows over the battery bay are filled in."""
import build123d as bd

from . import params as P
from . import tub as T
from .drive import wells

PANEL_HOLE_R = 1.3   # M2 clearance in the 1 mm sheet, wide enough for the countersink mouth
CSK_MOUTH_R = 2.0    # chamfer mouth under the base-panel screw heads (head rim dk 3.8 bears on the chamfer ring)
CSK_HOLE_R = 1.85     # clearance hole past the head cone: the head drops in and seats rim-flush with the bottom face
CSK_T = 0.1           # chamfer depth


def _screw_axes():
    return [(sx * (P.TUB_W / 2 - P.WALL - P.PANEL_BOSS_T / 2), sy) for sx in (1, -1) for sy in P.PANEL_SCREW_Y]


def _screw_holes(lid):
    return [bd.Pos(x, y, lid.root) * bd.Cylinder(PANEL_HOLE_R, 2 * (lid.top - lid.bottom)) for x, y in _screw_axes()]


def motor_pedestals():
    """Pads on the base panel the N10s rest on: can and gearbox pads, rising through the tub's pedestal slots."""
    out = []
    for side in (1, -1):
        mx = side * (P.WHEEL_X - P.WHEEL_W / 2 - P.DM_L / 2)
        can0, can1 = sorted((mx - side * P.CAN_X0_OFF, mx + side * P.CAN_X1_OFF))   # can span (mirrored)
        gb0, gb1 = sorted((mx + side * P.CAN_X1_OFF, mx + side * P.GB_FACE_OFF))    # gearbox span (mirrored)
        top = P.WHEEL_Z - P.DM_H / 2               # the motor's underside (can bottom)
        h = top - P.TUB_FLOOR_Z
        out.append(bd.Pos((can0 + can1) / 2, P.WHEEL_Y, P.TUB_FLOOR_Z + h / 2)
                   * bd.Box(can1 - can0 - P.CAN_PAD_TRIM, P.PED_PAD_W, h))
        out.append(bd.Pos((gb0 + gb1) / 2, P.WHEEL_Y, P.TUB_FLOOR_Z + h / 2)
                   * bd.Box(gb1 - gb0 - P.GB_PAD_TRIM, P.PED_PAD_W, h))
    return out


def base_panel():
    s = T.BASE.plate() - _screw_holes(T.BASE) - wells()
    for x, y in _screw_axes():   # csk seat: a short chamfer the head rim bears on + a clearance hole past the head
        z0 = P.TUB_FLOOR_Z - P.PANEL_T_BASE
        s = s - bd.Pos(x, y, z0 + CSK_T / 2) * bd.Cone(CSK_MOUTH_R, CSK_HOLE_R, CSK_T)
        s = s - bd.Pos(x, y, z0 + P.PANEL_T_BASE / 2) * bd.Cylinder(CSK_HOLE_R, 2 * P.PANEL_T_BASE)
    for p in motor_pedestals():
        s = s + p
    s.label = "panel_base"
    return s


def top_panel():
    lid = T.CHASSIS.lid_plate
    keyway = bd.Pos(P.SW_AT[0], P.SW_AT[1], lid.root) * bd.Cylinder(P.SW_W / 3, 3 * P.PANEL_T_TOP)
    sweep = bd.Pos(0, P.TUB_Y1 - P.SWEEP_SLOT_Y / 2, lid.root) * bd.Box(2 * P.DISC_SLOT_HALF, P.SWEEP_SLOT_Y, 2 * P.PANEL_T_TOP)
    leads = bd.Pos(P.NOTCH_X, P.TUB_Y1 - P.PAD_T / 2, lid.root) \
        * bd.Box(P.NOTCH_W, P.PAD_T + P.NOTCH_EXIT, 2 * P.PANEL_T_TOP + P.NOTCH_EXIT)   # phase-lead cable notch, matches the tub wall notch
    s = T.CHASSIS.lid(cuts=[*_screw_holes(lid), keyway, sweep, leads])
    s.label = "panel_top"
    return s
