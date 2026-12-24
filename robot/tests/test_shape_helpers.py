"""Drawing helpers of robot.shapes that the robots' model files share."""

import math

import pytest

from robot import shapes as S

TRI = [(0, 0), (4, 0), (0, 3)]
CUBE = [(x, y, z) for x in (0, 10) for y in (0, 10) for z in (0, 10)]


def bounds(s):
    b = s.bounding_box()
    return pytest.approx([*b.min, *b.max], abs=1e-6)


def test_box_takes_limits_in_any_order():
    assert [0, 1, 2, 3, 5, 7] == bounds(S.box(3, 0, 1, 5, 7, 2))
    assert [0, 1, 2, 3, 5, 7] == bounds(S.solid_box((3, 0), (1, 5), (7, 2)))


@pytest.mark.parametrize("rod, want", [
    (S.rod_x(1, 5, 2, 3, 4), [2, 2, 3, 5, 4, 5]), (S.rod_y(1, 5, 2, 3, 4), [2, 2, 3, 4, 5, 5]), (S.rod_z(1, 5, 2, 3, 4), [2, 3, 2, 4, 5, 5]),
    (S.solid_rod_x(1, 5, 2, 3, 4), [2, 2, 3, 5, 4, 5]), (S.solid_rod_z(1, 3, 4, 2, 5), [2, 3, 2, 4, 5, 5]),
    (S.solid_rod(1, (2, 3, 4), (1, 0, 0), 3), [2, 2, 3, 5, 4, 5])])
def test_rods(rod, want):
    assert want == bounds(rod)
    assert rod.volume == pytest.approx(3 * math.pi)


@pytest.mark.parametrize("points", [TRI, TRI[::-1]])
def test_prisms_run_between_their_limits_whichever_way_the_outline_turns(points):
    for make, want in ((S.prism_x, [1, 0, 0, 3, 4, 3]), (S.prism_y, [0, 1, 0, 4, 3, 3]), (S.prism_z, [0, 0, 1, 4, 3, 3])):
        for a, b in ((1, 3), (3, 1)):
            assert want == bounds(make(points, a, b))
            assert make(points, a, b).volume == pytest.approx(12)
    assert [1, 10, 20, 3, 14, 23] == bounds(S.prism_x(points, 1, 3, at=(10, 20)))


def test_slabs_round_all_or_some_corners():
    square = [(0, 0), (4, 0), (4, 4), (0, 4)]
    lost = 1 - math.pi / 4
    assert S.slab_z(square, 0, 1, fillet=1).volume == pytest.approx(16 - 4 * lost)
    assert S.slab_x(square, 0, 1, fillet=1, only=[0]).volume == pytest.approx(16 - lost)


def test_one_raises_on_pieces():
    a, b = S.box(0, 1, 0, 1, 0, 1), S.box(5, 6, 0, 1, 0, 1)
    for clean in ("", "first", "last"):
        assert S.one(a, clean).volume == pytest.approx(1)
    with pytest.raises(ValueError, match="got 2"):
        S.one(a + b)


def test_mirror_helpers():
    a = S.box(1, 2, 0, 1, 0, 1)
    assert [-2, 0, 0, -1, 1, 1] == bounds(S.for_side(a, -1))
    assert S.for_side(a, 1) is a
    assert S.both(a).volume == pytest.approx(2)


def test_convex_cavity_walls():
    assert S.convex(CUBE).volume == pytest.approx(1000)
    assert S.convex(CUBE, wall=1).volume == pytest.approx(8 * 8 * 8)
    assert [1, 1, 2, 9, 9, 13] == bounds(S.convex(CUBE, wall=1, top=-3, bottom=2))


def test_touches():
    edge = S.box(0, 1, 0, 1, 0, 1).edges()[0]
    assert S.touches(edge, (0.5, 0.5, 0.5), (1, 1, 1), 0.1)
    assert not S.touches(edge, (9, 9, 9), (1, 1, 1), 0.1)
