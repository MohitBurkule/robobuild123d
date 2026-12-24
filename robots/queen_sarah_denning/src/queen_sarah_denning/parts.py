"""Queen Sarah Denning's made parts, in the design frame of params.py; `build()` moves them to the spec frame (footprint
centred, wheel axle at z = 0). The tub and the pods come from robot.cad.chassis with this robot's own wheel bays, slopes,
scoop ramp and servo walls."""
import math
from functools import lru_cache

import build123d as bd
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN
from shapely import set_precision
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry import box as rect
from shapely.ops import unary_union

from robot.cad import fastener_catalog as fc
from robot.cad.bay import Box3
from robot.cad.chassis import Bracket, Chassis, Cradle, Lid, MotorFace, Plan, Press, ServoSeat, Shell, Stop
from robot.cad.holes import hole_tool
from robot.cad.parts_lib import both as pair, span as bx

from . import params as P

BIG = P.FAR
SIDES = ((1, "r"), (-1, "l"))


# ---- small builders -------------------------------------------------------------------------------------------------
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


GRAIN = 0.1                        # points of a polygon boolean closer than this become one


def clean(poly, tol=GRAIN):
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


def rod_x(x, y, z, r, length):
    return rod((x, y, z), (1, 0, 0), r, length)


def place(s):
    s = bd.Pos(*P.SHIFT) * s
    solids = s.solids()
    return solids[0] if len(solids) == 1 else bd.Compound(solids)


# ---- outlines -------------------------------------------------------------------------------------------------------
PLAN = Plan(((P.TUB_R, 0, 0), (P.TUB_R, P.KNEE_Y, 0), (P.TUB_F, P.FOOT_Y, 0), (P.TUB_F, P.LENGTH, 0)))


def plan_outline():
    return Polygon([c[:2] for c in PLAN.corners()])


def tub_profile(drop, z0, blunt=P.TOE):
    """Side profile under the lids (rear) and under the scoop sheet (front), `drop` mm inside those surfaces, front edge `blunt` high."""
    run = math.tan(P.RAMP)
    knee = P.KNEE_Y - (P.LID_T + drop) * math.tan(P.SLOPE / 2)
    ramp = P.ramp_z(P.FOOT_Y, P.PC_T + drop)
    toe = P.FOOT_Y + (ramp - z0 - blunt) / run
    step = P.top_z(P.FOOT_Y, P.LID_T + drop)         # flat ledge between the lid seat and the ramp, no feather edge
    return Polygon([(0, z0), (0, P.DECK_Z - drop), (knee, P.DECK_Z - drop), (P.FOOT_Y, step), (P.FOOT_Y + (ramp - step) / run, step),
                    (toe, z0 + blunt), (toe, z0)])


def lid_profile(d0=0.0, d1=P.LID_T):
    """The layer between d0 and d1 mm under the pod surface."""
    k = math.tan(P.SLOPE / 2)
    return Polygon([(0, P.HEIGHT - d0), (P.KNEE_Y - d0 * k, P.HEIGHT - d0), (P.FOOT_Y, P.top_z(P.FOOT_Y, d0)),
                    (P.FOOT_Y, P.top_z(P.FOOT_Y, d1)), (P.KNEE_Y - d1 * k, P.HEIGHT - d1), (0, P.HEIGHT - d1)])


def flipper_path():
    arc = [(P.HINGE_Y + P.HINGE_R * math.cos(math.radians(a)), P.HINGE_Z + P.HINGE_R * math.sin(math.radians(a))) for a in P.FLIP_ARC]
    return arc + [(P.KNEE_Y, P.HEIGHT + P.FLIP_PROUD), (P.FLIP_FRONT_Y, P.FLIP_FRONT_Z), (P.FLIP_FRONT_Y, P.FLIP_FRONT_Z - P.FLIP_LIP)]


# ---- screws (one table: the holes and the spec both come from it) -----------------------------------------------------
DOWN = (0, 0, -1)
INTO_SLOPE = (0.0, -math.sin(P.SLOPE), -math.cos(P.SLOPE))
INTO_RAMP = (0.0, -math.sin(P.RAMP), -math.cos(P.RAMP))


