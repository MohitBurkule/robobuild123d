"""Parametric chassis: measured parts, outlines, fittings that give way, the fit check, and tubs that come out whole for many choices."""

from __future__ import annotations

from dataclasses import replace

import pytest

bd = pytest.importorskip("build123d")

from robot.cad.bay import Box3  # noqa: E402
from robot.cad.chassis import (  # noqa: E402
    Bracket, Chassis, ChassisUnfit, Clamp, Gearmotor, Intent, Lid, MotorFace, MotorSeat, Pack, Plan, Post, Press, Rails, Servo, ServoSeat, Shell, Side,
    Stop, Strap, Window,
)
from robot.cad.chassis import variant  # noqa: E402
from robot.cad.chassis.chassis import MIN_SKIN  # noqa: E402
from robot.cad.chassis.fittings import give_way, span  # noqa: E402
from robot.cad.chassis.plan import inset_ring  # noqa: E402

TABBED, PLAIN = "bbb_n10_1000rpm", "n10_2200rpm_6v"     # with solder tabs and a collar; without, and drawn on its side
SMALL, LONG, WITH_LEAD = "lipo_2s_180", "lipo_2s_180_turnabot", "palmpower_2s_180_45c"
BOARD, SERVO = "bbb_malenki_nano", "servo_cs07"
HALF, REAR, FRONT, WALL, FLOOR, SEAM = 40.0, -42.0, 38.0, 1.6, 5.0, 23.0
AXLES, WHEEL_R = (-25.0, 22.0), 16.0
INTENT = {"motor": TABBED, "battery": SMALL, "board": BOARD, "wheels": tuple((y, WHEEL_R) for y in AXLES), "rear": REAR, "front": FRONT}


def near(values):
    return pytest.approx(values, abs=1e-3)


# ------------------------------------------------------------------------------------------------ bought parts
def test_gearmotor_is_measured_from_its_solid():
    m = Gearmotor.of(TABBED)
    assert (m.face, m.tail, m.back, m.tip) == near((11.25, -11.25, -12.75, 20.25))
    assert (m.width, m.height, m.collar_r, m.shaft_r, m.flat, m.tab_gap) == near((12, 10, 2, 1.5, 1, 4.5))
    assert m.roll == 0 and m.spec_rot(1) == (0, 0, 0) and m.spec_rot(-1) == (0, 0, 180)


def test_upright_gearmotor_is_laid_down():
    m = Gearmotor.of(PLAIN)
    assert (m.width, m.height) == near((12, 10)) and m.back == m.tail
    assert m.spec_rot(1) == (-90, 0, 0) and m.spec_rot(-1) == (90, 0, 180)


def test_gearmotor_stands_on_its_narrow_side():
    m = Gearmotor.of(TABBED, upright=True)
    assert (m.width, m.height, m.tab_gap, m.tab_low) == near((10, 12, 0, -3.75)) and m.spec_rot(1) == (-90, 0, 0)
    plain = Gearmotor.of(PLAIN, upright=True)
    assert (plain.width, plain.height, plain.roll) == near((10, 12, 0)) and plain.tab_gap > 0 and plain.tab_low is None


@pytest.mark.parametrize("motor, flat_axis", [(TABBED, 2), (PLAIN, 1)])
def test_d_bore_turns_with_the_motor(motor, flat_axis):
    b = Gearmotor.of(motor).d_bore(0, 5, 0, 0).bounding_box()
    hi = tuple(b.max)
    assert hi[flat_axis] == near(1.0) and hi[3 - flat_axis] == near(1.5)


def test_pack_yaw_and_lead():
    assert Pack.of(LONG).size == near((36, 18, 11)) and Pack.of(LONG, 90).size == near((18, 36, 11))
    assert Pack.of(LONG).leads("battery", Pack.of(LONG).at(0, 0, 0)) == ()
    pack = Pack.of(WITH_LEAD, 90)
    (name, lead), = pack.leads("battery", pack.at(0, 0, 0))
    assert name == "battery lead" and lead.hi[0] == near(-pack.size[0] / 2) and lead.size[0] == near(30)


@pytest.mark.parametrize("rot, ear_x", [((90, 0, 90), 5.65), ((90, 0, -90), -8.15)])
def test_servo_is_measured_as_it_lies(rot, ear_x):
    s = Servo.of(SERVO, rot)
    assert s.body.size == near((22.7, 23, 12)) and s.long == 1
    assert [e.lo[0] for e in s.ears] == near([ear_x] * 2) and (s.ears[0].lo[1], s.ears[1].hi[1]) == near((-16, 16))


def test_servo_without_ears_is_refused():
    with pytest.raises(ValueError, match="no mounting ears"):
        Servo.of("servo_cs07_no_ears")


