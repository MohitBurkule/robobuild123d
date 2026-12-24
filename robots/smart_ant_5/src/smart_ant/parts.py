"""All parts of Smart Ant 5 except the body. World coordinates at rest; the door group is turned into the slope frame at the end,
because the door is printed flat."""
from math import cos, hypot, radians, sin, tan

from build123d import Axis, Cone, FontStyle, Part, Plane, Polygon, Pos, Rectangle, Rot, Text, extrude, fillet, mirror

from robot.cad.rounding import soften, somewhere

from . import params as P
from .body import ALL, body, side_face
from .shapes import SLOPE, both, box, hull_x, rod_n, rod_x, rod_z, slab, total, xy, yz


def _t(y):
    """Distance down the slope of a point on the door's top face."""
    return P.unslope(y, P.slope((y - P.REAR[1]) / cos(radians(P.TILT)))[2])[0]


# ------------------------------------------------------------------------------------------------ door (slope frame)
def _rounded(face):
    """The window with corners as round as they fit."""
    for r in P.WINDOW_R:
        try:
            return fillet(face.vertices(), r)
        except Exception:  # noqa: BLE001 - corner too tight for this radius
            continue
    return face


def _windows():
    right = [(x, _t(y)) for x, y in P.WINDOW_EDGE]
    edge = Polygon(*right, *[(-x, t) for x, t in reversed(right)], align=None)
    columns = [-P.THRU, *[k * P.FIN_X for k in range(-2, 2 + 1)], P.THRU]
    cut = []
    for row, ys in enumerate(P.WINDOW_Y):
        t0, t1 = (_t(y) for y in ys)
        for a, b in zip(columns, columns[1:]):
            if row or a != -P.FIN_X:                            # the slots take the place of that one
                cell = edge & Pos((a + b) / 2, (t0 + t1) / 2) * Rectangle(b - a - P.FIN_W, t1 - t0)
                cut += [_rounded(f) for f in cell.faces() if f.area > P.WINDOW_MIN]
    t0, t1 = (_t(y) for y in P.SLOT_Y)
    for x0, x1 in P.SLOTS:
        cut.append(Pos((x0 + x1) / 2, (t0 + t1) / 2) * fillet(Rectangle(x1 - x0, t1 - t0).vertices(), (x1 - x0) / 2 - P.SNUG))
    return total(Pos(0, 0, -P.DOOR_T - 1) * extrude(c, P.DOOR_T + 2) for c in cut)


def _fins():
    line = [(t, h) for t, h in P.FIN_TOP]
    out = []
    for k in range(-2, 3):
        x = k * P.FIN_X
        pts = [(line[0][0], -P.DOOR_T / 2), *line, (line[-1][0], -P.DOOR_T / 2)]
        if abs(k) == 1:                                         # these two run up onto the door's hinge barrels
            t, n = P.unslope(*P.HINGE)
            pts = [(t, n), (t, n + P.BARREL_R - 0.4), *line[1:], (line[-1][0], -P.DOOR_T / 2), (line[0][0], -P.DOOR_T / 2)]
        out.append(yz(pts, (x - P.FIN_W / 2, x + P.FIN_W / 2)))
    for y, half in zip(P.CROSS_Y, P.CROSS_X):
        r = P.CROSS_W / 2
        bar = box((-half + r, half - r), (_t(y) - r, _t(y) + r), (-P.DOOR_T / 2, P.CROSS_H))
        out.append(bar + both(rod_z(r, (-P.DOOR_T / 2, P.CROSS_H), half - r, _t(y))))
    return total(out)


def _lip_point(s, n):
    """(y, z) at `s` down the aluminium strip and `n` above its top face."""
    a = radians(-P.LIP_TILT)
    return P.LIP_REAR[0] + s * cos(a) - n * sin(a), P.LIP_REAR[1] + s * sin(a) + n * cos(a)


