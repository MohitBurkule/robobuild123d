"""Entry point named by spec.json: `build(part=...)` returns one made part; running it rewrites spec.json."""

import sys
from pathlib import Path

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from goobers.make_spec import build, main, spec  # noqa: E402, F401

if __name__ == "__main__":
    main()