# ------------------------------------------------------------------------------------------------ outline
def test_tee_plan_is_offset_by_the_wall_everywhere():
    plan = Plan.tee(40, 25, -30, 0, 20, 2, 2, 1.2)
    outer, inner = (plan.sketch(d).bounding_box() for d in (0, WALL))
    assert (outer.max.X - inner.max.X, inner.min.Y - outer.min.Y, outer.max.Y - inner.max.Y) == near((WALL,) * 3)
    square = Plan(tuple((x, y, 0) for x, y, _ in plan.half))
    assert square.sketch().area == near(80 * 30 + 50 * 20)
    assert square.sketch(WALL).area == near((80 - 2 * WALL) * (30 - 2 * WALL) + (50 - 2 * WALL) * 20)


def test_bowed_rear_edge_is_offset_like_the_rest():
    square, bowed = (Plan(((34, -14, 0), (42, -5, 0), (28, 60, 0)), bow) for bow in (0, 3))
    exact = bd.Face(bowed.sketch().face().outer_wire().offset_2d(-WALL, kind=bd.Kind.INTERSECTION))
    assert bowed.sketch().bounding_box().min.Y == near(-17) and bowed.sketch(WALL).area == near(exact.area)
    assert bowed.reach(0, 0, 1, -1) == near(17) and bowed.reach(34, 0, 1, -1) == near(square.reach(34, 0, 1, -1))


def test_reach():
    plan = Plan.tee(40, 25, -30, 0, 20, 2, 2, 1.2)
    assert plan.half_width(-10) == near(40) and plan.half_width(10) == near(25)
    assert plan.reach(30, -10, 1, 1) == near(10) and plan.reach(10, -10, 1, 1) == near(30)
    with pytest.raises(ValueError):
        plan.half_width(50)


@pytest.mark.parametrize("inset, grown", [(5.0, True), (10.0, False)])
def test_post_grows_into_a_near_wall_only(inset, grown):
    x0, x1, y0, y1 = Post(HALF - inset, 0, 3).spans(Plan.rect(HALF, REAR, FRONT), WALL)
    assert (x0, y0, y1) == near((HALF - inset - 3, -3, 3))
    assert x1 == near(HALF if grown else HALF - inset + 3)


def test_post_beside_a_step_runs_on_to_its_corner():
    plan = Plan.tee(30, 40, REAR, -10, FRONT, 0, 0, 0)
    x0, x1, y0, y1 = Post(27, -10 + WALL - 3 - 0.5, 3).spans(plan, WALL)       # its front edge is 0.5 mm short of the wall behind the step
    assert (x0, x1, y1) == near((24, 30, -10 + WALL))


# ------------------------------------------------------------------------------------------------ fittings
def test_give_way_keeps_a_rib_and_drops_a_sliver():
    rib = span(0, 2, 0, 10, 0, 8)
    assert give_way([rib], [span(1.5, 9, -1, 11, 0, 5)], 1.0) == [span(0, 1.5, 0, 10, 0, 8)]
    assert give_way([rib], [span(0.5, 9, -1, 11, 0, 5)], 1.0) == []
    assert give_way([rib], [span(0.5, 9, -1, 11, 6, 9)], 1.0) == [span(0, 2, 0, 10, 0, 6)]     # it may stand below the part
    assert give_way([rib], [span(5, 9, 0, 9, 0, 5)], 1.0) == [rib]
    assert give_way([rib], [span(2 - 1e-9, 9, 0, 9, 0, 5)], 1.0) == [rib]                      # it only touches the part


def test_rails_round_the_corners_leave_the_middle_open():
    body = Box3((-10, -5, FLOOR), (10, 5, FLOOR + 8))
    blocks = Rails("pack", body, 1.2, 4, 0.2, lap=3).blocks(FLOOR)
    assert len(blocks) == 8 and all(b.hi[2] == near(FLOOR + 4) for b in blocks)
    assert min(max(abs(b.lo[0]), abs(b.hi[0])) for b in blocks) > 10 - 3
    assert all(min(abs(b.lo[0]), abs(b.hi[0])) >= 10 + 0.2 - 3 - 1e-9 for b in blocks)


def test_rails_can_close_round_a_part():
    body = Box3((-10, -5, FLOOR), (10, 5, FLOOR + 8))
    ring = bd.Part() + [b.solid() for b in Rails("pack", body, 1.2, 4, 0.2, lap="ring").blocks(FLOOR)]
    assert ring.volume == near((22.8 * 12.8 - 20.4 * 10.4) * 4.2) and len(ring.solids()) == 1


