"""Purple printed tub and its dark lid: robot.cad.chassis with this robot's rims, plug well and module joint."""

import build123d as bd

from robot.cad.chassis import Chassis, Clamp, Lid, MotorSeat, Pack, Plan, Post, Press, Rails, Shell
from robot.shapes import box as bx, one as solid, pair as both, rod_z, yz_face

from . import fasteners as F, params as P
from .front import key

BATTERY = Pack.of(P.BATTERY, P.LENGTHWISE)
PACK = BATTERY.at(P.BAT_X, P.BAT_Y, P.FLOOR_Z + P.LIE)
BOARD = Pack.of(P.ESC_ID, P.LENGTHWISE).at(P.ESC_X, P.ESC_Y, P.FLOOR_Z + P.LIE)
REAR_GAP = 6.0  # the rear screw's post runs out to the rear wall over this much room

CHASSIS = Chassis(
    Shell(Plan.rect(P.BODY_HX, P.BODY_Y0, P.BODY_Y1, P.CORNER_R), P.WALL, P.BODY_Z0, P.FLOOR_Z, P.TOP,
          tuple(Post(x, y, P.COL_R, square=True, **({} if x else {"min_gap": REAR_GAP})) for x, y in P.LID_SCREWS),
          corner_r=P.SOFT_R, notch_r=P.SOFT_R),
    Lid(Plan.rect(P.BODY_HX, P.LID_Y0, P.LID_Y1), P.SEAT_Z, P.TOP, P.SLIP),
    motors=tuple(MotorSeat(f"motor {a}", P.MOT, P.MOT_X, y, P.WHEEL_R, P.CRADLE_RIBS, P.CRADLE_CHEEK, P.GAP, P.SLIP)
                 for a, y in P.AXLES.items()),
    bays=tuple(Rails(n, body, P.RAIL_T, P.RAIL_H, P.SLIP) for n, body in (("battery", PACK), ("receiver", BOARD))),
    presses=(Press("battery", PACK, P.RAIL_T, P.BAT_RIB_L, P.SLIP), Press("receiver", BOARD, P.RAIL_T, P.ESC_RIB_L, P.SLIP)),
    clamp=Clamp(P.STOP_T, P.STOP_HY, P.STOP_REACH),
    loose=BATTERY.leads("battery", PACK),
)


def _rim(outer, lid_edge, inward):
    """End wall thickened to the lid edge at the top, with a 45 deg underside so it prints unsupported."""
    face = outer + inward * P.WALL
    ledge = lid_edge + inward * P.RIM_LEDGE
    drop = abs(ledge - face)
    z = P.SEAT_Z - 1.2
    pts = [(face - inward * 0.5, z - drop), (face, z - drop), (ledge, z), (ledge, P.SEAT_Z), (lid_edge, P.SEAT_Z)]
    pts += [(lid_edge, P.TOP), (face - inward * 0.5, P.TOP)]
    return bd.extrude(yz_face(bd.Polyline(*pts, close=True)), P.BODY_HX - 0.5, both=True)


def _plug_well():
    """Box under the lid window: springy walls grip the plug pair, end blocks stop it and hide its leads."""
    x, y = P.LINK_X, P.LINK_Y
    hx, hy = P.LINK[0] / 2, P.LINK[1] / 2
    bottom = P.LINK_TOP - P.LINK[2]
    (x0, x1), (y0, y1) = P.WIN_X, P.WIN_Y
    t, top = P.CLIP_T, P.SEAT_Z - P.GAP
    walls = [bx(x0 - t, x0, y0 - t, y1 + t, P.FLOOR_Z, top), bx(x1, x1 + t, y0 - t, y1 + t, P.FLOOR_Z, top)]
    out = []
    for s, end in ((-1, y0 - t), (1, y1 + t)):
        stop = y + s * (hy + P.SLIP)
        block = bx(x0 - t, x1 + t, stop, end, P.FLOOR_Z, top - P.WELL_DROP)
        lead = bx(x - P.LEAD_HW, x + P.LEAD_HW, stop - s, end + s, bottom, P.LINK_TOP - P.WELL_DROP - t)
        out.append(block - lead)
        c = y + s * (hy - P.CLIP_L / 2 - t)
        out.append(bx(x - hx - t, x + hx + t, c - P.CLIP_L / 2, c + P.CLIP_L / 2, P.FLOOR_Z, bottom))
        grip = bottom + P.LINK[2] * P.CLIP_FRAC
        out += [bx(x + k * hx, x + k * (hx + t), c - P.CLIP_L / 2, c + P.CLIP_L / 2, P.FLOOR_Z, grip) for k in (-1, 1)]
    return walls + out


def _module_joint():
    """Bosses behind the front wall for the module's screws, and the pads round its keys."""
    y1, r = P.BODY_Y1, P.MOD_BOSS_HX
    bosses = [bx(x - r, x + r, y1 - P.MOD_BOSS_L, y1 - P.WALL / 2, P.FLOOR_Z, P.MOD_SZ + r) for x in P.MOD_SCREWS]
    k = 2 * P.RAIL_T
    pad = bx(P.KEY_X - P.KEY_HX - k, P.IN_X + 0.5, y1 - P.WALL - 1.2, y1 - P.WALL / 2, P.FLOOR_Z, P.KEY_Z + P.KEY_HZ + k)
    return bosses + both(pad)


def build_tub():
    rims = [_rim(P.BODY_Y0, P.LID_Y0, 1), _rim(P.BODY_Y1, P.LID_Y1, -1)]
    return solid(F.cut("tub", CHASSIS.tub(rims + _plug_well() + _module_joint(), both(key(P.SLIP)))))


def build_lid():
    window = bx(*P.WIN_X, *P.WIN_Y, P.FLOOR_Z, P.TOP + P.EPS)
    window = bd.fillet(window.edges().filter_by(bd.Axis.Z), P.CORNER_R)
    spare = [rod_z(P.SPARE_D / 2, P.SEAT_Z - P.EPS, P.TOP + P.EPS, x, y) for x, y in P.SPARE_HOLES]
    return solid(F.cut("lid", CHASSIS.lid(cuts=[window, *spare])))


def build_tape():
    """Clear tape torn into a U round the rear screw."""
    (x0, x1), (y0, y1), w = P.TAPE_X, P.TAPE_Y, P.TAPE_W
    z = P.TOP, P.TOP + P.TAPE_T
    legs = bx(x0, x0 - w, y0, y1, *z) + bx(x1, x1 + w, y0, y1 + w, *z) + bx(x0, x1, y0, y0 + w, *z)
    inner = legs.edges().filter_by(bd.Axis.Z).filter_by(lambda e: e.center().Y == y0 + w)
    return solid(bd.fillet(inner, P.TAPE_R))
