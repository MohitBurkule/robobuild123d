"""arch.com_support: a robot whose mass lies ahead of its wheels leans onto its front, if there is a front to lean on."""
import numpy as np
import pytest

from robot.checks.architecture import resting_pose


def _box(x, y, z):
    return np.array([[a, b, c] for a in x for b in y for c in z], float)


WHEELS = np.vstack([_box((x, x + 8), (9, 13), (0, 24)) for x in (-50, 42)])   # contact line at y 11
COM = np.array([0, 33, 15.0])


def _tips(height):
    return np.vstack([_box((x, x + 4), (90, 96), (height, height + 2)) for x in (-30, 26)])


def test_leans_onto_fork_tips():
    deg, com, hull = resting_pose(np.vstack([WHEELS, _tips(5.0)]), COM)
    assert deg == pytest.approx(np.degrees(np.arctan2(5.0, 83)), abs=0.7)
    assert hull.geom_type == "Polygon"


def test_nothing_in_front_tips_over():
    assert resting_pose(WHEELS, COM) is None
    assert resting_pose(np.vstack([WHEELS, _tips(20.0)]), COM) is None            # would lean 13 deg
    behind = _box((-20, 20), (-60, -50), (3, 6))
    assert resting_pose(np.vstack([WHEELS, behind]), COM) is None                 # the skid is on the wrong side


def test_mass_ahead_of_the_front_contact_still_tips():
    assert resting_pose(np.vstack([WHEELS, _tips(5.0)]), np.array([0, 120, 15.0])) is None
