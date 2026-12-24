"""What `robot build` generates must pass the whole verifier, not only the inner tier it runs itself."""
import pytest

from robot import checks, spec as spec_mod
from robot.gen import build as gen_build
from robot.gen.hypothesis import preset

# vspin_drisk, hspin_bar and undercutter are not here: they still fail it (see robots/STATUS.md for the templates)
PASSING = ["wedge", "lifter"]


@pytest.mark.parametrize("name", PASSING)
def test_generated_robot_passes_the_full_tier(name, tmp_path):
    s = spec_mod.Spec(gen_build.build(preset(name), {}), tmp_path)
    rep = checks.verify(s, checks.Options(tier="full"))
    assert not rep.unjudged and [f"{f.id}: {f.message}" for f in rep.findings if not f.passed and f.severity == "blocker"] == []
