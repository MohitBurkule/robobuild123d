"""Writes spec.json (AWS 72 build). Run from the repo root: python3 robots/diplomatic_embargo_aws72/make_spec.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parent / "diplomatic_embargo" / "src"), str(HERE.parents[1])]
from robot.cad.fastener_catalog import spec_records  # noqa: E402
from embargo.speckit import Kit, r  # noqa: E402
from embargo72 import params as P  # noqa: E402
from embargo72.fasteners import screws  # noqa: E402
from robot.specgen import write_spec  # noqa: E402

K = Kit(P, "src/build_embargo72.py")
SLOPED = {"at": r(0, 0, P.TOP), "rot": r(P.TILT, 0, 0)}

INLAY = "black and red are one colour-split print: every letter is filled with fused PETG, so the solid plate has neither notch nor thin wall there"
INLAID = {"sharp_corners_ok": INLAY, "thin_wall_deviation": INLAY}

parts = [K.printed("tub", "tub", "structure", P.GREEN, "one-piece tub: four wheel wells, sloped nose with the blade slots"),
         K.printed("lid", "lid", "armor", P.DECK, "flat inset lid, one ear and screw on each side", "-z"),
         K.printed("plate", "plate", "armor", P.RED, "red name plate on the sloped nose, six screws", **SLOPED, **INLAID),
         K.printed("lettering", "lettering", "other", P.INKED, "name in black, colour-split print in the plate", fused_with="plate", **SLOPED, **INLAID),
         {"id": "hinge_pin", "kind": "pin", "material": "steel", "process": "bought", "stock": "2 mm steel rod", "shape": K.model("hinge_pin"),
          "at": r(0, P.HINGE_Y, P.HINGE_Z), "rot": r(0, 0, 0), "color": P.STEEL, "label": "one pin through all three blades"}]
joints = [("hinge_pin", "tub", "press_fit", "pin pressed through the nose blocks carries the blade loads in double shear")]
for i, x in enumerate(P.FORK_XS):
    parts.append({"id": f"blade_{i}", "kind": "other", "material": "steel", "process": "laser", "secondary_ops": ["drilled"], "shape": K.model("blade"),
                  "at": r(x, 0, 0), "rot": r(0, 0, 0), "color": P.STEEL, "label": "3 mm steel blade on edge, falls to the floor by its own weight",
                  "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": r(x, P.HINGE_Y, P.HINGE_Z), "min": P.FORK_DOWN, "max": P.FORK_UP,
                            "default": 0}})
    joints.append((f"blade_{i}", "hinge_pin", "shaft", "blade turns on the steel pin inside its slot so the tip follows the floor"))
parts += K.bought()

spec = K.spec("Diplomatic Embargo (AWS 72)", "diplomatic_embargo.aws72", parts, spec_records(screws()), K.connections(joints),
              "AWS wiki photo, AWS 72 build")

if __name__ == "__main__":
    write_spec(HERE, spec, end="\n")
    print("wrote spec.json,", len(spec["parts"]), "parts")
