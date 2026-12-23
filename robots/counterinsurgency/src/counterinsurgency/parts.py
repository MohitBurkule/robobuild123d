"""Counterinsurgency parts, one function per made part, in world coordinates at rest (wheels: axle frame)."""
import math

import build123d as bd

from robot.cad.holes import hole_tool

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def side_profile(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def both(part):
    """The part and its mirror image left / right."""
    return part + bd.mirror(part, bd.Plane.YZ)


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def under(depth):
    """Half space `depth` under the lid's top plane."""
    size = 4 * P.TALL
    return bd.Pos(*P.on_lid(0, P.F, depth)) * bd.Rot(-P.TILT, 0, 0) * bd.Pos(0, 0, -size / 2) * bd.Box(size, size, size)


def concave(solid, eps=0.02):
    """Straight inside edges: the solid fills 270 degrees round them."""
    owner, out = {}, []
    for f in solid.faces():
        for e in f.edges():
            owner.setdefault(tuple(round(c, 3) for c in (*(e @ 0.5), e.length)), (e, []))[1].append(f)
    for e, faces in owner.values():
        if len(faces) == 2:
            p = e @ 0.5
            n1, n2 = (f.normal_at(p) for f in faces)
            if abs(n1.dot(n2)) < 0.5 and solid.is_inside(p + n1 * eps - n2 * eps * 0.7):
                out.append(e)
    return out


def blend(solid, radius, pick):
    """Fillet the picked inside edges together. If the kernel refuses, halve the group until only the bad edges are left out."""
    def go(shape, mids):
        edges = [e for e in shape.edges() if any((e @ 0.5 - m).length < P.FIT for m in mids)]
        try:
            new = shape.fillet(radius, edges).solids()[0]
            if new.is_valid:
                return new
        except Exception:  # noqa: BLE001 - the kernel raises several kinds
            pass
        half = len(mids) // 2
        return go(go(shape, mids[:half]), mids[half:]) if half else shape

    mids = [e @ 0.5 for e in concave(solid) if pick(e)]
    return go(solid, mids) if mids else solid


def upright(e):
    return abs(e.tangent_at(0.5).Z) > 1 - P.FIT


# ------------------------------------------------------------------------------------------------ screws
def lid_hole(key, side):
    """Cutter for one half of a lid screw and its record; the screws stand square on the tilted lid."""
    axis = [-c for c in P.NORMAL]
    if side == "thread":
        return hole_tool(P.on_lid(*P.SCREWS[key], P.LID_T), axis, P.LID_SCREW, "csk", "tapped", side=side, engage=P.LID_BITE)
    return hole_tool(P.on_lid(*P.SCREWS[key]), axis, P.LID_SCREW, "csk", "tapped", grip=P.LID_T, side=side)


def switch_screws():
    return [(P.SW_X + s * P.SW_HOLE, P.SW_Y) for s in (1, -1)]


# ------------------------------------------------------------------------------------------------ prongs
def outer_prong():
    """Right outer prong: a ramp from just under the lid to the floor."""
    pts = [(P.FB - P.WALL, P.BELLY_Z), (P.FB - P.WALL, P.ARM_ROOT_Z), (P.F, P.ARM_ROOT_Z), (P.ARM_TIP, P.ARM_TIP_T),
           (P.ARM_TIP, P.TIP_Z), (P.F, P.BELLY_Z)]
    return side_profile(pts, P.ARM_IN, P.ARM_OUT)


def centre_prong(x0, x1, tip):
    """Side blade of the centre group: starts flush with the rim."""
    root = P.FB - P.WALL
    pts = [(root, P.BELLY_Z), (root, P.HF - P.LID_T - P.FIT), (P.F - P.WALL + P.FIT, P.HF - P.LID_T - P.FIT), (P.F, P.HF), (tip, P.PRONG_T + P.TIP_Z), (tip, P.TIP_Z), (P.F, P.BELLY_Z)]
    return side_profile(pts, x0, x1)


def middle_prong():
    y0, top = P.MID_Y0, P.on_lid(0, P.MID_Y0)[2]
    pts = [(y0, P.BELLY_Z), (y0, top), (P.CM_END, P.CM_END_T), (P.CM_END, P.TIP_Z), (P.F, P.BELLY_Z)]
    return side_profile(pts, P.CM_X0, P.CM_X1)


def clear_strip(extra=0.0):
    pts = [(P.CLEAR_ROOT - extra, P.TIP_Z), (P.CLEAR_ROOT - extra, P.TIP_Z + P.CLEAR_T), (P.CLEAR_TIP, P.TIP_Z + P.CLEAR_T),
           (P.CLEAR_TIP, P.TIP_Z)]
    return side_profile(pts, P.CM_X0, P.CM_X1)


def clear_tip():
    """Clear end of the middle prong, printed in one piece with it."""
    return one(clear_strip())


# ------------------------------------------------------------------------------------------------ tub
def shell(inset, z0):
    """Body box; the front wall leans in below the rim."""
    lean = (P.F - P.FB) / (P.LIP_Z - P.BELLY_Z)
    foot = P.FB + (z0 - P.BELLY_Z) * lean
    pts = [(P.REAR_Y + inset, z0), (P.REAR_Y + inset, P.TALL), (P.F - inset, P.TALL), (P.F - inset, P.LIP_Z), (foot - inset, z0)]
    return side_profile(pts, inset - P.BODY_HW, P.BODY_HW - inset)


def boss(x0, x1):
    """Thick root beside the slot, round at its outer front corner."""
    b = span(x0, x1, P.FB - P.WALL, P.F, P.BELLY_Z, P.TALL).solids()[0]
    outer = [e for e in b.edges().filter_by(bd.Axis.Z) if e.center().Y > P.FB and abs(e.center().X) > P.CR_X1]
    return b.fillet(P.WALL * 2, outer)


def wheel_guard():
    """Arm root ahead of the right wheel and the thin wall outside it, with a round rear end."""
    root = span(P.INNER_HW, P.ARM_OUT, P.ROOT_Y0, P.F, P.BELLY_Z, P.TALL)
    top = P.on_lid(0, P.PLATE_Y0)[2]
    wall = span(P.PLATE_IN, P.ARM_OUT, P.PLATE_Y0, P.ROOT_Y0 + P.EPS, P.BELLY_Z, top).solids()[0]
    wall = wall.fillet(P.PLATE_R, wall.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Y)[0])
    return root + wall


