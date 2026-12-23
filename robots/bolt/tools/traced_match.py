"""Scores Bolt against outlines traced by eye on the photos (pose/traced_outline.json), with the likeness gate's own camera search.

The automatic mask of AWS 60 takes in floor and a second robot. This says how good that mask is and how well the model
fits the real outline. It informs the PR only: the gate does not read it.
Run from the repo root: PYTHONPATH=. python3 robots/bolt/tools/traced_match.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from robot import spec as spec_mod, world as world_mod
from robot.checks import photocam
from robot.mask import photo_mask

HERE = Path(__file__).resolve().parents[1]
THR = 40


def full_mask(photo, size, crop):
    """The automatic mask, put back in the frame of the whole photo."""
    x0, y0, x1, y1 = (int(a * b) for a, b in zip(crop, size * 2))
    m = Image.fromarray(np.asarray(photo_mask(photo, THR, crop=crop)).astype("uint8") * 255).resize((x1 - x0, y1 - y0), 0)
    out = np.zeros(size[::-1], bool)
    out[y0:y1, x0:x1] = np.asarray(m) > 0
    return out


def main():
    ref = json.loads((HERE / "REFERENCE.json").read_text())
    tris = photocam.triangles(world_mod.World.build(world_mod.resolve(spec_mod.load(HERE / "spec.json"), fast=True)))
    for name, e in json.loads((HERE / "pose/traced_outline.json").read_text()).items():
        photo = HERE / "reference" / name
        size = Image.open(photo).size
        im = Image.new("L", size, 0)
        ImageDraw.Draw(im).polygon([tuple(p) for p in e["outline_px"]], fill=255)
        trace = np.asarray(im) > 0
        auto = full_mask(photo, size, ref["crop"][name])
        search = photocam.Search(tris, trace)
        fit = photocam.best(search, photocam.windows(ref["view"][name], None, name in ref["rear_ok"]))
        print(f"{name}: automatic mask vs trace {(auto & trace).sum() / (auto | trace).sum():.2f}; "
              f"model vs trace {search.compare(fit.cam)[0]['iou']:.2f} from {photocam.cam_name(fit.cam)}")


if __name__ == "__main__":
    main()
