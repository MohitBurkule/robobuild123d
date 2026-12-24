import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


@pytest.fixture
def reference_files(monkeypatch):
    """The reference a test's waiver cites counts as on file; test_no_shortcuts.py judges that rule itself."""
    from robot.checks import waiver

    monkeypatch.setattr(waiver, "reference_on_file", lambda spec: True)


def photo_folder(path):
    """A robot folder with one reference photo, as a sourced copy must have."""
    (path / "reference").mkdir(parents=True, exist_ok=True)
    (path / "reference" / "front.jpg").write_bytes(b"")
    return path
