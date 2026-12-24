"""Parametric chassis: measured parts, outlines, fittings that give way, the fit check, and tubs that come out whole for many choices."""

from __future__ import annotations

import pytest

bd = pytest.importorskip("build123d")

from robot.cad.bay import Box3  # noqa: E402
from robot.cad.chassis import Chassis, ChassisUnfit, Clamp, Gearmotor, Intent, Lid, MotorSeat, Pack, Plan, Post, Press, Rails, Servo, ServoSeat, Shell, Stop  # noqa: E402
from robot.cad.chassis import variant  # noqa: E402
from robot.cad.chassis.chassis import MIN_SKIN  # noqa: E402
from robot.cad.chassis.fittings import give_way, span  # noqa: E402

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


def test_rails_round_the_corners_leave_the_middle_open():
    body = Box3((-10, -5, FLOOR), (10, 5, FLOOR + 8))
    blocks = Rails("pack", body, 1.2, 4, 0.2, lap=3).blocks(FLOOR)
    assert len(blocks) == 8 and all(b.hi[2] == near(FLOOR + 4) for b in blocks)
    assert min(max(abs(b.lo[0]), abs(b.hi[0])) for b in blocks) > 10 - 3
    assert all(min(abs(b.lo[0]), abs(b.hi[0])) >= 10 + 0.2 - 3 - 1e-9 for b in blocks)


def test_rails_leave_out_a_side_and_share_each_pair_differently():
    body = Box3((-10, -5, FLOOR), (10, 5, FLOOR + 8))
    left, back, front = Rails("board", body, 1.2, 4, share=(0.2, 0.8), skip=("+x",)).blocks(FLOOR)
    assert left.size[1] == near(0.2 * 10) and left.hi[0] == near(-10)
    assert back.size[0] == front.size[0] == near(0.8 * 20)


def test_motor_seat_takes_its_own_grip_and_floor_clearance():
    m = Gearmotor.of(TABBED)
    blocks = MotorSeat("m", m, 0, 0, WHEEL_R, ((-3, -1),), 1.2, 0.25, slip=0.1, grip=8, under=0.9).blocks(FLOOR)
    seat = WHEEL_R - m.height / 2
    assert sorted({round(b.hi[2], 3) for b in blocks}) == near([seat - 0.9, seat + 8])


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


def test_servo_seat_needs_an_upright_ear_plate():
    with pytest.raises(ValueError, match="upright"):
        ServoSeat("servo", Servo.of(SERVO), (0, 0, SERVO_Z), (2, 2), 9, 0.2, 0.2).blocks(FLOOR)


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
        parts = {p["id"]: p for p in variant.variant_spec(robot)["parts"]}
    assert parts["battery"]["catalog"] == LONG and parts["motor_rr"]["catalog"] == "pololu_hpcb6v_50to1"
    assert parts["motor_rr"]["at"][0] == near(33.0 - WALL - 0.1 - 12.0)


def test_a_generator_may_give_hole_fixes_too():
    from pathlib import Path

    spec, fixes = variant.generated(Path(__file__).resolve().parents[2] / "robots" / "elevron_red")
    assert fixes.keys() <= {f["id"] for f in spec["fasteners"]} and fixes


def test_variant_values():
    assert variant._value("-42") == -42 and variant._value("1.5") == 1.5 and variant._value(TABBED) == TABBED
