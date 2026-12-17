"""build123d part builders for Steve (Stewie)."""
import math
from build123d import (
    Align,
    Axis,
    Box,
    Cone,
    BuildLine,
    BuildSketch,
    Cylinder,
    Line,
    Locations,
    Mode,
    Plane,
    Polygon,
    Spline,
    ThreePointArc,
    extrude,
    make_face,
)
from . import params as P


def build_tub():
    """Main dark-green 3D-printed chassis tub with smooth curved top arch and curved front slope."""
    half_w = P.TUB_W / 2.0
    # Smoothly curved top profile in YZ plane (matching Steve's arched green shell)
    curve_pts = [
        (P.TUB_REAR_Y, P.TUB_TOP_Z - 3.0),
        (-22.0, P.TUB_TOP_Z - 0.3),
        (-4.0, P.TUB_TOP_Z),
        (14.0, P.TUB_TOP_Z - 2.2),
        (26.0, P.TUB_TOP_Z - 9.0),
        (P.TUB_FRONT_Y, 8.0),
    ]
    with BuildSketch(Plane.YZ) as sk:
        with BuildLine():
            Line((P.TUB_REAR_Y, P.GROUND_CLEARANCE), (P.TUB_FRONT_Y, P.GROUND_CLEARANCE))
            Line((P.TUB_FRONT_Y, P.GROUND_CLEARANCE), (P.TUB_FRONT_Y, 8.0))
            Spline(*reversed(curve_pts))
            Line((P.TUB_REAR_Y, P.TUB_TOP_Z - 3.0), (P.TUB_REAR_Y, P.GROUND_CLEARANCE))
        make_face()
    outer = extrude(sk.sketch, amount=half_w, both=True)
    tub = outer

    # Central flipper slot (open to the floor top and the deck)
    slot_len = (P.TUB_FRONT_Y + 2.0) - P.SLOT_REAR_Y
    slot_yc = (P.SLOT_REAR_Y + P.TUB_FRONT_Y + 2.0) / 2.0
    tub = tub - Box(P.SLOT_W, slot_len, 40.0).translate((0.0, slot_yc, P.FLOOR_TOP + 20.0))

    # Left & right bays, open at the top under the bolted lids
    bay_w = P.BAY_OUT_X - P.BAY_IN_X
    bay_len = P.BAY_FRONT_Y - P.BAY_REAR_Y
    bay_yc = (P.BAY_FRONT_Y + P.BAY_REAR_Y) / 2.0
    for s in (-1.0, 1.0):
        bx = s * (P.BAY_IN_X + bay_w / 2.0)
        tub = tub - Box(bay_w, bay_len, 40.0).translate((bx, bay_yc, P.FLOOR_TOP + 20.0))

    # Internal features, clipped to the outer shell
    feats = None

    def add(f):
        nonlocal feats
        feats = f if feats is None else feats + f

    for s in (-1.0, 1.0):
        # lid screw pillars (heat-set inserts), fused to the side and end walls
        for py in P.PILLAR_YS:
            add(Cylinder(radius=P.PILLAR_R if py < 0 else P.PILLAR_R - 0.25, height=40.0).translate((s * P.PILLAR_X, py, P.FLOOR_TOP + 20.0)))
        # N10 gearbox cradle against the side wall
        gx0 = P.MOTOR_X + P.MOTOR_BODY_L / 2.0 - 9.1 - 0.25
        cw = P.BAY_OUT_X - gx0
        add(Box(cw, 12.5, P.AXLE_Z + 6.0 - P.FLOOR_TOP).translate(
            (s * (gx0 + cw / 2.0), P.WHEEL_Y, (P.FLOOR_TOP + P.AXLE_Z + 6.0) / 2.0)))
        # end stop under the motor can (keeps the gearmotor from sliding inboard; terminals stay clear above)
        se = P.MOTOR_X - P.MOTOR_BODY_L / 2.0 - 0.25
        add(Box(se - P.BAY_IN_X + 0.5, 6.0, P.AXLE_Z - 3.0 - P.FLOOR_TOP).translate(
            (s * (P.BAY_IN_X - 0.5 + (se - P.BAY_IN_X + 0.5) / 2.0), P.WHEEL_Y, (P.FLOOR_TOP + P.AXLE_Z - 3.0) / 2.0)))
    # servo ear posts on the right slot wall
    for ey in (P.SERVO_Y - 13.75, P.SERVO_Y + 13.75):
        add(Box(3.5, 3.0, P.SERVO_Z + 6.0 - P.FLOOR_TOP).translate(
            (-(P.BAY_IN_X + 1.75 - 0.25), ey, (P.FLOOR_TOP + P.SERVO_Z + 6.0) / 2.0)))
    tub = tub + (feats & outer)

    # hollow the solid nose pods under the front deck (closed cavity, 2.2 mm skin)
    for s in (-1.0, 1.0):
        cav = Box(P.BAY_OUT_X - P.BAY_IN_X, P.TUB_FRONT_Y - 2.2 - (P.BAY_FRONT_Y + 2.0), 30.0).translate(
            (s * (P.BAY_IN_X + P.BAY_OUT_X) / 2.0, (P.TUB_FRONT_Y - 2.2 + P.BAY_FRONT_Y + 2.0) / 2.0, P.FLOOR_TOP + 15.0))
        prof = extrude(_profile_face(), amount=40.0, both=True).translate((0, -2.2, -2.2))
        tub = tub - (cav & prof)

    # Wheel-guard standoffs outside the tyre (>= 1 mm clear of the tread)
    boss_r = 2.75
    boss_len = P.GUARD_X - half_w + 0.25
    boss_xc = half_w - 0.25 + boss_len / 2.0
    for s in (-1.0, 1.0):
        for dz in (-10.0, 10.0):
            tub = tub + (Cylinder(radius=boss_r, height=boss_len).rotate(Axis.Y, 90)
                         .translate((s * boss_xc, P.WHEEL_Y - 15.0, P.AXLE_Z + dz)))

    # gearbox pockets (0.25 mm per side), open at the top
    for s in (-1.0, 1.0):
        gx0 = P.MOTOR_X + P.MOTOR_BODY_L / 2.0 - 9.1 - 0.25
        gw = P.BAY_OUT_X - gx0 + 0.01
        tub = tub - Box(gw, 10.5, 20.0).translate((s * (gx0 + gw / 2.0), P.WHEEL_Y, P.AXLE_Z - 6.25 + 10.0))
    # hinge pin: 0.02 mm press fit in the slot walls
    tub = tub - (Cylinder(radius=P.HINGE_PIN_D / 2.0 - 0.025, height=P.TUB_W + 2.0)
                 .rotate(Axis.Y, 90).translate((0.0, P.HINGE_Y, P.HINGE_Z)))
    # motor shaft bores through the side walls
    tub = tub - (Cylinder(radius=1.8, height=P.TUB_W + 2.0).rotate(Axis.Y, 90)
                 .translate((0.0, P.WHEEL_Y, P.AXLE_Z)))
    # servo output spline through the right slot wall
    tub = tub - (Cylinder(radius=3.4, height=4.0).rotate(Axis.Y, 90)
                 .translate((-(P.SLOT_W / 2.0 + P.WALL_T / 2.0), P.HORN_Y, P.HORN_Z)))
    # switch lever slot through the floor (3 mm lever travel)
    tub = tub - Box(6.5, 3.6, 5.0).translate((P.SWITCH_X + 1.75, P.SWITCH_Y, P.FLOOR_TOP - 2.0))
    # heat-set insert bores (3.5 mm insert) in the pillar tops
    for s in (-1.0, 1.0):
        for py in P.PILLAR_YS:
            tub = tub - Cylinder(radius=1.7, height=10.5).translate(
                (s * P.PILLAR_X, py, pillar_top(py) - 7.5 + 10.5 / 2.0))
    # M2 pilot holes (1.6 mm) for the self-tapping screws: guard standoffs, servo ears, switch flange
    for s in (-1.0, 1.0):
        for dz in (-10.0, 10.0):
            tub = tub - (Cylinder(radius=0.8, height=9.0).rotate(Axis.Y, 90)
                         .translate((s * (P.GUARD_X - 4.5), P.WHEEL_Y - 15.0, P.AXLE_Z + dz)))
    for ey in (P.SERVO_Y - 13.75, P.SERVO_Y + 13.75):
        tub = tub - (Cylinder(radius=0.8, height=5.6).rotate(Axis.Y, 90)
                     .translate((-(P.BAY_IN_X + 3.25 - 2.8), ey, P.SERVO_Z)))
    for dx in (-7.5, 7.5):
        tub = tub - Cylinder(radius=1.1, height=P.FLOOR_T + 0.2).translate(
            (P.SWITCH_X + dx, P.SWITCH_Y, P.FLOOR_TOP - P.FLOOR_T / 2.0))
        tub = tub - Cone(1.9, 0.99, 0.9, align=(Align.CENTER, Align.CENTER, Align.MIN)).translate(
            (P.SWITCH_X + dx, P.SWITCH_Y, P.GROUND_CLEARANCE - 0.001))
    # wire channel under the rear of the slot: left bay <-> right bay
    tub = tub - Box(2.0 * P.BAY_IN_X + 1.0, 2.0, 5.0).translate((0.0, P.BAY_REAR_Y + 1.0, P.FLOOR_TOP + 2.5))
    return tub


