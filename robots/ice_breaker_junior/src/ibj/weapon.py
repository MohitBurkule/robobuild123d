"""Weapon module: core, two arms with their pods, cover, horns, strap, disc and shaft."""
import math

import build123d as bd

from . import params as P
from .screws import cut
from .shapes import SPOT_LEAN, box, flare, hull_yz, side, spot, MIN, xcyl, xy, yz, zcyl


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
    s += box(P.DISC_X1 + P.DISC_RUN, P.CORE_NOSE_X, y0, P.CORE_NOSE_Y, z0, zf)
    for sg in (1, -1):
        # ledge over the cover's tongue
        zl = zf + P.HOOK_T + P.FIT
        xl = x - P.INSERT_L - P.FIT + P.CORNER / 2
        s += box(sg * x, sg * xl, P.LEDGE_Y, y0 + P.CORE_WALL_Y + 1, zl, zl + P.LEDGE_T) & yz(_hump(P.COVER_T + P.FIT, rear=y0), -x, x)
        yb = P.ARM_SCREWS[0][0] - P.BOSS_R + P.BITE      # 45 degree fill in the end of the tongue's slot
        leg = P.SOFT_R + P.BITE
        s += yz([(yb, zl + P.BITE), (yb - leg - P.BITE, zl + P.BITE), (yb - leg, zl), (yb, zl - leg)], sg * x, sg * xl)
        s += box(sg * x, sg * (x - P.CORE_WALL_T), y0 + P.CORE_WALL_Y, y1 - P.CORE_END, z0, P.CORE_TOP) & yz(
            _hump(P.COVER_T + P.FIT, rear=P.CORE_Y0, z0=0), -x, x)
        for y, z in P.ARM_SCREWS:
            xi, c = x - P.INSERT_L - P.FIT, P.CORNER / 2
            plan = [(x, y - P.BOSS_R), (xi + c, y - P.BOSS_R), (xi, y - P.BOSS_R + c), (xi, y + P.BOSS_R), (x, y + P.BOSS_R)]
            s += xy([(sg * a, b) for a, b in plan], zf - P.BITE, P.CORE_TOP) & yz(_hump(P.COVER_T + P.FIT, rear=P.CORE_Y0), -x, x)
    s -= xcyl(P.DISC_R + P.DISC_RUN, P.DISC_X0 - P.DISC_RUN, P.DISC_X1 + P.DISC_RUN, P.AXLE_Y, P.AXLE_Z)
    return s - xcyl(P.POD_R + P.FIT, -P.FAR, P.FAR, P.AXLE_Y, P.AXLE_Z)


def core():
    """Printed spine: screwed down into the tub, the arms bolt to its flanks."""
    far, x = P.FAR, P.CORE_X
    keep = box(x, far, -far, far, 0, far) + box(-far, -x, -far, far, 0, far) + box(-far, far, -far, far, 0, P.CORE_Z0)
    ends = [(ex, P.CORE_Y1, P.CORE_Z0 + P.CORE_FLOOR_T / 2) for ex in (P.DISC_X0 - P.DISC_RUN, P.DISC_X1 + P.DISC_RUN)]
    ends += [(sx * P.CORE_X, P.CORE_Y1 - P.CORE_END, P.CORE_Z0 + P.CORE_FLOOR_T) for sx in (1, -1)]
    return cut(_core_body(), "core", keep + _tongues() + _shell(), ends)


def _lug_yz():
    return P.polar(P.LOCK_R, P.LOCK_DEG)


