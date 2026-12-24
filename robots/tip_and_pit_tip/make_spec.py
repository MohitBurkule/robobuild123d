"""Regenerates spec.json from src/tip/params.py and the parts it shares with Pit (../tip_and_pit/src). Run from the repo root: python3 robots/tip_and_pit_tip/make_spec.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.join(HERE, "..", "tip_and_pit", "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from tip import params as P  # noqa: E402
from tip import parts as Q  # noqa: E402
from tip_and_pit.record import record  # noqa: E402
from robot.specgen import write_spec  # noqa: E402

spec = record(P, Q, {
    "name": "Tip and Pit: Tip", "model": "src/build_tip.py",
    "reference": [{"image": "reference/tip_pit.aws62.webp", "mask": "reference/tip_pit.aws62_mask.png", "view": "iso", "approximate": True}],
})

if __name__ == "__main__":
    write_spec(HERE, spec, "spec.json")
    print(", ".join(f"{len(spec[k])} {k}" for k in ("parts", "fasteners", "connections", "wires")))