def pillar_top(y):
    """Z of the deck surface at a given Y (where the lid seats), measured from the profile."""
    return _pillar_top_cached(round(y, 3))


_PT = {}


def _pillar_top_cached(y):
    if y not in _PT:
        prof = _profile_solid()
        probe = Box(0.2, 0.2, 60.0).translate((0.0, y, 30.0))
        _PT[y] = (prof & probe).bounding_box().max.Z
    return _PT[y]


def _profile_face():
    curve_pts = [
        (P.TUB_REAR_Y, P.TUB_TOP_Z - 3.0),
        (-22.0, P.TUB_TOP_Z - 0.3),
        (-4.0, P.TUB_TOP_Z),
        (14.0, P.TUB_TOP_Z - 2.2),
        (26.0, P.TUB_TOP_Z - 9.0),
        (P.TUB_FRONT_Y, 8.0),
    ]
    with BuildSketch(Plane.YZ) as sk:
        with BuildLine():
            Line((P.TUB_REAR_Y, P.GROUND_CLEARANCE), (P.TUB_FRONT_Y, P.GROUND_CLEARANCE))
            Line((P.TUB_FRONT_Y, P.GROUND_CLEARANCE), (P.TUB_FRONT_Y, 8.0))
            Spline(*reversed(curve_pts))
            Line((P.TUB_REAR_Y, P.TUB_TOP_Z - 3.0), (P.TUB_REAR_Y, P.GROUND_CLEARANCE))
        make_face()
    return sk.sketch


