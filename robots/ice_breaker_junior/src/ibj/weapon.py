"""Weapon module: core, two arms with their pods, cover, horns, strap, disc and shaft."""
import math

import build123d as bd

from . import params as P
from .screws import cut
from .shapes import box, footed, hull_yz, side, spot, xcyl, xy, yz, zcyl


def _hump(drop=0.0, rear=P.ARM_REAR, front=P.ARM_FRONT, z0=P.ARM_Z0):
    """Side outline of the hump, lowered by `drop` (the arms sit under the cover)."""
    r = P.HUMP_ROUND - drop
    cz = P.hump_top(P.HUMP_REAR_Y) - drop - r
    cy = rear + r
    rounded = [(cy + r * math.cos(math.radians(a)), cz + r * math.sin(math.radians(a))) for a in P.HUMP_REAR_DEG]
    return [(rear, z0)] + rounded + [(front, P.hump_top(front) - drop), (front, z0)]


def _core_body():
    x, y0, y1, z0 = P.CORE_X, P.CORE_Y0, P.CORE_Y1, P.CORE_Z0
    zf = z0 + P.CORE_FLOOR_T
    s = box(-x, x, y0, y1, z0, zf)
    s += box(P.DISC_X1 + P.DISC_RUN, x, y0, P.CORE_NOSE_Y, z0, zf)
    for sg in (1, -1):
        # ledge over the cover's tongue
        zl = zf + P.HOOK_T + P.FIT
        s += box(sg * x, sg * (x - P.HOOK_W - P.FIT), y0, y0 + P.CORE_WALL_Y + 1, zl, zl + P.LEDGE_T)
        s += box(sg * x, sg * (x - P.CORE_WALL_T), y0 + P.CORE_WALL_Y, y1 - P.CORE_END, z0, P.CORE_TOP)
        for y, z in P.ARM_SCREWS:
            s += footed(sg * x, sg * (x - P.INSERT_L - 0.2), y - P.BOSS_R, y + P.BOSS_R, zf - P.BITE, P.CORE_TOP, P.FOOT, "-z") & yz(
                _hump(P.COVER_T + P.FIT, rear=P.CORE_Y0), -x, x)
    s -= xcyl(P.DISC_R + P.DISC_RUN, P.DISC_X0 - P.DISC_RUN, P.DISC_X1 + P.DISC_RUN, P.AXLE_Y, P.AXLE_Z)
    return s - xcyl(P.POD_R + P.FIT, -P.FAR, P.FAR, P.AXLE_Y, P.AXLE_Z)


def core():
    """Printed spine: screwed down into the tub, the arms bolt to its flanks."""
    far, x = P.FAR, P.CORE_X
    keep = box(x, far, -far, far, 0, far) + box(-far, -x, -far, far, 0, far) + box(-far, far, -far, far, 0, P.CORE_Z0)
    return cut(_core_body(), "core", keep + _tongues() + _shell())


def _lug_yz():
    return P.polar(P.LOCK_R, P.LOCK_DEG)


