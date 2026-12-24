"""Writes spec.json (AWS 76 build). Run from the repo root: python3 robots/diplomatic_embargo/make_spec.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from embargo import params as P  # noqa: E402
from embargo.fasteners import screws  # noqa: E402
from robot.cad.fastener_catalog import spec_records  # noqa: E402
from embargo.speckit import Kit, r  # noqa: E402
from robot.specgen import write_spec  # noqa: E402

K = Kit(P, "src/build_embargo.py")

parts = [K.printed("tub", "tub", "structure", P.BLACK, "one-piece tub: wheel pods, three fork cradles, motor and battery ribs"),
         K.printed("lid", "lid", "armor", P.SPARKLE, "flat inset lid, tongues close the axle slots", "-z")]
joints = []
for i, x in enumerate(P.FORK_XS):
    parts.append(K.printed(f"fork_{i}", "fork", "other", P.BLACK, "free-hinged printed fork", "+x", at=r(x, 0, 0), joint={
        "kind": "revolute", "axis": [1, 0, 0], "pivot": r(x, P.HINGE_Y, P.HINGE_Z), "min": P.FORK_DOWN, "max": P.FORK_UP, "default": 0}))
    parts.append({"id": f"tip_{i}", "kind": "other", "material": "aluminium", "process": "cnc", "shape": K.model("fork_tip"),
                  "parent": f"fork_{i}", "at": r(0, 0, 0), "rot": r(0, 0, 0), "color": P.ALU,
                  "label": "chisel tip, milled from 5 mm aluminium bar, replaceable with one screw"})
    parts.append({"id": f"hinge_pin_{i}", "kind": "pin", "material": "steel", "process": "bought", "stock": "2 mm steel rod", "shape": K.model("hinge_pin"),
                  "at": r(x, P.HINGE_Y, P.HINGE_Z), "rot": r(0, 0, 0), "color": P.ALU, "label": "hinge pin of one fork, ends flush in the cheeks"})
    joints += [(f"hinge_pin_{i}", "tub", "press_fit", "pin pressed through both cheeks of its cradle carries the fork loads in double shear"),
               (f"fork_{i}", f"hinge_pin_{i}", "shaft", "knuckle turns on the steel pin between two cheeks so the tip follows the floor"),
               (f"tip_{i}", f"fork_{i}", "screw", "tang fills the slot of the fork, one cross screw stops it sliding out", True)]
parts += K.bought()

spec = K.spec("Diplomatic Embargo", "diplomatic_embargo.aws76", parts, spec_records(screws()), K.connections(joints), "AWS wiki photo, AWS 76 build")

if __name__ == "__main__":
    write_spec(HERE, spec, end="\n")
    print("wrote spec.json,", len(spec["parts"]), "parts")