def _profile_solid():
    return extrude(_profile_face(), amount=1.0, both=True)


def build_lid(side: int = 1):
    """Curved dark-green top deck lid (+1 = left/+X, -1 = right/-X) following the chassis arch with 2 screws."""
    lid_w = (P.TUB_W / 2.0) - (P.SLOT_W / 2.0) - 0.5
    lid_yc = (P.TUB_REAR_Y + P.TUB_DECK_END_Y) / 2.0
    lid_zc = P.LID_Z + P.LID_T / 2.0
    pts_bot = [
        (P.TUB_REAR_Y - lid_yc, P.TUB_TOP_Z - 3.0 - lid_zc),
        (-22.0 - lid_yc, P.TUB_TOP_Z - 0.3 - lid_zc),
        (-4.0 - lid_yc, P.TUB_TOP_Z - lid_zc),
        (14.0 - lid_yc, P.TUB_TOP_Z - 2.2 - lid_zc),
        (P.TUB_DECK_END_Y - lid_yc, P.TUB_TOP_Z - 5.2 - lid_zc),
    ]
    pts_top = [(y, z + P.LID_T) for (y, z) in pts_bot]
    with BuildSketch(Plane.YZ) as sk:
        with BuildLine():
            Line(pts_bot[0], pts_top[0])
            Spline(*pts_top)
            Line(pts_top[-1], pts_bot[-1])
            Spline(*reversed(pts_bot))
        make_face()
    lid = extrude(sk.sketch, amount=lid_w / 2.0, both=True)
    # 2.2 mm clearance holes over the pillar inserts (real M2 button-head screws in `fasteners`)
    lid_xc = (P.SLOT_W / 2.0 + P.TUB_W / 2.0) / 2.0
    for py in P.PILLAR_YS:
        lid = lid - Cylinder(radius=1.1, height=20.0).translate((side * (P.PILLAR_X - lid_xc), py - lid_yc, 0.0))
    return lid


