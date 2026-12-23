"""Mask mode "cut": separate the robot from a busy but robot-free border (glossy wood, a lit table) by a graph cut.

Colour distance from one background colour fails where the floor itself runs from dark grain to white glare. Here the
photo's border describes the background with several colours, the middle starts as "probably robot", and a minimum cut
decides every pixel by its colour model and by edges (GrabCut: Rother, Kolmogorov, Blake 2004), a few rounds over. It
reads the photo only, never the model. It cannot see a black robot on a black table: nothing in the pixels can.
Other objects in the photo (a neighbour robot, a box) can be named as rough polygons (`other`): their pixels are
background and teach neither side its colours. The robot's edge is still found in the photo, and `drawn_edge` tells when
it was not: when the outline runs along a polygon where the photo itself shows no edge.
"""

from __future__ import annotations

import numpy as np

SIZE = 200          # px, long side while cutting; the edge is refined by the smoothing on the way back up
RIM = 0.05          # of the short side: sure background
COLOURS = 6         # per side
ROUNDS = 5
FLOOR_PCT = 97.0   # a pixel stranger to the floor colours than this share of the rim starts as robot
SMOOTH = 25.0       # weight of an edge-free neighbour pair, in the units of the log-likelihoods
ROUND = 0.8         # share of the rim inside `other` polygons from which they alone are the background
PLACE = 60.0        # with polygons: how far apart opposite photo edges count, in grey levels
BLUR = 9.0         # in the same units: a floor colour also holds this far beyond where it was named
SCALE = 100         # the flow solver counts in integers


def _models(X, k, rng):
    """[(weight, mean, inverse covariance, log det)] of k colour clusters of X (n, 3)."""
    from scipy.cluster.vq import kmeans2

    X = X[rng.permutation(len(X))[:6000]]
    _, lab = kmeans2(X, k, minit="++", seed=rng, iter=15)
    out = []
    for j in range(k):
        Q = X[lab == j]
        if len(Q) < 10:
            continue
        C = np.cov(Q.T) + np.diag([4.0] * 3 + [BLUR ** 2] * (Q.shape[1] - 3))   # 2 grey levels of noise at least
        out.append((len(Q) / len(X), Q.mean(0), np.linalg.inv(C), np.linalg.slogdet(C)[1]))
    return out


def _cost(models, X):
    """Negative log-likelihood of each colour under its best cluster."""
    c = [-np.log(w) + 0.5 * ld + 0.5 * np.einsum("ij,jk,ik->i", X - m, iC, X - m) for w, m, iC, ld in models]
    return np.min(c, axis=0)