def _side_screw(s, y):
    """(point, direction) of a side plate's screw at y, square to the sheet."""
    sloped = P.KNEE_Y < y < P.FOOT_Y
    a = P.TAPER if sloped else 0.0
    z = P.SIDE_SCREW_Z if y > P.FOOT_Y else P.top_z(y) - (P.SIDE_DROP_SLOPE if sloped else P.SIDE_DROP_DECK)
    return (s * P.half_width(y, P.HW_REAR + (P.PC_T / math.cos(a) - P.PC_T)), y, z), (-s * math.cos(a), -math.sin(a), 0)


def screws():
    """{id: (outer-surface point, direction, designation, grip, [through], thread part)}."""
    out = {}
    for s, n in SIDES:
        lid, plate = f"pod_{n}", f"side_{n}"
        for name, (x, y), d in (("rear", P.REAR_SCREW, DOWN), ("mid", P.MID_SCREW, DOWN), ("slope", P.SLOPE_SCREW, INTO_SLOPE)):
            out[f"fs_{lid}_{name}"] = ((s * x, y, P.top_z(y)), d, P.LID_SCREW, P.LID_T, [lid], "tub")
        x, y = P.SCOOP_SCREW
        out[f"fs_scoop_{n}"] = ((s * x, y, P.ramp_z(y)), INTO_RAMP, P.SHEET_SCREW, P.PC_T, ["scoop"], "tub")
        out[f"fs_battery_{n}"] = ((s * P.BAT_BOSS_X, P.BAR_Y, P.BAT_TOP + P.PC_T), DOWN, P.SHEET_SCREW, P.PC_T, ["battery_bar"], "tub")
        out[f"fs_esc_{n}"] = ((P.ESC_X, P.ESC_Y + s * P.ESC_BOSS_Y, P.ESC_TOP + P.PC_T), DOWN, P.SHEET_SCREW, P.PC_T, ["esc_bar"], "tub")
        for i, y in enumerate(P.SIDE_SCREW_Y):
            out[f"fs_{plate}_{i}"] = (*_side_screw(s, y), P.SHEET_SCREW, P.PC_T, [plate], "tub")
        for i, dy in enumerate(P.MOTOR_SCREWS):
            out[f"fs_motor_{n}_{i}"] = ((s * P.WELL_X, P.WHEEL_Y + dy, P.WHEEL_R), (-s, 0, 0), P.MOTOR_SCREW, P.WALL, ["tub"], f"motor_{n}")
    return out


def head_of(designation):
    return "csk" if designation == P.MOTOR_SCREW else "button"


@lru_cache(None)
def cutters():
    return {k: hole_tool(p, d, des, head_of(des), "tapped", grip=g, cbore=0.0) for k, (p, d, des, g, _, _) in screws().items()}


def drill(part, pid):
    """This part's side of every screw, but for the motors' holes, which come with their `MotorFace`."""
    for p, d, des, grip, thru, into in screws().values():
        if pid in thru and pid != "tub":
            part -= hole_tool(p, d, des, head_of(des), "tapped", grip=grip, side="head", cbore=0.0)[0]
        elif pid == into == "tub":                   # the thread starts at the joint face
            q = tuple(a + b * grip for a, b in zip(p, d))
            part -= hole_tool(q, d, des, head_of(des), "tapped", side="thread", engage=fc.parse(des).length - grip)[0]
    return part


# ---- chassis ----------------------------------------------------------------------------------------------------------
class WheelBayMotor(MotorFace):
    """Motor bolted to the inside of the wheel bay's wall, which stands in from the side of the tub."""

    def cuts(self, outside, top):
        return super().cuts(P.WELL_X, top)


class ServoWalls(ServoSeat):
    """The servo lies over the right motor, so it has no posts on the floor there: a wall under its body and a slotted one
    at its front end carry it from the bulkhead; its rear post hangs on the bulkhead (`servo_post`)."""

    def blocks(self, floor):
        y = self.body.hi[1] + self.gap
        root = P.BULK_X - P.FUSE
        return [Box3((root, P.STOP_Y, floor - P.FUSE), (P.SEAT_X, P.STOP_Y1, P.SEAT_Z)),
                Box3((root, y, floor - P.FUSE), (P.SEAT_X, y + self.t[1], P.SEAT_Z + P.SLIP + self.up))]


