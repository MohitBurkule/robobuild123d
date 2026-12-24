"""likeness.part_colour (warning): each part has the colour the photo shows where that part is.

The camera that `likeness.silhouette` fitted says which part every photo pixel shows. The median colour of those pixels, away
from the edges of the part, is compared with the colour the model draws there. Light changes brightness much and hue little,
so a hue counts only where both colours have one, and a brightness has to be far off."""

from __future__ import annotations

import colorsys

import numpy as np

from .photocam import _frame, project

GRID = 240           # rays across the robot
RIM = 2              # rays from a part's edge that are left out: the camera fit is good to about one
MIN_SHARE = 0.03     # a part showing less than this share of the robot is not judged
HUE_GAP = 45.0       # deg
SAT_COLOUR, SAT_GREY = 0.45, 0.18   # clearly coloured / clearly grey, neutral or black
VAL_SEEN = 0.40      # darker than this the colour cast of the photo hides the hue: black parts on a green mat look green
VAL_GAP = 0.50
CAST_HUE = 40.0      # a neutral part this near the hue of the floor reflects it or lets it through
CLEAR_SAT, CLEAR_LIGHT = 0.25, 0.7    # clear sheet is drawn light and grey: the photo shows what is behind it


def part_map(world, cam, without=()):
    """(ids, index array [row from the top, column], -1 = background) of what `cam` sees."""
    from ..meshq import first_hit
    import trimesh

    bodies = [b for b in world.bodies if not getattr(b, "is_wire", False) and b.mesh is not None and b.id not in without]
    owner = np.concatenate([np.full(len(b.mesh.faces), i) for i, b in enumerate(bodies)])
    m = trimesh.util.concatenate([trimesh.Trimesh(b.mesh.vertices, b.mesh.faces, process=False) for b in bodies])
    V = np.asarray(m.vertices, float)
    lo, hi = V.min(0), V.max(0)
    mid, R = (lo + hi) / 2, float(np.linalg.norm(hi - lo)) / 2
    x, y = project(V - mid, R, *cam)
    n = GRID
    step = (x.max() - x.min()) / n
    h = max(int(np.ceil((y.max() - y.min()) / step)), 1)
    X, Y = np.meshgrid(x.min() + (np.arange(n) + 0.5) * step, y.min() + (np.arange(h)[::-1] + 0.5) * step)
    pos, right, up = _frame(*cam[:3])
    P = mid + X.reshape(-1, 1) * right + Y.reshape(-1, 1) * up   # on the plane through the middle, where nothing is scaled
    far = R / cam[3] if cam[3] > 1e-3 else None
    D = P - (mid + pos * far) if far else np.tile(-pos, (len(P), 1))
    D = D / np.linalg.norm(D, axis=1, keepdims=True)
    O = P - D * (min(2 * R, 0.95 * far) if far else 2 * R)
    tri = first_hit(m, O, D)[1]
    out = np.where(tri >= 0, owner[np.maximum(tri, 0)], -1)
    return [b.id for b in bodies], out.reshape(h, n)


def photo_grid(photo, mask, shape):
    """The photo's colours and mask sampled on the grid of `part_map`: one width, aligned at the bottom, as the fit does."""
    ys, xs = np.nonzero(mask)
    x0, x1, y1 = xs.min(), xs.max() + 1, ys.max() + 1
    k = (x1 - x0) / shape[1]
    c = np.clip((x0 + (np.arange(shape[1]) + 0.5) * k).astype(int), 0, mask.shape[1] - 1)
    r = (y1 - (np.arange(shape[0])[::-1] + 0.5) * k).astype(int)
    ok = (r >= 0) & (r < mask.shape[0])
    r = np.clip(r, 0, mask.shape[0] - 1)
    return photo[np.ix_(r, c)], mask[np.ix_(r, c)] & ok[:, None]


def _hsv(c):
    return colorsys.rgb_to_hsv(*(float(v) / 255 for v in c[:3]))


def _gap(a, b):
    g = abs((a - b) * 360 % 360)
    return min(g, 360 - g)


def cast(photo_rgb, floor_rgb):
    """The floor's own hue: on a neutral part it is a reflection, or the floor seen through a gap or a clear sheet."""
    (hp, _, _), (hf, sf, vf) = _hsv(photo_rgb), _hsv(floor_rgb)
    return sf > SAT_GREY and vf > 0.1 and _gap(hp, hf) < CAST_HUE


def differs(photo_rgb, model_rgb, floor_rgb=(255, 255, 255), metal=False):
    """Text on how two colours (0..255) differ beyond what light does, or None. Bare metal is a mirror: how light it looks says nothing."""
    (hp, sp, vp), (hm, sm, vm) = _hsv(photo_rgb), _hsv(model_rgb)
    if min(sp, sm) >= SAT_COLOUR and min(vp, vm) >= VAL_SEEN:
        if _gap(hp, hm) > HUE_GAP:
            return "another hue"
    elif max(vp, vm) >= VAL_SEEN and sp >= SAT_COLOUR and vp >= VAL_SEEN and sm <= SAT_GREY:
        return None if cast(photo_rgb, floor_rgb) else "coloured in the photo, grey in the model"
    elif sm >= SAT_COLOUR and vm >= VAL_SEEN and sp <= SAT_GREY:
        return "grey in the photo, coloured in the model"
    if not metal and abs(vp - vm) > VAL_GAP:
        return "much lighter in the photo" if vp > vm else "much darker in the photo"
    return None


def looks_clear(rgb):
    _, s, v = _hsv(rgb)
    return s <= CLEAR_SAT and v >= CLEAR_LIGHT


def faults(world, cam, photo, mask, without=(), clear=(), metal=()):
    """[(part id, share of the robot, photo colour, model colour, text)] of the parts whose colour is not the photo's.
    `without`: parts the camera was fitted without. `clear`: parts of a material sold clear, not judged when drawn as clear; `metal`: of bare metal."""
    from scipy import ndimage as nd

    ids, M = part_map(world, cam, without)
    rgb, seen = photo_grid(photo, mask, M.shape)
    floor = np.median(photo[~mask], axis=0) if (~mask).any() else (255, 255, 255)
    total = max(int((M >= 0).sum()), 1)
    colour = {b.id: b.color for b in world.bodies}
    out = []
    for i in np.unique(M[M >= 0]):
        core = nd.binary_erosion(M == i, iterations=RIM) & nd.binary_erosion(seen, iterations=RIM)
        if core.sum() < MIN_SHARE * total or colour[ids[i]] is None:
            continue
        if ids[i] in clear and looks_clear(colour[ids[i]]):
            continue
        got = np.median(rgb[core], axis=0)
        why = differs(got, colour[ids[i]], floor, ids[i] in metal)
        if why:
            out.append((ids[i], float(core.sum()) / total, got.astype(int).tolist(), [int(v) for v in list(colour[ids[i]])[:3]], why))
    return sorted(out, key=lambda f: -f[1])
