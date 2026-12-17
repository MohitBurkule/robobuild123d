"""`robot hollow`: cores and analytic insets (STRUGGLES.md: solid kit chassis blew the mass budget)."""
from robot.look_hollow import _keep, cores, inset


def test_cores_strip_cuts_and_keep_places():
    box = {"type": "box", "size": [10, 10, 10]}
    s = {"type": "subtract", "base": {"type": "union", "items": [
        {"type": "place", "shape": box, "at": [1, 2, 3], "rot": [0, 0, 0]}, {"type": "cylinder", "radius": 5, "height": 9}]},
        "cut": [box]}
    c = cores(s)
    assert len(c) == 2 and c[0]["type"] == "place" and c[0]["at"] == [1, 2, 3]


def test_inset_shrinks_each_type():
    assert inset({"type": "box", "size": [20, 10, 8]}, 2)["size"] == [16, 6, 4]
    assert inset({"type": "box", "size": [20, 10, 3]}, 2) is None  # too thin to hollow
    p = inset({"type": "prism", "points": [[0, 0], [20, 0], [20, 10], [0, 10]], "height": 10}, 1)
    xs = [x for x, _ in p["points"]]
    assert min(xs) == 1 and max(xs) == 19 and p["height"] == 8


def test_keep_is_cylinder_for_round_parts():
    k = _keep([-5, -10, -10], [5, 10, 10], 1.5)  # a wheel: 20 x 20 round section, axis x
    assert k["shape"]["type"] == "cylinder" and k["shape"]["radius"] == 11.5
    assert _keep([0, 0, 0], [30, 20, 10], 1)["shape"]["type"] == "box"