def _motor_wall():
    """(hole, (countersink diameter, depth)) of the motor screws in the wall."""
    d = fc.parse(P.MOTOR_SCREW).d
    hole, wide = fc.clearance(d, "normal"), fc.head(d, "csk")[0] + P.CSK_CLEAR
    return hole, (wide, (wide - hole) / 2)


def _build_chassis():
    bulkheads = tuple((*sorted((s * P.IN_X, s * P.BULK_X)), 0, P.FOOT_Y) for s, _ in SIDES)
    (rx, ry), (mx, my) = P.REAR_SCREW, P.MID_SCREW
    r_in, r_back, r_front = P.REAR_BLOCK
    m_in, m_half = P.MID_BLOCK
    low, tray, esc_up = P.DECK_Z - P.BLOCK_DEEP, P.TRAY_UP - P.SEAT, P.ESC_WALL_UP - P.ESC_REST
    ahead = [Stop(1, P.BAT_CLIP_HALF, P.TRAY_T, tray, P.FIT, k * P.BAT_CLIP_X, axis=1) for k in (1, -1)]
    behind = Stop(-1, P.BAT_STOP_HALF, P.BAT_REAR - P.FIT + P.FUSE, tray, P.FIT, axis=1)
    boss, gap = P.ESC_BOSS_R, P.ESC_BOSS_Y - P.ESC_BOSS_R - P.RX.size[1] / 2
    return Chassis(
        # the finished tub is rounded in one go (`round_inside`), so the plan leaves its corners square
        Shell(PLAN, P.WALL, P.FLOOR_Z, P.FLOOR_TOP, P.DECK_Z, keep=bulkheads, corner_r=0, notch_r=0),
        Lid(Plan.rect(P.TUB_R, 0, P.KNEE_Y), P.DECK_Z, P.HEIGHT),
        motors=(WheelBayMotor("motor", P.MOT, P.MOTOR_X, P.WHEEL_Y, P.WHEEL_R, P.MOTOR_GAP, *_motor_wall()),),
        bays=(Cradle("battery", P.BAT_BOX, (), stops=(
                  *(Stop(k, P.BAR_BOSS / 2, P.BAR_BOSS, P.BAT_TOP - P.BAT_BOX.lo[2], P.FIT, P.BAR_LEAD) for k in (1, -1)), behind, *ahead)),
              Cradle("receiver", P.ESC_BOX, (), stops=(
                  *(Stop(k, P.BAT_STOP_HALF, P.TRAY_T, esc_up, P.FIT) for k in (1, -1)),
                  *(Stop(k, boss, 2 * boss, P.ESC_TOP - P.ESC_BOX.lo[2], gap, axis=1) for k in (1, -1)))),
              ServoWalls("servo", P.LIFT, P.SERVO_AT, (0.0, P.SEAT_T), P.SEAT_UP, P.FIT, P.SLIP)),
        presses=(Press("servo", P.LIFT.body.moved(P.SERVO_AT), P.PRESS_T, P.PRESS_L, P.SLIP),),
        loose=(("switch", P.SW_BOX),),
        brackets=(Bracket((rx - r_in, P.TUB_R, r_back, ry + r_front), low, "+x"), Bracket((mx - m_in, P.TUB_R, my - m_half, my + m_half), low, "+x")))


CHASSIS = _build_chassis()


# ---- fillets ----------------------------------------------------------------------------------------------------------
def component_boxes():
    """Pockets that must stay square: the bought parts sit flat in these corners. (x0, x1, y0, y1, z0, z1)"""
    parts = [b for bay in CHASSIS.bays for b in bay.boxes().values()] + [b for _, b in CHASSIS.loose]
    return [tuple(v for lim in zip(b.lo, b.hi) for v in lim) for b in parts]


PROBE = 0.02                       # how far beside an edge it is tried whether there is plastic
SHORT, SMOOTH, LEVEL = 0.3, 0.98, 0.99
NEAR = 0.6                         # an edge that moved less than this share of the radius is the same one
SAME, FINE = 1e-3, 1e-6


def concave_edges(s, min_len=SHORT):
    """The edges where two faces meet in an inside corner."""
    probe = BRepClass3d_SolidClassifier(s.wrapped)

    def inside(p):
        probe.Perform(gp_Pnt(p.X, p.Y, p.Z), FINE)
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
        if n1.dot(n2) > SMOOTH:                      # smooth already
            continue
        d = (n1 - n2).normalized() * PROBE
        if inside(m + d) and inside(m - d):
            out.append(e)
    return out