def test_rails_leave_out_a_side_and_share_each_pair_differently():
    body = Box3((-10, -5, FLOOR), (10, 5, FLOOR + 8))
    left, back, front = Rails("board", body, 1.2, 4, share=(0.2, 0.8), skip=("+x",)).blocks(FLOOR)
    assert left.size[1] == near(0.2 * 10) and left.hi[0] == near(-10)
    assert back.size[0] == front.size[0] == near(0.8 * 20)


@pytest.mark.parametrize("upright", [False, True])
def test_a_low_stop_stays_whole_under_the_solder_tabs(upright):
    m = Gearmotor.of(TABBED, upright=upright)
    seat = MotorSeat("m", m, 0, 0, WHEEL_R, ((-3, -1),), 1.2, 0.2, stop=Stop(-1, m.width / 2, 1.5, 1.6))
    stop = seat.stop.block(seat.body, FLOOR).solid()
    left = stop - seat.cuts(HALF, SEAM)
    assert left.volume == near(stop.volume)


def test_motor_seat_takes_its_own_grip_and_floor_clearance():
    m = Gearmotor.of(TABBED)
    blocks = MotorSeat("m", m, 0, 0, WHEEL_R, ((-3, -1),), 1.2, 0.25, slip=0.1, grip=8, under=0.9).blocks(FLOOR)
    seat = WHEEL_R - m.height / 2
    assert sorted({round(b.hi[2], 3) for b in blocks}) == near([seat - 0.9, seat + 8])


def test_cheeks_may_run_on_as_one_wall_past_the_saddles():
    m = Gearmotor.of(TABBED)
    blocks = MotorSeat("m", m, 0, 0, WHEEL_R, ((-3, -1), (4, 6)), 1.2, 0.25, walls=(-9, 11)).blocks(FLOOR)
    saddles, walls = blocks[:2], blocks[2:]
    assert [b.size[0] for b in saddles] == near([2, 2]) and len(walls) == 2
    assert all((b.lo[0], b.hi[0], b.size[1]) == near((-9, 11, 1.2)) for b in walls)


def test_tabbed_gearmotor_stands_on_its_narrow_side():
    m = Gearmotor.of(TABBED, upright=True)
    assert (m.width, m.height, m.tab_gap) == near((10, 12, 0)) and m.spec_rot(1) == (-90, 0, 0)
    assert Gearmotor.of(PLAIN, upright=True) == Gearmotor.of(PLAIN, lying=False)


def test_a_part_that_goes_in_from_beside_leaves_the_roof_over_it():
    body = Box3((-10, -5, FLOOR), (10, 5, FLOOR + 8))
    assert len(Rails("board", body, 1.2, 4).ways(SEAM)) == 1 and Rails("board", body, 1.2, 4, lifts=False).ways(SEAM) == []


SERVO_Z = 20.0


@pytest.mark.parametrize("rot", [(90, 0, 90), (90, 0, 0)])
@pytest.mark.parametrize("end", [0.0, 1.5])
def test_servo_seat_holds_the_ears_and_lets_the_servo_out(rot, end):
    seat = ServoSeat("servo", Servo.of(SERVO, rot), (0, 0, SERVO_Z), (2, 1.5), 9, 0.2, 0.3, end)
    blocks = seat.blocks(FLOOR)
    under = SERVO_Z - 6
    assert max(b.hi[2] for b in blocks) == near(under + 9)
    grown = [b.grown(0.2 - 1e-6) for b in seat.boxes().values()]
    assert all(min(min(h, k) - max(l, m) for l, h, m, k in zip(b.lo, b.hi, g.lo, g.hi)) <= 0 for b in blocks for g in grown)
    sills = [b for b in blocks if b.hi[2] == near(under - 0.3)]
    assert len(sills) == 2                                   # the servo stands off the floor: one under each ear
    long = seat.servo.long
    assert max(b.hi[long] for b in blocks) == near(16 + 0.2 + end)


def test_servo_seat_needs_its_ears_beside_the_servo():
    with pytest.raises(ValueError, match="stands on end"):
        ServoSeat("servo", Servo.of(SERVO, (0, 90, 0)), (0, 0, SERVO_Z), (2, 2), 9, 0.2, 0.2).blocks(FLOOR)


@pytest.mark.parametrize("gap", [0.25, 0.35])
@pytest.mark.parametrize("motor", [TABBED, PLAIN])
def test_stop_behind_a_motor_leaves_its_terminals_free(motor, gap):
    m = Gearmotor.of(motor)
    seat = MotorSeat("m", m, 0, 0, WHEEL_R, ((-3, -1),), 1.2, gap)
    block = Stop.behind(m, 1.2, 0.0, 0.1).block(seat.body, FLOOR)
    if m.back < m.tail:
        assert block.hi[1] < m.tab_gap / 2 and block.lo[1] > -m.tab_gap / 2
    else:
        assert block.hi[1] <= 0
    assert all((c & block.solid()) is None or not (c & block.solid()).solids() for c in seat.cuts(HALF, SEAM))


