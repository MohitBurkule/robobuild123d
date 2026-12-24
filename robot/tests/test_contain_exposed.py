from types import SimpleNamespace

from conftest import photo_folder

from robot.checks.contain import _exposed_ok


def _p(kind, exposed=True):
    return SimpleNamespace(kind=kind, _extra={"exposed": exposed})


def test_exposed_motor_needs_proven_replica(tmp_path):
    new = SimpleNamespace(raw={})
    claim = {"proven_design": {"robot": "Disector", "source": "builder"}}
    rep = SimpleNamespace(raw=claim, base_dir=photo_folder(tmp_path / "with_photo"))
    (tmp_path / "bare").mkdir()
    no_photo = SimpleNamespace(raw=claim, base_dir=tmp_path / "bare")
    only_word = SimpleNamespace(raw={"proven_design": True}, base_dir=rep.base_dir)
    assert not _exposed_ok(no_photo, _p("weapon_motor")) and not _exposed_ok(only_word, _p("weapon_motor"))
    assert not _exposed_ok(new, _p("weapon_motor"))
    assert _exposed_ok(rep, _p("weapon_motor"))
    assert _exposed_ok(new, _p("battery")) and not _exposed_ok(new, _p("servo", False))