def _refillet(solid, mids, rad):
    """`solid` with the edges nearest to `mids` rounded, or None if the kernel refuses."""
    have = [(e.position_at(0.5), e) for e in solid.edges()]
    near = [min(have, key=lambda t: (t[0] - m).length) for m in mids]
    try:
        new = solid.fillet(rad, [e for (p, e), m in zip(near, mids) if (p - m).length < NEAR * rad])
        if new.is_valid and len(new.solids()) == 1:
            return new.solids()[0]
    except Exception:  # noqa: BLE001 - the kernel refuses some corners
        pass
    return None


def _chains(edges):
    """Midpoints of the edges, one list for those that share an end."""
    out = []
    for e in edges:
        ends = [e.position_at(0), e.position_at(1)]
        hit = [c for c in out if any((p - q).length < SAME for p in ends for q in c[1])]
        out = [c for c in out if c not in hit]
        out.append((sum((c[0] for c in hit), [e.position_at(0.5)]), sum((c[1] for c in hit), ends)))
    return [mids for mids, _ in out]


def round_inside(s, r=P.FILLET_R, boxes=()):
    """Fillet the inside corners, except in the seats (`boxes`) of bought parts: the upright ones first and a little rounder,
    so that the edges round a floor or a boss foot become one smooth loop. Edges the kernel refuses stay as they are."""
    def free(e):
        b = e.bounding_box()
        lo, hi = tuple(b.min), tuple(b.max)
        return not any(all(lo[i] < c[2 * i + 1] + r and hi[i] > c[2 * i] - r for i in range(len(lo))) for c in boxes)

    line, arc = bd.GeomType.LINE, bd.GeomType.CIRCLE
    upright = lambda e: e.geom_type == line and abs(e.tangent_at(0.5).Z) > LEVEL  # noqa: E731
    level = lambda e: e.geom_type in (line, arc) and not upright(e)  # noqa: E731
    for rad, wanted in ((r + P.FILLET_STEP, upright), (r, level), (r - P.FILLET_STEP, lambda e: e.geom_type == line)):
        for mids in _chains(e for e in concave_edges(s) if wanted(e) and free(e)):
            new = _refillet(s, mids, rad)
            if new is None and len(mids) > 1:
                for m in mids:
                    s = _refillet(s, [m], rad) or s
            s = new or s
    return s


# ---- printed tub ----------------------------------------------------------------------------------------------------
def outside():
    """The tub's outside: its plan under the sloped lids and the scoop's ramp."""
    return side(tub_profile(0, P.FLOOR_Z), -BIG, BIG) & plan(plan_outline(), 0, BIG)


def chin():
    """Solid toe that carries the scoop almost to its edge."""
    tip, neck = P.chin_y(P.CHIN_Z + P.TOE), P.CHIN_Y
    toe = Polygon([(P.FOOT_Y, P.FLOOR_Z), (neck, P.FLOOR_Z + P.CHIN_RISE), (neck, P.ramp_z(neck, P.PC_T)), (tip, P.CHIN_Z + P.TOE), (tip, P.CHIN_Z)])
    return side(toe, -BIG, BIG) & plan(plan_outline(), 0, BIG)


def room():
    """What the tub's rooms may take: up to the lids behind, and between the bulkheads on into the nose under the ramp."""
    back = P.FOOT_Y - P.WALL
    bay = side(tub_profile(-P.ROOM_UP, P.FLOOR_TOP) & rect(P.WALL, 0, back, BIG), -BIG, BIG)
    low = rect(back - P.NOSE_LAP, 0, BIG, P.ramp_z(P.FOOT_Y, P.PC_T + P.WALL))
    return bay + side(tub_profile(P.WALL, P.FLOOR_TOP, blunt=P.NOSE_BLUNT) & low, -P.IN_X, P.IN_X)


