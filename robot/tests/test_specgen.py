"""robot.specgen: the record helpers the robots' make_spec.py files share."""
import json

import pytest

from robot import specgen as S

FILE = "src/build_x.py"


def test_numbers():
    assert S.rounded((1, 2.000049)) == [1.0, 2.0]
    assert S.rounded([[1, 2], (3.123456, 4)]) == [[1.0, 2.0], [3.1235, 4.0]]
    assert json.dumps(S.tidy([1, 2.123456])) == "[1, 2.1235]"
    assert json.dumps(S.floats([1, 2.123456])) == "[1.0, 2.123456]"


def test_shifted_takes_a_point_or_three_numbers():
    at = S.shifted((0, 0, -6.2))
    assert at(1, 2, 6.2) == at((1, 2, 6.2)) == [1, 2, 0.0]
    with pytest.raises(ValueError):
        at(1, 2)


def test_ordered_puts_the_rest_at_the_star_and_drops_none():
    fields = {"x": 1, "b": 2, "a": 3, "y": 4, "c": None}
    assert list(S.ordered(fields, "a * b c")) == ["a", "x", "y", "b"]


def test_maker_model_last():
    parts = []
    made = S.maker(FILE, "model", "at", into=parts)
    out = made("wheel_r", "wheel", "wheel", [1, 2, 3], material="tpu")
    assert parts == [out]
    assert json.dumps(out) == json.dumps({
        "id": "wheel_r", "kind": "wheel", "at": [1.0, 2.0, 3.0], "rot": [0.0, 0.0, 0.0], "material": "tpu",
        "shape": {"type": "model", "file": FILE, "params": {"part": "wheel"}}})
    assert made("tub", "structure")["shape"]["params"] == {"part": "tub"}


def test_only_printed_parts_get_an_orientation():
    made = S.maker(FILE, "material", "process", "up", order=S.MODEL_FIRST, when_printed={"solid_fraction": 1.0})
    printed, cut = made("tub", "structure", "petg", "fdm", "-z"), made("lid", "structure", "pc", "laser", "-z")
    assert printed["print_orientation"] == "-z" and printed["solid_fraction"] == 1.0
    assert "print_orientation" not in cut and "solid_fraction" not in cut


def test_model_params():
    made = S.maker(FILE, "side", params={"rev": "abc"}, param_fields=("side",), side=None)
    assert made("arm", "other", -1)["shape"]["params"] == {"part": "arm", "rev": "abc", "side": -1}
    out = made("arm", "other")
    assert out["shape"]["params"] == {"part": "arm", "rev": "abc"} and "side" not in out


def test_default_may_depend_on_the_call():
    made = S.maker(FILE, rot=lambda f: [10 if f["id"] == "tub" else 0, 0, 0])
    assert made("tub", "structure")["rot"] == [10.0, 0.0, 0.0]
    assert made("lid", "structure")["rot"] == [0.0, 0.0, 0.0]
    assert made("tub", "structure", rot=[5, 0, 0])["rot"] == [5.0, 0.0, 0.0]


def test_calls_do_not_share_lists():
    made = S.maker(FILE, rot_as=S.tidy)
    made("a", "other")["rot"][0] = 90
    assert made("b", "other")["rot"] == [0, 0, 0]


def test_bad_calls():
    cots = S.buyer("at", "rot")
    with pytest.raises(TypeError, match="missing: at"):
        cots("esc", "esc", "nano")
    with pytest.raises(TypeError, match="given twice: at"):
        cots("esc", "esc", "nano", [0, 0, 0], at=[1, 1, 1])
    with pytest.raises(TypeError, match="positional"):
        cots("esc", "esc", "nano", [0, 0, 0], [0, 0, 0], "extra")


def test_wire_leaves_out_an_empty_route():
    wire = S.wirer(external=True)
    assert wire("w", "a.x", "b.y", "power", 22) == {
        "id": "w", "from": "a.x", "to": "b.y", "kind": "power", "awg": 22, "slack_mm": S.SLACK_MM, "external": True}
    assert wire("w", "a.x", "b.y", "power", 22, [[1, 2, 3]])["via"] == [[1.0, 2.0, 3.0]]
    assert S.wirer("awg", "kind", "slack")("w", "a", "b", 22, "motor", 5)["slack_mm"] == 5


def test_overlap_note():
    assert S.overlapper(note=" [expires 2028-12-31]")("a", "b", 0.2, "why")["reason"] == "why [expires 2028-12-31]"


@pytest.mark.parametrize("collects", [True, False])
def test_insert_writes_part_joint_and_overlap(collects):
    parts, connections, overlaps = [], [], []
    cots = S.buyer("at", "rot", into=parts if collects else None)
    insert = S.inserter(cots, S.connector(into=connections), S.overlapper(into=overlaps), into=None if collects else parts)
    insert("ins", "tub", [0, 0, 1], parent="lid")
    assert [(p["id"], p["catalog"], p["retained"], p["parent"]) for p in parts] == [("ins", S.INSERT_ID, "press_fit", "lid")]
    assert connections[0]["interference_mm"] == S.INSERT_GRIP_MM and overlaps[0]["max_depth_mm"] == S.INSERT_MELT_MM


def test_revolute():
    assert S.revolute((0, 1, 2)) == {"kind": "revolute", "axis": [1, 0, 0], "pivot": [0.0, 1.0, 2.0], "min": 0, "max": 360, "default": 0}


def test_write_spec(tmp_path, capsys):
    path = S.write_spec(tmp_path, {"name": "X", "parts": [{}]}, end="\n")
    assert path.read_text() == '{\n "name": "X",\n "parts": [\n  {}\n ]\n}\n'
    assert "1 parts, 0 fasteners" in capsys.readouterr().out


def test_screwer():
    screws = []
    screw = S.screwer(into=screws, head="button", tool="ph1")
    out = screw("s0", "M2x6", (0, 0, 5), S.DOWN, ["lid"], "ins_0", access_before=["arm"])
    assert screws == [out]
    assert list(out) == [*S.FASTENER_ORDER.split()[:-1], "access_before"]
    assert out["at"] == [0.0, 0.0, 5.0] and out["removable"] is True and out["material"] == "steel"


def test_holes_are_measured_and_fixed(tmp_path, monkeypatch):
    records = {"s0": {"d": 2.0, "into": "nut", "grip": 3.0}, "s1": {"d": 2.0, "into": "insert", "grip": 1.0}}
    monkeypatch.setattr("robot.fasten_fill.measured", lambda path: records)
    spec = {"name": "X", "fasteners": [{"id": "s0"}, {"id": "s1"}, {"id": "s2", "hole": {"d": 3.0}}]}
    path = S.write_spec(tmp_path, spec, holes=True, hole_fixes={"s0": S.surface_nut(2.80001)})
    holes = [f["hole"] for f in json.loads(path.read_text())["fasteners"]]
    assert holes == [{"d": 2.0, "into": "nut", "grip": 3.0, "nut_fit": "surface", "nut_z": 2.8}, records["s1"], {"d": 3.0}]
    assert "hole" not in spec["fasteners"][0]
    with pytest.raises(ValueError, match="s9"):
        S.write_spec(tmp_path, spec, holes=True, hole_fixes={"s9": {"grip": 1}})