def arm(sgn):
    """One side plate of the hump with its round pod; right holds the motor, left the outer bearing."""
    pid = "arm_r" if sgn > 0 else "arm_l"
    ay, az = P.AXLE_Y, P.AXLE_Z
    web = _hump(P.COVER_T) + [(P.TOE_Y, P.TOE_Z), (P.LID_POD_Y, P.ARM_Z0)]      # runs down into the pod at a shallow angle
    plate = yz(web, P.ARM_X0, P.ARM_X1)
    rim_in = P.POD_IN_R if sgn > 0 else -P.POD_IN_L
    ly, lz = _lug_yz()
    pod = hull_yz([(ay, az, P.POD_R)], rim_in, P.POD_WALL_X1)
    pod += hull_yz([(ly, lz, P.LUG_R), (ay + P.LUG_R, az + P.LUG_R, 2 * P.LUG_R)], P.POD_WALL_X0 - P.LUG_R, P.POD_WALL_X1)
    pod += xcyl(P.LUG_R, rim_in, P.POD_WALL_X1, ly, lz)
    # filleted foot of the pod on the plate
    pod += (flare((P.ARM_X1, ay, az), (1, 0, 0), P.POD_R, P.SOFT_R, P.BITE) + flare(
        (P.ARM_X0, ay, az), (-1, 0, 0), P.POD_R, P.SOFT_R, P.BITE)) & yz(web, 0, P.FAR)
    # beak: sloping deflector from the pod's crown out to the lid
    beak, rim = _beak()
    s = plate + pod + beak
    cavity = spot((P.POD_WALL_X0, ay, az), (1, 0, 0), P.POD_R - P.POD_RIM - P.SOFT_R, P.FAR, P.SOFT_R, draft=0)
    s -= cavity
    # one block round both horn inserts, side by side with the cover's
    (ya, _), (_, zb) = P.HORN_SCREWS
    bosses = box(P.ARM_X1 - P.INSERT_L - P.FIT, P.ARM_X0 + P.BITE, P.HT_SCREW[1] + P.HT_FRONT - P.BITE, P.ARM_FRONT, P.TUB_TOP if sgn > 0 else zb - P.BOSS_R, P.FAR)      # right: down to the plate's edge
    bosses -= cavity          # the motor bell turns there
    x, y = P.HT_SCREW
    top = P.cover_land()
    xi = P.ARM_X1 - P.INSERT_L - P.FIT
    run = (xi - P.HT_IN) * P.HT_LEAN      # its front inner corner is cut off: the disc turns there
    ht = xy([(P.HT_IN, y - P.HT_HL), (P.ARM_X0 + P.BITE, y - P.HT_HL), (P.ARM_X0 + P.BITE, P.HT_NOSE_Y), (xi, P.HT_NOSE_Y),
             (P.HT_IN, P.HT_NOSE_Y - run)], top - P.INSERT_L - P.HT_DROP, P.FAR) & yz(
        _hump(P.COVER_T), 0, P.FAR)
    up, ys = 2 * P.HORN_RISE, y + P.HT_SPOT_R        # level land, rising to the hump just flat enough not to notch
    level = yz([(-P.FAR, top), (ys, top), (ys + up * SPOT_LEAN, top + up), (-P.FAR, top + up)], 0, P.FAR)
    s -= level
    s += ((bosses & yz(web, 0, P.FAR)) + ht) - level
    if sgn > 0:       # the rim runs on past the horn block: fillet between them
        s += flare((P.ARM_X1 - P.INSERT_L - P.FIT, ay, az), (-1, 0, 0), P.POD_R, P.SOFT_R, P.BITE) & box(
            0, P.ARM_X1, 0, P.ARM_FRONT, 0, P.FAR) & yz(web, 0, P.FAR)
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
    bell = (sgn * (P.ARM_X1 - P.INSERT_L - P.FIT), P.HORN_SCREWS[0][0] + P.BOSS_R, P.HORN_SCREWS[0][1])
    under = (sgn * P.ARM_X1, P.LID_POD_Y + P.POD_RIM * 2, P.ARM_Z0)
    keep = side(keep, sgn)
    if sgn < 0:
        keep += xcyl(P.BRG_R, P.BRG_X1 - P.BRG_T, P.BRG_X1, ay, az)
    return cut(s, pid, keep, [under, bell, (sgn * P.POD_WALL_X1, P.AXLE_Y, P.ARM_Z0)]) - side(level, sgn) - side(rim, sgn)


def _phase_port():
    """Slot at the back of the motor pod where the three phase leads leave."""
    hw = P.PHASE_PORT_W / 2
    slot = box(P.POD_WALL_X0 - P.PHASE_PORT_L, P.POD_WALL_X0, -P.POD_R - 1, -P.POD_R + 2 * P.POD_RIM, -hw, hw)
    slot = bd.fillet(slot.edges().filter_by(bd.Axis.Y).group_by(bd.Axis.X)[-1], P.SOFT_R + P.BITE)
    return bd.Pos(0, P.AXLE_Y, P.AXLE_Z) * bd.Rot(P.PHASE_PORT_DEG, 0, 0) * slot


