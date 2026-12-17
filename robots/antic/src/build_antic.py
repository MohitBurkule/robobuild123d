"""AntiC model entry point: spec.json parts are {"type": "model", "file": "src/build_antic.py", "params": {"part": ...}}."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from antic import parts as PP  # noqa: E402

BUILDERS = {
    "tub": PP.build_tub,
    "plate": PP.build_plate,
    "knuckle": PP.build_knuckle,
    "tip": PP.build_tip,
    "pin": PP.build_pin,
    "wheel": PP.build_wheel,
}


def build(part: str = "tub"):
    return BUILDERS[part]()


if __name__ == "__main__":
    from build123d import export_stl

    out = os.path.join(HERE, "..", "stl")
    os.makedirs(out, exist_ok=True)
    for name, fn in BUILDERS.items():
        export_stl(fn(), os.path.join(out, f"{name}.stl"))
    print("wrote", out)
