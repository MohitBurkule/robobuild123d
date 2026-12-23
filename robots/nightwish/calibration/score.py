"""Overlay the CAD on both photos through the solved cameras and measure the overlap with the traced outline.

    python3 robots/nightwish/calibration/score.py [out_dir]

No re-alignment: the model is drawn where the camera puts it, so size, place and shape all count.
Overlay colours: grey = both, red = photo only, blue = model only.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2])]

from solve import PHOTOS, centre_of, project  # noqa: E402

from robot import world  # noqa: E402
from robot.spec import load  # noqa: E402

ARM_POSE = {"nightwish_aws62.webp": 0.0, "nightwish.aws63.webp": -10.7}  # joint angle; the arm is held higher in 63


def silhouette(w, cam, centre, size):
    img = Image.new("L", size, 0)
    draw = ImageDraw.Draw(img)
    for b in w.bodies:
        if b.is_wire:
            continue
        V = np.asarray(b.mesh.vertices)
        px = project(V, cam, centre)
        for tri in px[np.asarray(b.mesh.faces)]:
            draw.polygon([tuple(p) for p in tri], fill=255)
    return np.asarray(img) > 0


def main(out):
    cams, marks = (json.loads((HERE / f).read_text()) for f in ("cameras.json", "landmarks.json"))
    r = world.resolve(load(HERE.parent / "spec.json"))
    scores = {}
    for photo, c in cams["photos"].items():
        zoom = cams["zoom"]
        pic = Image.open(PHOTOS / photo).convert("RGB")
        size = (pic.width * zoom, pic.height * zoom)
        truth = Image.new("L", size, 0)
        ImageDraw.Draw(truth).polygon([tuple(p) for p in marks["photos"][photo]["outline"]], fill=255)
        truth = np.asarray(truth) > 0
        w = world.World.build(r, {"arm": ARM_POSE[photo]})
        model = silhouette(w, np.array(c["camera"]), centre_of(photo, zoom), size)
        scores[photo] = round(float((model & truth).sum() / (model | truth).sum()), 3)
        img = np.asarray(pic.resize(size)).copy()
        for region, tint in ((model & truth, (150, 150, 150)), (truth & ~model, (230, 40, 40)), (model & ~truth, (50, 90, 255))):
            img[region] = img[region] // 2 + np.array(tint, np.uint8) // 2
        Image.fromarray(img).save(Path(out) / f"overlay_{Path(photo).stem}.png")
    print(json.dumps(scores))
    (HERE / "score.json").write_text(json.dumps(scores) + "\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else HERE)