# ------------------------------------------------------------------------------------------------ whole chassis
def by_hand(battery=SMALL, motor=TABBED, half=HALF, battery_x=0.0, lid_drop=0.0) -> Chassis:
    m, pack, plan = Gearmotor.of(motor), Pack.of(battery), Plan.rect(half, REAR, FRONT, 2.0)
    x = MotorSeat.x_at_wall(m, half, WALL, 0.1)
    body = pack.at(battery_x, -1.5, FLOOR)
    posts = tuple(Post(s * (half - 5), y, 3, square=True) for s in (-1, 1) for y in (REAR + 5, FRONT - 5))
    lid_plan = Plan.rect(half, REAR + 3 * bool(lid_drop), FRONT - 3 * bool(lid_drop))
    return Chassis(Shell(plan, WALL, FLOOR - 1.4, FLOOR, SEAM + lid_drop, posts), Lid(lid_plan, SEAM, SEAM + 1.6, 0.1 if lid_drop else 0.0),
                   motors=tuple(MotorSeat(f"motor {y:g}", m, x, y, WHEEL_R, ((x - 5, x - 3), (x + 6, x + 8)), 1.5, 0.25, 0.1) for y in AXLES),
                   bays=(Rails("battery", body, 1.2, 5.0, 0.1),), presses=(Press("battery", body, 1.2, 9.0, 0.1),),
                   clamp=Clamp(1.6, 1.2), loose=pack.leads("battery", body))


def sound(solid):
    return isinstance(solid, bd.Solid) and solid.is_valid and solid.volume > 0


@pytest.mark.parametrize("change", [{}, {"motor": PLAIN}, {"battery": LONG}, {"half": 44.0}, {"lid_drop": 1.6}])
def test_tub_and_lid_hold_the_parts_without_touching_them(change):
    c = by_hand(**change)
    tub, lid = c.tub(), c.lid()
    assert sound(tub) and sound(lid)
    width = 2 * change.get("half", HALF)
    assert tub.bounding_box().size.X == near(width) and lid.bounding_box().size.X <= width + 1e-3
    for name, box in c.boxes().items():
        for made in (tub, lid):
            hit = made & box.grown(-1e-3).solid()
            assert hit is None or hit.volume < (1e-3 if made is tub or "motor" not in name else 60), name    # the lid's finger stands between the tabs


def test_every_part_lifts_out():
    c = by_hand()
    tub = c.tub()
    for box in c.boxes().values():
        up = Box3(box.lo, (*box.hi[:2], SEAM + 10)).grown(-1e-3).solid()
        assert (tub & up) is None or (tub & up).volume < 1e-3


@pytest.mark.parametrize("change, words", [
    ({"half": 20.0}, "overlap"), ({"battery_x": 30.0}, "passes the wall"),
    ({"half": 20.0}, "motor"), ({"battery": WITH_LEAD}, "battery lead")])
def test_misfits_are_named(change, words):
    with pytest.raises(ChassisUnfit, match=words):
        by_hand(**change).tub()


def test_a_sloped_room_bounds_the_hollow_and_its_parts():
    c = by_hand()
    whole = bd.Pos(0, 0, SEAM) * bd.Box(4 * HALF, 4 * HALF, 4 * HALF)
    low = c.boxes()["battery"].hi[2] - 1
    assert c.tub(room=whole).volume == near(c.tub().volume)
    with pytest.raises(ChassisUnfit, match="slope"):
        c.tub(room=bd.Pos(0, 0, low - 2 * HALF) * bd.Box(4 * HALF, 4 * HALF, 4 * HALF))


def test_a_part_never_eats_the_wall():
    c = by_hand()
    ring = bd.extrude(c.shell.plan.sketch() - c.shell.plan.sketch(MIN_SKIN), 3)
    ring = bd.Pos(0, 0, FLOOR) * ring              # below the shafts: the wall is whole there
    assert (c.tub() & ring).volume == near(ring.volume)


# ------------------------------------------------------------------------------------------------ sloped nose, bolted motors, ties, brackets
SLOPE_Y, NOSE_Z, SCREW, SINK = 20.0, 12.0, 1.8, (3.3, 0.75)
OUTLINE = ((REAR, FLOOR - WALL), (FRONT, FLOOR - WALL), (FRONT, NOSE_Z), (SLOPE_Y, SEAM), (REAR, SEAM))
OPEN_TO = SLOPE_Y - WALL
TIE = Strap("battery", Pack.of(SMALL).at(0, -10, FLOOR), 1.5, 1.4, 0.4, 0.3, (Stop(-1, 9.0, WALL, 5.0, 0.3, axis=1),))


