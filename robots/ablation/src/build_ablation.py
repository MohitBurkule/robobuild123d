"""Entry point for spec.json model references; run it to regenerate spec.json."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ablation.assembly import build, write_poses, write_spec  # noqa: E402, F401

if __name__ == "__main__":
    for name, file in (("main", "spec.json"), ("aws76", "spec_aws76.json")):
        write_spec(Path(__file__).resolve().parents[1] / file, name)
    write_poses(Path(__file__).resolve().parents[1] / "REFERENCE.json")
