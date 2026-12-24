"""Lid with its ribs and hanging screw posts."""

import build123d as bd

from robot.cad.parts_lib import extrude_z, one, rect, rod_z
from robot.cad.rounding import combined, soften_plan
from robot.cad.servo_lifter import EPS, FAR, INSERT_R, M2_CLEAR, hanging_post

from . import params as P
from .planes import C, links, plan_at


def lid():
    pts = [(C.well_x1, P.REAR_Y), (C.well_x1, C.well_r), (P.HALF_W, C.well_r), *plan_at(P.LID_TOP)]
    face = bd.make_face(bd.Polyline(*C.mirrored_plan(pts), close=True)) - rect(*P.SLOT_X, P.SLOT_Y, FAR)
    body = extrude_z(soften_plan(face, P.BLEND), P.LID_Z, P.LID_TOP)
    for rib in C.holders(P.LID_Z + EPS):
        body += rib
    body = C.lid_rounded(body, P.LID_TOP)
    xs, ys = P.SWITCH
    sides = xs - P.SW_HOLE, xs + P.SW_HOLE
    for x in sides:
        body = combined(body, hanging_post(x, ys, P.LID_Z, P.SW_POST_L, P.SW_POST))
    pad = P.LID_Z - C.servo_top - C.fit                      # the pads round the link inserts end above the servo's forks
    for x, y in links():
        body = combined(body, hanging_post(x, y, P.LID_Z, pad, C.boss_r))
    window = bd.Pos(xs, ys, P.LID_Z) * bd.Box(*P.SW_WINDOW, 4 * P.SW_POST_L)
    holes = [bd.fillet(window.edges().filter_by(bd.Axis.Z), P.BLEND), *(rod_z(P.TAP_R, 0, FAR, x, ys) for x in sides)]
    holes += [rod_z(M2_CLEAR / 2, 0, FAR, *at) for at in C.screws] + [rod_z(INSERT_R, 0, FAR, *at) for at in links()]
    for hole in holes:
        body = combined(body, hole, cut=True)
    return one(body)
