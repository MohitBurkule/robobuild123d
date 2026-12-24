"""Draw the CAD through the solved camera of each reference photo, next to the photo, and print the outline match.

    python3 compare_photos.py        writes renders/compare_aws<NN>.png: photo | CAD | outline difference

Cameras and the landmarks they were solved from are in reference/cameras.json. The numbers printed are pinhole-camera
outline IoUs. They are not the verifier's likeness score, which uses flat cameras every 30 degrees.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import vls  # noqa: E402
from robot import render, spec as spec_mod, world as world_mod  # noqa: E402
from robot.checks import photobuild  # noqa: E402

PANEL_W = 700
LIGHT = np.array([-0.3, 0.5, 0.8]) / np.linalg.norm([-0.3, 0.5, 0.8])
AMBIENT, DIFFUSE = 0.5, 0.6
BOTH, PHOTO_ONLY, CAD_ONLY, NEITHER = (150, 90, 190), (70, 110, 255), (235, 60, 60), (255, 255, 255)


def draw(world, view):
    """(image, mask) of the world through one pinhole camera, PANEL_W wide."""
    w, h = view["size"]
    k = PANEL_W / w
    W, H = PANEL_W, round(h * k)
    R, eye, f = np.array(view["R"]), np.array(view["position"]) - [0, 0, vls.AXLE_Z], view["focal_px"] * k
    img = np.full((H, W, 3), 255, np.uint8)
    zbuf = np.full((H, W), np.inf)
    for b in world.bodies:
        T = b.mesh.triangles
        N = np.asarray(b.mesh.face_normals)
        N = np.where((((T[:, 0] - eye) * N).sum(1) > 0)[:, None], -N, N)
        shade = AMBIENT + DIFFUSE * np.clip(N @ LIGHT, 0, None)
        colours = np.clip(np.asarray(b.color or (200, 200, 200), float) * shade[:, None], 0, 255).astype(np.uint8)
        q = (T.reshape(-1, 3) - eye) @ R.T
        screen = np.c_[f * q[:, 0] / q[:, 2] + W / 2, f * q[:, 1] / q[:, 2] + H / 2, q[:, 2]].reshape(-1, 3, 3)
        render._raster(SimpleNamespace(w=W, h=H), screen, colours, zbuf, img)
    return img, np.isfinite(zbuf)


def main():
    ref = json.loads((HERE / "REFERENCE.json").read_text())
    builds = ref["build"]
    for view in json.loads((HERE / "reference/cameras.json").read_text())["views"]:
        stem = Path(view["photo"]).stem
        spec = spec_mod.load(str(HERE / builds.get(view["photo"], {}).get("spec", "spec.json")))
        solids = world_mod.resolve(spec, fast=True)
        world = photobuild.posed(solids, world_mod.World.build(solids), ref, view["photo"])[0]
        cad, mask = draw(world, view)
        size = mask.shape[::-1]
        photo = np.asarray(Image.open(HERE / "reference" / view["photo"]).convert("RGB").resize(size))
        want = np.asarray(Image.open(HERE / "reference" / f"{stem}_mask.png").convert("L").resize(size)) > 127
        diff = np.full_like(cad, NEITHER[0])
        diff[want & mask], diff[want & ~mask], diff[mask & ~want] = BOTH, PHOTO_ONLY, CAD_ONLY
        Image.fromarray(np.hstack([photo, cad, diff])).save(HERE / "renders" / f"compare_{stem.split('.')[-1]}.png")
        print(f"{stem}: outline IoU {(want & mask).sum() / (want | mask).sum():.3f}")


if __name__ == "__main__":
    main()
