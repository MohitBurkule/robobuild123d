"""Mask mode "cut": separate the robot from a busy but robot-free border (glossy wood, a lit table) by a graph cut.

Colour distance from one background colour fails where the floor itself runs from dark grain to white glare. Here the
photo's border describes the background with several colours, the middle starts as "probably robot", and a minimum cut
decides every pixel by its colour model and by edges (GrabCut: Rother, Kolmogorov, Blake 2004), a few rounds over. It
reads the photo only: no model, no drawn hint. It cannot see a black robot on a black table: nothing in the pixels can.
"""

from __future__ import annotations

import numpy as np

SIZE = 200          # px, long side while cutting; the edge is refined by the smoothing on the way back up
RIM = 0.05          # of the short side: sure background
COLOURS = 6         # per side
ROUNDS = 5
FLOOR_PCT = 97.0   # a pixel stranger to the floor colours than this share of the rim starts as robot
SMOOTH = 25.0       # weight of an edge-free neighbour pair, in the units of the log-likelihoods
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
        C = np.cov(Q.T) + 4.0 * np.eye(3)   # 2 grey levels of noise at least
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


def cut(rgb):
    """Boolean robot mask of an (H, W, 3) photo."""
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
    rng = np.random.default_rng(0)
    floor = _cost(_models(X[rim], COLOURS, rng), X)   # from the rim alone: a cut that strays cannot teach it the robot
    fg = (floor > np.percentile(floor[rim], FLOOR_PCT)) & ~rim
    for _ in range(ROUNDS):
        if fg.sum() < 50:
            break
        f = _cost(_models(X[fg], COLOURS, rng), X)
        f[rim] = floor[rim] + 1e4
        new = _min_cut(f, floor, (a, b), weight)
        if (new == fg).all():
            break
        fg = new
    up = Image.fromarray(np.uint8(fg.reshape(h, w)) * 255).resize((W, H), Image.BICUBIC)
    return np.asarray(up) > 127
