"""Refined for the Roboteers Pleasure: source of spec.json (saw) and spec_axe.json (axe).  Run: python3 src/build_refined.py

Numbers are in refined/params.py, tub and top plate in refined/tub.py (robot.cad.chassis), the other parts in refined/parts.py.
Mechanism: a 9 g servo turns a 7 tooth pinion, which swings the 18 tooth gear + arm (one print) about the cheek axle; a TC1404
outrunner on the LEFT of the arm head spins the beak saw directly."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [p for p in (str(HERE.parents[2]), str(HERE)) if p not in sys.path]


def build(part="tub"):
    """Tub or top plate, for the verifier."""
    from refined import tub

    return {"tub": tub.tub, "lid": tub.lid}[part]()


def spec(**builds):
    """The saw build; `axe=True` the axe build, `swinging=True` the saw build with a moving arm."""
    from refined import record

    return record.spec(**builds)


if __name__ == "__main__":
    from robot.specgen import write_spec

    swinging = "--swing" in sys.argv
    jobs = {".swing.json": {"swinging": True}} if swinging else {"spec.json": {}, "spec_axe.json": {"axe": True}}
    for name, kw in jobs.items():
        write_spec(HERE.parent, spec(**kw), name, holes=not swinging)
