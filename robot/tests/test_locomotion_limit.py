"""A robot that drives on wheels is a roller (150 g), whatever word its `locomotion` uses (STRUGGLES.md #1)."""
from types import SimpleNamespace as NS

from robot.checks.mass import is_roller


def _spec(loco, kinds):
    return NS(locomotion=loco, parts=[NS(kind=k) for k in kinds])


def test_wheel_words_are_roller():
    for w in ("wheels", "wheeled", "tracks", "roller", None, "anything"):
        assert is_roller(_spec(w, ["structure"]))


def test_walker_with_wheels_is_roller():
    assert is_roller(_spec("walker", ["structure", "wheel"]))


def test_true_walker_keeps_bonus():
    assert not is_roller(_spec("walker", ["structure", "structure"]))
    assert not is_roller(_spec("shuffler", ["structure"]))
