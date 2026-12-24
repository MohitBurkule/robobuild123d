import math

import build123d as bd
import pytest

from robot.cad import rounding as R

FLOOR, TOP = 2.0, 10.0


def tray():
    """20 x 16 x 10 tray with 2 mm walls: 4 upright inside corners and 4 round the floor."""
    return (bd.Pos(0, 0, TOP / 2) * bd.Box(20, 16, TOP) - bd.Pos(0, 0, FLOOR + TOP / 2) * bd.Box(16, 12, TOP)).solids()[0]


def corner_loss(r, length):
    """Material a fillet adds along a square corner."""
    return (1 - math.pi / 4) * r * r * length


def one(shape):
    assert shape.is_valid and len(shape.solids()) == 1
    return shape.solids()[0]


def test_inside_edges_are_the_concave_ones():
    assert len(R.inside_edges(tray())) == 8
    assert R.inside_edges(bd.Solid.make_box(5, 5, 5)) == []
    assert len(R.inside_edges(tray(), R.along("Z"))) == 4


def test_min_turn_leaves_shallow_bends():
    bend = math.tan(math.radians(30))
    s = bd.extrude(bd.make_face(bd.Polyline((-10, 0), (0, 0), (10, 10 * bend), (10, -5), (-10, -5), close=True)), 4).solids()[0]
    assert len(R.inside_edges(s)) == 1
    assert R.inside_edges(s, min_turn=R.NOTCH_TURN) == []


def test_picks():
    s = tray()
    floor = R.inside_edges(s, R.at_mid(lambda p: p.Z < FLOOR + 1))
    assert len(floor) == 4
    assert len(R.inside_edges(s, R.somewhere(lambda p: p.Z < FLOOR + 1))) == 8
    assert len(R.inside_edges(s, R.everywhere(lambda p: p.Z < FLOOR + 1))) == 4
    assert len(R.inside_edges(s, R.near([(8, 6, 6)], 0.5))) == 1
    assert len(R.inside_edges(s, R.along("Z", lambda p: p.X > 0))) == 2


def test_chains_join_edges_that_touch():
    s = tray()
    assert [len(c) for c in R.chains(R.inside_edges(s))] == [8]
    assert [len(c) for c in R.chains(R.inside_edges(s, R.along("Z")))] == [1] * 4


@pytest.mark.parametrize("options", [{"refind": True}, {"passes": 3}, {"passes": 3, "shrink": 0.02}])
def test_soften_rounds_every_corner(options):
    s = tray()
    out = one(R.soften(s, 1.0, **options))
    assert R.inside_edges(out, min_turn=R.NOTCH_TURN) == []
    assert out.volume > s.volume
    assert R.closed_mesh()(s, out)


def test_soften_upright_radius():
    s = tray()
    out = one(R.soften(s, 1.0, R.along("Z"), upright=1.5))
    assert out.volume - s.volume == pytest.approx(4 * corner_loss(1.5, TOP - FLOOR), rel=1e-3)


def test_soften_keeps_what_cannot_take_the_radius():
    s = tray()
    assert one(R.soften(s, 50.0)).volume == pytest.approx(s.volume)


def test_round_switch(monkeypatch):
    monkeypatch.setattr(R, "ROUND", False)
    s = tray()
    assert one(R.soften(s, 1.0)).volume == pytest.approx(s.volume)


@pytest.mark.parametrize("fn", [R.round_inside, R.soften_closed])
def test_axis_first(fn):
    s = tray()
    out = one(fn(s, 1.0))
    assert R.inside_edges(out, min_turn=R.NOTCH_TURN) == []


def test_soften_strict_rounds_a_connected_set():
    s = tray()
    assert one(R.soften_strict(s, 1.0, R.along("Z"))).volume - s.volume == pytest.approx(4 * corner_loss(1.0, 8), rel=1e-3)


def test_ease_falls_back_to_a_radius_that_fits():
    s = tray()
    out = one(R.ease(s, (50.0, 1.0), R.along("Z")))
    assert out.volume - s.volume == pytest.approx(4 * corner_loss(1.0, TOP - FLOOR), rel=1e-3)


def test_ease_variants():
    s = tray()
    for out in (R.ease(s, (1.0,), together=True), R.ease(s, (1.0,), upright=R.AXIS_R, passes=4, checks=(R.no_new_slivers,)),
                R.ease_many(s, (1.0,), R.along("Z")), R.blend(s, 1.0, R.along("Z"))):
        assert one(out).volume > s.volume


def test_ease_wants_one_solid():
    two = bd.Box(1, 1, 1) + bd.Pos(5, 0, 0) * bd.Box(1, 1, 1)
    with pytest.raises(ValueError, match="one solid"):
        R.ease(two, (0.1,))


def test_checks_reject():
    s = tray()
    mids = [e @ 0.5 for e in R.inside_edges(s, R.along("Z"))]
    assert R.fillet_at(s, mids, 1.0, checks=(R.fills, R.steady)) is not None
    assert R.fillet_at(s, mids, 1.0, checks=(lambda before, after: False,)) is None
    assert R.fillet_at(s, [bd.Vector(99, 0, 0)], 1.0) is None


def test_rounded_cutter():
    box = bd.Solid.make_box(10, 8, 6)
    assert len(R.rounded(box, 1.0).faces()) == 26
    top = R.rounded(box, 1.0, skip_top=True)
    assert len([e for e in top.edges() if min(v.Z for v in e.vertices()) > 5.9]) == 8      # flat top, round upright corners
    assert len(R.rounded(box, 1.0, floor_only=True).faces()) < len(top.faces())


def test_sketch_notches():
    ell = bd.Rectangle(10, 10) - bd.Pos(5, 5) * bd.Rectangle(10, 10)
    for out in (R.round_notches(ell, 1.0), R.soften_plan(ell, 1.0)):
        assert out.area - ell.area == pytest.approx(corner_loss(1.0, 1.0), rel=1e-3)
    assert ell.area - R.round_notches(ell, 1.0, notch=False).area == pytest.approx(5 * corner_loss(1.0, 1.0), rel=1e-3)
