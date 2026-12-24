"""The shared open-top tub and lid: one solid each, parts drop in, the records match the drawing."""
import build123d as bd
import pytest

from robot.cad.clamshell import Box, Clamshell, Motor, d_wheel, merge, mirror_plan, records
from robot.cad.parts_lib import extrude_z, rect, span

HALF_X, FRONT, REAR, WALL = 36.0, 32.0, -36.0, 2.0


@pytest.fixture(scope="module")
def shell():
    bay = rect(-HALF_X + WALL, HALF_X - WALL, REAR + WALL, FRONT - WALL)
    return Clamshell(outer=rect(-HALF_X, HALF_X, REAR, FRONT), bay=bd.Sketch() + bd.fillet(bay.vertices(), 1.5), z0=-9.0, z1=9.0,
                     motors=[Motor("m", 0.0, HALF_X - WALL)], battery=Box("lipo_2s_180", 0.0, 18.6), esc=Box("malenki_nano", 0.0, -16.0),
                     switch=Box("switch_slide_12x4", 0.0, -30.0), lid_screws=[(24.0, 22.0), (-24.0, 22.0), (24.0, -18.0), (-24.0, -18.0)])


def test_tub_and_lid_are_single_solids_that_do_not_overlap(shell):
    tub, lid = shell.tub(), shell.lid()
    assert tub.is_valid and lid.is_valid
    common = tub & lid
    assert common is None or sum(s.volume for s in common.solids()) < 0.01


def test_motor_can_and_battery_drop_in_from_above(shell):
    tub, m, (sx, sy, _) = shell.tub(), shell.motors[0], shell.battery.size
    can = span(m.x - 11, m.face_x, m.y - 6, m.y + 6, -5, 5)
    pack = extrude_z(rect(-sx / 2, sx / 2, 18.6 - sy / 2, 18.6 + sy / 2), shell.in_z, shell.z1 + 5)
    for body in (can, pack):
        for lift in (0, 10):
            common = tub & (bd.Pos(0, 0, lift) * body)
            assert common is None or sum(s.volume for s in common.solids()) < 0.01


def test_records_mirror_the_motors_and_name_every_screw(shell):
    spec = merge({"parts": []}, records(shell, wheel_x=42.0))
    at = {p["id"]: p["at"] for p in spec["parts"]}
    assert at["motor_mr"][0] == -at["motor_ml"][0] and at["wheel_mr"][0] == 42.0
    assert {f["threads_into"] for f in spec["fasteners"]} == {i for i in at if i.startswith("ins_lid")}
    assert len(spec["wires"]) == 4


def test_standing_board_is_turned_on_its_edge(shell):
    flat, up = Box("malenki_nano", 0, 0), Box("malenki_nano", 0, 0, standing=True)
    assert up.size == (flat.size[0], flat.size[2], flat.size[1])


def test_wheel_keeps_a_floor_behind_the_shaft(shell):
    wheel = d_wheel(shell.motors[0], 42.0, 12.0, 12.0, tread=(20, 0.6))
    assert wheel.is_inside((5.8, 0, 0)) and not wheel.is_inside((0, 0, 0))


def test_mirror_plan_closes_the_outline():
    assert mirror_plan([(0, 5), (4, 5), (4, -5)]) == [(0, 5), (4, 5), (4, -5), (-4, -5), (-4, 5)]
