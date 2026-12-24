"""Pinhole camera search for a reference photo, near the view the photo is declared to show.

A phone photo of a 150 mm robot is taken from 200-400 mm away and at any angle, so an orthographic outline on a 30
degree camera grid cannot match it even for a perfect model (0.6-0.8 IoU, where the photo's own camera gives 0.9).
`refine` starts from the best grid cameras and searches azimuth, elevation, roll and distance, within limits:

  azimuth    the declared view's sector and at most AZ_MARGIN beyond it (half a grid step)
  elevation  EL_RANGE, and within EL_MARGIN of a declared elevation
  roll       +-ROLL_MAX: a hand-held photo is nearly level
  distance   MIN_DIST robot radii or more; up to orthographic (1 / distance = 0)

Shape and pose of the model never change: only the camera moves. Anything the model is compared with (the stock
templates) goes through the same search. The outline is scored exactly like `reference.compare`: cropped, scaled to one
width, aligned at the bottom left.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np

AZ_MARGIN = 15.0
EL_RANGE = (5.0, 75.0)
EL_MARGIN = 15.0
ROLL_MAX = 10.0
MIN_DIST = 2.5  # robot radii (half the bbox diagonal): closer than this no phone gets the whole robot in the frame
SEARCH_W = 160  # outline width while searching, px
FINAL_W = 400
MIN_TRI_PX2 = 0.05
COARSE_MM = 0.8
POLISH_STEP = (4.0, 4.0, 3.0, 0.06)
POLISH_EVALS = 80
FINAL_STEP = (1.0, 1.0, 0.8, 0.02)
FINAL_EVALS = 40
TOP, BOTTOM = (270.0, 90.0, 0.0, 0.0), (90.0, -90.0, 0.0, 0.0)  # cameras of a `top` / `bottom` photo


def key():
    """Everything the search depends on, for a cache key."""
    return repr((AZ_MARGIN, EL_RANGE, EL_MARGIN, ROLL_MAX, MIN_DIST, SEARCH_W, COARSE_MM, START_EL, N_START, POLISH_STEP, POLISH_EVALS, FINAL_W,
                 FINAL_STEP, FINAL_EVALS, "cropped"))


def triangles(world, without=()):
    """All the solid triangles of a robot (wires excluded), as the outline of a photo shows them; `without` = part ids."""
    tris = [b.mesh.triangles for b in world.bodies if not getattr(b, "is_wire", False) and b.mesh is not None
            and b.id not in without]
    return np.concatenate(tris) if tris else np.zeros((0, 3, 3))


def coarse(T, mm=COARSE_MM):
    """T with its corners moved to a `mm` grid and the triangles that vanish or repeat dropped: the outline moves by
    less than a pixel of the scored width, a dense mesh gets several times smaller."""
    K = np.round(np.asarray(T, float) / mm).astype(np.int32)
    flat = (K[:, 0] == K[:, 1]).all(1) | (K[:, 1] == K[:, 2]).all(1) | (K[:, 0] == K[:, 2]).all(1)
    K = K[~flat]
    first = np.lexsort(K.transpose(2, 0, 1))[:, 0]  # start every triangle at its lowest corner: winding is kept
    K = np.take_along_axis(K, ((first[:, None] + np.arange(3)) % 3)[:, :, None], axis=1)
    return np.unique(K.reshape(-1, 9), axis=0).reshape(-1, 3, 3) * mm


def centred(T):
    """(triangles about their bbox centre, radius)."""
    P = T.reshape(-1, 3)
    lo, hi = P.min(0), P.max(0)
    return T - (lo + hi) / 2, float(np.linalg.norm(hi - lo)) / 2


def _frame(az, el, roll):
    """(towards the camera, right, up) unit vectors."""
    a, e, r = np.radians([az, el, roll])
    pos = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.array([-np.sin(a), np.cos(a), 0.0])
    up = np.cross(pos, right)
    return pos, right * np.cos(r) + up * np.sin(r), up * np.cos(r) - right * np.sin(r)


def project(T, R, az, el, roll, inv):
    """(x, y) of every triangle vertex, y up, for a camera at direction (az, el) (0 = robot's right, 90 = front) at
    distance R / inv looking at the robot's centre; inv = 0 is orthographic."""
    pos, right, up = _frame(az, el, roll)
    s = 1.0 / np.maximum(1.0 - (T @ pos) * (inv / R), 1e-3)
    return (T @ right) * s, (T @ up) * s


class Warp:
    """Moves points so that a flat view along -z (x right, y up) shows what `cam` sees of the robot with triangles T."""

    def __init__(self, T, cam):
        P = T.reshape(-1, 3)
        self.mid = (P.min(0) + P.max(0)) / 2
        self.R, self.cam = centred(T)[1], cam

    def __call__(self, T):
        T = T - self.mid
        return np.stack([*project(T, self.R, *self.cam), T @ _frame(*self.cam[:3])[0]], -1)


def outline(x, y, width):
    """Filled silhouette of the projected triangles, `width` px wide, row 0 at the top (holes filled, as in a mask)."""
    from PIL import Image, ImageDraw
    from scipy import ndimage as nd

    x0, y1 = x.min(), y.max()
    k = width / max(x.max() - x0, 1e-9)
    H = int(np.ceil((y1 - y.min()) * k)) + 1
    X, Y = (x - x0) * k, (y1 - y) * k
    # signed: a face turned away is behind one turned to the camera, so half of a closed mesh need not be drawn
    area = ((X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0]) - (X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0])) / 2
    keep = area > MIN_TRI_PX2
    img = Image.new("L", (width + 1, min(H, 8 * width)), 0)
    draw = ImageDraw.Draw(img).polygon
    for t in np.stack([X[keep], Y[keep]], -1).reshape(-1, 6).tolist():
        draw(t, fill=255)
    return _cropped(nd.binary_fill_holes(np.asarray(img) > 0))


