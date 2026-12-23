"""Entry point named by spec.json: `build(part=...)` returns one printed solid; running it rewrites spec.json."""

import sys
from pathlib import Path

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from little_sytes.make_spec import build, main  # noqa: E402, F401

if __name__ == "__main__":
    main()