def _min_cut(fg_cost, bg_cost, pairs, weight):
    """True where a node stays on the robot side."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import breadth_first_order, maximum_flow

    n = len(fg_cost)
    s, t, idx = n, n + 1, np.arange(n)
    low = np.minimum(fg_cost, bg_cost)
    a, b = pairs
    i = np.concatenate([np.full(n, s), idx, a, b])
    j = np.concatenate([idx, np.full(n, t), b, a])
    c = np.concatenate([bg_cost - low, fg_cost - low, weight, weight])
    G = coo_matrix((np.round(c * SCALE).astype(np.int32), (i, j)), shape=(n + 2, n + 2)).tocsr()
    rest = G - maximum_flow(G, s, t).flow
    rest.data = np.maximum(rest.data, 0)
    rest.eliminate_zeros()
    side = np.zeros(n + 2, bool)
    side[breadth_first_order(rest, s, return_predecessors=False)] = True
    return side[:n]


def polygons(shape, polys):
    """Boolean (H, W) mask of polygons given in pixels [[(x, y), ...], ...]."""
    from PIL import Image, ImageDraw

    img = Image.new("L", (shape[1], shape[0]))
    for q in polys:
        ImageDraw.Draw(img).polygon([tuple(map(float, xy)) for xy in q], fill=255)
    return np.asarray(img) > 0


EDGE_NEAR = 3       # px at mask size: the outline "runs along" a polygon side within this
EDGE_COLOUR = 24.0  # RGB distance across the outline that counts as an edge in the photo


def drawn_edge(rgb, mask, other):
    """Share of the robot's outline that was drawn and not seen: it lies on the border of `other` and the photo has the
    same colour on both sides. A polygon round another object scores about 0; one laid across the robot does not."""
    from scipy import ndimage as nd

    rim = mask & ~nd.binary_erosion(mask)
    if not rim.any() or not other.any():
        return 0.0
    y, x = np.nonzero(rim)
    near = nd.distance_transform_edt(~other)[y, x] <= EDGE_NEAR
    out = nd.gaussian_filter(mask.astype(float), 2.0)
    n = -np.stack([nd.sobel(out, axis=0), nd.sobel(out, axis=1)])[:, y, x]
    n /= np.linalg.norm(n, axis=0) + 1e-9
    soft = nd.gaussian_filter(np.asarray(rgb, float), (1.0, 1.0, 0))

    def at(d):
        r = np.clip(np.round(y + d * n[0]).astype(int), 0, mask.shape[0] - 1)
        c = np.clip(np.round(x + d * n[1]).astype(int), 0, mask.shape[1] - 1)
        return soft[r, c]

    step = np.max([np.linalg.norm(at(d) - at(d - 2 * EDGE_NEAR), axis=1) for d in range(0, 2 * EDGE_NEAR + 1, 2)], axis=0)
    return float((near & (step < EDGE_COLOUR)).mean())


def cut(rgb, other=None):
    """Boolean robot mask of an (H, W, 3) photo; `other` (H, W) marks pixels that show something else."""
    from PIL import Image

    H, W = rgb.shape[:2]
    k = min(1.0, SIZE / max(H, W))
    h, w = max(8, round(H * k)), max(8, round(W * k))
    small = np.asarray(Image.fromarray(np.uint8(rgb)).resize((w, h), Image.LANCZOS), float)
    X = small.reshape(-1, 3)
    m = max(2, round(RIM * min(h, w)))
    rim = np.ones((h, w), bool)
    rim[m:-m, m:-m] = False
    rim = rim.ravel()
    ids = np.arange(h * w).reshape(h, w)
    a = np.concatenate([ids[:, :-1].ravel(), ids[:-1].ravel()])
    b = np.concatenate([ids[:, 1:].ravel(), ids[1:].ravel()])
    d2 = ((X[a] - X[b]) ** 2).sum(1)
    weight = SMOOTH * np.exp(-d2 / (2 * d2.mean() + 1e-9))
    other = np.zeros(h * w, bool) if other is None else np.asarray(
        Image.fromarray(np.uint8(other) * 255).resize((w, h), Image.BOX)).ravel() > 127
    rng = np.random.default_rng(0)
    if (other & rim).sum() >= ROUND * rim.sum():
        # the surroundings are named all round: they alone are the background, since the rim may hold a wheel. What is
        # left starts as robot, and where a colour is counts too: a black tyre is not the black table behind it.
        never, k = other, 2 * COLOURS
        X = np.hstack([X, np.mgrid[:h, :w].reshape(2, -1).T / max(h, w) * PLACE])
        floor = _cost(_models(X[never], k, rng), X)
        fg = ~never
    else:
        rim, k = rim & ~other, COLOURS
        never = rim | other
        floor = _cost(_models(X[rim], k, rng), X)   # from the rim alone: a cut that strays cannot teach it the robot
        fg = (floor > np.percentile(floor[rim], FLOOR_PCT)) & ~never
    back = np.where(other, 0.0, floor)
    for _ in range(ROUNDS):
        if fg.sum() < 50:
            break
        f = _cost(_models(X[fg], k, rng), X)
        f[never] = floor[never] + 1e4
        new = _min_cut(f, back, (a, b), weight)
        if (new == fg).all():
            break
        fg = new
    up = Image.fromarray(np.uint8(fg.reshape(h, w)) * 255).resize((W, H), Image.BICUBIC)
    return np.asarray(up) > 127