def _tongue():
    """The door's front edge drops to the floor and carries the lip."""
    y0, y1, z = P.TONGUE
    n = -P.STRIP_T - P.SHEET_T
    a, b = _lip_point(-P.FIT, n), _lip_point((y1 - P.LIP_REAR[0]) / cos(radians(P.LIP_TILT)), n)
    lean = tan(radians(P.LIP_TILT))                             # the step behind the lip leans with its rear edge
    fall = tan(radians(P.TILT))
    y = (a[0] + lean * (P.REAR[2] + fall * P.REAR[1] - a[1])) / (1 + lean * fall)
    pts = [(y0, z), (y1, z), b, a, P.slope(_t(y))[1:], P.slope(_t(y0))[1:]]
    return yz(pts, (-P.LIP_X, P.LIP_X))


def _to_slope(shape):
    return SLOPE.inverse() * shape


def door():
    end = _t(P.TONGUE[1]) + P.DOOR_T                            # the tongue goes on in line with the sides
    side = [(P.REAR[0], 0), (P.KINK[0], P.KINK_T), (P.KINK[0] + (P.FRONT[0] - P.KINK[0]) * (end - P.KINK_T) / (P.FRONT_T - P.KINK_T), end)]
    outline = side + [(-x, t) for x, t in reversed(side)]
    d = xy(outline, (-P.DOOR_T, 0)) & box(ALL, (0, _t(P.TONGUE[0] + 1)), ALL)
    tongue = _to_slope(_tongue()) & xy(outline, ALL)
    t, n = P.unslope(*P.HINGE)
    d += total(hull_x([(t, n, P.BARREL_R), *P.ARM_FEET], xs) for xs in P.DOOR_KNUCKLES)
    tp, np = P.unslope(*P.PIN)
    for xs in (P.LUG_RIGHT, P.LUG_LEFT):
        d += hull_x([(tp, np, P.LUG_R), *[(tp + s * P.LUG_FOOT, -P.DOOR_T / 2, P.LUG_FOOT_R) for s in (-1, 1)]], xs)
    d = soften(d + tongue, P.EASE, somewhere(_door_loads), refind=True)    # while the plate is still plain: quick and clean
    groove = rod_x(P.EASE, ALL, *_lip_point(P.EASE - P.FIT, -P.STRIP_T - P.SHEET_T))      # round corner under the sheet's rear edge
    d = d - _windows() + _fins() - _to_slope(groove)
    d -= rod_x(P.PIN_R + P.SNUG, (-P.THRU, P.THRU), t, n)
    d -= rod_x(P.SCREW["clear"], (P.LUG_RIGHT[0] - 1, P.THRU), tp, np) + rod_x(P.THREAD_R, (P.LUG_LEFT[0] - 1, P.LUG_LEFT[1] + 1), tp, np)
    return d - _to_slope(_lip_holes(P.INSERT_R, (-P.THRU, 1)))


def _door_loads(p):
    """At the link lugs, the hinge arms and the foot of the tongue: rounding wanted."""
    t = P.unslope(*P.PIN)[0]
    lugs = abs(p.X) < 2 - P.LUG_LEFT[0] and abs(p.Y - t) < 2 * P.EASE_REACH and p.Z < P.EASE - P.DOOR_T
    return lugs or p.Y < P.DOOR_T or (_t(P.TONGUE[0] - 1) < p.Y < _t(P.LIP_REAR[0] - 1) and p.Z < 1 - P.DOOR_T)


# ------------------------------------------------------------------------------------------------ lip (slope frame, moves with the door)
def _lip_holes(r, ns):
    out = []
    for x in P.LIP_SCREW_X:
        mid = _lip_point(P.LIP_SCREW_S, sum(ns) / 2)
        out.append(both(Pos(x, *mid) * Rot(-P.LIP_TILT, 0, 0) * rod_z(r, (-(ns[1] - ns[0]) / 2, (ns[1] - ns[0]) / 2), 0, 0)))
    return total(out)


def _sinks():
    """Countersinks for flush M2 heads in the strip."""
    r, h = P.SCREW["csk_r"], P.SCREW["csk_h"]
    cone = Rot(-P.LIP_TILT, 0, 0) * Pos(0, 0, -h / 2) * Cone(r - h, r, h)
    return total(both(Pos(x, *_lip_point(P.LIP_SCREW_S, 0)) * cone) for x in P.LIP_SCREW_X)


