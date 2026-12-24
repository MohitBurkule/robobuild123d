"""Parametric chassis, the less usual options: sunk and sloped lids, motors that slide out or stand on a bulkhead, posts beside the
tub, rails and presses with sides of their own, switch and servo holders, silent fillet failures, turned robots, spec records."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

bd = pytest.importorskip("build123d")

from robot import catalog, shapes, xform  # noqa: E402
from robot.cad.bay import Box3  # noqa: E402
from robot.cad.chassis import (  # noqa: E402
    Bracket, Chassis, ChassisUnfit, Clamp, FilletLost, Gearmotor, Lid, MotorFace, MotorSeat, Pack, Plan, Post, Press, Rails, RailSide, Servo, ServoFrame,
    ServoSeat, Shell, Stance, SwitchPosts,
)
from robot.cad.chassis.shell import unshrunk  # noqa: E402
from robot.cad.chassis.records import Drive, Held, LidScrews, inserts, records  # noqa: E402
from robot.cad.clamshell import Box, Clamshell, Motor  # noqa: E402
from robot.cad.clamshell import records as clamshell_records  # noqa: E402

MOTOR, BATTERY, BOARD, SWITCH, SERVO = "bbb_n10_1000rpm", "lipo_2s_180", "malenki_nano", "switch_slide_12x4", "servo_cs07"
HALF, REAR, FRONT, WALL, BELLY, FLOOR, SEAM, LID_T = 42.0, -40.0, 40.0, 2.0, 2.0, 3.6, 22.0, 2.0
AXLE_Y, AXLE_Z, FIT, PLAY, SEAT_R = -24.0, 10.0, 0.2, 0.2, 1.2
PLAN = Plan.rect(HALF, REAR, FRONT)
INNER = PLAN.inset(WALL)
M = Gearmotor.of(MOTOR)
SADDLES = ((-4.0, -2.0), (4.0, 6.0))            # from the motor's origin


def near(values):
    return pytest.approx(values, abs=1e-3)


def sound(solid):
    return isinstance(solid, bd.Solid) and solid.is_valid and solid.volume > 0


def at(solid, x, y, z):
    return solid.is_inside(bd.Vector(x, y, z))


def shared(a, b) -> float:
    hit = a & b
    return hit.volume if hit is not None else 0.0


def seat(outside=HALF, **how) -> MotorSeat:
    x = MotorSeat.x_at_wall(M, outside, WALL, FIT)
    return MotorSeat("motor", M, x, AXLE_Y, AXLE_Z, tuple((x + a, x + b) for a, b in SADDLES), 1.4, FIT, FIT, **how)


def tub_of(lid: Lid, top=SEAM, motors=(), **how) -> Chassis:
    return Chassis(Shell(PLAN, WALL, BELLY, FLOOR, top, corner_r=how.pop("corner_r", 1.0), notch_r=0), lid, motors=motors, **how)


SUNK = Lid(INNER, SEAM, SEAM + LID_T, PLAY, seat_r=SEAT_R, relief=(SEAT_R, SEAT_R), all_round=True)


# ------------------------------------------------------------------------------------------------ outline
def test_inset_gives_the_same_outline_as_a_plan():
    for plan in (Plan.tee(30.0, 22.0, REAR, 5.0, FRONT, 4.0, 3.0, 2.0), Plan(((30.0, REAR, 5.0), (30.0, FRONT, 0.0)), bow=6.0)):
        moved = plan.inset(WALL)
        assert moved.sketch().area == near(plan.sketch(WALL).area)
        assert moved.inset(-WALL).sketch().area == pytest.approx(plan.sketch().area, rel=1e-3)
        box, same = moved.sketch().bounding_box(), plan.sketch(WALL).bounding_box()
        assert (box.min.Y, box.max.Y, box.max.X) == near((same.min.Y, same.max.Y, same.max.X))


def test_outline_that_crosses_itself_is_named():
    bow_tie = Plan(((20.0, REAR, 0), (20.0, 0.0, 0), (30.0, -10.0, 0), (5.0, -20.0, 0), (30.0, FRONT, 0)))
    assert not PLAN.problems(WALL) and "crosses itself" in bow_tie.problems()[0]
    assert "nothing is left" in Plan.rect(1.5, REAR, FRONT).problems(WALL)[0] and "nothing is left" in Plan.rect(1.5, -1.5, 1.5).problems(WALL)[0]
    assert not Plan.tee(HALF, HALF - WALL / 2, REAR, 0.0, FRONT, 0.0, 0.0, 0.0).problems(WALL)       # a step shorter than the wall
    with pytest.raises(ChassisUnfit, match="lid: .* crosses itself"):
        tub_of(Lid(bow_tie, SEAM, SEAM + LID_T)).tub()


@pytest.mark.parametrize("plan", [PLAN, Plan(((HALF, REAR + 6, 0), (HALF, FRONT, 0)), bow=6.0)])
def test_plan_knows_its_inside(plan):
    assert plan.holds(0, REAR + 0.5) and plan.holds(HALF - 0.1, 0) and not plan.holds(HALF + 0.1, 0) and not plan.holds(0, REAR - 0.5)
    assert not plan.holds(HALF - 0.1, REAR - 0.1) and plan.gap_to(HALF + 3, 0, 0, -1) == near(3) and plan.gap_to(HALF + 3, 0, 0, 1) == math.inf


# ------------------------------------------------------------------------------------------------ sunk lid
@pytest.mark.parametrize("relief", [(SEAT_R, SEAT_R), SEAT_R])
def test_sunk_lid_with_a_seat_that_is_round_all_the_way(relief):
    c = tub_of(replace(SUNK, relief=relief), SEAM + LID_T, corner_r=0)
    c = replace(c, shell=replace(c.shell, wall=2 * WALL))
    tub, lid = c.tub(), c.lid()
    assert sound(tub) and sound(lid) and shared(tub, lid) < 1e-3
    for x, y in ((HALF - WALL - 0.1, 0), (0, FRONT - WALL - 0.1), (0, REAR + WALL + 0.1)):
        assert at(tub, x, y, SEAM + 0.1) and not at(tub, x, y, SEAM + LID_T - 0.1) and not at(lid, x, y, SEAM + 0.1)


def test_tongue_of_a_sunk_lid_is_one_with_it():
    c = tub_of(SUNK, SEAM + LID_T, (seat(),), clamp=Clamp(0, 1.0, bridge=1.4))
    tub, lid = c.tub(), c.lid()
    assert sound(lid) and shared(tub, lid) < 1e-3
    assert at(lid, HALF - WALL / 2, AXLE_Y, SEAM + LID_T / 2) and at(lid, HALF - WALL / 2, AXLE_Y, SEAM - 2)
    wide = replace(c, clamp=Clamp(0, 1.0, bridge=1.4, bridge_play=(0.0, 0.0))).lid()
    assert wide.bounding_box().max.X == near(HALF) and lid.bounding_box().max.X == near(HALF - FIT)
    with pytest.raises(ValueError):         # without the bridge the tongue hangs in the air
        replace(c, clamp=Clamp(0, 1.0)).lid()


def test_finish_may_run_before_the_seat_is_cut():
    c, deep = tub_of(Lid(INNER, SEAM, SEAM + LID_T, PLAY), SEAM + LID_T, corner_r=0), 5.0
    inside = HALF - WALL
    filler = bd.Pos(inside - deep / 2, 0, SEAM) * bd.Box(deep + 1, deep, 2 * deep)      # what a careless rounding leaves in the seat
    seen, clean = [], c.tub().volume
    for turn in ("first", "last", "both"):
        tub = c.tub(finish=lambda body: seen.append(body.volume) or body + (filler & c.shell.block()), seat=turn)
        assert at(tub, inside - 1, 0, SEAM + 1) == (turn == "first") and tub.volume > clean
    assert seen[0] == near(seen[2])
    with pytest.raises(ValueError, match="seat must be"):
        c.tub(seat="never")


# ------------------------------------------------------------------------------------------------ sloped lid
@pytest.mark.parametrize("tilt", [12.0, -9.0])
def test_sloped_lid_closes_a_tub_that_ends_under_it(tilt):
    slope, pack = math.tan(math.radians(tilt)), Pack.of(BATTERY).at(0, 0, FLOOR)
    lid = Lid(PLAN, SEAM, SEAM + LID_T, tilt=tilt)
    top = lid.under(REAR, FRONT)[1]
    c = Chassis(Shell(PLAN, WALL, BELLY, FLOOR, top, (Post(HALF - 6, FRONT - 6, 3), Post(6 - HALF, FRONT - 6, 3))), lid, presses=(Press("battery", pack, 1.2, 9.0, FIT),),
                bays=(Rails("battery", pack, 1.2, 4.0, FIT),))
    tub, cover = c.tub(), c.lid()
    assert sound(tub) and sound(cover) and shared(tub, cover) < 1e-3
    for y in (REAR + 1, 0.0, FRONT - 1):
        z = SEAM + slope * y
        assert at(tub, HALF - 1, y, z - 0.1) and not at(tub, HALF - 1, y, z + 0.1)
        assert at(cover, HALF - 1, y, z + 0.1) and at(cover, HALF - 1, y, z + LID_T) and not at(cover, HALF - 1, y, z + LID_T / math.cos(math.radians(tilt)) + 0.1)
    assert at(cover, 0.25 * pack.size[0], 0, pack.hi[2] + 1) and at(tub, HALF - 6, FRONT - 6, SEAM + slope * (FRONT - 6) - 1)
    high = replace(c, loose=(("mast", Box3((15, -5, FLOOR), (20, 5, SEAM))),))
    with pytest.raises(ChassisUnfit, match="mast stands"):
        high.tub()
    with pytest.raises(ChassisUnfit, match="under the sloped lid"):
        replace(c, shell=replace(c.shell, top=SEAM)).tub()


def test_sloped_lid_sinks_between_the_walls():
    lid = Lid(INNER, SEAM, SEAM + LID_T, PLAY, seat_r=SEAT_R, relief=(SEAT_R, SEAT_R), all_round=True, tilt=8.0, pivot=REAR, rim=LID_T)
    c = Chassis(Shell(PLAN, 2 * WALL, BELLY, FLOOR, lid.under(REAR, FRONT)[1] + 1.1 * LID_T), lid)
    tub, cover, z = c.tub(), c.lid(), SEAM - REAR * math.tan(math.radians(8.0))
    assert sound(tub) and sound(cover) and shared(tub, cover) < 1e-3
    assert at(tub, HALF - 1, 0, z + LID_T - 0.1) and at(tub, HALF - WALL - 0.1, 0, z + 0.1) and not at(tub, HALF - WALL - 0.3, 0, z + 0.9)


# ------------------------------------------------------------------------------------------------ motors
@pytest.mark.parametrize("way, end", [("-y", REAR), ("+y", FRONT)])
def test_motor_slides_out_sideways_under_what_stands_over_it(way, end):
    c = tub_of(Lid(PLAN, SEAM, SEAM + LID_T), motors=(seat(exit=way),), clamp=Clamp(1.2, 1.0))
    x, roof = c.motors[0].body.center[0], AXLE_Z + M.height / 2
    shelf = bd.Pos(0, AXLE_Y, roof + 2) * bd.Box(2 * HALF, 16, 2)
    tub, lid = c.tub([shelf]), c.lid()
    assert sound(tub) and sound(lid) and at(tub, x, AXLE_Y, roof + 2)
    sweep = c.motors[0].way_out.grown(-FIT)
    assert shared(tub, sweep.solid()) < 1e-3
    outer = HALF - WALL / 2
    assert not at(tub, outer, AXLE_Y, AXLE_Z) and at(tub, outer, AXLE_Y, AXLE_Z + M.collar_r + 2) and not at(tub, outer, (AXLE_Y + end) / 2, AXLE_Z)
    blocked = replace(c, loose=(("board", Box3((x - 5, end / 2 + AXLE_Y / 2 - 1, 6), (x + 5, end / 2 + AXLE_Y / 2 + 1, 12))),))
    with pytest.raises(ChassisUnfit, match="board stands in the way out of the motor right"):
        blocked.tub()


def test_motor_leaves_by_the_front_the_rear_or_the_top():
    assert seat().way_out is None
    with pytest.raises(ValueError, match="not by"):
        _ = seat(exit="+x").way_out


@pytest.mark.parametrize("bolted", [True, False])
def test_motor_on_a_bulkhead_leaves_the_side_whole(bolted):
    well = 30.0
    face = MotorFace("motor", M, MotorFace.x_at_wall(M, well, WALL, FIT), AXLE_Y, AXLE_Z, FIT, 1.8, (3.3, 0.75), wall_x=well)
    c = tub_of(Lid(PLAN, SEAM, SEAM + LID_T), motors=(face if bolted else seat(well, wall_x=well),))
    wall = bd.Pos(well - WALL / 2, 0, SEAM / 2 + BELLY) * bd.Box(WALL, 2 * FRONT, SEAM - BELLY) & c.shell.block()
    tub = c.tub(shapes.pair(wall))
    assert sound(tub) and not at(tub, well - WALL / 2, AXLE_Y, AXLE_Z) and at(tub, HALF - WALL / 2, AXLE_Y, AXLE_Z)
    if bolted:                                  # the countersinks lie in the bulkhead
        y, z = M.mounts[0]
        assert not at(tub, well - 0.1, AXLE_Y + y + 1.4, AXLE_Z + z) and at(tub, well - WALL + 0.1, AXLE_Y + y + 1.4, AXLE_Z + z)


# ------------------------------------------------------------------------------------------------ parts on edge, posts
@pytest.mark.parametrize("yaw", [0, 90])
def test_pack_stands_on_its_long_edge(yaw):
    flat, up = Pack.of(BOARD, yaw), Pack.of(BOARD, yaw, on_edge=True)
    long = yaw // 90
    assert up.size[long] == near(flat.size[long]) and up.size[2] == near(flat.size[1 - long]) and up.size[1 - long] == near(flat.size[2])
    assert up.spec_rot == (90, 0, yaw) and Pack.of(BOARD, rot=up.spec_rot).size == up.size and flat.spec_rot == (0, 0, yaw)
    placed = shapes.place(shapes.to_solid(catalog.find(BOARD).shape), xform.pose((0, 0, 0), up.spec_rot)).bounding_box().size
    assert tuple(placed) == near(up.size)


def test_square_post_rounds_its_free_corners_only():
    alone, near_wall = (Post(x, 0, 3, square=True, corner_r=1.0) for x in (0, HALF - 5))
    lost = 1 - math.pi / 4                      # of the square of a corner's radius
    assert alone.sketch(PLAN, WALL).area == near(36 - 4 * lost)
    x0, x1, y0, y1 = near_wall.spans(PLAN, WALL)
    assert x1 == near(HALF) and near_wall.sketch(PLAN, WALL).area == near((x1 - x0) * (y1 - y0) - 2 * lost)


def test_posts_and_brackets_stand_beside_the_tub():
    x, y = HALF + 3.5, 10.0
    posts = tuple(Post(s * x, y, 3, square=True, corner_r=1.0) for s in (1, -1))
    ear = Bracket.at_wall(PLAN, WALL, x, -10.0, 3.0, SEAM - 6, "-x")
    plain = tub_of(Lid(PLAN, SEAM, SEAM + LID_T))
    tub = replace(plain, shell=replace(plain.shell, posts=posts), brackets=(ear,)).tub()
    assert ear.outside and sound(tub) and tub.bounding_box().size.X == near(2 * (x + 3))
    for side in (1, -1):
        assert at(tub, side * x, y, BELLY + 0.1) and at(tub, side * x, y, SEAM - 0.1) and at(tub, side * x, -10, SEAM - 1) and not at(tub, side * x, -10, BELLY + 0.1)
    assert (tub & Box3((-HALF, REAR, BELLY), (HALF, FRONT, SEAM)).solid()).volume == near(plain.tub().volume)
    with pytest.raises(ValueError, match="touches no wall"):
        Post(HALF + 10, 0, 3).spans(PLAN, WALL)


# ------------------------------------------------------------------------------------------------ rails, presses, switch, servo
PACK = Pack.of(BATTERY).at(0, 0, FLOOR)


@pytest.mark.parametrize("how", [{}, {"share": (0.9, 0.3)}, {"lap": 5.0}, {"lap": "ring"}, {"skip": ("+x",)}])
def test_a_side_with_no_numbers_of_its_own_is_like_the_rest(how):
    corners = lambda bs: sorted((*map(near_round, b.lo), *map(near_round, b.hi)) for b in bs)  # noqa: E731
    near_round = lambda v: round(v, 6)  # noqa: E731
    plain = Rails("battery", PACK, 1.2, 4.0, FIT, **how)
    union = lambda bs: sum((b.solid() for b in bs[1:]), bs[0].solid()).volume  # noqa: E731
    own = replace(plain, sides=(RailSide("+x"),)).blocks(FLOOR)
    assert union(own) == near(union(plain.blocks(FLOOR)))
    if "lap" not in how:
        assert corners(own) == corners(plain.blocks(FLOOR))


def test_rail_side_with_its_own_gap_height_length_and_place():
    walls = Rails("battery", PACK, 1.2, 4.0, FIT, sides=(RailSide("+x", gap=1.0, up=7.0, t=2.0, share=0.2, at=3.0),)).blocks(FLOOR)
    right = max(walls, key=lambda b: b.lo[0])
    assert (right.lo[0], right.hi[0], right.hi[2]) == near((PACK.hi[0] + 1, PACK.hi[0] + 3, FLOOR + 7))
    assert right.center[1] == near(3) and right.size[1] == near(0.2 * (PACK.size[1] + 2 * FIT))
    assert min(b.lo[0] for b in walls) == near(PACK.lo[0] - FIT - 1.2) and sorted(b.hi[2] for b in walls)[:3] == near([FLOOR + 4] * 3)


def test_press_with_ribs_of_its_own():
    lid = Lid(PLAN, SEAM, SEAM + LID_T)
    assert [b.center[0] for b in Press("b", PACK, 1.2, 9.0, FIT).blocks(lid)] == near([-7, 7])
    a, b = Press("b", PACK, 0, 0, FIT, ribs=((-4.0, 1.0, 6.0), (0.0, 2.0, 10.0)), axis=0).blocks(lid)
    assert (a.center[1], a.size[1], a.size[0]) == near((-4, 1, 6)) and (b.center[1], b.size[1], b.size[0]) == near((0, 2, 10))
    assert Press("b", Box3((0, 0, 0), (9, 9, SEAM)), 1.2, 9.0, FIT).blocks(lid) == []


@pytest.mark.parametrize("yaw", [0, 90])
def test_switch_hangs_between_two_posts_under_its_slot(yaw):
    pack = Pack.of(SWITCH, yaw)
    body = pack.at(5, 5, SEAM - FIT - pack.size[2])
    reach = (3.0, 1.0)[::1 if not yaw else -1]
    c = tub_of(Lid(PLAN, SEAM, SEAM + LID_T), bays=(SwitchPosts("switch", body, 1.4, FIT, 1.4, (-reach[0], reach[0], -reach[1], reach[1])),))
    tub, lid = c.tub(), c.lid()
    long, (x, y, _) = yaw // 90, body.center
    end = body.size[long] / 2
    spot = lambda d: (x, y + d) if long else (x + d, y)  # noqa: E731
    assert shared(tub, body.solid()) < 1e-3 and all(at(tub, *spot(s * (end - 0.7)), body.lo[2] - 1) for s in (1, -1))
    assert not at(tub, x, y, body.lo[2] - 1) and at(tub, *spot(end + FIT + 0.7), body.hi[2] - 0.1)
    assert not at(lid, *spot(2.5), SEAM + 1) and at(lid, *spot(3.5), SEAM + 1)


def test_servo_seat_carries_level_ears_and_may_hold_one_only():
    servo = Servo.of(SERVO)
    s = ServoSeat("servo", servo, (0, 0, 20.0), (2, 1.5), 30, 0.2, 0.1, 1.5)
    ear = s.boxes()["servo ear high"]
    tops = sorted({round(b.hi[2], 3) for b in s.blocks(FLOOR)})
    assert tops == near([ear.lo[2] - 0.1, s.body.lo[2] + 30])
    assert all(shared(b.solid(), p.grown(-1e-3).solid()) < 1e-3 for b in s.blocks(FLOOR) for p in s.boxes().values())
    one = replace(s, hold=(1,)).blocks(FLOOR)
    assert 2 * len(one) == len(s.blocks(FLOOR)) and min(b.lo[0] for b in one) > 0


@pytest.mark.parametrize("rot, axis", [((0, 90, 0), 0), ((0, 90, 90), 1)])
def test_servo_on_end_slides_into_its_frame(rot, axis):
    servo = Servo.of(SERVO, rot)
    ear = servo.at(0, 0, 20.0)[" ear high"]
    side = 1 if ear.center[axis] > 0 else -1
    face = ear.lo[axis] if side > 0 else ear.hi[axis]
    f = ServoFrame("servo", servo, (0, 0, 20.0), face, 3.0, (2.0, 4.0), 0.2)
    blocks, across = f.blocks(FLOOR), 1 - axis
    assert (min(b.lo[across] for b in blocks), max(b.hi[across] for b in blocks)) == near((f.body.lo[across] - 2.2, f.body.hi[across] + 4.2))
    assert all(shared(b.solid(), p.solid()) < 1e-3 for b in blocks for p in f.boxes().values())
    depth = [v for b in blocks for v in (b.lo[axis], b.hi[axis])]
    assert (min(depth), max(depth)) == near(sorted((face, face - side * 3)))
    with pytest.raises(ValueError, match="one ear above the other"):
        replace(f, servo=Servo.of(SERVO)).blocks(FLOOR)


# ------------------------------------------------------------------------------------------------ silent fillet failure
def test_finish_that_loses_the_rim_is_caught():
    c = tub_of(Lid(PLAN, SEAM, SEAM + LID_T))
    low = Box3((-HALF, REAR, 0), (HALF, FRONT, SEAM - 3)).solid()
    with pytest.raises(FilletLost, match=r"3.00 mm at \+z"):
        c.tub(finish=lambda body: body & low)
    assert c.tub(finish=lambda body: body & low, trims=True).bounding_box().max.Z == near(SEAM - 3)
    with pytest.raises(FilletLost, match=r"rounding took .* 1.00 mm at -y"):
        unshrunk(low, low & Box3((-HALF, REAR + 1, 0), (HALF, FRONT, 2 * SEAM)).solid(), "rounding")
    assert sound(c.tub(finish=lambda body: body))


# ------------------------------------------------------------------------------------------------ stance
@pytest.mark.parametrize("stance, tip", [(Stance("+x"), (3, -1, 2)), (Stance("-x"), (-3, 1, 2)), (Stance("-y"), (-1, -3, 2)), (Stance(inverted=True, level=5), (-1, 3, 8))])
def test_stance_turns_solids_boxes_and_poses_alike(stance, tip):
    b = Box3((0, 0, 0), (1, 3, 2))
    assert stance.point(b.hi) == near(tip)
    box = stance.solid(b.solid()).bounding_box()
    turned = stance.box(b)
    assert (*box.min, *box.max) == near((*turned.lo, *turned.hi))
    for rot in ((0, 0, 0), (90, 0, 90), (-90, 0, 180), (0, 90, 30)):
        where, turn = stance.pose((4, 5, 6), rot)
        assert xform.pose(where, turn) == pytest.approx(stance.matrix @ xform.pose((4, 5, 6), rot), abs=1e-6)
    assert stance.direction((0, 0, 1)) == ((0, 0, -1) if stance.inverted else (0, 0, 1))


def test_stance_knows_four_fronts():
    with pytest.raises(ValueError, match="forward must be"):
        Stance("+z").point((0, 0, 0))


# ------------------------------------------------------------------------------------------------ records
WHEEL_X, SCREWS = 50.0, ((30.0, 30.0), (-30.0, 30.0))


def test_records_say_what_the_clamshell_said():
    packs = {"battery": (Pack.of(BATTERY), (0, 10, FLOOR)), "esc": (Pack.of(BOARD, on_edge=True), (0, 26, FLOOR)),
             "switch": (Pack.of(SWITCH, 90), (20, 10, SEAM - 0.1 - Pack.of(SWITCH).size[2]))}
    m = replace(seat(), name="motor_m", z=0.0)
    z = {"z0": -M.height / 2 - 1.6 - FIT, "z1": SEAM + LID_T}
    c = Chassis(Shell(PLAN, WALL, z["z0"], FLOOR, SEAM), Lid(PLAN, SEAM, SEAM + LID_T), (m,), loose=tuple((n, p.at(*where)) for n, (p, where) in packs.items()))
    ours = records(c, LidScrews(SCREWS), Drive(WHEEL_X), {
        "battery": Held(packs["battery"][0], "battery", "2S LiPo pack in its fence, under the lid pad"),
        "esc": Held(packs["esc"][0], "esc", "receiver and dual brushed ESC in its fence, under the lid pad"), "switch": Held.switch(packs["switch"][0])})
    old = Clamshell(None, None, z["z0"], z["z1"], [Motor("m", AXLE_Y, m.x + M.face, MOTOR)], Box(BATTERY, 0, 10), Box(BOARD, 0, 26, standing=True), Box(SWITCH, 20, 10, turned=True),
                    list(SCREWS), floor_t=FLOOR - z["z0"], lid_t=LID_T)
    theirs = clamshell_records(old, WHEEL_X)
    assert list(ours) == list(theirs)
    for kind, entries in theirs.items():
        assert [list(e) for e in ours[kind]] == [list(e) for e in entries]          # the same keys in the same order
        for a, b in zip(ours[kind], entries):
            assert a == b


def test_records_of_an_inserts_group_and_of_missing_bays():
    group = inserts("front", [(5.0, FRONT + 1.5, 9.0)], "-y", "wedge", "tub", grip=1.5, length=5)
    assert group["parts"][0]["at"] == near([5, FRONT - 1.5, 9]) and group["parts"][0]["rot"] == [90, 0, 0]
    assert group["fasteners"][0]["through"] == ["wedge"] and group["fasteners"][0]["threads_into"] == "ins_front0"
    c = tub_of(Lid(PLAN, SEAM, SEAM + LID_T))
    with pytest.raises(KeyError, match="no bay `battery`"):
        records(c, LidScrews(()), Drive(WHEEL_X), {"battery": Held(Pack.of(BATTERY), "battery", "")})
    with pytest.raises(ValueError, match="sloped lid"):
        records(tub_of(Lid(PLAN, SEAM, SEAM + LID_T, tilt=3.0)), LidScrews(SCREWS), Drive(WHEEL_X), {})
