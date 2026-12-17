"""build123d part builders for AntiC. World frame (X right, Y forward, Z up) unless a docstring says otherwise."""
import math

from build123d import Align, Axis, Box, BuildLine, BuildSketch, Cylinder, Line, Plane, Polyline, extrude, make_face

from . import params as P

MIN = (Align.CENTER, Align.CENTER, Align.MIN)


def _side_profile():
    """YZ outline of the side walls: tall rear box, hinge cheek, then down under the sloped plate to the low nose."""
    gap = P.SIDE_GAP
    pts = [
        (P.REAR_Y, P.GROUND_CLEARANCE),
        (P.FRONT_Y, P.GROUND_CLEARANCE),
        (P.FRONT_Y, P.plate_under_z(P.FRONT_Y) - gap),
        (P.HINGE_Y + 5.0, P.plate_under_z(P.HINGE_Y + 5.0) - gap),
        (P.HINGE_Y + 5.0, P.HINGE_Z + 4.5),
        (P.HINGE_Y - 5.0, P.HINGE_Z + 4.5),
        (P.HINGE_Y - 8.0, P.BOX_TOP_Z),
        (P.REAR_Y, P.BOX_TOP_Z),
    ]
    with BuildSketch(Plane.YZ) as sk:
        with BuildLine():
            Polyline(*pts, close=True)
        make_face()
    return sk.sketch


def build_tub():
    """Printed nylon tub: floor, side walls (hinge cheeks), low rear/front walls, tank saddles, motor cradles, ram cheeks."""
    outer = extrude(_side_profile(), amount=P.OUT_X, both=True)
    tub = outer - Box(2 * P.IN_X, P.IN_FRONT_Y - P.IN_REAR_Y, 80.0, align=MIN).translate(
        (0, (P.IN_FRONT_Y + P.IN_REAR_Y) / 2.0, P.FLOOR_TOP))
    feats = []
    for sx in P.SADDLE_XS:   # CO2 tank saddles
        sad = Box(4.0, P.SADDLE_L, P.TANK_Z - P.FLOOR_TOP, align=MIN).translate((sx, P.TANK_Y, P.FLOOR_TOP))
        sad = sad - Cylinder(8.25 + 0.25, 10.0).rotate(Axis.Y, 90).translate((sx, P.TANK_Y, P.TANK_Z))
        feats.append(sad)
    for s in (-1.0, 1.0):
        # N10 gearbox cradle against the side wall + end stop under the can
        gx0 = P.MOTOR_X + P.MOTOR_BODY_L / 2.0 - 9.1 - 0.25
        cw = P.IN_X - gx0
        cr = Box(cw, 12.5, P.AXLE_Z + 6.0 - P.FLOOR_TOP, align=MIN).translate((s * (gx0 + cw / 2.0), P.AXLE_Y, P.FLOOR_TOP))
        cr = cr - Box(cw + 0.02, 10.5, 20.0, align=MIN).translate((s * (gx0 + cw / 2.0), P.AXLE_Y, P.AXLE_Z - 6.25))
        feats.append(cr)
        se = P.MOTOR_X - P.MOTOR_BODY_L / 2.0 - 0.25
        feats.append(Box(3.0, 6.0, P.AXLE_Z - 3.0 - P.FLOOR_TOP, align=MIN).translate((s * (se - 1.5), P.AXLE_Y, P.FLOOR_TOP)))
        # ram clevis cheeks
        feats.append(Box(2.0, 6.0, 3.3, align=MIN).translate((s * 4.25, P.RAM_Y, P.FLOOR_TOP)))
    for f in feats:
        tub = tub + f
    # bores: hinge pin (0.05 mm press in the walls), motor shafts, regulator through the right wall, clevis pin
    tub = tub - Cylinder(P.HINGE_PIN_D / 2.0 - 0.025, 2 * P.OUT_X + 2).rotate(Axis.Y, 90).translate((0, P.HINGE_Y, P.HINGE_Z))
    tub = tub - Cylinder(1.8, 2 * P.OUT_X + 2).rotate(Axis.Y, 90).translate((0, P.AXLE_Y, P.AXLE_Z))
    tub = tub - Cylinder(7.25, 6.0).rotate(Axis.Y, 90).translate((P.IN_X, P.TANK_Y, P.TANK_Z))
    tub = tub - Cylinder(1.0, 14.0).rotate(Axis.Y, 90).translate((0, P.RAM_Y, P.FLOOR_TOP + 0.5 + 1.5))
    # switch lever slot + csk holes for its two screws
    tub = tub - Box(6.5, 3.6, 5.0).translate((P.SWITCH_X + 1.75, P.SWITCH_Y, P.FLOOR_TOP - 2.0))
    from build123d import Cone
    for dx in (-7.5, 7.5):
        tub = tub - Cylinder(1.1, P.FLOOR_T + 0.4).translate((P.SWITCH_X + dx, P.SWITCH_Y, P.FLOOR_TOP - P.FLOOR_T / 2.0))
        tub = tub - Cone(1.9, 0.99, 0.9, align=MIN).translate((P.SWITCH_X + dx, P.SWITCH_Y, P.GROUND_CLEARANCE - 0.001))
    # lightening windows in the floor between the parts (kept >= 3 mm from every seat)
    for (x0, x1, y0, y1) in ((-26.0, 26.0, 37.0, 47.0), (-26.0, -12.0, -12.0, 0.0), (-23.0, -10.0, -33.0, -15.0), (10.0, 23.0, -40.0, -20.0)):
        tub = tub - Box(x1 - x0, y1 - y0, 6.0).translate(((x0 + x1) / 2, (y0 + y1) / 2, P.GROUND_CLEARANCE))
    return tub


