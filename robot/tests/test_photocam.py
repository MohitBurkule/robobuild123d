"""Pinhole camera search for reference photos (robot.checks.photocam)."""
import numpy as np
import pytest
import trimesh

from robot.checks import photocam as pc
from robot.checks import reference as ref


def _bot():
    """Lopsided on every axis, so no other view gives the same outline."""
    body = trimesh.creation.box((80, 100, 25))
    weapon = trimesh.creation.cylinder(22, 8, sections=40).apply_transform(
        trimesh.transformations.rotation_matrix(np.pi / 2, (0, 1, 0))).apply_translation((15, 60, 8))
    mast = trimesh.creation.box((10, 10, 30)).apply_translation((-30, -35, 20))
    return trimesh.util.concatenate([body, weapon, mast]).triangles


def _photo(cam):
    return pc.Search(_bot(), np.ones((4, 4), bool)).mask(cam)


@pytest.mark.parametrize("cam,view", [((52, 33, 5, 0.3), "front_right_iso"), ((140, 20, -6, 0.1), "front_left_iso"),
                                      ((275, 40, 0, 0.35), "rear"), ((270, 80, 0, 0.2), "top")])
def test_finds_the_camera_of_a_photo(cam, view):
    S = pc.Search(_bot(), _photo(cam))
    fit = pc.best(S, pc.windows(view))
    assert S.compare(fit.cam)[0]["iou"] > 0.92
    assert pc.cam_name(fit.cam).startswith(view)


def test_camera_stays_inside_the_declared_view():
    S = pc.Search(_bot(), _photo((52, 33, 0, 0.2)))
    for view in ("rear", "left", "front_left_iso"):
        (lo, hi), (e0, e1) = pc.windows(view)[0][1:]
        az, el, roll, inv = pc.best(S, pc.windows(view)).cam
        assert lo <= az <= hi and e0 <= el <= e1 and abs(roll) <= pc.ROLL_MAX and 0 <= inv <= 1 / pc.MIN_DIST
    el = pc.best(S, pc.windows("front_right_iso", 60)).cam[1]
    assert 45 <= el <= 75


def test_wrong_side_scores_clearly_worse():
    S = pc.Search(_bot(), _photo((52, 33, 0, 0.2)))
    right = pc.best(S, pc.windows("front_right_iso")).iou
    assert right - pc.best(S, pc.windows("rear_left_iso")).iou > 0.06
    assert pc.best(S, pc.other_views("rear_left_iso")).iou > 0.9   # finds the true side when the label is wrong


def test_never_mirrored_and_rear_only_when_allowed():
    assert pc.other_views("top") == pc.other_views(None) == []
    assert all(w[1] == (-15, 195) for w in pc.windows()[:1]) and pc.windows(None, None, True)[0][1] is None
    S = pc.Search(_bot(), _photo((60, 30, 0, 0.0))[:, ::-1])
    assert pc.best(S, pc.windows("front_right_iso")).iou < 0.9


def test_coarse_triangles_keep_the_outline():
    m = trimesh.creation.icosphere(5, 40)
    C = pc.coarse(m.triangles, 2.0)
    assert len(C) < len(m.faces) * 0.6
    a, b = (pc.outline(*pc.project(T, 40, 20, 30, 0, 0.2), 200) for T in (m.triangles, C))
    assert ref.compare(a, b)[0]["iou"] > 0.96


def test_warp_shows_the_same_picture():
    T, cam = _bot(), (52, 33, 5, 0.3)
    W = pc.Warp(T, cam)(T)
    assert ref.compare(pc.outline(W[..., 0], W[..., 1], 300), _photo(cam))[0]["iou"] > 0.99


def test_thin_tip_leaves_no_blank_rows():
    """A fork tip too thin to draw used to leave blank rows under the outline, and the search aligned on those."""
    body = np.array([[[0, 0], [100, 0], [100, 40]], [[0, 0], [100, 40], [0, 40]]], float)
    tip = np.array([[[100, 0], [101, -3], [101, -2.999]]])
    T = np.concatenate([body, tip])
    m = pc.outline(T[:, :, 0], T[:, :, 1], 160)
    assert m.any(1).all() and m.any(0).all()