def slope_block():
    """Block under the slope's screw, on a 45 degree underside from the outer wall."""
    x, z = P.SLOPE_SCREW[0], P.top_z(P.SLOPE_SCREW_Y)
    x0, x1, z0, z1 = x - P.SLOPE_BLOCK_X, x + P.SLOPE_BLOCK_L, z - P.SLOPE_BLOCK_DOWN, z + P.SLOPE_BLOCK_UP
    return front(Polygon([(x1, z1), (x0, z1), (x0, z0), (x1, z0 - (x1 - x0))]), *P.SLOPE_BLOCK_Y)


def pin_boss():
    """Boss on the left bulkhead for the hinge pin."""
    x0, x1, z, r = -P.BULK_X + P.FUSE, -P.BULK_X - P.PIN_BOSS, P.HINGE_Z, P.PIN_BOSS_R
    return front(Polygon([(x0, z + r), (x1, z + r), (x1, z - r), (x0, z - r - P.PIN_BOSS_LEAN)]), P.HINGE_Y - r, P.HINGE_Y + r)


def servo_post():
    """Post behind the servo, over the motor, on the bridge that the motor rests against."""
    low, y1 = P.MOTOR_TOP + P.SLIP, P.SERVO_Y + P.LIFT.body.lo[1] - P.FIT
    return bx(P.BULK_X - P.FUSE, P.REAR_POST_X, P.REAR_POST_Y, y1, low, P.SEAT_Z + P.SLIP + P.SEAT_UP)


def switch_collar():
    half_x, half_y = (v / 2 + P.SW_FIT for v in P.SW.size[:2])
    y, t = P.SWITCH_Y, P.SW_WALL
    ring = bx(-half_x - t, half_x + t, y - half_y - t, y + half_y + t, P.FLOOR_Z, P.FLOOR_TOP + P.SW_UP)
    return ring, [bx(-half_x, half_x, y - half_y, y + half_y, P.FLOOR_TOP, BIG),
                  bx(-half_x, P.KNOB_X, y - P.KNOB_Y, y + half_y, 0, P.FLOOR_TOP + P.OPEN)]


def tub_adds(collar):
    """What this robot's tub has beside the chassis' own walls and fittings."""
    top = P.MOTOR_TOP + P.SLIP
    right = [bx(P.MOTOR_FACE_X, BIG, 0, P.WELL_Y + P.WALL, P.FLOOR_Z, P.WELL_Z + P.WALL),                     # wheel wells
             bx(P.BULK_X, P.MOTOR_FACE_X, P.STOP_Y, P.STOP_Y1, P.FLOOR_Z, P.STOP_TOP),                        # motor front stop
             bx(P.REAR_POST_X - P.BRIDGE_L, P.REAR_POST_X, P.BRIDGE_Y, P.STOP_Y + P.BRIDGE_LAP, top, P.STOP_TOP), slope_block()]
    right += [rod(p, d, P.SIDE_BOSS_R, P.SIDE_BOSS_L) for p, d in (_side_screw(1, y) for y in P.SIDE_SCREW_Y if y < P.FOOT_Y)]
    middle = bx(-P.IN_X - P.OPEN, P.IN_X + P.OPEN, P.STOP_Y, P.STOP_Y1, P.FLOOR_Z, P.SHIELD_TOP)
    return [*(pair(a) for a in right), middle, pin_boss(), servo_post(), collar]


def servo_cuts():
    """Room for the servo and its ears in the walls that carry it, open to the bulkhead for the horn, and for its lead."""
    body, low, high = P.LIFT.at(*P.SERVO_AT).values()
    f, z0 = P.FIT, P.SEAT_Z
    return [bx(low.lo[0] - f, low.hi[0] + f, low.lo[1] - f, high.hi[1] + f, z0, BIG),
            bx(0, body.hi[0] + f, body.lo[1] - f, body.hi[1] + f, z0, BIG),
            bx(*P.LEAD_X, P.STOP_Y - 2 * P.SLIP, P.STOP_Y1 + P.SLIP, P.STOP_TOP, P.STOP_TOP + P.LEAD_UP)]


def motor_cuts():
    """The motor's way in from below, and its shaft's."""
    half, h, y, z = P.MOT.width / 2 + P.SLIP, P.MOT.height / 2, P.WHEEL_Y, P.WHEEL_R
    return [bx(P.IN_X - P.OPEN, P.MOTOR_FACE_X, y - half, y + half, z - h, z + h + P.SLIP),
            bx(P.HATCH_X, P.MOTOR_FACE_X, P.WALL, P.STOP_Y, 0, z),
            bx(P.MOTOR_FACE_X - P.OPEN, P.WELL_X + P.OPEN, y - P.SLOT_HALF, y + P.SLOT_HALF, 0, z)]