def build_guard():
    """Outboard wheel guard plate in local YZ-aligned frame (curved front edge, flat rear edge)."""
    hw = P.GUARD_L / 2.0
    hh = P.GUARD_H / 2.0
    pts_curve = [
        (-hw + 3.0, hh),
        (2.0, hh),
        (hw - 2.0, hh - 5.0),
        (hw, 0.0),
        (hw - 3.0, -hh + 5.0),
        (0.0, -hh),
        (-hw + 3.0, -hh),
    ]
    with BuildSketch(Plane.YZ) as sk:
        with BuildLine():
            Spline(*pts_curve)
            Line((-hw + 3.0, -hh), (-hw, -hh))
            Line((-hw, -hh), (-hw, hh))
            Line((-hw, hh), (-hw + 3.0, hh))
        make_face()
    plate = extrude(sk.sketch, amount=P.GUARD_T / 2.0, both=True)
    for dz in (-10.0, 10.0):   # M2 clearance holes over the two rear standoffs
        plate = plate - Cylinder(radius=1.1, height=4.0).rotate(Axis.Y, 90).translate((0.0, -15.0, dz))
    return plate


def build_wheel():
    """Ø28 x 8 mm wheel with circumferential tread grooves, axis along X."""
    r = P.WHEEL_D / 2.0
    w = P.WHEEL_W
    wheel = Cylinder(radius=r, height=w).rotate(Axis.Y, 90)
    for dx in (-2.2, 0.0, 2.2):
        groove_outer = Cylinder(radius=r + 0.5, height=0.8).rotate(Axis.Y, 90).translate((dx, 0, 0))
        groove_inner = Cylinder(radius=r - 0.8, height=1.0).rotate(Axis.Y, 90).translate((dx, 0, 0))
        wheel = wheel - (groove_outer - groove_inner)
    # 3 mm D-bore for the N10 D-shaft (flat 1.0 mm from the axis carries the torque)
    bore = Cylinder(radius=1.5, height=w + 2.0).rotate(Axis.Y, 90) - Box(w + 4.0, 3.2, 2.0).translate((0, 0, 2.0))
    wheel = wheel - bore
    return wheel


def build_flipper():
    return _finish_arm(_arm_blank())


def _arm_blank():
    """Black 3D-printed central flipper arm in local frame (hinge at origin (0,0,0))."""
    top_pts = [
        (-3.0, 3.0),
        (12.0, 7.2),
        (30.0, 7.5),
        (46.0, 3.5),
        (54.0, -1.8),
        (65.0, -6.5),
    ]
    bot_pts = [
        (65.0, -11.0),
        (50.0, -4.5),
        (26.0, 1.0),
        (-3.0, -3.5),
    ]
    with BuildSketch(Plane.YZ) as sk:
        with BuildLine():
            Spline(*top_pts)
            Line(top_pts[-1], bot_pts[0])
            Spline(*bot_pts)
            Line(bot_pts[-1], top_pts[0])
        make_face()
    arm = extrude(sk.sketch, amount=P.ARM_W / 2.0, both=True)
    bore = Cylinder(radius=P.HINGE_PIN_D / 2.0 + 0.1, height=P.ARM_W + 2.0).rotate(Axis.Y, 90)
    return arm - bore


def _finish_arm(arm):
    # side lug the servo horn pushes up on (0.5 mm above the horn at rest)
    lug_z0 = (P.HORN_Z + 1.5 + 0.5) - P.HINGE_Z
    lug = Box(2.4, 4.0, -3.0 - lug_z0).translate(
        (-(P.ARM_W / 2.0 + 1.2 - 0.5), P.HORN_Y + 10.0 - P.HINGE_Y, (lug_z0 - 3.0) / 2.0))
    arm = arm + lug
    zb = scoop_seat_local()
    for bx, by in P.SCOOP_BOLTS:   # bosses up to the scoop flange, heat-set insert bores in them
        ly = by - P.HINGE_Y
        za = _arm_top_local(arm, bx, ly) - 1.0
        arm = arm + Cylinder(radius=2.6, height=zb - za, align=(Align.CENTER, Align.CENTER, Align.MIN)).translate((bx, ly, za))
        arm = arm - Cylinder(radius=1.7, height=4.5).translate((bx, ly, zb - 2.25 + 0.01))
    return arm