def nosed(motor=TABBED, tie=TIE, **shell) -> Chassis:
    """Sloped nose with a roof, rear motors bolted to the walls, the pack under a cable tie, lid screws in brackets."""
    m, plan = Gearmotor.of(motor), Plan.rect(HALF, REAR, FRONT)
    face = MotorFace("motor", m, MotorFace.x_at_wall(m, HALF, WALL, 0.05), AXLES[0], WHEEL_R, 0.2, SCREW, SINK)
    return Chassis(Shell(plan, WALL, FLOOR - WALL, FLOOR, SEAM, side=Side(OUTLINE, OPEN_TO, SEAM), **shell), Lid(plan, SEAM, SEAM + 1.6),
                   motors=(face,), bays=(tie,), brackets=(Bracket.at_wall(plan, WALL, HALF - 4, 5.0, 3.0, SEAM - 6, "+x"),))


def solid_at(solid, x, y, z):
    return solid.is_inside(bd.Vector(x, y, z))


def test_inset_ring_moves_every_side():
    ring = [(0, 0), (10, 0), (10, 10), (5, 5), (0, 10)]
    points, outside = zip(*inset_ring(ring, 1))
    assert points[0] == near((1, 1)) and points[1] == near((9, 1)) and points[3] == near((5, 5 - 2 ** 0.5))
    assert outside == (True, True, True, False, True)


def test_roof_follows_the_nose_one_wall_thick():
    tub = nosed().tub()
    assert sound(tub)
    y = (SLOPE_Y + FRONT) / 2
    top, run, rise = (SEAM + NOSE_Z) / 2, FRONT - SLOPE_Y, SEAM - NOSE_Z
    roof = WALL * (run ** 2 + rise ** 2) ** 0.5 / run                    # upright through the slope
    assert solid_at(tub, 0, y, top - 0.1) and solid_at(tub, 0, y, top - roof + 0.1)
    assert not solid_at(tub, 0, y, top + 0.1) and not solid_at(tub, 0, y, top - roof - 0.1)
    assert not solid_at(tub, 0, OPEN_TO - 1, SEAM - 0.1)                  # behind the roof the room is open


def test_part_under_the_roof_is_named():
    with pytest.raises(ChassisUnfit, match="battery lies .* under the roof"):
        nosed(tie=Strap("battery", Pack.of(SMALL).at(0, SLOPE_Y - 9, FLOOR), 1.5, 1.4, 0.4)).tub()


def test_bolted_motor_leaves_the_wall_whole_above_its_shaft():
    tub, m = nosed().tub(), Gearmotor.of(TABBED)
    wall, y = HALF - WALL / 2, AXLES[0]
    assert not solid_at(tub, wall, y, WHEEL_R) and solid_at(tub, wall, y, WHEEL_R + m.collar_r + 1)
    assert m.mounts == ((-4.5, 0.0), (4.5, 0.0))
    for dy, dz in m.mounts:
        assert not solid_at(tub, -wall, y + dy, WHEEL_R + dz) and not solid_at(tub, wall, y + dy, WHEEL_R + dz)
        sunk = HALF - 0.1, y + dy, WHEEL_R + dz + SCREW / 2 + 0.2         # beside the hole, in the countersink
        assert not solid_at(tub, *sunk) and solid_at(tub, wall, *sunk[1:])


def test_tie_across_the_other_way():
    tie = Strap("battery", TIE.body, 1.5, 1.4, 0.4, at=2.0, axis=1)
    slots = [c.bounding_box() for c in tie.cuts(FLOOR - WALL, FLOOR)]
    assert [(b.min.X, b.max.X) for b in slots] == [near((0.5, 3.5))] * 2
    assert (slots[0].max.Y, slots[1].min.Y) == near((TIE.body.lo[1] - 0.4, TIE.body.hi[1] + 0.4))


def windowed(face="+x") -> Chassis:
    """A pack that slides in through the side, up to a stop, under a lip that the tub keeps."""
    plan, pack = Plan.rect(HALF, REAR, FRONT), Pack.of(SMALL)
    body = pack.at(HALF - WALL / 2 - pack.size[0] / 2, 0, FLOOR)
    held = Window(Rails("battery", body, 1.2, 4, 0.2, skip=("+x",)), face, 0.3, 0.1)
    return Chassis(Shell(plan, WALL, FLOOR - WALL, FLOOR, SEAM), Lid(plan, SEAM, SEAM + 1.6), bays=(held,))