def full_len():
    """Distance from the rear edge (over the pin) to the wedge tip along the plate underside."""
    return (P.TIP_Y - P.HINGE_Y) / math.cos(P.PLATE_ANG)


def build_plate():
    """Polycarbonate flipper plate, in the hinge frame (pin axis = X axis), rest pose. Stops 4 mm short of the tip strip."""
    a = P.PLATE_ANG
    L = full_len() - 4.0
    w0, w1 = P.PLATE_REAR_HALF_W, P.PLATE_HALF_W
    with BuildSketch(Plane.XY) as sk:
        with BuildLine():
            Polyline((-w0, 0), (w0, 0), (w1, 0.45 * L), (w1, L), (-w1, L), (-w1, 0.45 * L), close=True)
        make_face()
    plate = extrude(sk.sketch, amount=P.PLATE_T)
    plate = plate.rotate(Axis.X, -math.degrees(a)).translate((0, 0, P.KNUCKLE_R))
    for x, d in _plate_holes():
        plate = plate - Cylinder(1.1, 20.0).rotate(Axis.X, -math.degrees(a)).translate(_on_plate(x, d, 0.0))
    return plate


def _on_plate(x, d, h):
    """Hinge-frame point at distance d along the plate underside from the rear edge, h above the underside."""
    a = P.PLATE_ANG
    return (x, d * math.cos(a) + h * math.sin(a), P.KNUCKLE_R - d * math.sin(a) + h * math.cos(a))


def _plate_holes():
    """(x, distance along the plate) of the screws: 2 into the knuckle bar, 2 through the tip strip."""
    return [(-15.0, 5.5), (15.0, 5.5), (-20.0, full_len() - 9.0), (20.0, full_len() - 9.0)]


def build_knuckle():
    """Printed nylon hinge bar under the plate's rear edge, round the pin (hinge frame)."""
    bar = Cylinder(P.KNUCKLE_R, 2 * P.PLATE_REAR_HALF_W).rotate(Axis.Y, 90)
    pad = Box(2 * P.PLATE_REAR_HALF_W, 9.0, 5.0, align=(Align.CENTER, Align.MIN, Align.MIN)).translate((0, 0, 0))
    bar = bar + pad.rotate(Axis.X, -math.degrees(P.PLATE_ANG)).translate((0, 0, 0))
    # trim anything above the plate underside
    cut = Box(2 * P.PLATE_HALF_W + 2, 40.0, 20.0, align=(Align.CENTER, Align.MIN, Align.MIN))
    cut = cut.rotate(Axis.X, -math.degrees(P.PLATE_ANG)).translate((0, -10.0 * math.cos(P.PLATE_ANG), P.KNUCKLE_R + 10.0 * math.sin(P.PLATE_ANG)))
    bar = bar - cut
    bar = bar - Cylinder(P.HINGE_PIN_D / 2.0 + 0.1, 2 * P.PLATE_REAR_HALF_W + 2).rotate(Axis.Y, 90)
    for x, d in _plate_holes()[:2]:   # heat-set insert bores (3.4) for the plate screws
        bar = bar - Cylinder(1.7, 4.5, align=(Align.CENTER, Align.CENTER, Align.MAX)).rotate(
            Axis.X, -math.degrees(P.PLATE_ANG)).translate(_on_plate(x, d, 0.01))
    return bar


def build_tip():
    """1 mm pink-anodised aluminium tip strip under the plate's front edge (hinge frame); 4 mm stands proud as the lip."""
    a = P.PLATE_ANG
    tip = Box(2 * P.PLATE_HALF_W, P.TIP_LEN, P.TIP_T, align=(Align.CENTER, Align.MIN, Align.MAX))
    tip = tip.translate((0, full_len() - P.TIP_LEN, 0)).rotate(Axis.X, -math.degrees(a)).translate((0, 0, P.KNUCKLE_R))
    for x, d in _plate_holes()[2:]:
        tip = tip - Cylinder(1.1, 20.0).rotate(Axis.X, -math.degrees(a)).translate(_on_plate(x, d, 0.0))
    return tip


def build_pin():
    return Cylinder(P.HINGE_PIN_D / 2.0, 2 * P.OUT_X).rotate(Axis.Y, 90)


def build_wheel():
    """25 x 8 TPU wheel with a 3 mm D-bore for the N10 shaft, axis along X."""
    r = P.WHEEL_D / 2.0
    w = P.WHEEL_W
    wheel = Cylinder(r, w).rotate(Axis.Y, 90)
    for k in range(6):   # lightening pockets in the hub web
        ang = math.radians(60 * k)
        wheel = wheel - Cylinder(3.0, w - 3.0).rotate(Axis.Y, 90).translate((0, 6.5 * math.cos(ang), 6.5 * math.sin(ang)))
    bore = Cylinder(1.5, w + 2.0).rotate(Axis.Y, 90) - Box(w + 4.0, 3.2, 2.0).translate((0, 0, 2.0))
    return wheel - bore


