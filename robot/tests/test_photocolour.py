"""likeness.part_colour: the photo's colour of each part, through the fitted camera."""
import numpy as np
import pytest

from robot import spec
from robot.checks import photocolour as pc
from robot.world import World, resolve

CAM = (60.0, 35.0, 0.0, 0.2)
FLOOR = (30, 120, 60)


def robot(tmp_path, **colour):
    parts = [("tub", "#c03020", [0, 0, 0], [80, 80, 12], "pla"), ("deck", "#202020", [0, 0, 16], [60, 60, 20], "pla")]
    d = {"name": "t", "parts": [{"id": i, "kind": "structure", "material": m, "process": "fdm", "color": colour.get(i, c), "at": at,
                                 "shape": {"type": "box", "size": size}} for i, c, at, size, m in parts]}
    return World.start(resolve(spec.Spec(d, tmp_path), fast=True))


def photo(world, scale=2):
    """A picture of the robot on a green floor from CAM, with its mask."""
    ids, M = pc.part_map(world, CAM)
    lut = np.array([[int(v) for v in list(world.body(i).color)[:3]] for i in ids] + [FLOOR], float)
    M = np.pad(M, 20, constant_values=-1).repeat(scale, 0).repeat(scale, 1)
    return lut[M], M >= 0


def test_the_same_colours_pass_whatever_the_light(tmp_path):
    w = robot(tmp_path)
    img, mask = photo(w)
    assert pc.faults(w, CAM, img, mask) == [] and pc.faults(w, CAM, img * 0.7, mask) == []


@pytest.mark.parametrize("part, colour, word", [("tub", "#2040c0", "hue"), ("deck", "#e0e0e0", "darker"), ("tub", "#808080", "grey in the model")])
def test_a_part_in_another_colour_is_named(tmp_path, part, colour, word):
    img, mask = photo(robot(tmp_path))
    bad = pc.faults(robot(tmp_path, **{part: colour}), CAM, img, mask)
    assert [f[0] for f in bad] == [part] and word in bad[0][4]


def test_reflections_clear_sheet_and_bare_metal_are_no_fault(tmp_path):
    img, mask = photo(robot(tmp_path, deck="#28a050"))               # the green floor shows on a grey part
    w = robot(tmp_path, deck="#909090")
    assert pc.faults(w, CAM, img, mask) == []
    img, mask = photo(robot(tmp_path, deck="#101010"))
    w = robot(tmp_path, deck="#e0e8e8")
    assert pc.faults(w, CAM, img, mask) != []
    assert pc.faults(w, CAM, img, mask, clear={"deck"}) == [] == pc.faults(w, CAM, img, mask, metal={"deck"})