def test_part_leaves_through_its_window():
    c = windowed()
    body = c.boxes()["battery"]
    lip = Box3((body.lo[0], -2, body.hi[2] + 0.1), (body.lo[0] + 2, 2, SEAM - 1)).solid() + Box3((body.lo[0], -2, SEAM - 2), (HALF, 2, SEAM - 1)).solid()
    tub = c.tub([lip])
    way = Box3(body.lo, (HALF + 5, *body.hi[1:])).solid()
    assert sound(tub) and ((tub & way) is None or (tub & way).volume < 1e-3)
    assert solid_at(tub, body.lo[0] + 1, 0, SEAM - 3) and solid_at(tub, HALF - WALL / 2, 0, body.hi[2] + 0.5)      # lip and wall over it stay
    assert c.tub(room=bd.Pos(0, 0, SEAM / 2) * bd.Box(2 * (HALF - WALL), 4 * HALF, 4 * HALF)).is_valid
    with pytest.raises(ChassisUnfit, match="battery passes the wall"):
        windowed("-x").tub()


def test_motor_without_screw_holes_cannot_be_bolted():
    with pytest.raises(ChassisUnfit, match="no screw holes"):
        nosed(PLAIN).tub()


def test_bolted_motors_need_room_to_slide_in():
    m, plan = Gearmotor.of(TABBED), Plan.rect(25, REAR, FRONT)
    face = MotorFace("motor", m, MotorFace.x_at_wall(m, 25, WALL, 0.05), AXLES[0], WHEEL_R, 0.2, SCREW, SINK, out=12.0)
    assert face.short > 0
    with pytest.raises(ChassisUnfit, match="motor lacks .* to slide out of the wall"):
        Chassis(Shell(plan, WALL, FLOOR - WALL, FLOOR, SEAM), Lid(plan, SEAM, SEAM + 1.6), (face,)).tub()


@pytest.mark.parametrize("out, fits", [(6.0, True), (30.0, False)])
def test_shaft_tip_rises_in_a_groove_of_a_closed_wall(out, fits):
    m, plan, y, up = Gearmotor.of(TABBED), Plan.rect(HALF, REAR, FRONT), AXLES[0], 6.0
    x = HALF - 3 * WALL - m.face
    seat = MotorSeat("motor", m, x, y, WHEEL_R - 4, ((x - 5, x),), WALL, 0.3, out=out, rise=up)
    keep = tuple(tuple(sorted((s * (HALF - 3 * WALL), s * HALF))) + (REAR, FRONT) for s in (1, -1))
    c = Chassis(Shell(plan, WALL, FLOOR - WALL, FLOOR, SEAM, keep=keep), Lid(plan, SEAM, SEAM + WALL), (seat,))
    if not fits:
        with pytest.raises(ChassisUnfit, match="motor lacks .* to slide out of the wall"):
            c.tub()
        return
    tub, skin, tip = c.tub(), HALF - WALL / 4, x + m.tip - out
    for s in (1, -1):
        assert not solid_at(tub, s * skin, y, seat.z) and solid_at(tub, s * skin, y, seat.z + m.collar_r + 1)
        assert not solid_at(tub, s * tip, y, seat.z + up) and solid_at(tub, s * (tip + 1), y, seat.z + up)


def test_tie_slots_and_fence():
    tub, (x1, y0, _) = nosed().tub(), (TIE.body.hi[0], *TIE.body.lo[1:])
    under, y = FLOOR - WALL / 2, TIE.body.center[1]
    for s in (-1, 1):
        assert not solid_at(tub, s * (x1 + TIE.out + TIE.t / 2), y, under) and solid_at(tub, s * (x1 + TIE.out + TIE.t + 0.2), y, under)
    fence = y0 - TIE.stops[0].play - WALL / 2
    assert solid_at(tub, 0, fence, FLOOR + 4) and not solid_at(tub, 0, fence, FLOOR + 6)


@pytest.mark.parametrize("lean, near_wall", [("+x", (39, 5)), ("-x", (31, 5)), ("+y", (35, 9)), ("-y", (35, 1))])
def test_bracket_leans_down_to_its_wall(lean, near_wall):
    b = Bracket((30, 40, 0, 10), 15, lean).solid(SEAM)
    assert sound(bd.Solid(b.solids()[0].wrapped)) and len(b.solids()) == 1
    assert b.volume == near(10 * 10 * (SEAM - 15) + 10 ** 3 / 2)
    x, y = near_wall
    assert b.solids()[0].is_inside(bd.Vector(x, y, 15 - 8.5)) and not b.solids()[0].is_inside(bd.Vector(70 - x, 10 - y, 15 - 8.5))


