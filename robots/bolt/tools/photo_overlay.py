"""Projects the Bolt model through the solved photo cameras (pose/solved_cameras.json) and scores it on the photo masks.

The gate in robot/checks/likeness.py searches its own camera; this uses each camera solved from named points, with no
scaling or alignment, so it says whether the parts land where the photo shows them.
Run from the repo root: python3 robots/bolt/tools/photo_overlay.py   (writes compare/overlay_*.png)
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation
import trimesh

from robot import spec as spec_mod, world as world_mod
from robot.mask import photo_mask

HERE = Path(__file__).resolve().parents[1]
LIGHT = np.array([0.32, -0.21, 0.92])
MAX_EDGE = 4.0
BLEND = 0.45
WHOLE = (0, 0, 1, 1)


def rgb(h):
    h = (h or "#888888").lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def triangles(world, r):
    tris, cols = [], []
    for b in world.bodies:
        if b.is_wire or b.mesh is None:
            continue
        v, f = trimesh.remesh.subdivide_to_size(b.mesh.vertices, b.mesh.faces, MAX_EDGE, max_iter=14)
        t = v[f]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        rp = r.parts[b.part_idx] if b.part_idx is not None else None
        c = rgb("#c8c8c8" if rp is None else rp.part.color or getattr(rp.cat, "color", None))
        tris.append(t)
        cols.append(c * (0.55 + 0.45 * np.clip(n @ LIGHT, 0, 1))[:, None])
    return np.concatenate(tris), np.concatenate(cols)


def main():
    s = spec_mod.load(HERE / "spec.json")
    r = world_mod.resolve(s, fast=True)
    tris, cols = triangles(world_mod.World.build(r), r)
    ref = json.loads((HERE / "REFERENCE.json").read_text())
    for name, cam in json.loads((HERE / "pose/solved_cameras.json").read_text()).items():
        im = Image.open(HERE / "reference" / name).convert("RGB")
        q = tris @ Rotation.from_rotvec(cam["rotvec"]).as_matrix().T + cam["t_mm"]
        uv = cam["focal_px"] * q[..., :2] / q[..., 2:] + cam["centre_px"]
        model, sil = im.copy(), Image.new("L", im.size, 0)
        d1, d2 = ImageDraw.Draw(model), ImageDraw.Draw(sil)
        for i in np.argsort(-np.linalg.norm(q.mean(1), axis=1)):
            p = [tuple(a) for a in uv[i]]
            d1.polygon(p, fill=tuple(int(x) for x in cols[i]))
            d2.polygon(p, fill=255)
        W, H = im.size
        x0, y0, x1, y1 = (int(a * b) for a, b in zip(ref["crop"].get(name, WHOLE), (W, H, W, H)))
        m = photo_mask(HERE / "reference" / name, float((ref.get("mask_thr") or {}).get(name, 40)), crop=ref["crop"].get(name),
                       mode=(ref.get("mask_mode") or {}).get(name, "plain"),
                       others=[o["poly"] for o in (ref.get("not_robot") or {}).get(name, [])])
        m = np.asarray(Image.fromarray(m).resize((x1 - x0, y1 - y0))) > 0
        a = np.asarray(sil)[y0:y1, x0:x1] > 0
        print(f"{name}: IoU {(a & m).sum() / (a | m).sum():.3f}; model inside photo mask {(a & m).sum() / a.sum():.3f}")
        sheet = Image.new("RGB", (W * 3, H))
        for k, t in enumerate((im, model, Image.blend(im, model, BLEND))):
            sheet.paste(t, (k * W, 0))
        sheet.save(HERE / "compare" / f"overlay_{Path(name).stem}.png")


if __name__ == "__main__":
    main()
