"""Draw the model through the three solved photo cameras and print the outline overlap (IoU).

python3 robots/ice_breaker_junior/photofit/overlay.py [out_dir]   (default: ../renders)
Left half: photo with the model outline in red. Right half: model with the photo outline in magenta.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
import build_ibj  # noqa: E402

GREY, WHITE_CUT, SCALE = (80, 80, 80), 245, 0.62
BGR = {"guard": (160, 70, 20), "wheel": (190, 195, 185), "weapon": (200, 200, 205), "fork": (95, 95, 85),
       "horn": (95, 95, 85), "strap": (95, 95, 85), "arm": (90, 70, 95)}


def mesh(pid):
    from ibj import params as P
    v, t = build_ibj.build(pid).tessellate(0.15, 0.25)
    return pid, np.array([tuple(q) for q in v]) + P.ORIGIN.get(pid, (0, 0, 0)), np.array(t)


def biggest(mask):
    cnt, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    return max(cnt, key=cv2.contourArea)


def triangles(cam, meshes):
    rot, _ = cv2.Rodrigues(np.array(cam["rotvec"]))
    for pid, v, t in meshes:
        q = v @ rot.T + cam["t_mm"]
        uv = np.array(cam["centre_px"]) + cam["f_px"] * q[:, :2] / q[:, 2:]
        n = np.cross(q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]])
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
        col = np.array(BGR.get(pid.split("_")[0], GREY), float)
        for i in np.flatnonzero(n[:, 2] < 0):
            yield q[t[i], 2].mean(), uv[t[i]], col * (0.4 - 0.6 * n[i, 2] - 0.2 * n[i, 1])


def overlay(name, cam, meshes, out):
    rgb = np.array(Image.open(HERE.parent / f"reference/ice_breaker_junior.{name}.webp").convert("RGB"))
    photo = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    h, w = photo.shape[:2]
    model, mask = np.full((h, w, 3), 255, np.uint8), np.zeros((h, w), np.uint8)
    for _, tri, col in sorted(triangles(cam, meshes), key=lambda x: -x[0]):
        p = (tri * 16).round().astype(np.int32)
        cv2.fillConvexPoly(model, p, tuple(map(float, np.clip(col, 0, 255))), shift=4)
        cv2.fillConvexPoly(mask, p, 1, shift=4)
    dark = cv2.morphologyEx((photo.min(2) < WHITE_CUT).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5)))
    edge = biggest(dark)
    real = cv2.drawContours(np.zeros_like(dark), [edge], -1, 1, -1)
    cv2.drawContours(photo, [biggest(mask)], -1, (0, 0, 255), 3)
    cv2.drawContours(model, [edge], -1, (255, 0, 255), 2)
    sheet = cv2.resize(np.hstack([photo, model]), None, fx=SCALE, fy=SCALE)
    cv2.imwrite(str(out / f"photofit_{name}.png"), sheet)
    return (mask & real).sum() / (mask | real).sum()


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "renders"
    with ProcessPoolExecutor(4) as ex:
        meshes = list(ex.map(mesh, build_ibj.PARTS))
    for name, cam in json.loads((HERE / "cameras.json").read_text())["cameras"].items():
        print(name, f"IoU {overlay(name, cam, meshes, out):.3f}")
