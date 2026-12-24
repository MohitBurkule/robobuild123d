"""Shared part builders: exact limits, volumes against closed forms, and the options of the part dataclasses."""

from __future__ import annotations

import math

import pytest

bd = pytest.importorskip("build123d")

from robot.cad import parts_lib as L  # noqa: E402
from robot.shapes import ShapeError  # noqa: E402

R, LOW, HIGH = 2.0, -3.0, 5.0
RUN = HIGH - LOW
AT = (7.0, 11.0)
TRIANGLE = [(0, 0), (4, 0), (0, 3)]
TRIANGLE_AREA = 6.0


def limits(shape):
    b = shape.bounding_box()
    return [b.min.X, b.max.X, b.min.Y, b.max.Y, b.min.Z, b.max.Z]


def near(values):
    return pytest.approx(values, abs=1e-4)


def test_span_takes_limits_in_either_order():
    want = [1, 3, -2, 4, 0, 5]
    assert limits(L.span(1, 3, -2, 4, 0, 5)) == near(want)
    assert limits(L.span(3, 1, 4, -2, 5, 0)) == near(want)


@pytest.mark.parametrize("builder, axis", [(L.rod_x, 0), (L.rod_y, 1), (L.rod_z, 2)])
def test_rods(builder, axis):
    want = [v for c in AT for v in (c - R, c + R)]
    want[2 * axis:2 * axis] = [LOW, HIGH]
    for ends in ((LOW, HIGH), (HIGH, LOW)):
        rod = builder(R, *ends, *AT)
        assert limits(rod) == near(want)
        assert rod.volume == pytest.approx(math.pi * R ** 2 * RUN)


def test_rod_along_starts_before_its_point():
    rod = L.rod_along((0, *AT), (1, 0, 0), R, HIGH, back=-LOW)
    assert limits(rod)[:2] == near([LOW, HIGH])
    assert limits(rod) == near(limits(L.x_rod(HIGH, LOW, AT, R)))


@pytest.mark.parametrize("builder, axis", [(L.side_profile, "X"), (L.front_profile, "Y"), (L.plan_profile, "Z")])
@pytest.mark.parametrize("points", [TRIANGLE, TRIANGLE[::-1]])
@pytest.mark.parametrize("ends", [(LOW, HIGH), (HIGH, LOW)])
def test_profiles(builder, axis, points, ends):
    solid = builder(points, *ends)
    box = solid.bounding_box()
    assert (getattr(box.min, axis), getattr(box.max, axis)) == near((LOW, HIGH))
    assert solid.volume == pytest.approx(TRIANGLE_AREA * RUN)


def test_rect_and_hull():
    assert L.rect(4, 1, 5, 7).area == pytest.approx(6)
    link = L.hull_yz([(0, 0, R), (RUN, 0, R)], 1, 0)
    assert link.volume == pytest.approx(math.pi * R ** 2 + 2 * R * RUN)


def test_left_and_right():
    right = L.span(1, 3, 0, 1, 0, 1)
    assert L.both(right).volume == pytest.approx(2 * right.volume)
    assert limits(L.on_side(right, 1)) == near(limits(right))
    for left in (L.mirrored(right), L.on_side(right, -1), L.mirror_of(lambda: right)()):
        assert limits(left) == near([-3, -1, 0, 1, 0, 1])


def test_solid_counts():
    unit = L.span(0, 1, 0, 1, 0, 1)
    joined = L.total(iter([unit, L.span(1, 2, 0, 1, 0, 1), L.span(2, 3, 0, 1, 0, 1)]))
    assert len(L.one(joined).faces()) == 6
    with pytest.raises(ShapeError):
        L.one(unit + L.span(2, 3, 0, 1, 0, 1))
    with pytest.raises(ValueError):
        L.single(L.both(L.span(1, 2, 0, 1, 0, 1)))


def test_numbers():
    assert L.polar(R, 90) == pytest.approx((0, R))
    assert L.polar_at(*AT, R, 180) == pytest.approx((AT[0] - R, AT[1]))
    assert all(v > 0 for v in L.catalog_size("servo_cs07"))


def test_tyre():
    radius, width, bore, ribs, height = 15.0, 10.0, 12.0, 20, 1.0
    plain = L.Tyre(radius, width, bore).build()
    assert plain.volume == pytest.approx(math.pi * (radius ** 2 - bore ** 2) * width)
    assert limits(plain)[:2] == near([-width / 2, width / 2])
    ribbed = L.Tyre(radius, width, bore, rib_h=height, ribs=ribs).build()
    staggered = L.Tyre(radius, width, bore, rib_h=height, ribs=ribs, rows=2).build()
    band = math.pi * ((radius - height) ** 2 - bore ** 2) * width
    assert band < ribbed.volume < plain.volume
    assert staggered.volume == pytest.approx(ribbed.volume)
    assert len(staggered.faces()) > len(ribbed.faces())
    assert L.Tyre(radius, width, bore, edge_r=1.0).build().volume < plain.volume


def test_d_shaft_wheel():
    radius, width, shaft, flat = 10.0, 4.0, 3.0, 0.5
    solid = L.DShaftWheel(radius, width, shaft, flat).build()
    assert limits(solid)[:2] == near([0, width])
    assert not solid.is_inside(bd.Vector(1, 0, shaft / 2 - flat - 0.01))
    assert solid.is_inside(bd.Vector(1, 0, shaft / 2 - flat + 0.01))
    holed = L.DShaftWheel(radius, width, shaft, flat, holes=5, hole_r=1.0, hole_pcr=6.0).build()
    assert solid.volume - holed.volume == pytest.approx(5 * math.pi * width)
    assert L.DShaftWheel(radius, width, shaft, flat, teeth=12, tooth_d=1.0, tooth_gap=1.0).build().volume < solid.volume


def test_blind_bore_ends_at_its_depth():
    depth = 4.0
    cutter = L.BlindBore(R, depth, end_r=0.5).at((*AT, HIGH), (0, 0, -1))
    box = cutter.bounding_box()
    assert (box.min.Z, box.max.Z) == near((HIGH - depth, HIGH + L.OVERRUN))
    assert cutter.volume < math.pi * R ** 2 * (depth + L.OVERRUN)


def test_fence():
    gap, wall, root, height = 0.2, 1.0, 0.1, 3.0
    solid = L.Fence(gap, wall, root).at(*AT, 0.0, 10.0, 6.0, height)
    half_x, half_y = 5 + gap + wall, 3 + gap + wall
    assert limits(solid) == near([AT[0] - half_x, AT[0] + half_x, AT[1] - half_y, AT[1] + half_y, -root, height])
    assert solid.volume == pytest.approx((4 * half_x * half_y - 4 * (5 + gap) * (3 + gap)) * (height + root))


def test_switch_seat():
    seat = L.SwitchSeat(length=8.0, width=4.0, slot=(3.0, 1.0), relief=(1.0, 0.2), lift=1.0, root=0.1)
    pad, window = seat.at(*AT, 2.0, cut_from=1.0)
    assert limits(pad) == near([AT[0] - 5, AT[0] + 5, AT[1] - 3, AT[1] + 3, 1.9, 3.0])
    assert limits(window) == near([AT[0] - 1.5, AT[0] + 4.2, AT[1] - 2.2, AT[1] + 2.2, 1.0, 3.0 + L.OVERRUN])