def arm(sgn):
    """One side plate of the hump with its round pod; right holds the motor, left the outer bearing."""
    pid = "arm_r" if sgn > 0 else "arm_l"
    ay, az = P.AXLE_Y, P.AXLE_Z
    plate = yz(_hump(P.COVER_T), P.ARM_X0, P.ARM_X1)
    rim_in = P.POD_IN_R if sgn > 0 else -P.POD_IN_L
    ly, lz = _lug_yz()
    pod = hull_yz([(ay, az, P.POD_R)], rim_in, P.POD_WALL_X1)
    pod += hull_yz([(ly, lz, P.LUG_R), (ay + P.LUG_R, az + P.LUG_R, 2 * P.LUG_R)], P.POD_WALL_X0 - P.LUG_R, P.POD_WALL_X1)
    pod += xcyl(P.LUG_R, rim_in, P.POD_WALL_X1, ly, lz)
    # beak: sloping deflector from the pod's crown out to the lid
    s = plate + pod + _beak()
    if sgn > 0:       # flat rim round the bore of the lowest motor screw
        s += xcyl(P.COLLAR_R, P.POD_WALL_X0, P.POD_WALL_X1 + P.WM_RECESS[2], *P.polar(P.WM_BOLT_R, P.WM_BOLT_DEG[2]))
    s -= spot((P.POD_WALL_X0, ay, az), (1, 0, 0), P.POD_R - P.POD_RIM - P.SOFT_R, P.FAR, P.SOFT_R)
    s -= box(P.POD_WALL_X1 + P.BITE, P.FAR, -P.FAR, P.LID_FRONT + P.FIT, 0, P.ARM_Z0)      # the beak stops above the lid
    # one block round both horn inserts, side by side with the cover's
    (ya, _), (_, zb) = P.HORN_SCREWS
    bosses = footed(P.ARM_X1 - P.INSERT_L - P.FIT, P.ARM_X0 + P.BITE, P.HT_SCREW[1] + P.HT_HL - P.BITE, ya + P.BOSS_R, zb - P.BOSS_R, P.FAR, P.FOOT, "+x")
    bosses -= xcyl(P.POD_R - P.POD_RIM, -P.FAR, P.FAR, ay, az)          # the motor bell turns there
    x, y = P.HT_SCREW
    top = P.cover_land()
    ht = footed(P.HT_IN, P.ARM_X0 + P.BITE, y - P.HT_HL, y + P.HT_HL, top - P.INSERT_L - P.HT_DROP, P.FAR, P.FOOT, "+x") & yz(
        _hump(P.COVER_T), 0, P.FAR)
    level = spot((x, y, top), (0, 0, -1), P.HT_SPOT_R, 2 * P.HT_SPOT_R)
    s -= level
    s += ((bosses & yz(_hump(P.COVER_T), 0, P.FAR)) + ht) - level
    if sgn < 0:
        s += xcyl(P.BRG_R + P.BRG_WALL, -P.BRG_X1, P.POD_WALL_X0 + P.SKIN, ay, az)
    s = side(s, sgn)
    s -= xcyl(P.DISC_R + P.DISC_RUN, P.DISC_X0 - P.DISC_RUN, P.DISC_X1 + P.DISC_RUN, ay, az)
    ly, lz = P.polar(P.LOCK_R, P.LOCK_DEG)
    s -= xcyl(P.LOCK_D / 2, -P.FAR, P.FAR, ly, lz)
    if sgn < 0:
        s -= xcyl(P.BRG_R, P.BRG_X1 - P.BRG_T, 0, ay, az) + xcyl(P.BRG_RELIEF_R, P.BRG_X1 - P.BRG_T - P.BRG_RELIEF_L, 0, ay, az)
    else:
        s -= _phase_port()
    keep = _horn_body() + box(P.CORE_X - P.HOOK_W, P.CORE_X, P.CORE_Y0, P.CORE_Y1 - P.CORE_END, 0, P.CORE_TOP)
    keep += box(P.ARM_X1, P.FAR, -P.FAR, P.LID_POD_Y, 0, P.ARM_Z0)
    return cut(s, pid, side(keep, sgn))


def _phase_port():
    """Slot at the back of the motor pod where the three phase leads leave."""
    hw = P.PHASE_PORT_W / 2
    slot = box(P.POD_WALL_X0 - P.PHASE_PORT_L, P.POD_WALL_X0, -P.POD_R - 1, -P.POD_R + 2 * P.POD_RIM, -hw, hw)
    return bd.Pos(0, P.AXLE_Y, P.AXLE_Z) * bd.Rot(P.PHASE_PORT_DEG, 0, 0) * slot


def _beak():
    """Solid deflector: its face goes through the photo points, its back sits on the pod wall."""
    t, f, r, b, c = (bd.Vector(*p) for p in P.BEAK)
    n = (f - t).cross(r - t).normalized()
    n = n if n.X > 0 else -n
    flat = [p - n * (p - t).dot(n) for p in (t, f, b, r, c)]
    face = bd.make_face(bd.Polyline(*flat, close=True))
    face = (face & box(P.POD_WALL_X0, P.FAR, 0, P.FAR, P.ARM_Z0, P.FAR)).faces()[0]
    solid = bd.extrude(face, P.FAR, dir=(-1, 0, 0)) & box(P.POD_WALL_X0, P.FAR, 0, P.FAR, 0, P.FAR)
    # blunt rim: the front face is drawn smaller and widens at 45 degrees going back
    depth = P.FAR / 3
    small = bd.offset(face, -P.EDGE / 2, kind=bd.Kind.INTERSECTION)
    return solid & bd.loft([small, bd.Pos(*(-n * depth)) * bd.offset(face, depth, kind=bd.Kind.INTERSECTION)])


def _tongues():
    """Two tongues of the cover reach under the core's rear ledges: lower the cover, push it forward, two screws in front."""
    x, y0, y1, z = P.CORE_X, P.ARM_REAR - P.COVER_T, P.CORE_Y0 + P.HOOK_L, P.ARM_Z0
    return bd.Part() + [box(s * x, s * (x - P.HOOK_W), y0, y1, z + P.BITE, z + P.HOOK_T - P.BITE) for s in (1, -1)]


