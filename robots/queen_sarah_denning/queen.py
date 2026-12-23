"""Queen Sarah Denning: parametric build123d parts.

Design frame: x = robot right, y = forward from the rear wall, z = up from the floor. `place()` moves a finished solid
to the spec frame (footprint centred, wheel axle at z = 0). The master sizes come from a bundle solve of three photos
(tools/solve_photos.py): 100 mm wide at the rear, straight for 30 mm, tapering to 77 mm at the scoop, 45 mm tall.
"""
import math
from functools import lru_cache

import build123d as bd
from shapely import set_precision
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry import box as rect
from shapely.ops import unary_union

from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN

from robot.cad.holes import hole_tool

# ---- masters read from the photos ---------------------------------------------------------------------------------
LENGTH, HEIGHT = 110.0, 45.0
HW_REAR, HW_FRONT = 50.0, 38.5     # half width over the clear side plates
KNEE_Y, FOOT_Y, FOOT_Z = 30.0, 85.0, 18.0   # deck/slope edge; slope/scoop edge
FLIP_HW, FLIP_PROUD = 17.5, 2.0    # flipper half width, height above the pods
# ---- design choices -----------------------------------------------------------------------------------------------
WALL, FLOOR_Z, LID_T, PC_T = 1.6, 2.5, 2.0, 1.0
GAP = 1.0                          # running clearance beside the flipper
WHEEL_R, WHEEL_W, WHEEL_Y = 12.0, 6.5, 8.9
MOTOR_FACE_X, MOTOR_HALF_Y, MOTOR_HALF_Z = 43.0, 6.0, 5.0
MOTOR_SCREWS = (-4.5, 4.5)         # catalog: gearbox tapped holes
MOTOR_REAR_X = 16.0                # inner end of the belly hatch, clear of the motor terminals
MOTOR_FRONT = 12.25                # catalog: motor origin to its output face
HINGE_Y, HINGE_Z = 12.0, 34.6
HINGE_R = HEIGHT + FLIP_PROUD - HINGE_Z
FLIP_FRONT_Y, FLIP_FRONT_Z, FLIP_LIP = FOOT_Y - 4.0, 23.5, 8.0
FLIP_T, FLIP_FLANGE, FLIP_RANGE = 1.6, 9.0, 50.0
SERVO = (23.0, 12.0, 22.7)         # catalog body
SERVO_OUT, SERVO_EAR_L, SERVO_EAR_Z = 5.9, 32.0, (5.65, 8.15)
FIT = 0.15                         # printed pocket clearance per side
BATTERY = (18.0, 28.0, 10.0)
BATTERY_Y = 33.0
BAR_Y = BATTERY_Y + 8.0            # clear of the battery lead
ESC = (16.0, 23.0)
ESC_AT = (-31.0, 38.7)
SWITCH, SWITCH_Y = (11.8, 3.8, 4.0), 60.0
BAR_W, BAR_GAP = 7.0, 0.1           # hold-down bars over battery and receiver
BAT_BOSS_X, ESC_BOSS_Y = 12.4, ESC[1] / 2 + 4.2
CHIN_Z = 0.4
TOE = 1.0                          # height of the blunt nose edge of the tub
EYE_T, EYE_BOND, EYE_MIN = 1.0, 0.45, 1.0            # inlay depth; how far it runs into the pod so both print as one
SHIFT = (0.0, -LENGTH / 2, -WHEEL_R)

IN_X = FLIP_HW + GAP               # bulkhead inner face
BULK_X = IN_X + WALL               # bulkhead outer face
TUB_R, TUB_F = HW_REAR - PC_T, HW_FRONT - PC_T
TAPER = math.atan2(TUB_R - TUB_F, FOOT_Y - KNEE_Y)
SLOPE = math.atan2(HEIGHT - FOOT_Z, FOOT_Y - KNEE_Y)
RAMP = math.atan2(FOOT_Z - PC_T, LENGTH - FOOT_Y)
FLOOR_TOP = FLOOR_Z + WALL
STOP_Y = 2 * WHEEL_Y - WALL        # wall in front of the motors, as far off as the rear wall: room for the corner fillets
SERVO_X = IN_X + 0.4 + SERVO[2] / 2
SERVO_Y = HINGE_Y + SERVO_OUT
WELL_X = MOTOR_FACE_X + WALL
WELL_Y, WELL_Z = WHEEL_Y + WHEEL_R + 1.5, 2 * WHEEL_R + 2.0
BAT_TOP = FLOOR_TOP + 0.1 + BATTERY[2] + BAR_GAP
ESC_TOP = FLOOR_TOP + 0.05 + 5.0 + BAR_GAP
BIG = 200.0


def half_width(y, base=TUB_R):
    return base - max(0.0, min(y, FOOT_Y) - KNEE_Y) * math.tan(TAPER)


def top_z(y, drop=0.0):
    """Pod surface height at y, `drop` mm under it (measured square to the surface)."""
    if y <= KNEE_Y:
        return HEIGHT - drop
    return HEIGHT - (y - KNEE_Y) * math.tan(SLOPE) - drop / math.cos(SLOPE)


