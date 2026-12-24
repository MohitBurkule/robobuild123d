"""`robot fleet`: which robots a change touches, and when a blocker is news."""

import json

from robot import fleet

ALL = ["robots/a/spec.json", "robots/a/spec_wedge.json", "robots/b/spec.json"]


def test_a_robot_change_verifies_every_build_of_that_robot_only():
    assert fleet.touched(["robots/a/params.py", "README.md"], ALL) == ALL[:2]
    assert fleet.touched(["robots/b/reference/front.jpg"], ALL) == ALL[2:]


def test_shared_code_verifies_all_and_papers_nothing():
    assert fleet.touched(["robot/checks/mass.py"], ALL) == ALL and fleet.touched(["src/build123d/geometry.py"], ALL) == ALL
    assert not fleet.touched(["robot/tests/test_mass.py", "robot/GUIDE.md", "robots/a/README.md", "robots/a/renders/iso.png", "robots/STATUS.json"], ALL)


def test_shards_cover_every_build_once():
    for n in (0, 1, 9, 150, 500):
        k = fleet.shards(n)
        assert k <= fleet.MAX_SHARDS and sorted(x for i in range(k) for x in range(n)[i::k]) == list(range(n))


def test_only_a_blocker_beyond_the_known_ones_is_new():
    known = {"robots/a/spec.json": {"mass.limit": 1, "wire.sharp": 3}}
    row = lambda **b: {"build": "robots/a/spec.json", "blockers": b, "examples": {}}
    assert not fleet.worse([row(**{"mass.limit": 1, "wire.sharp": 2})], known)
    assert fleet.worse([row(**{"wire.sharp": 4})], known) == [("robots/a/spec.json", "wire.sharp", 4, 3)]
    assert fleet.worse([row(**{"arch.x": 1})], known) and "**new** `arch.x`" in fleet.table([row(**{"arch.x": 1})], known)


def test_status_file_keeps_builds_not_run_and_drops_deleted_ones(tmp_path):
    for n in "ab":
        (tmp_path / "robots" / n).mkdir(parents=True)
        (tmp_path / "robots" / n / "spec.json").write_text("{}")
    path = tmp_path / "robots" / "STATUS.json"
    row = lambda n, b: {"build": f"robots/{n}/spec.json", "blockers": b, "examples": {}, "seconds": 5}
    fleet.save_status([row("a", {"x": 1}), row("b", {}), row("gone", {"y": 1})], path)
    fleet.save_status([row("b", {"z": 2})], path)
    assert fleet.load_status(path) == {"robots/a/spec.json": {"x": 1}, "robots/b/spec.json": {"z": 2}}
    assert "seconds" not in json.loads(path.read_text())["builds"][0] and "0 of 2 builds pass" in path.with_suffix(".md").read_text()


def test_a_crashed_or_stuck_verify_is_red(tmp_path):
    (tmp_path / "spec.json").write_text("not json")
    assert fleet.verify(str(tmp_path / "spec.json"))["blockers"] == {"fleet.no_verdict": 1}


def test_the_templates_are_judged_too():
    from robot import fleet
    b = fleet.builds()
    assert "robot/templates/wedge_2wd.json" in b and not any("templates/revron" in x for x in b)
    a = (fleet.ROOT / "robot/templates/wedge_2wd.json").read_text()
    assert a == (fleet.ROOT / "robots/wedge_2wd/spec.json").read_text()      # the start is the reference robot, which passes the full tier