def _beak():
    """Solid deflector: its face goes through the photo points, its back sits on the pod wall. Second: what is still too thin at its outer end, to cut off last."""
    t, f, r, b, c = (bd.Vector(*p) for p in P.BEAK)
    n = (f - t).cross(r - t).normalized()
    n = n if n.X > 0 else -n
    flat = [p - n * (p - t).dot(n) for p in (t, f, b, r, c)]
    face = bd.make_face(bd.Polyline(*flat, close=True))
    face = (face & box(P.POD_WALL_X0, P.BEAK_X, 0, P.FAR, P.ARM_Z0, P.FAR)).faces()[0]
    solid = bd.extrude(face, P.FAR, dir=(-1, 0, 0)) & box(P.POD_WALL_X0, P.FAR, 0, P.FAR, 0, P.FAR)
    # blunt rim: the front face is drawn smaller and widens at 45 degrees going back
    depth = P.FAR / 3

    def blunt(edge):
        small = bd.offset(face, -edge / 2, kind=bd.Kind.INTERSECTION)
        return bd.loft([small, bd.Pos(*(-n * depth)) * bd.offset(face, depth, kind=bd.Kind.INTERSECTION)])

    beak = solid & blunt(P.EDGE)
    return beak, (beak - blunt(P.EDGE_TIP)) & box(P.BEAK_THIN_X, P.FAR, 0, P.FAR, 0, P.FAR)


def _tongues():
    """Two tongues of the cover reach under the core's rear ledges: lower the cover, push it forward, two screws in front."""
    x, y0, y1, z = P.CORE_X, P.ARM_REAR - P.COVER_T / 2, P.CORE_Y0 + P.HOOK_L, P.ARM_Z0
    return bd.Part() + [box(s * x, s * (x - P.HOOK_W), y0, y1, z, z + P.HOOK_T - P.BITE) for s in (1, -1)]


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
    lean = (top - P.hump_top(yr)) / P.HT_RAMP * P.COVER_T     # its back edge stands square to the ramp
    zw = P.hump_top(P.WINDOW_Y0)
    s -= yz([(P.WINDOW_Y0 - P.FAR / P.COVER_T * lean, zw + P.FAR), (P.WINDOW_Y0 + lean, zw - P.COVER_T), (P.WINDOW_Y0 + lean, 0),
             (P.FAR, 0), (P.FAR, zw + P.FAR)], P.DISC_X0 - P.DISC_RUN, P.WINDOW_X1)
    s -= xcyl(P.POD_R + P.FIT, -P.FAR, P.FAR, P.AXLE_Y, P.AXLE_Z)
    s -= xcyl(P.DISC_R + P.COVER_DISC_RUN, P.DISC_X0 - P.DISC_RUN, P.DISC_X1 + P.DISC_RUN, P.AXLE_Y, P.AXLE_Z)
    s += _tongues()
    arms = yz(_hump(P.COVER_T, front=P.COVER_FRONT), -P.ARM_X1, P.ARM_X1) - box(-P.CORE_X, P.CORE_X, -P.FAR, P.FAR, 0, P.FAR)
    roots = [(sx * (P.CORE_X - P.HOOK_W), P.ARM_REAR, P.ARM_Z0 + P.HOOK_T / 2) for sx in (1, -1)]
    return cut(s, "cover", arms + _core_body(), roots)


def _horn_body():
    ys, zs = zip(*P.HORN_SCREWS)
    ty, tz = P.HORN_TIP
    knee, x0, x1 = (ys[0], zs[0] + P.HORN_RISE, P.HORN_R0), P.ARM_X1, P.ARM_X1 + P.HORN_T      # leans forward only above the pod
    s = hull_yz([(ys[1], zs[1], P.HORN_R1), (ys[0], zs[0], P.HORN_WAIST), knee], x0, x1) + hull_yz([knee, (ty, tz, P.HORN_R1)], x0, x1)
    zh = zs[0] + P.HORN_HOLE_Z      # spare hole, on the centre line
    s -= xcyl(P.HORN_HOLE_R, 0, P.FAR, knee[0] + (ty - knee[0]) * (zh - knee[1]) / (tz - knee[1]), zh)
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
