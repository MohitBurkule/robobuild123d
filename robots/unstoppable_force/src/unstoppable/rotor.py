"""Rotor parts, drawn about the axle in the rotor's own frame with the motor at +x; `on_side` turns them over for a build with it at -x."""
import math

import build123d as bd

from . import params as P
from .geo import closed, cyl_x, for_side, polygon, side_plate
from .screws import table


def s_centre():
    """Smooth centre line of the S, tooth to tooth."""
    half = [bd.Vector(*p) for p in P.S_LINE]
    return bd.Spline(*half, *(p * -1 for p in reversed(half[:-1])))


def s_side(sign, n=24):
    """Points on one face of the S: half its thickness off the centre line, thickest at the axis."""
    line, out = s_centre(), []
    for i in range(n + 1):
        u = i / n
        p, d = line @ u, line % u
        t = P.S_T[1] + (P.S_T[0] - P.S_T[1]) * abs(2 * u - 1)
        out.append((p.X - sign * d.Y * t / 2, p.Y + sign * d.X * t / 2))
    return out


def s_face():
    a, b = s_side(1), s_side(-1)
    f = bd.make_face(bd.Spline(*a) + bd.Line(a[-1], b[-1]) + bd.Spline(*reversed(b)) + bd.Line(b[0], a[0]))
    return f & bd.Circle(P.TIP_R)


def web_x():
    """x of the bell web and the far web: (inner, outer) each, motor side first."""
    x1 = P.BELL_TOP - P.GAP
    return (x1 - P.WEB_T, x1), (P.ROTOR_X0 + P.WEB_FAR, P.ROTOR_X0)


def on_side(make):
    return lambda: for_side(P.MOTOR_SIDE, make())


def bored(b):
    b = for_side(P.MOTOR_SIDE, b - cyl_x(P.AXLE_R, P.ROTOR_X0 - 1, P.BELL_TOP + 1))
    for f in table().values():
        if "rotor" in f.through:
            b -= bd.Pos(0, -P.AXIS_Y, -P.AXIS_Z) * f.cutter()
    return b


def blade():
    """S-shaped bar milled from aluminium, one tooth up at the back and one down at the front, with a window round the axle."""
    (bell_in, bell_out), (far_in, _) = web_x()
    y, z = P.S_LINE[1]
    turn = bd.Rot(0, 0, math.degrees(math.atan2(z, y)))      # x now points along the tooth
    teeth = s_face() - turn * bd.Rectangle(2 * P.NOTCH_R, P.FAR)
    b = side_plate(s_face(), P.ROTOR_X0, bell_out) + side_plate(teeth, bell_out - P.EPS, P.ROTOR_X1)
    win = bd.Pos((bell_in + far_in) / 2, 0) * bd.RectangleRounded(bell_in - far_in, 2 * P.WINDOW_REACH, P.WINDOW_R)
    lean = math.degrees(math.atan2(P.S_LINE[1][1], P.S_LINE[1][0]))         # the window follows the slope of the S
    b -= bd.Rot(lean - 180, 0, 0) * bd.extrude(bd.Plane.XY * win, P.FAR, both=True)
    return bored(b)


def drum():
    """Aluminium drum, open at both ends, with one web on the bell and two tangent tails half a turn apart."""
    (bell_in, bell_out), _ = web_x()
    r, a = P.DRUM_R, P.rad(P.TAIL_ROOT)
    reach = math.sqrt(P.TIP_R ** 2 - r ** 2)
    tail = polygon((0, 0), (0, r), (-reach, r), (-r * math.sin(a), r * math.cos(a)))
    f = bd.Rot(0, 0, P.DRUM_TURN) * closed(bd.Circle(r) + tail + bd.Rot(0, 0, 180) * tail, P.CORNER_R)
    d = side_plate(f, P.ROTOR_X0, P.ROTOR_X1) - cyl_x(r - P.DRUM_T, bell_out, P.FAR) - cyl_x(r - P.DRUM_T, P.ROTOR_X0 - 1, bell_in)
    n, bc, hr = P.DRUM_WEB_HOLES
    for k in range(n):
        a = 2 * math.pi * k / n
        d -= cyl_x(hr, bell_in - 1, bell_out + 1, bc * math.cos(a), bc * math.sin(a))
    return bored(d)


def rotor():
    return {"blade": blade, "drum": drum}[P.ROTOR]()


def bearing_x():
    """(inner, outer) face of the bearing, motor side positive."""
    return -P.ARM_X1 + P.BEARING["w"], -P.ARM_X1


def axle():
    """5 mm bar through both webs, on through the bearing to the lock nut."""
    return cyl_x(P.AXLE_R, web_x()[0][1] - P.GAP, bearing_x()[1] - P.WASHER_T - P.NUT_H - P.AXLE_END)


def collar():
    """Ribbed collar clamped between the far web and the inner race."""
    x0, x1 = -P.ARM_X0 + P.COLLAR_GAP, P.ROTOR_X0 - P.GAP
    r = P.DRUM_R - P.DRUM_T if P.ROTOR == "drum" else P.COLLAR_R
    c = cyl_x(r, x0, x1)
    x, (w, d) = (x0 + x1) / 2, P.COLLAR_GROOVE
    c -= cyl_x(r + 1, x - w / 2, x + w / 2) - cyl_x(r - d, x - w, x + w)
    c += cyl_x(P.COLLAR_BOSS_R, bearing_x()[0] + P.GAP, x0 + P.EPS)
    return c - cyl_x(P.AXLE_R + P.GAP, -P.FAR, P.FAR)


def washer():
    x = bearing_x()[1] - P.GAP
    return cyl_x(P.COLLAR_BOSS_R, x, x - P.WASHER_T) - cyl_x(P.AXLE_R + P.GAP, -P.FAR, P.FAR)


def bearing():
    x0, x1 = bearing_x()
    b = cyl_x(P.BEARING["od"] / 2, x0, x1) - cyl_x(P.BEARING["bore"] / 2, -P.FAR, P.FAR)
    return bd.Pos(0, P.AXIS_Y, P.AXIS_Z) * b