def test_bracket_in_the_way_of_a_part_is_named():
    c = nosed()
    low = Bracket.at_wall(c.shell.plan, WALL, HALF - 4, AXLES[0], 3.0, WHEEL_R)
    with pytest.raises(ChassisUnfit, match="motor right and bracket 0 right overlap"):
        Chassis(c.shell, c.lid_plate, c.motors, brackets=(low,)).tub()


def test_finish_rounds_before_the_cuts():
    seen = []
    c = nosed(corner_r=0.0, notch_r=0.0)
    plain = c.tub(finish=lambda body: seen.append(body.volume) or body)
    assert seen[0] > plain.volume == near(c.tub().volume)


def test_a_frame_open_below_with_stops_beside_the_solder_tabs():
    low, tabs, m = 4.0, 4.2, Gearmotor.of(TABBED)
    plan = Plan.rect(HALF, REAR, FRONT)
    x = MotorSeat.x_at_wall(m, HALF, WALL, 0.3)
    seats = tuple(MotorSeat("m", m, x, 0, WHEEL_R, ((x, x + 2),), 1.2, 0.3, 0.3, way=0.0, tab_half=t) for t in (tabs, None))
    frames = [Chassis(Shell(plan, WALL, low, low - 1, SEAM), Lid(plan, SEAM, SEAM + 1), (s,)) for s in seats]
    stop = bd.Pos(x + m.tail - 1, 0, (low + SEAM) / 2) * bd.Box(1, m.width, SEAM - low)
    beams = [bd.Pos(0, s * (m.width / 2 + 1), low + 1) * bd.Box(2 * HALF - WALL, 2, 2) for s in (-1, 1)]
    kept, cut = (f.tub([stop, *beams]) for f in frames)
    assert (stop & kept).volume > (stop & cut).volume
    assert not kept.is_inside((0, 0, low + 0.1)) and kept.is_inside((HALF - WALL / 2, 0, low + 0.1))


def test_way_of_zero_cuts_only_the_motor():
    m = Gearmotor.of(TABBED)
    full, bare = (MotorSeat("m", m, 0, 0, WHEEL_R, (), 1.2, 0.4, 0.2, way=w).cuts(HALF, SEAM)[0].bounding_box().size for w in (None, 0.0))
    assert (full.X, full.Y) == near((m.length + 0.4, m.width + 0.8)) and (bare.X, bare.Y) == near((m.length, m.width))


def test_a_whole_wall_keeps_a_hole_only_and_asks_for_room_inside():
    m, plan = Gearmotor.of(PLAIN), Plan.rect(HALF, REAR, FRONT)
    seat = MotorSeat("motor", m, MotorSeat.x_at_wall(m, HALF, WALL, 0.1), AXLES[0], WHEEL_R, ((HALF - 12, HALF - WALL),), 1.5, 0.25, 0.1,
                     out=m.tip - m.face + 1, rise=SEAM - WHEEL_R)
    tub = Chassis(Shell(plan, WALL, FLOOR - WALL, FLOOR, SEAM), Lid(plan, SEAM, SEAM + 1.6), (seat,)).tub()
    wall, above = HALF - WALL / 2, WHEEL_R + m.collar_r + 1
    assert sound(tub) and not solid_at(tub, wall, AXLES[0], WHEEL_R) and solid_at(tub, wall, AXLES[0], above)
    narrow = Plan.rect(HALF / 2, REAR, FRONT)
    tight = replace(seat, x=MotorSeat.x_at_wall(m, HALF / 2, WALL, 0.1))
    with pytest.raises(ChassisUnfit, match="motor lacks .* to slide out of the wall"):
        Chassis(Shell(narrow, WALL, FLOOR - WALL, FLOOR, SEAM), Lid(narrow, SEAM, SEAM + 1.6), (tight,)).tub()


def test_sunk_lid_clears_the_round_corner_of_its_seat():
    plan, seat = Plan.rect(HALF, REAR, FRONT), Plan.rect(HALF - WALL, REAR, FRONT)
    r, shell = 1.2, Shell(plan, 3 * WALL, FLOOR - WALL, FLOOR, SEAM + 1.6)
    round_seat = Lid(seat, SEAM, SEAM + 1.6, 0.2, seat_r=r, relief=(r, r / 2))
    tub, lid = Chassis(shell, round_seat).tub(), Chassis(shell, round_seat).lid()
    corner = HALF - WALL - 0.1, 0, SEAM + 0.1
    assert sound(tub) and sound(lid) and solid_at(tub, *corner) and not solid_at(Chassis(shell, Lid(seat, SEAM, SEAM + 1.6)).tub(), *corner)
    hit = tub & lid
    assert hit is None or hit.volume < 1e-3