def tub():
    collar, collar_cuts = switch_collar()
    block = outside() + chin()
    windows = [(y - P.VENT_HALF, y + P.VENT_HALF) for y in P.VENT_Y] + [P.WIRE_Y]
    right = [bx(P.WELL_X, BIG, -BIG, P.WELL_Y, -BIG, P.WELL_Z), *motor_cuts(),
             *(bx(P.IN_X - P.OPEN, P.BULK_X + P.FUSE, *w, P.FLOOR_TOP, P.VENT_TOP) for w in windows)]
    cuts = [*(pair(c) for c in right), *servo_cuts(), *collar_cuts,
            bx(-P.IN_X, P.IN_X, -P.OPEN, P.FOOT_Y - P.WALL, P.FLIP_ROOM_Z, BIG),
            rod_x(-P.BULK_X - P.PIN_BOSS_LEAN, P.HINGE_Y, P.HINGE_Z, P.PIN_R - P.PIN_PRESS, P.PIN_SEAT)]
    t = CHASSIS.tub([chin(), *(a & block for a in tub_adds(collar))], cuts, block=block, room=room())
    return drill(round_inside(t, boxes=component_boxes()), "tub")


# ---- pods (lids) ------------------------------------------------------------------------------------------------------
@lru_cache(None)
def lids():
    """Both pods in one piece: the deck with its ribs over the servo, and the slope ahead of it."""
    return CHASSIS.lid([side(lid_profile(), -BIG, BIG) & plan(plan_outline(), 0, BIG)])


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
        n = CHORDS * (len(run) - 1)
        out += [(p.X, p.Y) for p in (e.position_at(i / n) for i in range(n))]
    return Polygon(out).buffer(0)


CHORDS = 4                         # per drawn point
STICKER_R, LINE_R = 1.05, 0.35     # tips of the white border and of the black line
LINE_OUT = 0.6                     # the black line, printed wider than drawn
APART = 1e-3
REOPEN = 0.999                     # share of the inset that is given back, so that no two outlines touch
RIM_STEP = 28.0


def printable(poly, r=P.EYE_MIN / 2):
    """Opening: drops everything narrower than 2 r and rounds the tips, so a 0.4 mm nozzle can lay every colour."""
    p = poly.buffer(-r).buffer(r * REOPEN).simplify(GRAIN / 10)
    return unary_union([g for g in getattr(p, "geoms", [p]) if g.area > 1.0])


@lru_cache(None)
def eye_layers():
    """Disjoint plan regions; the black line takes every gap too narrow for its neighbours."""
    white = printable(_curve("white"), STICKER_R)
    core = printable(white.buffer(-P.EYE_MIN) & _curve("black").buffer(LINE_OUT))
    inside = core.buffer(-P.EYE_MIN)
    glint, pupil = printable(_curve("glint") & inside), printable(_curve("pupil") & inside)
    iris = printable((_curve("iris") & inside) - glint.buffer(APART) - pupil.buffer(APART))
    sclera = printable((_curve("sclera") & inside) - iris - glint - pupil)
    black = printable(core - unary_union([iris, sclera, glint, pupil]), LINE_R)
    return dict(white=white - core, black=black, sclera=sclera, iris=iris, pupil=pupil, glint=glint, all=white)


def eye_rim(step=RIM_STEP):
    """Points round the inlay pocket on the pod face, for the corner note in the spec."""
    ring = eye_layers()["all"].exterior
    n = math.ceil(ring.length / step)
    return [(q.x, q.y, P.top_z(q.y, P.EYE_T)) for q in (ring.interpolate(i / n, normalized=True) for i in range(n))]


def _eye(name):
    return plan(eye_layers()[name], 0, BIG)