def post(x0, x1, y0, y1, depth):
    """Column from the tub floor to `depth` under the lid plane (0: the lid seat trims it to the ledge)."""
    return span(x0, x1, y0, y1, P.DECK_Z - P.EPS, P.TALL) & under(depth)


def motor_cradle():
    """Right motor: rib ahead of the gearbox, seat under it, stop behind it."""
    front = P.AXLE_Y + P.MOTOR_HALF_Y + P.CORNER
    out = post(P.CRADLE_X0, P.INNER_HW + P.EPS, front, front + P.RIB, 0)
    out += post(P.MOTOR_WALL, P.INNER_HW + P.EPS, P.REAR_IN - P.EPS, front + P.EPS, 0)
    seat = P.on_lid(0, P.AXLE_Y)[2]
    under_motor = (seat - P.AXLE_Z) * P.COS + P.MOTOR_H / 2 + P.FIT / 2
    out += post(P.INNER_HW - P.POST * 2, P.INNER_HW - P.POST, P.AXLE_Y - P.POST, P.AXLE_Y + P.POST, under_motor)     # free-standing: no fillet under the motor's corners
    x1 = P.MOTOR_BACK - P.POCKET
    out += post(x1 - P.WALL, x1, P.AXLE_Y - P.STOP_W, P.AXLE_Y, under_motor - P.STOP_H)
    return out


def battery_bay():
    """Two rails under the pack, stops at its free end and its rear face."""
    half_y = (P.BAT_W * P.COS + P.BAT_H * P.SIN) / 2
    seat = P.BAT_DEPTH + P.BAT_H / 2 + P.FIT / 2
    x0, x1 = P.BAT_X - P.BAT_L / 2, P.BAT_X + P.BAT_L / 2
    out = None
    for x in (x0 + P.POST, x1 - P.POST):
        rail = post(x - P.RIB / 2, x + P.RIB / 2, P.SLOT_Y0, P.FB, seat)
        out = rail if out is None else out + rail
    y0 = P.BAT_Y - half_y - P.FIT
    out += post(x1 + P.FIT, x1 + P.FIT + P.RIB, P.SLOT_Y0, P.FB, P.BAT_DEPTH)
    stop = x0 + P.POST
    out += post(stop - P.POST, stop + P.RIB / 2, y0 - P.RIB, y0, P.BAT_DEPTH + P.RIB)
    out += post(stop - P.RIB / 2, stop + P.RIB / 2, y0 - P.RIB, P.SLOT_Y0 + P.EPS, seat)
    return out


