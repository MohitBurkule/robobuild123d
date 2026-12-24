"""robot.cad.four_wheel: the shared inside of the four-motor box robots."""
import math

import pytest

from robot.cad.four_wheel import Drive, Gearmotor, WedgePlate
from robot.catalog import find
from robot.checks import process
from robot.shapes import to_solid

DRIVE = Drive(bay_x=33, wall=1.6, axles=(-19.0, -80.0), floor_z=-9.6, lid_z=11.2, wheel_x=40, wheel_r=14, wheel_w=8, hub_r=11, treads=12, tread_h=0.8)


def test_gearmotor_matches_the_catalog():
    m = Gearmotor()
    entry = find(m.catalog)
    box = to_solid(entry.shape).bounding_box()
    assert (box.min.X, box.max.X, box.max.Y, box.max.Z) == pytest.approx((-m.tail, m.shaft_end, m.long_half, m.short_half))
    assert entry.shaft["at"][0] == pytest.approx(m.face) and entry.shaft["dia"] == pytest.approx(m.shaft_d)


def test_hub_and_tyre_are_single_solids_that_nest():
    hub, tyre = DRIVE.hub(), DRIVE.tyre()
    assert hub.is_valid and tyre.is_valid
    assert (hub & tyre) is None or (hub & tyre).volume == pytest.approx(0, abs=1e-6)
    assert tyre.volume < math.pi * (14**2 - 11**2) * 8


@pytest.mark.parametrize("flat", [False, True])
def test_cradle_leaves_the_motor_free(flat):
    m = Gearmotor(flat=flat)
    d = Drive(**{**DRIVE.__dict__, "motor": m})
    x0, x1 = d.motor_x - m.tail, d.motor_x + m.face
    for rib in d.cradles(-10) + d.hold_downs(12):
        for s in rib.solids():
            b = s.bounding_box()
            apart = b.max.X <= x0 or b.min.X >= x1 or b.min.Z >= m.half_z or b.max.Z <= -m.half_z or any(
                b.min.Y >= y + m.half_y or b.max.Y <= y - m.half_y for y in [min(d.axles, key=lambda a: abs(a - s.center().Y))])
            assert apart


def test_wedge_plate_is_a_foldable_sheet_on_its_slope():
    w = WedgePlate((0, 9), (20, -11), 39, 1.5, 1.5, 60, ((9, 10), (9, 18)))
    plate = w.build()
    problems, info = process.analyse_sheet_bent(plate, "aluminium", [])
    assert not problems and info["bends"] == 2
    assert w.point(w.length) == pytest.approx((20, -11))
    assert (plate & w.nose(-10, -8, 30)) is None or (plate & w.nose(-10, -8, 30)).volume == pytest.approx(0, abs=1e-6)