def pod(s):
    """One side of the lids, beside the flipper, with the pocket of its eye. The left one is worked on as a mirror image."""
    half = lids() if s > 0 else bd.mirror(lids(), bd.Plane.YZ)
    p = round_inside((half & bx(P.IN_X, BIG, -BIG, BIG, -BIG, BIG)).solids()[0])
    p -= _eye("all") & side(lid_profile(-1, P.EYE_T), 0, BIG)
    return drill(p if s > 0 else bd.mirror(p, bd.Plane.YZ), "pod_r" if s > 0 else "pod_l")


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
    e = _eye(name) & side(lid_profile(0, P.EYE_T + P.EYE_BOND), 0, BIG)
    return e if s > 0 else bd.mirror(e, bd.Plane.YZ)


# ---- flipper ------------------------------------------------------------------------------------------------------------
HUB_SEGMENTS = 24


def _webs(path):
    """(y, z) section of the flipper's side webs: along its strip, and round the hinge."""
    y, z = P.HINGE_Y, P.HINGE_Z
    ahead = path.buffer(-P.FLIP_FLANGE, single_sided=True, join_style=2) & rect(P.KNEE_Y, 0, BIG, BIG)
    behind = Polygon([*((y + a, z + b) for a, b in P.WEB_REAR), *P.WEB_TOP, (y + P.WEB_LOW[0], z + P.WEB_LOW[1])])
    return clean(unary_union([ahead, Point(y, z).buffer(P.HUB_R, HUB_SEGMENTS), behind]) & Polygon(flipper_path()).convex_hull)


def flipper():
    path, x, y, z = LineString(flipper_path()), P.FLIP_HW, P.HINGE_Y, P.HINGE_Z
    skin = clean(path.buffer(-P.FLIP_T, single_sided=True, join_style=2))
    f = side(skin, -x, x) + pair(side(_webs(path), x - P.WEB_IN, x - P.WEB_OUT))
    f += rod_x(x - P.HUB_IN, y, z, P.HUB_R, P.HUB_L) + rod_x(P.WEB_OUT - x, y, z, P.PIN_HUB_R, P.PIN_HUB_L)
    half = P.HORN_HALF + P.HORN_PLAY
    f -= bx(x - P.HORN_SEAT, BIG, y - half, y + half, z - half, z + half)
    f -= rod_x(-x - P.OPEN, y, z, P.PIN_R + P.PIN_PLAY, P.PIN_HOLE)         # blind: the pin cannot walk inward
    top = P.HEIGHT + P.FLIP_PROUD
    fall = (top - P.FLIP_FRONT_Z) / (P.FLIP_FRONT_Y - P.KNEE_Y)
    for at in P.SEAM_Y:
        f -= bx(-BIG, BIG, at - P.SEAM_HALF, at + P.SEAM_HALF, top - (at - P.KNEE_Y) * fall - P.SEAM_DEEP, BIG)
    return f


def servo_horn():
    x0, x1, r = P.FLIP_HW - P.HORN_SEAT + P.HORN_LAP, P.FLIP_HW - P.WEB_OUT, P.HORN_HALF
    face = P.LIFT.at(*P.SERVO_AT)[""].lo[0]
    return (bx(x0, x1, P.HINGE_Y - r, P.HINGE_Y + r, P.HINGE_Z - r, P.HINGE_Z + r)
            + rod_x(x1 - P.HORN_LAP, P.HINGE_Y, P.HINGE_Z, P.HORN_R, face - x1 + P.HORN_LAP))


def hinge_pin():
    return rod_x(-P.BULK_X - P.PIN_BOSS, P.HINGE_Y, P.HINGE_Z, P.PIN_R, P.PIN_L)


# ---- polycarbonate ----------------------------------------------------------------------------------------------------
def scoop():
    c, s, t = math.cos(P.RAMP), math.sin(P.RAMP), P.PC_T
    y0 = P.FOOT_Y + P.SCOOP_GAP + t * s              # clears the pods and side plates
    a = (y0, P.ramp_z(y0))
    ln = (P.LENGTH - t * s - y0) / c
    b = (y0 + ln * c, a[1] - ln * s)
    poly = Polygon([a, b, (b[0] - t * s, b[1] - t * c), (a[0] - t * s, a[1] - t * c)])
    return drill(side(poly, -P.HW_FRONT, P.HW_FRONT), "scoop")