def strip():
    s1 = (P.LIP_FRONT[0] - P.LIP_REAR[0]) / cos(radians(P.LIP_TILT))
    p = yz([_lip_point(*q) for q in ((0, 0), (s1, 0), (s1, -P.STRIP_T), (0, -P.STRIP_T))], (-P.LIP_X, P.LIP_X))
    return _to_slope(p - _lip_holes(P.SCREW["clear"], (-9, 9)) - _sinks())


def sheet():
    """Clear sheet under the strip, bent so that its front half lies on the floor."""
    n0, n1 = -P.STRIP_T, -P.STRIP_T - P.SHEET_T
    ground, top = P.SHEET_GROUND, P.SHEET_GROUND + P.SHEET_T
    low = _lip_point(0, n1)
    a = radians(P.LIP_TILT)
    y_low = low[0] + (low[1] - ground) * cos(a) / sin(a)          # where the undersides meet
    high = _lip_point(0, n0)
    y_top = high[0] + (high[1] - top) * cos(a) / sin(a)
    face = Plane.YZ * Polygon(low, (y_low, ground), (P.SHEET_TIP, ground), (P.SHEET_TIP, top), (y_top, top), high, align=None)
    p = Pos(-P.LIP_X, 0, 0) * extrude(face, 2 * P.LIP_X, dir=(1, 0, 0))
    edges = p.edges().filter_by(Axis.X)
    inner = min(edges, key=lambda e: abs(e.center().Y - y_top) + abs(e.center().Z - top))
    p = fillet(inner, P.BEND_R)
    outer = min(p.edges().filter_by(Axis.X), key=lambda e: abs(e.center().Y - y_low) + abs(e.center().Z - ground))
    p = fillet(outer, P.BEND_R + P.SHEET_T)
    return _to_slope(p - _lip_holes(P.SCREW["clear"], (-9, 9)) - _sinks())


# ------------------------------------------------------------------------------------------------ hinge and link
def hinge_pin():
    return rod_x(P.PIN_R, (-P.PIN_HALF, P.PIN_HALF), *P.HINGE)


def horn():
    h = hull_x([(*P.SERVO_YZ, P.HUB_R), (*P.HORN_PIN, P.EYE_R)], P.HORN_X)
    return h - rod_x(P.THREAD_R, P.HORN_X, *P.HORN_PIN) - rod_x(P.SPLINE_R, (P.HORN_X[0] - 1, P.HORN_X[1] + 1), *P.SERVO_YZ)


def link():
    b = hull_x([(*P.PIN, P.EYE_R), (*P.HORN_PIN, P.EYE_R)], P.LINK_X)
    return b - total(rod_x(P.PIN_R + P.SNUG, (-P.THRU, P.THRU), *p) for p in (P.PIN, P.HORN_PIN))


def horn_pin():
    """M2 screw through the link into the horn."""
    x = P.LINK_X[0] - 0.05
    return rod_x(P.PIN_R, (x, x + P.HORN_SCREW), *P.HORN_PIN) + rod_x(P.HEAD_R, (x - P.HEAD_H, x), *P.HORN_PIN)


def door_pin():
    """M2 screw through the right lug and the link into the left lug."""
    x, (t, n) = P.LUG_RIGHT[1], P.unslope(*P.PIN)
    return rod_x(P.PIN_R, (x - P.LINK_SCREW, x), t, n) + rod_x(P.HEAD_R, (x, x + P.HEAD_H), t, n)


# ------------------------------------------------------------------------------------------------ straps
def _sunk_hole(x, y, face, up=1):
    """Clearance hole with a flush M2 countersink in the face at height `face`, which looks up (1) or down (-1)."""
    r, h = P.SCREW["csk_r"], P.SCREW["csk_h"]
    cone = Cone(r - h, r, h) if up > 0 else Cone(r, r - h, h)
    return rod_z(P.SCREW["clear"], ALL, x, y) + Pos(x, y, face - up * h / 2) * cone


def _strap(screw):
    s = extrude(fillet(Rectangle(P.STRAP_W, 2 * (screw + P.POST_R)).vertices(), P.STRAP_R), P.STRAP_T)
    return s - total(_sunk_hole(0, k * screw, P.STRAP_T) for k in (1, -1))


