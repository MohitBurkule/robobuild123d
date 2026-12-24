import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def photo_folder(path):
    """A robot folder with one reference photo, as a sourced copy must have."""
    (path / "reference").mkdir(parents=True, exist_ok=True)
    (path / "reference" / "front.jpg").write_bytes(b"")
    return path