def _shell():
    s = yz(_hump(0.0, rear=P.ARM_REAR - P.COVER_T, front=P.COVER_FRONT), -P.ARM_X1, P.ARM_X1)
    return s - yz(_hump(P.COVER_T, rear=P.ARM_REAR, front=P.FAR, z0=0), -P.FAR, P.FAR)


def cover():
    s = _shell()
    # level step across the roof for the two screws, with a gentle ramp behind it
    y0, y1, top = P.HT_SCREW[1] - P.HT_PAD_R, P.HT_SCREW[1] + P.HT_PAD_R, P.cover_seat()
    yr = y0 - P.HT_RAMP
    s += yz([(y1, top), (y0, top), (yr, P.hump_top(yr)), (yr, P.hump_top(yr) - P.HT_PAD_SINK), (y1, top - P.HT_PAD_SINK)],
            -P.ARM_X1, P.ARM_X1)
    # slot for the disc, open to the front (the window in the photos)
    s -= box(P.DISC_X0 - P.DISC_RUN, P.WINDOW_X1, P.WINDOW_Y0, P.FAR, 0, P.FAR)
    s -= xcyl(P.POD_R + P.FIT, -P.FAR, P.FAR, P.AXLE_Y, P.AXLE_Z)
    s -= xcyl(P.DISC_R + P.COVER_DISC_RUN, P.DISC_X0 - P.DISC_RUN, P.DISC_X1 + P.DISC_RUN, P.AXLE_Y, P.AXLE_Z)
    s += _tongues()
    arms = yz(_hump(P.COVER_T, front=P.COVER_FRONT), -P.ARM_X1, P.ARM_X1) - box(-P.CORE_X, P.CORE_X, -P.FAR, P.FAR, 0, P.FAR)
    return cut(s, "cover", arms + _core_body())


def _horn_body():
    ys, zs = zip(*P.HORN_SCREWS)
    ty, tz = P.HORN_TIP
    s = hull_yz([(ys[1], zs[1], P.HORN_R1), (ys[0], zs[0], P.HORN_WAIST), (ys[0], zs[0] + P.HORN_RISE, P.HORN_R0), (ty, tz, P.HORN_R1)], P.ARM_X1, P.ARM_X1 + P.HORN_T)
    s -= xcyl(P.HORN_HOLE_R, 0, P.FAR, (ys[0] + ty) / 2, zs[0] + P.HORN_HOLE_Z)
    return s


def horn(sgn):
    return cut(side(_horn_body(), sgn), "horn_r" if sgn > 0 else "horn_l")


def strap():
    (y0, z0), (y1, z1) = P.ARM_SCREWS
    x0, x1, r, rw = P.ARM_X1, P.ARM_X1 + P.STRAP_T, P.STRAP_R, P.STRAP_R * P.STRAP_WAIST
    ym, zm = (y0 + y1) / 2 - P.STRAP_WAIST_DY, z0 - P.STRAP_WAIST_DZ
    s = hull_yz([(y0, z0, r), (ym, zm, rw)], x0, x1) + hull_yz([(ym, zm, rw), (y1, z1, r)], x0, x1)
    return cut(s, "strap")


def disc():
    """Three teeth: 77 degree arcs at full radius joined by flats, laser cut from 3 mm steel plate."""
    r, half = P.DISC_R, P.DISC_ARC / 2
    edges = []
    pt = lambda a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    n = P.DISC_TEETH
    for k in range(n):
        c = P.DISC_PHASE + 360.0 / n * k
        edges.append(bd.ThreePointArc(pt(c - half), pt(c), pt(c + half)))
        edges.append(bd.Line(pt(c + half), pt(c + 360.0 / n - half)))
    plate = bd.extrude(bd.make_face(bd.Wire(edges)), P.DISC_T)
    s = bd.Pos(P.DISC_X0, P.AXLE_Y, P.AXLE_Z) * bd.Plane.YZ.location * plate
    s -= xcyl(P.SHAFT_R, -P.FAR, P.FAR, P.AXLE_Y, P.AXLE_Z)
    for k in range(n):
        y, z = P.polar(P.LOCK_R, P.LOCK_DEG + 360.0 / n * k)
        s -= xcyl(P.LOCK_D / 2, -P.FAR, P.FAR, y, z)
    return cut(s, "weapon")


def wshaft():
    return xcyl(P.SHAFT_R, P.WSHAFT_X0, P.WSHAFT_X1, P.AXLE_Y, P.AXLE_Z)


def wbearing():
    return xcyl(P.BRG_R, P.BRG_X1 - P.BRG_T, P.BRG_X1, P.AXLE_Y, P.AXLE_Z) - xcyl(P.SHAFT_R, -P.FAR, P.FAR, P.AXLE_Y, P.AXLE_Z)