def servo_strap():
    return _strap(P.SERVO_SCREW)


def battery_strap():
    return _strap(P.BATTERY_SCREW)


# ------------------------------------------------------------------------------------------------ base
def _floor_outline(y0, y1, z, gap):
    lean = (P.SOLE[0] - P.FRONT[0]) / (P.FRONT[2] - P.SOLE[1])
    x = P.SOLE[0] - lean * (z - P.SOLE[1]) - P.WALL * 1.08 - gap
    return x, y0, y1


def base():
    x, y0, y1 = _floor_outline(*P.BASE_Y, P.PAD_TOP, P.FIT)
    p = box((-x, x), (y0, y1), (P.BASE_Z, P.BASE_TOP)) + box((-x, x), (P.BRASS_Y[0] - 1, y1), (P.BASE_Z, P.PAD_TOP))
    p += box((-P.PAD_X, P.PAD_X), (y0, P.REAR_POST[1] + P.POST_R + P.EASE), (P.BASE_Z, P.PAD_TOP))
    r = P.RECESS_R + P.WALL + P.FIT
    y = P.FIT + (r ** 2 - (P.AXLE_Z - P.BASE_TOP) ** 2) ** 0.5              # clear of the wheel wall
    notch = box((P.WALL_X - P.FIT, P.THRU), (-P.THRU, y), (-P.THRU, P.THRU))
    p -= both(fillet(notch.edges().filter_by(Axis.Z), P.EASE))
    top, (left, right) = P.AXLE_Z - P.MOTOR_H / 2 - P.SNUG, P.BEARER_X
    ribs = total(box((a, a + P.RIB), (-P.BEARER, P.BEARER), (P.BASE_Z, top)) for a in (P.MOTOR_IN + left, P.WALL_X - right))
    p += both(ribs) + _esc_rails() + _switch_pad()
    p = soften(p, P.EASE, somewhere(lambda q: q.Y < P.BASE_WINDOW[1][0] - 2), refind=True)
    wx, ys = P.BASE_WINDOW
    p -= fillet(box((-wx, wx), ys, (0, P.PAD_TOP + 1)).edges().filter_by(Axis.Z), P.WINDOW_ROUND)
    return p - both(total(_sunk_hole(*q, P.BASE_Z, -1) for q in (P.REAR_POST, *P.FRONT_POSTS))) - _switch_cuts()


def _esc_rails():
    """A ring round the board, open at its corners, and two bearers under it."""
    (x, y, z), (hx, hy) = P.ESC_AT, P.ESC_HALF
    (cx, cy), g = P.ESC_CORNER, P.ESC_PLAY
    zs = (P.BASE_Z, P.BASE_TOP + P.ESC_RAIL_H)
    ring = total(box((x + s * (hx + g), x + s * (hx + g + P.RIB)), (y - hy + cy, y + hy - cy), zs) for s in (1, -1)) + \
        total(box((x - hx + cx, x + hx - cx), (y + s * (hy + g), y + s * (hy + g + P.RIB)), zs) for s in (1, -1))
    under = total(box((x + s * P.ESC_BEARER, x + s * (P.ESC_BEARER + P.RIB)), (y - hy + cy, y + hy - cy), (P.BASE_Z, P.ESC_TOP - P.ESC_T)) for s in (1, -1))
    return ring + under


def _switch_pad():
    x, y = P.SWITCH_XY
    pad = box((x - P.SWITCH_PAD[0], x + P.SWITCH_PAD[0]), (y - P.SWITCH_PAD[1], y + P.SWITCH_PAD[1]), (P.BASE_Z, P.SWITCH_SEAT))
    return pad


def _switch_cuts():
    x, y = P.SWITCH_XY
    off, hl, hw = P.SWITCH_LEVER
    window = box((x + off - hl, x + off + hl), (y - hw, y + hw), (0, P.SWITCH_SEAT + 1))
    return fillet(window.edges().filter_by(Axis.Z), P.LEVER_R) + total(rod_z(P.INSERT_R, (0, P.SWITCH_SEAT + 1), x + s * P.SWITCH_EAR, y) for s in (1, -1))