def _cropped(m):
    """m without its empty margins. Small faces are not drawn, so a thin fork tip can leave blank rows below the outline;
    aligned with them in, the search fits a camera to an outline a few pixels too high."""
    r, c = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
    return m[r[0]:r[-1] + 1, c[0]:c[-1] + 1] if len(r) else m


def _iou(a, b):
    """IoU of two outlines of one width, aligned at the bottom."""
    h = min(a.shape[0], b.shape[0])
    w = min(a.shape[1], b.shape[1])
    i = np.count_nonzero(a[a.shape[0] - h:, :w] & b[b.shape[0] - h:, :w])
    return i / max(np.count_nonzero(a) + np.count_nonzero(b) - i, 1)


def _limits(az_range, el_range):
    lo, hi = az_range or (-1e9, 1e9)
    return np.array([lo, el_range[0], -ROLL_MAX, 0.0]), np.array([hi, el_range[1], ROLL_MAX, 1.0 / MIN_DIST])


def _cam(c):
    return tuple(round(float(v), 3) for v in c)


class Search:
    """One model against one photo mask."""

    def __init__(self, T, mask):
        from .reference import normalise

        self.T, self.R = centred(np.asarray(T, float))
        self.C = coarse(self.T)
        self.full, self.small, self.large = mask, normalise(mask, SEARCH_W), normalise(mask, FINAL_W)
        self.evals = 0

    def score(self, cam, width=SEARCH_W):
        self.evals += 1
        return _iou(outline(*project(self.C, self.R, *cam), width), self.small if width == SEARCH_W else self.large)

    def refine(self, starts, az_range=None, el_range=EL_RANGE):
        """Best (score, (az, el, roll, inv)) from the start cameras [(az, el)]: a short pattern search on each."""
        lo, hi = _limits(az_range, el_range)
        best = (-1.0, None)
        for az, el in starts:
            for inv in (0.0, 0.25):
                c = np.clip(np.array([az, el, 0.0, inv], float), lo, hi)
                s = self.score(c)
                step = np.array([10.0, 8.0, 4.0, 0.12])
                for _ in range(5):
                    for k in range(4):
                        for sg in (1, -1):
                            n = c.copy()
                            n[k] += sg * step[k]
                            n = np.clip(n, lo, hi)
                            if n[k] == c[k]:
                                continue
                            v = self.score(n)
                            if v > s + 1e-4:
                                c, s = n, v
                                break
                    step /= 1.8
                if s > best[0]:
                    best = (s, c)
        return best

    def polish(self, fit, az_range=None, el_range=EL_RANGE, width=SEARCH_W, steps=POLISH_STEP, evals=POLISH_EVALS):
        """The same limits, all four numbers moved together (Nelder-Mead): the pattern search moves one at a time and
        stops short where, say, turning and coming closer only help together."""
        from scipy.optimize import minimize

        lo, hi = _limits(az_range, el_range)
        c = np.asarray(fit.cam, float)
        simplex = np.vstack([c] + [c + np.eye(4)[k] * d * (1 if c[k] + d <= hi[k] else -1)
                                   for k, d in enumerate(steps)])
        res = minimize(lambda x: -self.score(np.clip(x, lo, hi), width), c, method="Nelder-Mead",
                       options={"initial_simplex": simplex, "maxfev": evals, "xatol": 0.02, "fatol": 1e-4})
        return Fit(float(-res.fun), _cam(np.clip(res.x, lo, hi))) if -res.fun > fit.iou else fit

    def finish(self, fit, az_range=None, el_range=EL_RANGE):
        """A last short polish at the width the match is judged at: at SEARCH_W a pixel is worth about 0.01 of IoU."""
        at = Fit(self.score(fit.cam, FINAL_W), fit.cam)
        return self.polish(at, az_range, el_range, FINAL_W, FINAL_STEP, FINAL_EVALS)

    def mask(self, cam, width=FINAL_W):
        return outline(*project(self.T, self.R, *cam), width)

    def compare(self, cam):
        """`reference.compare` of the outline from this camera with the mask: (stats, model mask, photo mask)."""
        from .reference import compare

        return compare(self.mask(cam), self.full)