def esc_shelf():
    """Posts under the front and rear edges of the board, with lips that locate it."""
    seat = P.ESC_DEPTH + P.ESC_H / 2 + P.FIT / 2
    half_y = P.ESC_W / 2 * P.COS
    out = None
    for s in (1, -1):
        edge = P.ESC_AT[1] + s * half_y
        lo, hi = sorted((edge - s * P.RIB, edge + s * (P.POCKET + P.RIB)))
        a, b = sorted((edge + s * P.POCKET, edge + s * (P.POCKET + P.RIB)))
        pair = post(P.ESC_X - P.POST, P.ESC_X + P.POST, lo, hi, seat) + post(P.ESC_X - P.POST, P.ESC_X + P.POST, a, b, P.ESC_DEPTH)
        out = pair if out is None else out + pair
        x = P.ESC_X + s * (P.ESC_L / 2 + P.POCKET)
        x0, x1 = sorted((x, x + s * P.RIB))
        out += post(x0, x1, P.ESC_AT[1] - P.POST / 2, P.ESC_AT[1] + P.POST / 2, P.ESC_DEPTH)
    return out


def slot_well():
    """Closed box round the slot, so the slot never opens into the electronics."""
    return post(P.SLOT_X0 - P.WELL_WALL, P.SLOT_X1 + P.WELL_WALL, P.SLOT_Y0 - P.WELL_WALL, P.FB, 0)


def slot_opening(z0):
    box = span(P.SLOT_X0, P.SLOT_X1, P.SLOT_Y0, P.F + P.EPS, z0, P.TALL).solids()[0]
    return box.fillet(P.BLEND, box.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[0])


def slot_cut():
    cut = slot_opening(P.WELL_Z)
    for y in P.WELL_RIDGES:
        cut -= span(P.SLOT_X0, P.SLOT_X1, y - P.RIB / 2, y + P.RIB / 2, P.WELL_Z, P.WELL_Z + P.WELL_RIDGE_H)
    return cut


def switch_block():
    hx, hy = P.SW_L / 2 + P.BLEND + P.SW_WALL, P.SW_W / 2 + P.BLEND + P.SW_WALL
    return span(P.SW_X - hx, P.SW_X + hx, P.SW_Y - hy, P.SW_Y + hy, P.DECK_Z - P.EPS, P.SW_TOP)


def switch_cut():
    """Flange pocket from below, the case goes on up through the block; pilots for its two screws."""
    x, y = P.SW_X, P.SW_Y
    hx, hy = P.SW_L / 2 + P.BLEND, P.SW_W / 2 + P.BLEND          # round corners stay outside the flange
    flange = span(x - hx, x + hx, y - hy, y + hy, -P.POST, P.SW_SEAT).solids()[0]
    flange = flange.fillet(P.BLEND_UP, flange.edges().filter_by(bd.Axis.Z))
    cut = flange.fillet(P.BLEND, flange.faces().sort_by(bd.Axis.Z)[-1].edges())
    hx, hy = P.SW_BODY_L / 2 + P.CORNER, P.SW_W / 2 + P.CORNER
    case = span(x - hx, x + hx, y - hy, y + hy, P.BELLY_Z - P.EPS, P.SW_TOP + P.EPS).solids()[0]
    cut += case.fillet(P.BLEND, case.edges().filter_by(bd.Axis.Z))
    for sx, sy in switch_screws():
        cut += rod_z(P.M2_TAP / 2, P.BELLY_Z, P.SW_TOP + P.EPS, sx, sy)
    return cut


def lid_plan(grow=0.0):
    """Lid outline with every corner rounded: rectangle and two ears over the outer screws."""
    def rect(x0, x1, y0, y1):
        return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rectangle(x1 - x0, y1 - y0)
    plan = rect(-P.LID_HW, P.LID_HW, P.LID_Y0, P.LID_Y1) + rect(-P.EAR_X, P.EAR_X, P.EAR_Y0, P.LID_Y1)
    plan = bd.fillet(plan.vertices(), P.EAR_R)
    return bd.extrude(bd.offset(plan, grow) if grow else plan, P.TALL).solids()[0]


def lid_seat():
    """Recess for the lid, round where the rim meets the ledge."""
    tool = one(lid_plan(P.FIT) - under(P.LID_T))
    low = [e for e in tool.edges() if abs((e @ 0.5 - bd.Vector(*P.on_lid(0, P.F, P.LID_T))).dot(bd.Vector(*P.NORMAL))) < P.FIT / 2]
    return tool.fillet(P.BLEND, low)


def screw_column(key, wall_y, x1=None):
    """Square column round an inner lid screw, tied to the wall at `wall_y`; `x1` runs it on to a neighbour."""
    x, y = P.SCREWS[key]
    toward = math.copysign(P.COLUMN_R, y - wall_y)
    y0, y1 = sorted((wall_y, y + toward))
    return post(x - P.COLUMN_R, x + P.COLUMN_R if x1 is None else x1, y0, y1, 0)


def inside(p):
    """Points in the electronics room."""
    return abs(p.X) < P.INNER_HW + P.FIT and P.REAR_IN - P.FIT < p.Y < P.F - P.WALL + P.FIT and p.Z < P.TALL