def brass():
    x, y0, y1 = _floor_outline(*P.BRASS_Y, P.PAD_TOP + P.BRASS_T, P.FIT)
    p = box((-x, x), (y0, y1), (P.PAD_TOP, P.PAD_TOP + P.BRASS_T))
    return p - both(total(rod_z(P.SCREW["clear"], (0, P.THRU), *q) for q in P.FRONT_POSTS))


# ------------------------------------------------------------------------------------------------ wheels (origin at the axle, right side)
def hub():
    """Blue five-spoke hub with a blind D bore."""
    x0, x1 = P.WHEEL_X
    rim, inset = P.HUB_OUT_R - P.HUB_RIM, P.HUB_INSET
    h = rod_x(P.HUB_OUT_R, (x0, x1), 0, 0) - rod_x(rim, (x0 - 1, x1 + 1), 0, 0) + rod_x(P.HUB_WALL_R, (x0, x1), 0, 0)
    spoke = box((x0 + inset, x1 - inset), (-P.SPOKE_W / 2, P.SPOKE_W / 2), (0, rim + P.HUB_RIM / 2))
    h += total(Rot(360 / P.SPOKES * k + P.SPOKE_TURN, 0, 0) * spoke for k in range(P.SPOKES))
    r = P.SHAFT_R - P.PRESS
    return h - (rod_x(r, (x0 - 1, P.SHAFT_END + P.FIT), 0, 0) & box((0, P.THRU), (-r, r), (-r, P.SHAFT_FLAT - P.PRESS)))


def tyre():
    """White ribbed tyre."""
    x0, x1 = P.WHEEL_X
    t = rod_x(P.WHEEL_R, (x0, x1), 0, 0)
    groove = Pos(0, 0, P.WHEEL_R) * box((x0 - 1, x1 + 1), (-0.8, 0.8), (-P.TREAD_DEPTH, 1))
    t -= total(Rot(360 / P.TREADS * (k + 0.5), 0, 0) * groove for k in range(P.TREADS))
    return t - rod_x(P.HUB_OUT_R, (x0 - 1, x1 + 1), 0, 0)


def _film(sx, text, size, y, up):
    """Letters cut from film on a side wall, inside corners rounded to what a cutter leaves."""
    out = Part()
    for face in Text(text, size, font_style=FontStyle.BOLD).faces():
        for q in [(v.X, v.Y) for v in face.vertices()]:
            for r in P.TEXT_CUT_R:
                corner = min(face.vertices(), key=lambda v: hypot(v.X - q[0], v.Y - q[1]))
                try:
                    new = face.fillet_2d(r, [corner])
                except (ValueError, RuntimeError):              # a smooth point on a curve, nothing to round
                    continue
                if new.area < face.area:                        # an outside corner stays sharp
                    break
                if min(e.length for e in new.edges()) > P.TEXT_CRUMB:
                    face = new
                    break
        out += extrude(side_face(sx) * Pos(sx * (y - P.TEXT_Y), up) * face, P.TEXT_T)
    return out


def lettering(sx):
    """The robot's name along the lower edge of a side wall."""
    return _film(sx, P.TEXT, P.TEXT_H, P.TEXT_Y, P.TEXT_UP)


def number(sx):
    """Black start number above the name."""
    return _film(sx, P.NUMBER, P.NUMBER_H, P.NUMBER_Y, P.NUMBER_UP)


def flipped(fn):
    return lambda: mirror(fn(), Plane.YZ)


PARTS = {"body": body, "door": door, "strip": strip, "sheet": sheet, "hinge_pin": hinge_pin, "horn": horn, "link": link,
         "horn_pin": horn_pin, "door_pin": door_pin, "servo_strap": servo_strap, "battery_strap": battery_strap,
         "base": base, "brass": brass, "hub_r": hub, "hub_l": flipped(hub), "tyre_r": tyre, "tyre_l": flipped(tyre),
         "name_r": lambda: lettering(1), "name_l": lambda: lettering(-1),
         "number_r": lambda: number(1), "number_l": lambda: number(-1)}
