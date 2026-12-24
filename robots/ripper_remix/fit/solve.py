"""Solve the three photo cameras and the mirror-symmetric corners of Ripper Remix together. Writes solved.json.

Frame: +X robot right (image left), +Y forward, Z = 0 floor. Scale: scoop half width U.x = 1 unit * HALF (photos carry no scale).
"""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R

HALF = 50.0
H = Path(__file__).parent
L = json.loads((H / "landmarks.json").read_text())
SIZE = {"aws72": (1239, 1100), "aws77": (552, 539), "aws70": (304, 343)}
AZ = {"aws72": 110, "aws77": 90, "aws70": 92}
P = list(SIZE)
names = sorted({k.split("_")[0] for p in P for k in L[p]} | {"E", "G", "Fb"})
ix = {n: i for i, n in enumerate(names)}
N = 3 * len(names)
FLOOR = [("B", .05), ("V", .5), ("Uf", .5), ("G", 2.), ("P12", 3.), ("P13", 3.)]
SAME = [(1, "T", "U"), (1, "U", "Uf"), (0, "U", "Uf"), (0, "Fr", "Fc"), (0, "Fc", "Fb"), (2, "P12", "G"), (2, "P1", "P2"), (2, "Fb", "T"), (2, "P12", "P13")]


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
        o += [d.ravel() / s, (C[p][7:9] * 1000 - [w / 2, h / 2]) / (.15 * w), [np.log(C[p][6] * 1000 / (1.8 * w)) / .6]]
    for p, a, b, px in L["lines"]:
        (ax, ay), (bx, by) = cam(C[p], np.array([pt(X, a), pt(X, b)]))
        o.append([((bx - ax) * (px[1] - ay) - (by - ay) * (px[0] - ax)) / np.hypot(bx - ax, by - ay) / (.0022 * SIZE[p][0])])
    o += [[(X[ix[a]][k] - X[ix[b]][k]) / .5] for k, a, b in SAME]
    o += [[X[ix[n]][2] / s] for n, s in FLOOR] + [[(X[ix["U"]][0] - HALF) / .01, X[ix["B"]][1] / .01]]
    return per if full else np.concatenate([np.ravel(a) for a in o])


G = {"T": (32, -30, 22), "U": (50, -30, 15), "V": (50, -8, 0), "B": (45, 0, 0), "C": (43, -8, 7), "Uf": (50, -30, 0), "pin": (26, -105, 45), "Fr": (18, -100, 45),
     "Fc": (18, -70, 42), "Fb": (18, -35, 22), "P1": (24, -95, 38), "P2": (32, -95, 38), "P3": (36, -95, 36), "P4": (42, -90, 30), "P5": (44, -70, 27), "P6": (40, -62, 28),
     "P7": (32, -70, 38), "P8": (44, -65, 20), "P10": (45, -90, 20), "P11": (48, -100, 15), "P12": (48, -65, 2), "P13": (48, -100, 2), "E": (30, -35, 20), "G": (35, -35, 2)}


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
    for d in (200, 350):
        v0 = np.r_[np.array([G[n] for n in names], float).ravel(), *[look(AZ[p], el, d, p) for p in P]]
        s = least_squares(res, v0, loss="soft_l1", x_scale="jac", max_nfev=300)
        print(el, d, round(s.cost, 1))
        best = s if best is None or s.cost < best.cost else best
X = best.x[:N].reshape(-1, 3)
out = {"scale": f"scoop half width = {HALF}", "points": {n: X[i].round(1).tolist() for n, i in ix.items()}, "cameras": {}}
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
