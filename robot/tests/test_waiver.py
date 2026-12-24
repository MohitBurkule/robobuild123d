"""Per-fastener waivers (robot/checks/waiver.py)."""

import pytest

from robot.checks import waiver
from robot.finding import BLOCKER, WARNING, fail
from robot.spec import Spec

REVRON = {"reference_bom": {"parts": {"RV14": 1}}}
GOOD = "RV14 switch screw is a self-tapper per RVRN reference, no hole record"


@pytest.fixture(autouse=True)
def files(monkeypatch):
    monkeypatch.setattr(waiver, "reference_on_file", lambda spec: True)   # judged in test_no_shortcuts.py


def _run(waive, fid="fs1", group="fastener", check="fastener.hole_record.length", reference=REVRON):
    spec = Spec({"fasteners": [{"id": "fs1", "waive": waive}, {"id": "fs2"}], **reference})
    f = fail(check, group, BLOCKER, "t", "m").on(fid)
    return f, waiver.apply(spec, [f])


def test_valid_waiver_downgrades():
    f, used = _run({"fastener.hole_record": GOOD})
    assert f.severity == WARNING and f"waived: {GOOD}" in f.message
    assert used == [{"fastener": "fs1", "check": f.id, "reason": GOOD, "valid": True}]


def test_no_reason_blocks():
    f, used = _run({"fastener.hole_record": ""})
    assert f.severity == BLOCKER and waiver.INVALID in f.message and not used[0]["valid"]


def test_no_citation_blocks():
    f, _ = _run({"fastener.hole_record": "the screw is fine, trust me, really long reason"})
    assert f.severity == BLOCKER and waiver.INVALID in f.message


def test_other_fastener_unaffected():
    f, used = _run({"fastener.hole_record": GOOD}, fid="fs2")
    assert f.severity == BLOCKER and not used


def test_forbidden_group_unaffected():
    for g in sorted(waiver.FORBIDDEN):
        f, used = _run({g: GOOD}, group=g, check=f"{g}.x")
        assert f.severity == BLOCKER and not used


def test_another_robots_reference_proves_nothing():
    for ref in ({}, {"reference_bom": {"parts": {"BB01": 1}}}):
        f, used = _run({"fastener.hole_record": "RV14 has a self-tapper with no hole record here"}, reference=ref)
        assert f.severity == BLOCKER and not used[0]["valid"], ref


def test_measured_strength_is_never_waived():
    for check in waiver.MEASURED:
        f, used = _run({check: GOOD}, group=check.split(".")[0], check=check)
        assert f.severity == BLOCKER and not used


def test_a_group_name_waives_nothing():
    f, used = _run({"fastener": GOOD})
    assert f.severity == BLOCKER and not used
