"""Every spinning weapon kind gets the spinner checks; MR63 bearings come in two widths."""
import json
from pathlib import Path

import pytest

from robot import spec
from robot.checks import Options, verify
from robot.checks.arm_sweep import SPIN_WEAPONS

TPL = Path(__file__).parents[1] / "templates" / "vspin_drisk.json"


def _seen(kind, groups):
    d = json.loads(TPL.read_text())
    next(p for p in d["parts"] if p["kind"] == "weapon")["weapon"]["kind"] = kind
    d["parts"] = [p for p in d["parts"] if p["kind"] != "locking_bar"]
    return {f.id for f in verify(spec.Spec(d), Options(fast=True, only=groups)).findings}


def test_ring_is_judged_like_a_disc():
    groups = ["legal", "spinner"]
    assert "ring" in SPIN_WEAPONS
    assert _seen("ring", groups) == _seen("disc", groups) != _seen("lifter", groups)


@pytest.mark.parametrize("width, good", [(2.0, True), (2.5, True), (3.2, False)])
def test_mr63_widths(width, good):
    d = {"name": "b", "parts": [{"id": "brg", "kind": "bearing", "designation": "MR63ZZ", "at": [0, 0, 10],
                                 "shape": {"type": "cylinder", "radius": 3, "height": width}}]}
    bad = {f.id for f in verify(spec.Spec(d), Options(fast=True, only=["cots"])).findings if not f.passed}
    assert ("cots.dims_mismatch" not in bad) is good