def test_motors_that_do_not_sit_opposite():
    c = by_hand()
    right, left = (MotorSeat(f"motor {y:g}", m.motor, m.x, y, m.z, m.ribs, m.cheek, m.gap, m.slip, sides=(s,))
                   for m, y, s in zip(c.motors, AXLES, (1, -1)))
    c = Chassis(c.shell, c.lid_plate, (right, left), c.bays, clamp=c.clamp)
    assert {n for n in c.boxes() if n.startswith("motor")} == {f"motor {AXLES[0]:g} right", f"motor {AXLES[1]:g} left"}
    tub, wall = c.tub(), HALF - WALL / 2
    assert sound(tub) and sound(c.lid())
    for y, s in zip(AXLES, (1, -1)):
        assert not solid_at(tub, s * wall, y, WHEEL_R) and solid_at(tub, -s * wall, y, WHEEL_R)


def test_clamp_without_a_finger():
    c = by_hand()
    seat, lid = c.motors[0], c.lid_plate
    full, bare = (Clamp(t, 1.2, over=over).blocks(seat, lid, HALF) for t, over in ((1.6, None), (0.0, 0.6)))
    assert len(full) == len(bare) + 1 and all(b.hi[2] == lid.root for b in bare)
    assert bare[-1].lo[2] == near(seat.z + seat.motor.collar_r + 0.6) and full[-1].lo[2] == near(seat.z + seat.motor.collar_r + seat.gap)
    assert sound(Chassis(c.shell, lid, c.motors, clamp=Clamp(0.0, 1.2)).lid())


# ------------------------------------------------------------------------------------------------ from an intent
@pytest.mark.parametrize("change", [{}, {"motor": "pololu_hpcb6v_50to1"}, {"motor": PLAIN, "battery": "lipo_2s_450"}, {"battery": LONG},
                                    {"wheels": ((-20.0, 18.0),)}, {"half_width": 44.0}, {"front": 46.0}])
def test_intent_gives_a_checked_tub(change):
    c = Intent(**{**INTENT, **change}).chassis()
    assert not c.problems()
    assert sound(c.tub()) and sound(c.lid())
    assert {"battery", "board"} <= set(c.boxes())


def test_intent_body_is_as_narrow_as_its_parts_allow():
    half = Intent(**INTENT).chassis().shell.plan.half_width(0)
    with pytest.raises(ChassisUnfit):
        Intent(**INTENT, half_width=half - 1).chassis()
    assert Intent(**{**INTENT, "battery": "lipo_2s_450"}).chassis().shell.plan.half_width(0) >= half


# ------------------------------------------------------------------------------------------------ changed robots
def test_variant_regenerates_a_robot_with_other_masters():
    from pathlib import Path

    from robot import params_override

    robot = Path(__file__).resolve().parents[2] / "robots" / "immovable_object"
    values = {"BODY_Y0": -42, "MOTOR": "pololu_hpcb6v_50to1", "BATTERY": LONG}
    with params_override.active({str(variant.params_file(robot)): values}, purge_root=robot):
        parts = {p["id"]: p for p in variant.generated(robot)[0]["parts"]}
    assert parts["battery"]["catalog"] == LONG and parts["motor_rr"]["catalog"] == "pololu_hpcb6v_50to1"
    assert parts["motor_rr"]["at"][0] == near(33.0 - WALL - 0.1 - 12.0)


@pytest.mark.parametrize("name, values", [("i_saw_that", {"BATTERY": LONG}), ("speed_demon", {"BATTERY": LONG, "BODY_Y0": -33.0}),
                                          ("i_never_asked_for_this", {"BATTERY": LONG, "AXLE_REAR": -53.6}),
                                          ("diplomatic_embargo", {"BATTERY": SMALL, "WALL": 2.4}), ("divebomb", {"BATTERY": SMALL, "Y_REAR": -30.6})])
def test_migrated_robots_take_another_pack(name, values):
    from pathlib import Path

    from robot import params_override, shapes

    robot = Path(__file__).resolve().parents[2] / "robots" / name
    with params_override.active({str(variant.params_file(robot)): values}, purge_root=robot):
        parts = {p["id"]: p for p in variant.generated(robot)[0]["parts"]}
        tub = shapes.to_solid(parts["tub"]["shape"], robot)
    assert parts["battery"]["catalog"] == values["BATTERY"] and tub.is_valid and len(tub.solids()) == 1


def test_a_generator_may_give_hole_fixes_too():
    from pathlib import Path

    spec, fixes = variant.generated(Path(__file__).resolve().parents[2] / "robots" / "elevron_red")
    assert fixes.keys() <= {f["id"] for f in spec["fasteners"]} and fixes


def test_variant_values():
    assert variant._value("-42") == -42 and variant._value("1.5") == 1.5 and variant._value(TABBED) == TABBED
