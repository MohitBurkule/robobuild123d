"""Ring weapon, motor pod with its leg, the cheek that carries the far shaft end, shaft and bearing."""

import math

import build123d as bd

from . import params as P
from .geo import box, fuse, one, rod, slab


def _tooth():
    """Tooth outline round to the point where its back runs tangent into the rim."""
    y, z = P.TOOTH[-1]
    ang = math.atan2(z, y) - math.acos(P.RING_R / math.hypot(y, z))
    return (*P.TOOTH, (P.RING_R * math.cos(ang), P.RING_R * math.sin(ang)))


def _web(cy, cz):
    """Rim centred on (cy, cz), S web through the hub at the origin, one tooth, with a window if it is tall."""
    c = bd.Pos(cy, cz)
    pts = _tooth()
    tooth = c * bd.Polygon((0, 0), *pts, align=None)
    disc = c * bd.Circle(P.RING_R) + tooth
    # round the corner where the tooth leaves the rim, on a tall one also the corner under its hook
    corners = [bd.Vector(cy + y, cz + z) for y, z in (P.neck_foot(), P.TOOTH[1])[:2 if P.TOOTH_RIB else 1]]
    disc = bd.fillet([disc.vertices().sort_by_distance(q)[0] for q in corners], P.SPOKE_ROUND if P.TOOTH_RIB else P.RUN)
    web = bd.Circle(P.HUB_R) + (c * (bd.Circle(P.RING_R) - bd.Circle(P.RING_IN)))
    half = P.RING_IN / 2 + P.SPOKE_SHIFT
    for s in (-1, 1):
        web += bd.Rot(0, 0, P.SPOKE_TILT) * bd.Pos(-s * P.SPOKE_SHIFT, s * half) * bd.Rectangle(P.SPOKE_W, 2 * half)
    windows = c * bd.Circle(P.RING_IN) - web
    holes = [bd.fillet(windows.vertices(), P.SPOKE_ROUND)]
    if P.TOOTH_RIB:
        # the window follows the tooth without its barb (AWS76)
        inner = bd.offset(bd.Polygon(*pts[:2], *pts[3:], align=None), -P.TOOTH_RIB) - bd.Circle(P.RING_R + P.RUN)
        holes += [c * bd.fillet(f.vertices(), P.RUN) for f in inner.faces() if f.area > P.HUB_R]
    for h in holes:
        disc -= h
    return disc


def _centroid(sk):
    a = sum(f.area for f in sk.faces())
    return [sum(f.area * getattr(f.center(bd.CenterOf.MASS), k) for f in sk.faces()) / a for k in "XY"]


def build_disc():
    """Local frame: axle at the origin, spin axis x, tooth up. The rim sits off-centre so that the one-tooth
    disc balances on the axle."""
    cy = cz = 0.0
    for _ in range(6):
        sk = _web(cy, cz)
        y, z = _centroid(sk)
        cy, cz = cy - y, cz - z
    sk = bd.Rot(0, 0, P.REST_DEG) * sk
    reach = max(math.hypot(v.X, v.Y) for v in sk.vertices())
    if reach > P.SWEEP_R:
        raise ValueError(f"tooth reaches {reach:.2f} mm, the slot is cut for {P.SWEEP_R}")
    solid = fuse(*bd.extrude(bd.Plane.YZ.offset(-P.DISC_T / 2) * sk, P.DISC_T, dir=(1, 0, 0)).solids())
    solid = solid.cut(rod((-P.DISC_T, 0, 0), (1, 0, 0), P.SHAFT_R + P.FIT / 2, 2 * P.DISC_T))
    for y, z in bell_holes():
        solid = solid.cut(rod((-P.DISC_T, y, z), (1, 0, 0), P.M2_CLEAR_R, 2 * P.DISC_T))
    return one(solid)


def bell_holes():
    a = [math.radians(P.TOP_HOLE_PHASE + 90 * k) for k in range(4)]
    return [(P.TOP_HOLE_R * math.cos(t), P.TOP_HOLE_R * math.sin(t)) for t in a]