def ramp_z(y, drop=0.0):
    return FOOT_Z - (y - FOOT_Y) * math.tan(RAMP) - drop / math.cos(RAMP)


# ---- small builders -------------------------------------------------------------------------------------------------
def bx(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def _faces(poly):
    polys = getattr(poly, "geoms", [poly])
    out = []
    for p in polys:
        f = bd.make_face(bd.Polyline(*[tuple(c) for c in p.exterior.coords]))
        for h in p.interiors:
            f -= bd.make_face(bd.Polyline(*[tuple(c) for c in h.coords]))
        out.append(f)
    return out


def _extrude(poly, plane, h):
    s = None
    for f in _faces(poly):
        e = bd.extrude(plane * f, h)
        s = e if s is None else s + e
    return s


def clean(poly, tol=0.1):
    """Drop slivers and near-duplicate points left by polygon booleans."""
    poly = set_precision(poly, tol)
    polys = [p for p in getattr(poly, "geoms", [poly]) if p.area > 0.5]
    return unary_union(polys).simplify(tol / 2)


def plan(poly, z0, z1):
    """Extrude an (x, y) polygon from z0 to z1."""
    return _extrude(poly, bd.Plane.XY.offset(z0), z1 - z0)


def side(poly, x0, x1):
    """Extrude a (y, z) polygon from x0 to x1."""
    return _extrude(poly, bd.Plane.YZ.offset(x0), x1 - x0)


def front(poly, y0, y1):
    """Extrude an (x, z) polygon from y0 to y1."""
    return _extrude(poly, bd.Plane.XZ.offset(-y1), y1 - y0)


def rod(p, d, r, length):
    """Cylinder from point p along direction d."""
    return bd.Plane(origin=p, z_dir=d) * bd.Cylinder(r, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def pair(s):
    return s + bd.mirror(s, bd.Plane.YZ)


def place(s):
    s = bd.Pos(*SHIFT) * s
    solids = s.solids()
    return solids[0] if len(solids) == 1 else bd.Compound(solids)


# ---- outlines -------------------------------------------------------------------------------------------------------
def plan_outline(base=TUB_R, inset=0.0, y1=LENGTH):
    pts = [(base, 0), (base, KNEE_Y), (half_width(FOOT_Y, base), FOOT_Y), (half_width(FOOT_Y, base), y1)]
    p = Polygon(pts + [(-x, y) for x, y in reversed(pts)])
    return p.buffer(-inset, join_style=2) if inset else p


def tub_profile(drop, z0, blunt=1.0):
    """Side profile under the lids (rear) and under the scoop sheet (front), `drop` mm inside those surfaces, front edge `blunt` high."""
    knee = KNEE_Y - (LID_T + drop) * math.tan(SLOPE / 2)
    toe = FOOT_Y + (ramp_z(FOOT_Y, PC_T + drop) - z0) / math.tan(RAMP)
    step = top_z(FOOT_Y, LID_T + drop)               # flat ledge between the lid seat and the ramp, no feather edge
    return Polygon([(0, z0), (0, HEIGHT - LID_T - drop), (knee, HEIGHT - LID_T - drop),
                    (FOOT_Y, step), (FOOT_Y + (ramp_z(FOOT_Y, PC_T + drop) - step) / math.tan(RAMP), step),
                    (toe - blunt / math.tan(RAMP), z0 + blunt), (toe - blunt / math.tan(RAMP), z0)])


def chin_y(z):
    """Where the underside of the scoop is z above the floor."""
    return FOOT_Y + (ramp_z(FOOT_Y, PC_T) - z) / math.tan(RAMP)


def soft(poly, r=1.1):
    """Round only the inside corners of a section."""
    return poly.buffer(r, 8).buffer(-r, 8, join_style=2).simplify(0.01)


def lid_profile(d0=0.0, d1=LID_T):
    """The layer between d0 and d1 mm under the pod surface."""
    k = math.tan(SLOPE / 2)
    return Polygon([(0, HEIGHT - d0), (KNEE_Y - d0 * k, HEIGHT - d0), (FOOT_Y, top_z(FOOT_Y, d0)),
                    (FOOT_Y, top_z(FOOT_Y, d1)), (KNEE_Y - d1 * k, HEIGHT - d1), (0, HEIGHT - d1)])


def flipper_path():
    arc = [(HINGE_Y + HINGE_R * math.cos(math.radians(a)), HINGE_Z + HINGE_R * math.sin(math.radians(a)))
           for a in range(230, 89, -10)]
    top = HEIGHT + FLIP_PROUD
    return arc + [(KNEE_Y, top), (FLIP_FRONT_Y, FLIP_FRONT_Z), (FLIP_FRONT_Y, FLIP_FRONT_Z - FLIP_LIP)]


# ---- screws (one table: the holes and the spec both come from it) -----------------------------------------------------
def _n_slope():
    return (0.0, -math.sin(SLOPE), -math.cos(SLOPE))


def screws():
    """{id: (outer-surface point, direction, designation, grip, [through], thread part)}."""
    out = {}
    for s, side_ in ((1, "r"), (-1, "l")):
        lid = f"pod_{side_}"
        out[f"fs_{lid}_rear"] = ((s * 41.0, 4.0, HEIGHT), (0, 0, -1), "M2x8", LID_T, [lid], "tub")
        out[f"fs_{lid}_mid"] = ((s * 44.6, 21.5, HEIGHT), (0, 0, -1), "M2x8", LID_T, [lid], "tub")
        out[f"fs_{lid}_slope"] = ((s * 32.1, 67.8, top_z(67.8)), _n_slope(), "M2x8", LID_T, [lid], "tub")
        out[f"fs_scoop_{side_}"] = ((s * 29.8, 95.0, ramp_z(95.0)), (0, -math.sin(RAMP), -math.cos(RAMP)), "M2x6", PC_T,
                                    ["scoop"], "tub")
        out[f"fs_battery_{side_}"] = ((s * BAT_BOSS_X, BAR_Y, BAT_TOP + PC_T), (0, 0, -1), "M2x6", PC_T, ["battery_bar"], "tub")
        out[f"fs_esc_{side_}"] = ((ESC_AT[0], ESC_AT[1] + s * ESC_BOSS_Y, ESC_TOP + PC_T), (0, 0, -1), "M2x6", PC_T, ["esc_bar"], "tub")
        plate = f"side_{side_}"
        for i, y in enumerate((13.0, 40.0, 56.0, 76.0, 92.0)):
            a = TAPER if KNEE_Y < y < FOOT_Y else 0.0
            z = 5.8 if y > FOOT_Y else top_z(y) - (9.0 if y < KNEE_Y else 8.5)
            out[f"fs_{plate}_{i}"] = ((s * half_width(y, HW_REAR + (PC_T / math.cos(a) - PC_T)), y, z),
                                      (-s * math.cos(a), -math.sin(a), 0), "M2x6", PC_T, [plate], "tub")
        for i, dy in enumerate(MOTOR_SCREWS):
            out[f"fs_motor_{side_}_{i}"] = ((s * WELL_X, WHEEL_Y + dy, WHEEL_R), (-s, 0, 0), "M1.6x4", WALL, ["tub"],
                                            f"motor_{side_}")
    return out


def head_of(designation):
    return "csk" if designation.startswith("M1.6") else "button"


@lru_cache(None)
def cutters():
    return {k: hole_tool(p, d, des, head_of(des), "tapped", grip=g, cbore=0.0) for k, (p, d, des, g, _, _) in screws().items()}


def drill(part, pid):
    for k, (p, d, des, grip, thru, into) in screws().items():
        if pid in thru:
            part -= hole_tool(p, d, des, head_of(des), "tapped", grip=grip, side="head", cbore=0.0, csk_clear=0.1)[0]
        elif pid == into and pid == "tub":           # the thread starts at the joint face
            q = tuple(a + b * grip for a, b in zip(p, d))
            part -= hole_tool(q, d, des, head_of(des), "tapped", side="thread", engage=float(des.split("x")[1]) - grip)[0]
    return part


# ---- fillets ----------------------------------------------------------------------------------------------------------
FILLET_R = 1.07


def component_boxes():
    """Pockets that must stay square: the bought parts sit flat in these corners. (x0, x1, y0, y1, z0, z1)"""
    ex, ey = ESC_AT
    out = []
    out += [(SERVO_X - SERVO[2] / 2, SERVO_X + SERVO[2] / 2, SERVO_Y - SERVO[0] / 2, SERVO_Y + SERVO[0] / 2, HINGE_Z - 6, HINGE_Z + 6),
            (SERVO_X - SERVO_EAR_Z[1], SERVO_X - SERVO_EAR_Z[0], SERVO_Y - SERVO_EAR_L / 2, SERVO_Y + SERVO_EAR_L / 2, HINGE_Z - 6, HINGE_Z + 6),
            (-BATTERY[0] / 2, BATTERY[0] / 2, BATTERY_Y - BATTERY[1] / 2, BATTERY_Y + BATTERY[1] / 2, FLOOR_TOP, BAT_TOP),
            (ex - ESC[0] / 2, ex + ESC[0] / 2, ey - ESC[1] / 2, ey + ESC[1] / 2, FLOOR_TOP, ESC_TOP),
            (-SWITCH[0] / 2, SWITCH[0] / 2, SWITCH_Y - SWITCH[1] / 2, SWITCH_Y + SWITCH[1] / 2, FLOOR_TOP, FLOOR_TOP + SWITCH[2])]
    return out


def concave_edges(s, min_len=1.5):
    """(edge, normal 1, normal 2) where two faces meet in an inside corner, and a point-in-solid test."""
    probe = BRepClass3d_SolidClassifier(s.wrapped)

    def inside(p):
        probe.Perform(gp_Pnt(p.X, p.Y, p.Z), 1e-6)
        return probe.State() == TopAbs_IN

    sides = {}
    for f in s.faces():
        for e in f.edges():
            sides.setdefault(hash(e.wrapped), []).append((e, f))
    out = []
    for v in sides.values():
        if len(v) != 2 or v[0][0].length < min_len:
            continue
        e = v[0][0]
        m = e.position_at(0.5)
        n1, n2 = (f.normal_at(m) for _, f in v)
        if n1.dot(n2) > 0.98:                        # smooth already
            continue
        d = (n1 - n2).normalized() * 0.02
        if inside(m + d) and inside(m - d):
            out.append((e, n1, n2))
    return out, inside


def round_inside(s, r=FILLET_R, boxes=()):
    """Fillet the inside corners, except in the seats (`boxes`) of bought parts: the upright ones first and a little rounder,
    so that the edges round a floor or a boss foot become one smooth loop. Edges the kernel refuses stay as they are."""
    def free(e):
        b = e.bounding_box()
        lo, hi = (b.min.X, b.min.Y, b.min.Z), (b.max.X, b.max.Y, b.max.Z)
        return not any(all(lo[i] < c[2 * i + 1] + r and hi[i] > c[2 * i] - r for i in range(3)) for c in boxes)

    def attempt(solid, mids, rad):
        have = [(e.position_at(0.5), e) for e in solid.edges()]
        near = [min(have, key=lambda t: (t[0] - m).length) for m in mids]
        try:
            new = solid.fillet(rad, [e for (p, e), m in zip(near, mids) if (p - m).length < 0.6 * rad])
            if new.is_valid and len(new.solids()) == 1:
                return new.solids()[0]
        except Exception:  # noqa: BLE001 - the kernel refuses some corners
            pass
        return None

    line, arc = bd.GeomType.LINE, bd.GeomType.CIRCLE
    upright = lambda e: e.geom_type == line and abs(e.tangent_at(0.5).Z) > 0.99  # noqa: E731
    level = lambda e: e.geom_type in (line, arc) and not upright(e)  # noqa: E731
    for rad, wanted in ((r + 0.06, upright), (r, level), (r - 0.06, lambda e: e.geom_type == line)):
        chains = []                                  # edges that share an end are filleted together
        for e in (e for e, _, _ in concave_edges(s, 0.3)[0] if wanted(e) and free(e)):
            ends = [e.position_at(0), e.position_at(1)]
            hit = [c for c in chains if any((p - q).length < 1e-3 for p in ends for q in c[1])]
            chains = [c for c in chains if c not in hit]
            chains.append((sum((c[0] for c in hit), [e.position_at(0.5)]), sum((c[1] for c in hit), ends)))
        for mids, _ in chains:
            new = attempt(s, mids, rad)
            if new is None and len(mids) > 1:
                for m in mids:
                    s = attempt(s, [m], rad) or s
            s = new or s
    return s


# ---- printed tub ----------------------------------------------------------------------------------------------------
def tub():
    outer = side(tub_profile(0, FLOOR_Z), -BIG, BIG) & plan(plan_outline(), 0, BIG)
    cavity = side(tub_profile(-5.0, FLOOR_TOP) & rect(WALL, 0, FOOT_Y - WALL, BIG), -BIG, BIG)
    nose = side(tub_profile(WALL, FLOOR_TOP, blunt=2.6) & rect(FOOT_Y - WALL - 1.0, 0, BIG, ramp_z(FOOT_Y, PC_T + WALL)), -IN_X, IN_X)
    t = outer - ((cavity + nose) & plan(plan_outline(inset=WALL), 0, BIG))
    tip, neck = chin_y(CHIN_Z + TOE), FOOT_Y + 12.0
    chin = Polygon([(FOOT_Y, FLOOR_Z), (neck, FLOOR_Z + 1), (neck, ramp_z(neck, PC_T)), (tip, CHIN_Z + TOE), (tip, CHIN_Z)])   # carries the scoop almost to its edge
    t += side(chin, -BIG, BIG) & plan(plan_outline(), 0, BIG)
    solid = t + outer                               # everything added below stays inside the outer shape
    deck = HEIGHT - LID_T
    add = [pair(bx(IN_X, BULK_X, 0, FOOT_Y, FLOOR_Z, BIG)),                                      # bulkheads
           pair(bx(MOTOR_FACE_X, BIG, 0, WELL_Y + WALL, FLOOR_Z, WELL_Z + WALL)),                # wheel wells
           pair(bx(BULK_X, MOTOR_FACE_X, STOP_Y, STOP_Y + WALL, FLOOR_Z, 19.0)),                     # motor front stop
           bx(-IN_X - 1, IN_X + 1, STOP_Y, STOP_Y + WALL, FLOOR_Z, 13.0),                        # same wall across the middle, shields the battery
           pair(bx(24, 27, 1.0, STOP_Y + 0.4, WHEEL_R + MOTOR_HALF_Z + 0.1, 19.0))]                      # bridge the motor rests against
    # lid screw bosses: brackets on the outer wall with a 45 degree underside, printable without support
    wall1 = TUB_R - 0.5
    add.append(pair(front(Polygon([(wall1, deck), (38, deck), (38, deck - 8), (wall1, WELL_Z)]), 2.0 - WALL, 6.2)))
    add.append(pair(front(Polygon([(wall1, deck), (42.0, deck), (42.0, deck - 8), (wall1, WELL_Z + 3)]), 18.7, 24.3)))
    zs = top_z(67.8)
    add.append(pair(front(Polygon([(44, zs + 5), (29.2, zs + 5), (29.2, zs - 9), (44, zs - 23.4)]), 62.0, 70.0)))
    # side plate and scoop bosses, along their own screws
    for k, (p, d, _, _, _, _) in screws().items():
        if "side" in k and p[1] < FOOT_Y:
            add.append(rod(p, d, 2.9, 7.2))
    add.append(front(Polygon([(-BULK_X + 0.5, HINGE_Z + 4), (-BULK_X - 2.4, HINGE_Z + 4), (-BULK_X - 2.4, HINGE_Z - 4),
                              (-BULK_X + 0.5, HINGE_Z - 7)]), HINGE_Y - 4, HINGE_Y + 4))              # hinge pin boss
    # servo cradle on the right: the servo drops in from the top, its ears key into slots, the lid holds it down
    sx0, sx1 = SERVO_X - SERVO[2] / 2, SERVO_X + SERVO[2] / 2
    z0 = HINGE_Z - SERVO[1] / 2 - 0.1
    yb = SERVO_Y + SERVO[0] / 2 + FIT
    add += [bx(BULK_X - 0.5, 41.0, STOP_Y, STOP_Y + WALL, FLOOR_Z, z0), bx(BULK_X - 0.5, 41.0, yb, yb + 2.0, FLOOR_Z, HINGE_Z + 5),
            bx(BULK_X - 0.5, 27.0, 0.5, SERVO_Y - SERVO[0] / 2 - FIT, WHEEL_R + MOTOR_HALF_Z + 0.1, HINGE_Z + 5)]
    ex0, ex1 = SERVO_X - SERVO_EAR_Z[1] - FIT, SERVO_X - SERVO_EAR_Z[0] + FIT
    cut = [bx(ex0, ex1, SERVO_Y - SERVO_EAR_L / 2 - FIT, SERVO_Y + SERVO_EAR_L / 2 + FIT, z0, BIG),
           bx(0, sx1 + FIT, SERVO_Y - SERVO[0] / 2 - FIT, yb, z0, BIG)]
    # battery, receiver and switch trays
    bw, bl = BATTERY[0] / 2 + FIT, BATTERY[1] / 2 + FIT
    add += [pair(bx(bw, bw + 6.5, BAR_Y - 3.25, BAR_Y + 3.25, FLOOR_Z, BAT_TOP)),
            bx(-6, 6, STOP_Y + WALL - 0.5, BATTERY_Y - bl, FLOOR_Z, FLOOR_TOP + 5),
            pair(bx(3, 7, BATTERY_Y + bl, BATTERY_Y + bl + 1.2, FLOOR_Z, FLOOR_TOP + 5))]
    ex, ey = ESC_AT
    ew, el = ESC[0] / 2 + FIT, ESC[1] / 2 + FIT
    for k in (-1, 1):
        add += [bx(ex + k * ew, ex + k * (ew + 1.2), ey - 6, ey + 6, FLOOR_Z, FLOOR_TOP + 4),
                bx(ex - 2.9, ex + 2.9, ey + k * (ESC_BOSS_Y - 2.9), ey + k * (ESC_BOSS_Y + 2.9), FLOOR_Z, ESC_TOP)]
    sw, sl = SWITCH[1] / 2 + 0.1, SWITCH[0] / 2 + 0.1
    add.append(bx(-sl - 1.4, sl + 1.4, SWITCH_Y - sw - 1.4, SWITCH_Y + sw + 1.4, FLOOR_Z, FLOOR_TOP + 3))
    cut += [bx(-sl, sl, SWITCH_Y - sw, SWITCH_Y + sw, FLOOR_TOP, BIG), bx(-sl, 3.5, SWITCH_Y - 1.4, SWITCH_Y + sw, 0, FLOOR_TOP + 1)]
    for a in add:
        t += a & solid
    # openings
    cut += [pair(bx(WELL_X, BIG, -BIG, WELL_Y, -BIG, WELL_Z)),
            bx(-IN_X, IN_X, -1, FOOT_Y - WALL, 26.0, BIG),
            pair(bx(IN_X - 1, MOTOR_FACE_X, WHEEL_Y - MOTOR_HALF_Y - 0.1, WHEEL_Y + MOTOR_HALF_Y + 0.1,
                    WHEEL_R - MOTOR_HALF_Z, WHEEL_R + MOTOR_HALF_Z + 0.1)),
            pair(bx(MOTOR_REAR_X, MOTOR_FACE_X, WALL, STOP_Y, 0, WHEEL_R)),   # belly hatch
            pair(bx(MOTOR_FACE_X - 1, WELL_X + 1, WHEEL_Y - 2.4, WHEEL_Y + 2.4, 0, WHEEL_R)),                         # shaft slot
            pair(rod((MOTOR_FACE_X - 1, WHEEL_Y, WHEEL_R), (1, 0, 0), 2.4, 5)),
            bx(29, 36, STOP_Y - 0.2, STOP_Y + WALL + 0.1, 19, 26),                                                         # servo lead
            bx(-IN_X, IN_X, FOOT_Y - WALL - 0.1, FOOT_Y - WALL, 0, 0.1)]
    for y in (42.0, 54.0, 66.0):                    # wire and weight windows, 9 mm bridges
        cut.append(pair(bx(IN_X - 1, BULK_X + 0.5, y - 4.5, y + 4.5, FLOOR_TOP, 13.0)))
    cut.append(pair(bx(IN_X - 1, BULK_X + 0.5, 17.5, 24.5, FLOOR_TOP, 13.0)))
    for c in cut:
        t -= c
    t -= rod((-BULK_X - 3, HINGE_Y, HINGE_Z), (1, 0, 0), 1.45, 6)
    return drill(round_inside(t.solids()[0], boxes=component_boxes()), "tub")


# ---- pods (lids) ------------------------------------------------------------------------------------------------------
def pod_plan():
    return plan_outline() & rect(IN_X, 0, BIG, FOOT_Y)


def _curve(name):
    """One drawn eye outline: smooth curves between the corner points, as about 1 mm chords."""
    pts, corners = EYE[name], EYE_CORNERS[name]
    ring, out = pts + pts, []
    for a, b in zip(corners, corners[1:] + [corners[0] + len(pts)]):
        run = ring[a:b + 1]
        if len(run) == 2:
            out.append(run[0])
            continue
        e = bd.Edge.make_spline([bd.Vector(*q) for q in run])
        n = 4 * (len(run) - 1)
        out += [(p.X, p.Y) for p in (e.position_at(i / n) for i in range(n))]
    return Polygon(out).buffer(0)


def printable(poly, r=EYE_MIN / 2):
    """Opening: drops everything narrower than 2 r and rounds the tips, so a 0.4 mm nozzle can lay every colour."""
    p = poly.buffer(-r).buffer(r * 0.999).simplify(0.01)
    return unary_union([g for g in getattr(p, "geoms", [p]) if g.area > 1.0])


@lru_cache(None)
def eye_layers():
    """Disjoint plan regions; the black line takes every gap too narrow for its neighbours."""
    white = printable(_curve("white"), 1.05)
    core = printable(white.buffer(-EYE_MIN) & _curve("black").buffer(0.6))
    inside = core.buffer(-EYE_MIN)
    glint, pupil = printable(_curve("glint") & inside), printable(_curve("pupil") & inside)
    iris = printable((_curve("iris") & inside) - glint.buffer(1e-3) - pupil.buffer(1e-3))
    sclera = printable((_curve("sclera") & inside) - iris - glint - pupil)
    black = printable(core - unary_union([iris, sclera, glint, pupil]), 0.35)
    return dict(white=white - core, black=black, sclera=sclera, iris=iris, pupil=pupil, glint=glint, all=white)


def eye_rim(step=28.0):
    """Points round the inlay pocket on the pod face, for the corner note in the spec."""
    ring = eye_layers()["all"].exterior
    n = math.ceil(ring.length / step)
    return [(q.x, q.y, top_z(q.y, EYE_T)) for q in (ring.interpolate(i / n, normalized=True) for i in range(n))]


def _eye(name):
    return plan(eye_layers()[name], 0, BIG)


def pod(s, bare=False):
    p = side(lid_profile(), 0, BIG) & plan(pod_plan(), 0, BIG)
    if s > 0:                                        # pads that hold the servo down in its cradle
        z = HINGE_Z + SERVO[1] / 2 + 0.1
        p += bx(BULK_X + 1.3, 40, 16.0, 17.4, z, HEIGHT - 1) + bx(BULK_X + 1.3, 40, 25.0, 26.4, z, HEIGHT - 1)
    p = round_inside(p.solids()[0])
    p -= _eye("all") & side(lid_profile(-1, EYE_T), 0, BIG)
    if s < 0:
        p = bd.mirror(p, bd.Plane.YZ)
    return drill(p, "pod_r" if s > 0 else "pod_l")


# Sticker outlines (x, y) of the right eye: traced from photo aws70 and projected on the pod through the solved camera.
EYE = dict(
    white=[(27.8, 2.8), (29.0, 13.0), (27.3, 19.8), (23.3, 25.9), (21.1, 33.8), (20.3, 42.2), (19.6, 52.3), (19.4, 61.6),
           (21.1, 68.2), (25.0, 74.1), (28.5, 79.0), (31.5, 82.9), (31.8, 81.3), (29.8, 73.7), (29.2, 68.8), (30.3, 66.1),
           (33.4, 62.2), (37.7, 55.5), (41.2, 48.8), (43.0, 41.5), (42.6, 35.5), (39.5, 29.2), (34.7, 19.8), (31.4, 10.1)],
    black=[(28.6, 8.2), (30.0, 14.5), (28.2, 20.7), (24.6, 26.9), (22.3, 33.8), (21.5, 42.2), (20.8, 52.9), (20.6, 61.3),
           (22.3, 67.1), (26.2, 73.3), (30.2, 79.0), (28.6, 73.8), (28.0, 68.8), (29.3, 65.2), (32.4, 61.0), (36.5, 54.4),
           (40.0, 48.0), (41.8, 41.5), (41.4, 36.0), (38.4, 30.0), (33.8, 20.6), (30.8, 12.1)],
    sclera=[(39.3, 33.8), (36.2, 30.5), (32.3, 27.8), (27.9, 28.3), (25.9, 31.5), (24.6, 38.9), (23.4, 48.9), (23.0, 60.0),
            (23.9, 64.5), (25.6, 68.0), (27.0, 65.2), (30.5, 60.0), (35.0, 53.4), (38.4, 47.0), (39.8, 40.5)],
    iris=[(38.6, 42.8), (36.4, 38.2), (32.7, 35.9), (27.8, 34.4), (25.9, 36.0), (25.4, 38.9), (24.6, 45.6), (24.0, 52.3),
          (24.0, 57.6), (27.1, 58.4), (31.6, 56.2), (35.6, 51.6), (38.0, 47.0)],
    pupil=[(32.6, 46.9), (28.5, 44.9), (25.4, 44.2), (25.0, 48.3), (27.8, 48.4), (30.4, 47.9)],
    glint=[(31.3, 32.0), (29.8, 31.9), (28.5, 33.6), (28.6, 35.8), (30.0, 36.2), (31.2, 34.4)],
)
EYE_CORNERS = dict(white=[0, 11], black=[0, 10], sclera=[3, 9], iris=[3, 9], pupil=[0, 2, 3], glint=[0])


def eye(s, name):
    e = _eye(name) & side(lid_profile(0, EYE_T + EYE_BOND), 0, BIG)
    return e if s > 0 else bd.mirror(e, bd.Plane.YZ)


# ---- flipper ------------------------------------------------------------------------------------------------------------
SEAMS = ((KNEE_Y, 0.5), (56.0, 0.5), (73.0, 0.5))       # y of the panel lines on the strip, groove depth


def flipper():
    path = LineString(flipper_path())
    skin = clean(path.buffer(-FLIP_T, single_sided=True, join_style=2))
    hub = Point(HINGE_Y, HINGE_Z).buffer(6.0, 24)
    front_web = path.buffer(-FLIP_FLANGE, single_sided=True, join_style=2) & rect(KNEE_Y, 0, BIG, BIG)
    rear_web = unary_union([hub, Polygon([(HINGE_Y - 6, HINGE_Z), (HINGE_Y - 6, 46.5), (KNEE_Y + 4, 45), (KNEE_Y + 4, 38),
                                          (HINGE_Y + 5, HINGE_Z - 3)])])
    web = clean(unary_union([front_web, rear_web]) & Polygon(flipper_path()).convex_hull)
    f = side(skin, -FLIP_HW, FLIP_HW)
    f += pair(side(web, FLIP_HW - 2.2, FLIP_HW - 0.3))
    f += rod((FLIP_HW - 5.0, HINGE_Y, HINGE_Z), (1, 0, 0), 6.0, 4.7)
    f += rod((-FLIP_HW + 0.3, HINGE_Y, HINGE_Z), (1, 0, 0), 4.0, 4.0)
    f -= bx(FLIP_HW - 4.0, BIG, HINGE_Y - 3.1, HINGE_Y + 3.1, HINGE_Z - 3.1, HINGE_Z + 3.1)
    f -= rod((-FLIP_HW - 1, HINGE_Y, HINGE_Z), (1, 0, 0), 1.6, 4.4)            # blind: the pin cannot walk inward
    fall = (HEIGHT + FLIP_PROUD - FLIP_FRONT_Z) / (FLIP_FRONT_Y - KNEE_Y)
    for y, depth in SEAMS:
        f -= bx(-BIG, BIG, y - 0.35, y + 0.35, HEIGHT + FLIP_PROUD - (y - KNEE_Y) * fall - depth, BIG)
    return f


def servo_horn():
    face = SERVO_X - SERVO[2] / 2
    return (bx(FLIP_HW - 3.9, FLIP_HW - 0.3, HINGE_Y - 3.05, HINGE_Y + 3.05, HINGE_Z - 3.05, HINGE_Z + 3.05)
            + rod((FLIP_HW - 0.4, HINGE_Y, HINGE_Z), (1, 0, 0), 3.0, face - FLIP_HW + 0.4))


def hinge_pin():
    return rod((-BULK_X - 2.4, HINGE_Y, HINGE_Z), (1, 0, 0), 1.5, 8.5)


# ---- polycarbonate ----------------------------------------------------------------------------------------------------
def scoop():
    c, s = math.cos(RAMP), math.sin(RAMP)
    y0 = FOOT_Y + 0.3 + PC_T * s                     # clears the pods and side plates
    a = (y0, ramp_z(y0))
    ln = (LENGTH - PC_T * s - a[0]) / c
    b = (a[0] + ln * c, a[1] - ln * s)
    poly = Polygon([a, b, (b[0] - PC_T * s, b[1] - PC_T * c), (a[0] - PC_T * s, a[1] - PC_T * c)])
    return drill(side(poly, -HW_FRONT, HW_FRONT), "scoop")


def side_plate(s):
    """One bent sheet: straight beside the wheel bay, folded inward along the taper, folded back beside the scoop."""
    line = [(TUB_R, 0), (TUB_R, KNEE_Y), (TUB_F, FOOT_Y), (TUB_F, LENGTH - 6)]
    outer = list(LineString(line).parallel_offset(PC_T, "right", join_style=2).coords)
    outer = sorted(outer, key=lambda q: q[1])
    r = 4.0                                          # inside bend radius
    with bd.BuildSketch() as sk:
        with bd.BuildLine():
            w = bd.Polyline(*line, *reversed(outer), close=True)
            v = lambda q: min(w.vertices(), key=lambda t: (t.X - q[0]) ** 2 + (t.Y - q[1]) ** 2)  # noqa: E731
            corners = [(v(line[1]), r), (v(outer[1]), r + PC_T), (v(line[2]), r + PC_T), (v(outer[2]), r)]
            for c, rad in corners:
                q = (c.X, c.Y)
                bd.fillet(min(bd.BuildLine._get_context().line.vertices(), key=lambda t: (t.X - q[0]) ** 2 + (t.Y - q[1]) ** 2), rad)
        bd.make_face()
    p = bd.extrude(sk.sketch, HEIGHT)
    k = 0.3
    toe = FOOT_Y + (ramp_z(FOOT_Y, PC_T + k) - FLOOR_Z) / math.tan(RAMP)
    prof = Polygon([(0, WELL_Z + 1), (WELL_Y + 1.0, WELL_Z + 1), (WELL_Y + 1.0, FLOOR_Z), (toe, FLOOR_Z),
                    (0, FLOOR_Z + toe * math.tan(RAMP))])
    slope = Polygon([(0, 0), (FOOT_Y + 30, 0), (FOOT_Y + 30, top_z(FOOT_Y + 30, k)), (KNEE_Y, HEIGHT - k), (0, HEIGHT - k)])
    p = p & side(prof & slope, 0, BIG)
    if s < 0:
        p = bd.mirror(p, bd.Plane.YZ)
    return drill(p, "side_r" if s > 0 else "side_l")


def battery_bar():
    return drill(bx(-15.6, 15.6, BAR_Y - BAR_W / 2, BAR_Y + BAR_W / 2, BAT_TOP, BAT_TOP + PC_T), "battery_bar")


def esc_bar():
    r = ESC_BOSS_Y + 3.0
    return drill(bx(ESC_AT[0] - BAR_W / 2, ESC_AT[0] + BAR_W / 2, ESC_AT[1] - r, ESC_AT[1] + r, ESC_TOP, ESC_TOP + PC_T), "esc_bar")


# ---- wheels -------------------------------------------------------------------------------------------------------------
HUB_R, WHEEL_X = 7.8, 46.0


def tyre(s):
    x = WHEEL_X if s > 0 else -WHEEL_X - WHEEL_W
    return rod((x, WHEEL_Y, WHEEL_R), (1, 0, 0), WHEEL_R, WHEEL_W) - rod((x - 1, WHEEL_Y, WHEEL_R), (1, 0, 0), HUB_R - 0.1, BIG)


def hub(s):
    h = rod((WHEEL_X - 0.6, WHEEL_Y, WHEEL_R), (1, 0, 0), HUB_R, WHEEL_W + 0.6)
    h += rod((WHEEL_X, WHEEL_Y, WHEEL_R), (1, 0, 0), 3.0, WHEEL_W + 0.7)          # closed cap over the shaft end
    bore = rod((WHEEL_X - 1, WHEEL_Y, WHEEL_R), (1, 0, 0), 1.52, MOTOR_FACE_X + 9.1 - WHEEL_X + 1)
    flat = bx(0, BIG, 0, BIG, WHEEL_R + 1.02, BIG)
    h -= bore - flat
    for dy in MOTOR_SCREWS:                           # driver holes for the motor screws
        h -= rod((WHEEL_X - 1, WHEEL_Y + dy, WHEEL_R), (1, 0, 0), 1.35, BIG)
    return h if s > 0 else bd.mirror(h, bd.Plane.YZ)


PARTS = {"tub": lambda: tub(), "flipper": flipper, "servo_horn": servo_horn, "hinge_pin": hinge_pin, "scoop": scoop,
         "battery_bar": battery_bar, "esc_bar": esc_bar}
for _s, _n in ((1, "r"), (-1, "l")):
    PARTS |= {f"pod_{_n}": lambda s=_s: pod(s), f"side_{_n}": lambda s=_s: side_plate(s),
              f"tyre_{_n}": lambda s=_s: tyre(s), f"hub_{_n}": lambda s=_s: hub(s)}
    for _e in EYE:
        PARTS[f"eye_{_e}_{_n}"] = lambda s=_s, e=_e: eye(s, e)


def build(part):
    return place(PARTS[part]())
