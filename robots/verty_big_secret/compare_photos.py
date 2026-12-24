"""Draw every build through the solved camera of its photo: `python3 robots/verty_big_secret/compare_photos.py`.

Writes renders/compare_aws<NN>.png (photo | CAD | outline difference) here and in ../verty_big_secret_aws72, and prints the outline
match for the solved cameras. The verifier's likeness score fits its own camera.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VLS = HERE.parent / "verty_little_secret"


def main():
    sys.path.insert(0, str(VLS))
    spec = importlib.util.spec_from_file_location("vls_compare_photos", VLS / "compare_photos.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    for folder in (HERE, HERE.parent / "verty_big_secret_aws72"):
        tool.HERE = folder
        tool.main()


if __name__ == "__main__":
    main()