# ---------------------------------------------------------------- the photo's declared view
SECTORS = {"front": (90, 90), "rear": (270, 270), "right": (0, 0), "left": (180, 180), "front_right_iso": (30, 60),
           "front_left_iso": (120, 150), "rear_left_iso": (210, 240), "rear_right_iso": (300, 330)}
FLAT = {"top": TOP, "bottom": BOTTOM}
VIEWS = (*SECTORS, *FLAT)
START_EL = (10.0, 25.0, 45.0)
N_START = 3


class Fit(NamedTuple):
    iou: float
    cam: tuple | None  # (azimuth deg, elevation deg, roll deg, robot radii / distance)


NO_FIT = Fit(0.0, None)


def windows(view=None, elevation=None, rear_ok=False):
    """[(start cameras [(az, el)], azimuth limits, elevation limits)] a photo of this view may have been taken from."""
    if view in FLAT:
        az, el = FLAT[view][:2]
        return [([(az, el)], (az - AZ_MARGIN, az + AZ_MARGIN), tuple(sorted((el, el - np.sign(el) * EL_MARGIN))))]
    els, el_range = START_EL, EL_RANGE
    if elevation:
        els = (float(elevation),)
        el_range = (max(EL_RANGE[0], elevation - EL_MARGIN), min(EL_RANGE[1], elevation + EL_MARGIN))
    if view:
        lo, hi = SECTORS[view]
    else:
        lo, hi = (0, 330) if rear_ok else (0, 180)
    limits = None if not view and rear_ok else (lo - AZ_MARGIN, hi + AZ_MARGIN)
    out = [([(a, e) for a in range(lo, hi + 1, 30) for e in els], limits, el_range)]
    return out + (windows("top") if not view else [])


def other_views(view):
    """`windows` of every sector that does not touch the declared one: a better match there means the model faces the
    wrong way. Nothing for a photo from straight above or below."""
    if not view or view in FLAT:
        return []
    lo, hi = SECTORS[view]
    out = []
    for a in range(0, 360, 30):
        gap = min(abs((a - x + 180) % 360 - 180) for x in (lo, hi))
        if gap > AZ_MARGIN * 2 and not lo <= a <= hi:
            out.append(([(a, e) for e in START_EL], (a - AZ_MARGIN, a + AZ_MARGIN), EL_RANGE))
    return out


def best(search, wins, n_start=N_START):
    """Fit of the best camera in `wins`: every start scored, the best `n_start` refined inside their own window. Its IoU is
    measured at FINAL_W."""
    g = sorted(((search.score((*s, 0.0, 0.0)), i, s) for i, w in enumerate(wins) for s in w[0]), reverse=True)
    out, win = NO_FIT, None
    for _, i, s in g[:n_start]:
        iou, cam = search.refine([s], wins[i][1], wins[i][2])
        if iou > out.iou:
            out, win = Fit(float(iou), _cam(cam)), wins[i]
    return search.finish(search.polish(out, *win[1:]), *win[1:]) if win else out


def cam_name(cam):
    if cam is None:
        return "none"
    az, el, roll, inv = cam
    if abs(el) > 75:
        side = "top" if el > 0 else "bottom"
    else:
        a = az % 360
        side = ("right", "front_right_iso", "front", "front_left_iso", "left", "rear_left_iso", "rear",
                "rear_right_iso")[int((a + 15) // 90 * 2 + ((a + 15) % 90 >= 30)) % 8]
    far = "far away" if inv < 0.02 else f"{1 / inv:.1f} robot radii away"
    return f"{side} (azimuth {az % 360:.0f}, elevation {el:.0f}, roll {roll:+.0f}, {far})"


def axes(cam):
    """(direction the camera looks along, its up vector)."""
    pos, _, up = _frame(*cam[:3])
    return -pos, up