def _ease_key(post, x0, x1):
    """Bevel the upright corners of a post where it sits in its socket, whose corners are rounded."""
    y0, y1, z0, c = P.POST_Y0, P.POST_Y1, P.POST_Z0, P.POST_EASE
    for y, inward in ((y0, c), (y1, -c)):
        for x, turn in ((x0, c), (x1, -c)):
            corner = bd.Pos(0, 0, z0) * bd.Polygon((x, y), (x + turn, y), (x, y + inward), align=None)
            post = post.cut(bd.extrude(corner, P.DECK_Z - z0, dir=(0, 0, 1)).solid())
    return one(post)


def _post(x0, x1, r):
    """Post from the socket straight up to a round head of radius r on the axle."""
    outline = ((P.POST_Y0, P.POST_Z0), (P.POST_Y1, P.POST_Z0), (P.POST_Y1, P.AXLE_Z), (P.POST_Y0, P.AXLE_Z))
    post = _ease_key(slab(outline, x0, x1), x0, x1)
    return post.fuse(rod((min(x0, x1), P.AXLE_Y, P.AXLE_Z), (1, 0, 0), r, abs(x1 - x0)))


def build_pod_motor():
    """Black sleeve round the weapon motor, end cap and leg in one print."""
    pod = rod((P.POD_X0, P.AXLE_Y, P.AXLE_Z), (1, 0, 0), P.POD_R, P.POD_X1 - P.POD_X0)
    pod = pod.fuse(_post(P.LEG_X0, P.LEG_X1, (P.POST_Y1 - P.POST_Y0) / 2))
    pod = pod.cut(rod((P.STATOR_X, P.AXLE_Y, P.AXLE_Z), (1, 0, 0), P.POD_BORE, P.POD_X1 - P.POD_X0))
    pod = pod.cut(rod((P.POD_X0 - P.RUN, P.AXLE_Y, P.AXLE_Z), (1, 0, 0), P.SHAFT_R + P.RUN, P.POD_CAP_T + 2 * P.RUN))
    h = P.LEAD_W / 2  # phase leads leave through the top rear of the cap
    pod = pod.cut(box(P.POD_X0 - P.RUN, P.STATOR_X + P.LEAD_W, P.AXLE_Y - P.POD_R - P.RUN, P.AXLE_Y - P.LEAD_R + P.LEAD_W / 4,
                      P.AXLE_Z - h, P.AXLE_Z + h))
    return one(pod)


def build_cheek():
    c = _post(P.CHEEK_X0, P.CHEEK_X1, P.CHEEK_R)
    # above the bevel the arm is as wide as its round head (AWS76)
    y0, y1 = P.AXLE_Y - P.CHEEK_R, min(P.AXLE_Y + P.CHEEK_R, P.FRONT_Y)
    c = one(c.fuse(slab(((y0, P.bevel_z(y0) + P.CHEEK_SIT), (y1, P.bevel_z(y1) + P.CHEEK_SIT), (y1, P.AXLE_Z), (y0, P.AXLE_Z)), P.CHEEK_X0, P.CHEEK_X1)))
    ax = (P.CHEEK_X0 - P.EPS, P.AXLE_Y, P.AXLE_Z)
    c = c.cut(rod(ax, (1, 0, 0), P.BEARING_OD / 2 + P.FIT / 4, P.BEARING_W))
    return one(c.cut(rod(ax, (1, 0, 0), P.SHAFT_R + P.RUN, 2 * P.CHEEK_X1)))


def build_shaft():
    """GR1507 5 mm shaft in the motor frame, its end threaded M5 as on the drawing."""
    shaft = rod((P.SHAFT_LO, 0, 0), (1, 0, 0), P.SHAFT_R, P.SHAFT_HI - P.SHAFT_LO)
    for k in range(round(P.THREAD_L / P.THREAD_PITCH)):  # rings, not a helix: same envelope, far lighter mesh
        x = P.SHAFT_HI - (k + 1) * P.THREAD_PITCH
        ring = rod((x, 0, 0), (1, 0, 0), P.SHAFT_R + P.FIT, P.THREAD_PITCH / 2)
        shaft = shaft.cut(ring.cut(rod((x, 0, 0), (1, 0, 0), P.THREAD_ROOT_R, P.THREAD_PITCH / 2)))
    return one(shaft)


def build_bearing():
    ring = rod((-P.BEARING_W / 2, 0, 0), (1, 0, 0), P.BEARING_OD / 2, P.BEARING_W)
    return one(ring.cut(rod((-P.BEARING_W, 0, 0), (1, 0, 0), P.SHAFT_R, 2 * P.BEARING_W)))