def at_prong_root(e):
    """Step from the rim down to an outer prong."""
    p = e @ 0.5
    return abs(p.Y - P.F) < P.FIT and abs(p.Z - P.ARM_ROOT_Z) < P.FIT and abs(p.X) > P.ARM_IN


def tub():
    """Printed tub with all five prongs and both wheel guards in one piece."""
    outer = shell(0, P.BELLY_Z) + boss(P.SLOT_X1, P.BOSS_R) + boss(P.BOSS_L, P.SLOT_X0) + both(wheel_guard())
    outer += both(outer_prong()) + centre_prong(P.CR_X0, P.CR_X1, P.CR_TIP) + centre_prong(P.CL_X0, P.CL_X1, P.CL_TIP)
    outer = blend(one(outer & under(0)), P.BLEND, lambda e: (upright(e) and e.length > P.POST) or at_prong_root(e))
    body = outer - shell(P.WALL, P.DECK_Z)
    body += both(motor_cradle()) + screw_column("b", P.REAR_IN - P.EPS) + screw_column("m", P.F - P.WALL + P.EPS, P.SLOT_X0) + slot_well()
    body = blend(one(body & under(0)), P.BLEND_UP, lambda e: upright(e) and inside(e @ 0.5))
    body = blend(body, P.BLEND, lambda e: inside(e @ 0.5))
    body += (battery_bay() + esc_shelf() + switch_block()) & under(0)
    body = one(body)
    body -= lid_seat()
    body -= slot_cut() + switch_cut()
    for s in (1, -1):
        slot = span(P.MOTOR_WALL - P.EPS, P.BODY_HW + P.EPS, P.AXLE_Y - P.SHAFT_SLOT / 2, P.AXLE_Y + P.SHAFT_SLOT / 2, P.AXLE_Z, P.TALL)
        slot += rod_x(P.SHAFT_SLOT / 2, P.MOTOR_WALL - P.EPS, P.BODY_HW + P.EPS, P.AXLE_Y, P.AXLE_Z)
        body -= slot if s > 0 else bd.mirror(slot, bd.Plane.YZ)
    body += middle_prong() - clear_strip(-P.SEAM)
    for key in P.SCREWS:
        body -= lid_hole(key, "thread")[0]
    return one(body)


# ------------------------------------------------------------------------------------------------ lid
def lid():
    """Flat plate flush in the rim, square to its four screws, two ribs on the battery."""
    body = one((lid_plan() & under(0)) - under(P.LID_T))
    low = body.faces().sort_by(bd.Axis((0, 0, 0), P.NORMAL))[0]
    body = body.chamfer(P.BLEND - P.FIT / 2, None, low.edges())     # clears the round corner of its seat
    body -= slot_opening(0)
    for s in (1, -1):
        x = P.BAT_X + s * P.BAT_L / 4
        rib = span(x - P.RIB / 2, x + P.RIB / 2, P.BAT_Y - P.BAT_W / 4, P.BAT_Y + P.BAT_W / 4, 0, P.TALL) & under(P.LID_T - P.FIT)
        body += rib - under(P.BAT_DEPTH - P.BAT_H / 2 - P.FIT)
    for key in P.SCREWS:
        body -= lid_hole(key, "head")[0]
    return one(body)


# ------------------------------------------------------------------------------------------------ wheels (axle frame, axle on X)
def hub():
    """Printed hub: rim, spokes, boss with a D bore pressed on the shaft."""
    half = P.WHEEL_W / 2
    ring = rod_x(P.HUB_R, -half, half) - rod_x(P.HUB_R - P.RIM_T, -half - P.EPS, half + P.EPS)
    body = ring + rod_x(P.HUB_BOSS_R, -half, half)
    spoke = span(-half + P.RUN, half - P.RUN, -P.SPOKE_W / 2, P.SPOKE_W / 2, 0, P.HUB_R - P.RIM_T / 2)
    for k in range(P.SPOKES):
        body += bd.Rot(360 * k / P.SPOKES, 0, 0) * spoke
    r = P.SHAFT_R + P.BORE_FIT
    return one(body - (rod_x(r, -half - P.EPS, half + P.EPS) & span(-half - P.EPS, half + P.EPS, -r, r, -r, P.FLAT_Z + P.BORE_FIT)))


def tyre():
    """Cast rubber ring."""
    half = P.WHEEL_W / 2
    return one(rod_x(P.WHEEL_R, -half, half) - rod_x(P.HUB_R, -half - P.EPS, half + P.EPS))


PARTS = {"tub": tub, "clear_tip": clear_tip, "lid": lid, "hub": hub, "tyre": tyre}
