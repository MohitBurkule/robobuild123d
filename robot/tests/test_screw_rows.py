"""ScrewRow, drill and spec_records: one row cuts the holes and writes the record."""

import math

import pytest

from robot.cad import fastener_catalog as fc
from robot.cad.holes import hole, hole_tool

PLATE_T, HOST_T = 3.0, 12.0
AT, DOWN = (1.0, 2.0, PLATE_T), (0, 0, -1)


def row(**kw):
    return fc.ScrewRow(**{**dict(id="s", size="M2x8", at=AT, axis=DOWN, through=("plate",), into="tub", grip=PLATE_T), **kw})


def block(z0, z1):
    from robot.shapes import box

    return box(-10, 10, -10, 10, z0, z1)


def test_size_and_points():
    s = row()
    assert (s.diameter, s.length) == (2.0, 8.0)
    assert s.point(s.grip) == (1.0, 2.0, 0.0)
    assert s.insert_centre() == (1.0, 2.0, -fc.insert(2.0)[1] / 2)


@pytest.mark.parametrize("size, head, key", [("M2x6", "button", "hex1.3"), ("M2x6", "cap", "hex1.5"), ("M3x8", "button", "hex2"),
                                             ("M1.6x3", "csk", "hex0.9")])
def test_default_key_comes_from_the_catalog(size, head, key):
    assert row(size=size, head=head).key == key
    assert row(size=size, head=head, tool="ph1").key == "ph1"


def test_record_is_the_one_of_the_hole_tool():
    for kw in ({}, {"head": "cap", "opts": {"cbore": 0.5}}, {"head": "csk", "thread": "insert"}, {"thread": "nut", "opts": {"nut": "thin"}}):
        s = row(**kw)
        rec = hole_tool(s.at, s.axis, s.size, s.head, s.thread, grip=s.grip, **s.opts)[1]
        assert s.record() == rec


def test_to_spec_keys():
    d = row(reason="why", before=("lid",), extra={"lock": "threadlock"}).to_spec(material="steel")
    assert d["reason"] == "why" and d["access_before"] == ["lid"] and d["lock"] == "threadlock" and d["material"] == "steel"
    assert d["through"] == ["plate"] and d["threads_into"] == "tub" and d["removable"] is True and d["tool"] == "hex1.3"
    assert not {"reason", "access_before"} & row().to_spec().keys()
    assert row().to_spec(removable=False, threads_into="ins")["threads_into"] == "ins"
    assert fc.spec_records([row()]) == [row().to_spec()]


def test_sunk_head_bears_at_the_row_point():
    rec = row(sunk=0.5).record()
    assert rec.at == pytest.approx(AT)
    assert rec.hole["cbore_depth"] == 0.5


def test_drill_cuts_each_part_by_its_role():
    s = row()
    plate, tub, other = block(0, PLATE_T), block(-HOST_T, 0), block(-HOST_T, PLATE_T)
    assert fc.drill(other, "other", [s]) is other
    clear_r, tap_r = fc.clearance(2.0) / 2, fc.tap_drill(2.0) / 2
    assert plate.volume - fc.drill(plate, "plate", [s]).volume == pytest.approx(math.pi * clear_r**2 * PLATE_T)
    depth = hole(tub, (0, 0, 0), DOWN, s.size, "button", "tapped", side="thread", engage=s.length - s.grip)[1].hole["thread_depth"]
    assert tub.volume - fc.drill(tub, "tub", [s]).volume == pytest.approx(math.pi * tap_r**2 * depth)


def test_drill_hosted_insert_and_own_cutters():
    s = row(into="ins", thread="insert")
    tub = block(-HOST_T, 0)
    assert fc.drill(tub, "tub", [s]) is tub
    assert fc.drill(tub, "tub", [s], hosted=("ins",)).volume < tub.volume
    seen = []

    def mine(q):
        seen.append(q.id)
        return q.head_cutter(q.grip)

    fc.drill(block(0, PLATE_T), "plate", [s], passing=mine)
    assert seen == ["s"]


def test_thread_cutter_defaults_to_the_tip():
    s = row(opts={"cbore": 1.0})
    a = s.thread_cutter()
    b = s.thread_cutter(start=s.grip, engage=1.0 + s.length - s.grip)
    assert a.volume == pytest.approx(b.volume)
    assert s.thread_cutter(engage=2.0).volume < a.volume


def test_bolt_circle():
    pts = fc.bolt_circle(5.0, 4, 90.0, (1.0, 2.0))
    assert pts[0] == pytest.approx((1.0, 7.0)) and pts[1] == pytest.approx((-4.0, 2.0)) and len(pts) == 4
