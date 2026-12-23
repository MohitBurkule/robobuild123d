"""Model seen through the two solved photo cameras: `python3 robots/burning_tiger/fit/overlay.py [spec.json] [outdir]`.
Writes persp_<photo>.png (photo | model | outline overlay) and prints the perspective silhouette IoU."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROBOT = HERE.parent
sys.path[:0] = [str(ROBOT.parents[1]), str(ROBOT / "src")]
from robot import spec as spec_mod, world as world_mod  # noqa: E402
from tiger import params as P  # noqa: E402

SS = 0.5                                   # half-size frames are plenty for a silhouette
LIGHT = np.array([.35, .45, .82])


def model(path):
    r = world_mod.resolve(spec_mod.load(path), fast=True)
    out = []
    for b in world_mod.World.build(r).bodies:
        if b.is_wire:
            continue
        col = (154, 160, 166) if b.fastener or not b.color else tuple(b.color)[:3]
        out.append((b, col))
    return out


def draw(tris, cols, cam, size):
    v = (tris.reshape(-1, 3) - [0, 0, P.LID_TOP]) / P.SCALE
    q = v @ np.array(cam["R"]).T + cam["t"]
    uv = (cam["f"] * q[:, :2] / q[:, 2:] + cam["pp"]) * SS
    uv, z = uv.reshape(-1, 3, 2), q[:, 2].reshape(-1, 3).mean(1)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    shade = .45 + .55 * np.clip(n @ LIGHT, 0, 1)
    w, h = [int(s * SS) for s in size]
    img, sil = Image.new("RGB", (w, h), "white"), Image.new("L", (w, h))
    d, ds = ImageDraw.Draw(img), ImageDraw.Draw(sil)
    seen = ((np.array(cam["pos"]) * P.SCALE + [0, 0, P.LID_TOP] - tris[:, 0]) * n).sum(1) > 0     # front faces only
    for i in np.argsort(-z):
        if not seen[i]:
            continue
        t = [tuple(p) for p in uv[i]]
        d.polygon(t, fill=tuple(int(c * shade[i]) for c in cols[i]))
        ds.polygon(t, fill=255)
    return img, np.array(sil) > 0


def subdivide(t, c, lim=4.0):
    """Split long triangles so the painter's sort by centre depth holds."""
    for _ in range(9):
        e = np.linalg.norm(t - np.roll(t, -1, 1), axis=2)
        big = e.max(1) > lim
        if not big.any():
            break
        b, k = t[big], e[big].argmax(1)
        i = np.arange(len(b))
        p, q, r = b[i, k], b[i, (k + 1) % 3], b[i, (k + 2) % 3]
        m = (p + q) / 2
        t = np.concatenate([t[~big], np.stack([p, m, r], 1), np.stack([m, q, r], 1)])
        c = np.concatenate([c[~big], c[big], c[big]])
    return t, c


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else ROBOT / "spec.json"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROBOT / "compare"
    only = sys.argv[3:] or ["aws74", "aws76"]
    T, C = [], []
    for b, col in model(path):
        V, F = np.asarray(b.mesh.vertices), np.asarray(b.mesh.faces)
        T.append(V[F]), C.append(np.tile(col, (len(F), 1)))
    T, C = subdivide(np.concatenate(T), np.concatenate(C))
    cams = json.loads((HERE / "solved.json").read_text())["cameras"]
    for n in only:
        photo = Image.open(ROBOT / f"reference/burning_tiger.{n}.webp").convert("RGB")
        img, sil = draw(T, C, cams[n], photo.size)
        ph = photo.resize(img.size)
        mask = np.array(ph).min(2) < 245
        iou = (sil & mask).sum() / (sil | mask).sum()
        ov = np.full((*sil.shape, 3), 255, np.uint8)
        ov[sil & mask], ov[sil & ~mask], ov[mask & ~sil] = (150, 90, 190), (235, 60, 60), (70, 110, 255)
        sheet = Image.new("RGB", (img.width * 3, img.height), "white")
        for i, im in enumerate((ph, img, Image.fromarray(ov))):
            sheet.paste(im, (i * img.width, 0))
        sheet.save(out / f"persp_{n}.png")
        print(f"{n}: perspective silhouette IoU {iou:.3f}")


if __name__ == "__main__":
    main()