def side_plate(s):
    """One bent sheet: straight beside the wheel bay, folded inward along the taper, folded back beside the scoop."""
    line = [(P.TUB_R, 0), (P.TUB_R, P.KNEE_Y), (P.TUB_F, P.FOOT_Y), (P.TUB_F, P.LENGTH - P.SIDE_END)]
    outer = sorted(LineString(line).parallel_offset(P.PC_T, "right", join_style=2).coords, key=lambda q: q[1])
    r, r_out = P.BEND_R, P.BEND_R + P.PC_T
    with bd.BuildSketch() as sk:
        with bd.BuildLine() as bl:
            bd.Polyline(*line, *reversed(outer), close=True)
            for q, rad in ((line[1], r), (outer[1], r_out), (line[2], r_out), (outer[2], r)):
                bd.fillet(min(bl.vertices(), key=lambda t: (t.X - q[0]) ** 2 + (t.Y - q[1]) ** 2), rad)  # noqa: B023
        bd.make_face()
    k, top, far = P.PLATE_GAP, P.HEIGHT - P.PLATE_GAP, P.FOOT_Y + P.ROOM_AHEAD
    toe = P.FOOT_Y + (P.ramp_z(P.FOOT_Y, P.PC_T + k) - P.FLOOR_Z) / math.tan(P.RAMP)
    y, z = P.WELL_Y + P.OPEN, P.WELL_Z + P.OPEN
    prof = Polygon([(0, z), (y, z), (y, P.FLOOR_Z), (toe, P.FLOOR_Z), (0, P.FLOOR_Z + toe * math.tan(P.RAMP))])
    slope = Polygon([(0, 0), (far, 0), (far, P.top_z(far, k)), (P.KNEE_Y, top), (0, top)])
    p = bd.extrude(sk.sketch, P.HEIGHT) & side(prof & slope, 0, BIG)
    return drill(p if s > 0 else bd.mirror(p, bd.Plane.YZ), "side_r" if s > 0 else "side_l")


def battery_bar():
    x, y = P.BAT_BOSS_X + P.BAR_END, P.BAR_W / 2
    return drill(bx(-x, x, P.BAR_Y - y, P.BAR_Y + y, P.BAT_TOP, P.BAT_TOP + P.PC_T), "battery_bar")


def esc_bar():
    x, y = P.BAR_W / 2, P.ESC_BOSS_Y + P.ESC_BAR_END
    return drill(bx(P.ESC_X - x, P.ESC_X + x, P.ESC_Y - y, P.ESC_Y + y, P.ESC_TOP, P.ESC_TOP + P.PC_T), "esc_bar")


# ---- wheels -------------------------------------------------------------------------------------------------------------
def tyre(s):
    x = P.WHEEL_X if s > 0 else -P.WHEEL_X - P.WHEEL_W
    return rod_x(x, P.WHEEL_Y, P.WHEEL_R, P.WHEEL_R, P.WHEEL_W) - rod_x(x - 1, P.WHEEL_Y, P.WHEEL_R, P.RIM_R - P.TYRE_PRESS, BIG)


def hub(s):
    x, y, z = P.WHEEL_X, P.WHEEL_Y, P.WHEEL_R
    h = rod_x(x - P.HUB_BACK, y, z, P.RIM_R, P.WHEEL_W + P.HUB_BACK) + rod_x(x, y, z, P.CAP_R, P.WHEEL_W + P.CAP_OUT)
    h -= P.MOT.d_bore(x - P.OPEN, P.MOTOR_X + P.MOT.tip + P.BORE_SPARE, y, z, P.BORE_EASE)
    for dy in P.MOTOR_SCREWS:                         # driver holes for the motor screws
        h -= rod_x(x - P.OPEN, y + dy, z, P.DRIVER_R, BIG)
    return h if s > 0 else bd.mirror(h, bd.Plane.YZ)


PARTS = {"tub": tub, "flipper": flipper, "servo_horn": servo_horn, "hinge_pin": hinge_pin, "scoop": scoop,
         "battery_bar": battery_bar, "esc_bar": esc_bar}
for _s, _n in SIDES:
    PARTS |= {f"pod_{_n}": lambda s=_s: pod(s), f"side_{_n}": lambda s=_s: side_plate(s),
              f"tyre_{_n}": lambda s=_s: tyre(s), f"hub_{_n}": lambda s=_s: hub(s)}
    for _e in EYE:
        PARTS[f"eye_{_e}_{_n}"] = lambda s=_s, e=_e: eye(s, e)


def build(part):
    return place(PARTS[part]())
