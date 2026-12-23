"""Silhouette overlap seen from the solved cameras (cameras.json), with perspective.

The shared likeness check tries parallel cameras on a 30 degree grid. These photos are close-ups, so the near side
looks bigger. This script projects the model through the camera that was solved from landmarks and compares it with
the photo mask. Nothing is fitted here. Run from the repo root: python robots/valkyrie/tools_perspective.py [out_dir]"""
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..")), os.path.join(HERE, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from robot import spec as spec_mod  # noqa: E402
from robot.world import World, resolve  # noqa: E402
from valkyrie import params as P  # noqa: E402


def silhouette(bodies, cam, scale, shape):
    R, t = np.array(cam["R"]), np.array(cam["t_mm"])
    img = np.zeros(shape, np.uint8)
    for b in bodies:
        v = (np.asarray(b.mesh.vertices) - [0, 0, P.SHELL_TOP]) @ R.T + t      # solve frame: z = 0 at the shell's top edge
        px = (np.array(cam["centre_px"]) + cam["focal_px"] * v[:, :2] / v[:, 2:]) * scale
        for tri in np.round(px[np.asarray(b.mesh.faces)] * 16).astype(np.int32):
            cv2.fillConvexPoly(img, tri, 255, shift=4)
    return img


def main(out=None):
    world = World.build(resolve(spec_mod.load(os.path.join(HERE, "spec.json"))), {})
    bodies = [b for b in world.bodies if not b.is_wire]
    for name, cam in json.load(open(os.path.join(HERE, "cameras.json")))["cameras"].items():
        photo = os.path.join(HERE, "reference", name)
        mask_path = photo.replace(".webp", "_mask.png")
        if not os.path.exists(mask_path):
            continue
        mask = cv2.imread(mask_path, 0) > 127
        im = cv2.imread(photo)
        sil = silhouette(bodies, cam, mask.shape[1] / im.shape[1], mask.shape) > 0
        print(f"{name}: IoU {np.sum(sil & mask) / np.sum(sil | mask):.3f}")
        if out:
            show = cv2.resize(im, mask.shape[::-1])
            show[mask & ~sil] = (0, 0, 255)       # red: photo only
            show[sil & ~mask] = (255, 128, 0)     # blue: model only
            cv2.imwrite(os.path.join(out, "perspective_" + name.replace(".webp", ".jpg")), show)


if __name__ == "__main__":
    main(*sys.argv[1:2])