def scoop_seat_local():
    """Underside of the scoop's flat flange, in the flipper-hinge frame."""
    return P.SCOOP_TOP_Z - P.HINGE_Z - P.SCOOP_T


def _arm_top_local(arm, x, ly):
    return (arm & Box(0.3, 0.3, 200.0).translate((x, ly, 0.0))).bounding_box().max.Z


def arm_top(y_world, x=0.0):
    """World Z of the arm's top surface (rest pose) at a world Y, before the insert bores."""
    return _arm_top_local(_arm_blank(), x, y_world - P.HINGE_Y) + P.HINGE_Z


def build_scoop():
    """Bent aluminium scoop (flat top flange, one 45 deg bend, sloped blade), in the flipper-hinge local frame.

    Made from one flat blank: a trapezoid cut, then a single bend with an inside radius above 1 x thickness.
    """
    t = P.SCOOP_T
    y0 = P.SCOOP_TOP_Y - P.HINGE_Y
    z0 = P.SCOOP_TOP_Z - P.HINGE_Z
    z_tip = P.SCOOP_TIP_Z - P.HINGE_Z
    flat = 10.0
    r_in = 2.5                      # inside bend radius (lower face)
    ro = r_in + t
    a2 = math.radians(45.0)
    p0 = (y0, z0)
    p1 = (y0 + flat, z0)
    c = (p1[0], p1[1] - ro)         # bend centre below the sheet
    p2 = (c[0] + ro * math.sin(a2), c[1] + ro * math.cos(a2))
    pm = (c[0] + ro * math.sin(a2 / 2), c[1] + ro * math.cos(a2 / 2))
    d2 = (math.cos(a2), -math.sin(a2))
    n2 = (-math.sin(a2), -math.cos(a2))
    l2 = (p2[1] - z_tip) / math.sin(a2)
    p3 = (p2[0] + d2[0] * l2, p2[1] + d2[1] * l2)
    q0 = (p0[0], p0[1] - t)
    q1 = (p1[0], p1[1] - t)
    q2 = (c[0] + r_in * math.sin(a2), c[1] + r_in * math.cos(a2))
    qm = (c[0] + r_in * math.sin(a2 / 2), c[1] + r_in * math.cos(a2 / 2))
    q3 = (p3[0] + n2[0] * t, p3[1] + n2[1] * t)
    with BuildSketch(Plane.YZ) as sk_yz:
        with BuildLine():
            Line(p0, p1)
            ThreePointArc(p1, pm, p2)
            Line(p2, p3)
            Line(p3, q3)
            Line(q3, q2)
            ThreePointArc(q2, qm, q1)
            Line(q1, q0)
            Line(q0, p0)
        make_face()
    raw_sheet = extrude(sk_yz.sketch, amount=P.SCOOP_BOT_W / 2.0, both=True)

    # Trapezoidal blank: narrow at the flange, wide at the lip
    hw_bot = P.SCOOP_BOT_W / 2.0
    hw_top = P.SCOOP_TOP_W / 2.0
    for s in (-1.0, 1.0):
        cut_pts = [
            (s * hw_top, y0 - 5.0),
            (s * (hw_bot + 15.0), y0 - 5.0),
            (s * (hw_bot + 15.0), p3[0] + 5.0),
            (s * hw_bot, p3[0] + 5.0),
        ]
        with BuildSketch(Plane.XY) as sk_cut:
            Polygon(*cut_pts, align=None)
        cutter = extrude(sk_cut.sketch, amount=40.0, both=True)
        raw_sheet = raw_sheet - cutter

    # 2 x M2 clearance holes in the flat flange (the real bolts are in `fasteners`)
    for bx, by in P.SCOOP_BOLTS:
        raw_sheet = raw_sheet - Cylinder(radius=1.1, height=40.0).translate((bx, by - P.HINGE_Y, 0.0))
    return raw_sheet


def build_hinge_pin():
    """Steel hinge pin along X."""
    return Cylinder(radius=P.HINGE_PIN_D / 2.0, height=P.SLOT_W + 2.0 * P.WALL_T).rotate(Axis.Y, 90)


def build_horn():
    """Printed servo horn."""
    hub = Cylinder(radius=3.0, height=1.5).rotate(Axis.Y, 90)
    return hub + Box(1.5, 12.0, 3.0).translate((0.0, 6.0, 0.0))
