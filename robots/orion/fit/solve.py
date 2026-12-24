"""Solve the three photo cameras and the mirror-symmetric corners of Orion together. Writes solved.json.

Frame: +X robot right (image left), +Y forward, Z = 0 floor. Scale: half width at the floor corner W = HALF (photos carry no scale).
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R

HALF = 50.0
H = Path(__file__).parent
L = json.loads((H / "landmarks.json").read_text())
SIZE = {"aws72": (1337, 1162), "aws70": (473, 611), "aws69": (664, 751)}
AZ = {"aws72": 120, "aws70": 95, "aws69": 100}
P = sys.argv[1:] or list(SIZE)
names = sorted({k.split("_")[0] for p in SIZE for k in L[p]} | {"B"})
ix = {n: i for i, n in enumerate(names)}
N = 3 * len(names)
FLOOR = [("PF", 1.), ("RO", .5), ("RI", .5), ("W", .5), ("R", .5)]
SAME = [(0, "K2", "K"), (1, "K2", "K"), (0, "C2", "PF"), (0, "D2", "PF"), (0, "D", "PF"), (0, "K", "RO"), (0, "A", "RO"), (1, "RI", "RO"), (0, "R", "T"), (0, "S", "T"), (2, "D2", "D")]


def pt(X, k):
    n, s = k.split("_")
    return X[ix[n]] * [1 if s == "i" else -1, 1, 1]


def cam(c, X):
    q = R.from_rotvec(c[:3]).apply(X) + c[3:6] * 100
    return c[6] * 1000 * q[:, :2] / q[:, 2:] + c[7:9] * 1000


def res(v, full=False):
    X = v[:N].reshape(-1, 3)
    C = {p: v[N + 9 * i:N + 9 * i + 9] for i, p in enumerate(P)}
    o, per = [], []
    for p in P:
        w, h = SIZE[p]
        s = 0.0022 * w
        ks = list(L[p])
        d = cam(C[p], np.array([pt(X, k) for k in ks])) - np.array([L[p][k] for k in ks])
        per += [(p, k, *np.round(e, 1)) for k, e in zip(ks, d) if np.hypot(*e) > 2.5 * s]
        o += [d.ravel() / s, (C[p][7:9] * 1000 - [w / 2, h / 2]) / (.07 * w), [np.log(np.abs(C[p][6]) * 1000 / (1.8 * w)) / .6]]
    for p, a, b, px in [q for q in L["lines"] if q[0] in P]:
        (ax, ay), (bx, by) = cam(C[p], np.array([pt(X, a), pt(X, b)]))
        o.append([((bx - ax) * (px[1] - ay) - (by - ay) * (px[0] - ax)) / np.hypot(bx - ax, by - ay) / (.0022 * SIZE[p][0])])
    o += [[(X[ix[a]][k] - X[ix[b]][k]) / .5] for k, a, b in SAME]
    o += [[X[ix[n]][2] / s] for n, s in FLOOR] + [[(X[ix["W"]][0] - HALF) / .01, X[ix["RO"]][1] / .01]]
    o += [(X - X0).ravel() / 60]        # weak pull to the first guess keeps unseen points finite
    return per if full else np.concatenate([np.ravel(a) for a in o])


G = {"PF": (22, 0, 0), "RO": (28, 0, 0), "RI": (24, 0, 0), "W": (50, -45, 0), "S": (50, -75, 15), "T": (50, -100, 25), "R": (50, -80, 0), "K": (27, -75, 38), "K2": (27, -75, 42),
     "C2": (22, -80, 45), "D2": (22, -115, 52), "L2": (28, -118, 55), "D": (22, -115, 52), "A": (28, -118, 55), "B": (42, -118, 35),}


X0 = np.array([G[n] for n in names], float)


def look(az, el, d, p):
    a, e = np.radians([az, el])
    c = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    x = np.cross(-c, [0, 0, 1])
    x /= np.linalg.norm(x)
    M = np.array([x, np.cross(-c, x), -c])
    w, h = SIZE[p]
    return np.r_[R.from_matrix(M).as_rotvec(), (M @ [0, 50, -15] + [0, 0, d]) / 100, d * w / 110 / 1000, w / 2000, h / 2000]


best = None
for el in (30, 45, 60):
    for d in (300,):
        v0 = np.r_[np.array([G[n] for n in names], float).ravel(), *[look(AZ[p], el, d, p) for p in P]]
        s = least_squares(res, v0, loss="soft_l1", x_scale="jac", max_nfev=150)
        print(el, d, round(s.cost, 1))
        best = s if best is None or s.cost < best.cost else best
X = best.x[:N].reshape(-1, 3)
out = {"scale": f"half width at W = {HALF}", "points": {n: X[i].round(1).tolist() for n, i in ix.items()}, "cameras": {}}
for i, p in enumerate(P):
    c = best.x[N + 9 * i:N + 9 * i + 9]
    M = R.from_rotvec(c[:3]).as_matrix()
    v = -M.T @ (c[3:6] * 100) - [0, -50, 15]
    out["cameras"][p] = {"R": M.round(5).tolist(), "t": (c[3:6] * 100).round(2).tolist(), "f": round(c[6] * 1000, 1), "pp": (c[7:9] * 1000).round(1).tolist(),
                         "azimuth": round(float(np.degrees(np.arctan2(v[1], v[0]))), 1), "elevation": round(float(np.degrees(np.arcsin(v[2] / np.linalg.norm(v)))), 1), "distance": round(float(np.linalg.norm(v)))}
    print(p, {k: q for k, q in out["cameras"][p].items() if k not in "Rt"})
print(*[f"{k} {q}" for k, q in out["points"].items()], sep="\n")
print(*res(best.x, True), sep="\n")
(H / "solved.json").write_text(json.dumps(out, indent=1))
