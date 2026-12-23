"""Joint solve of the three photo cameras (AWS 63, 65, 67) and the 3D landmarks. Frame: +X robot right, +Y forward, +Z up,
floor at z = 0. Suffix _r / _l: mirror pair, _n: single point. Scale: the M2 pan heads are 4 mm across."""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R

H = Path(__file__).parent
L = json.loads((H / "landmarks.json").read_text())
SIZE = {"aws67": (1352, 1232), "aws63": (485, 475), "aws65": (680, 478)}
SIG = {"aws67": 5.0, "aws63": 2.0, "aws65": 2.2}
SOFT = {"wf": 4, "wb": 4, "piv": 2, "obot": 3, "otop": 2, "fbot": 1.5, "rt": 3, "wfb": 3, "wbb": 3, "otip": 2, "oclip": 2, "btop": 2}
P = list(L)
names = sorted({k if k[-1] == "n" else k[:-2] for p in P for k in L[p]})
ix = {n: i for i, n in enumerate(names)}
n = len(names)


def key(k):
    return k if k[-1] == "n" else k[:-2]


def pt(X, k):
    q = X[ix[key(k)]].copy()
    if k[-1] != "n":
        q[0] = abs(q[0]) * (1 if k[-1] == "r" else -1)
    return q


def cam(c, W, size):
    q = R.from_rotvec(c[:3]).apply(W) + c[3:6] * 100
    f = c[6] * size[0]
    return np.c_[f * q[:, 0] / q[:, 2] + c[7] * size[0], f * q[:, 1] / q[:, 2] + c[8] * size[0]]


HEADS = {"aws67": {"wu_r": 52, "wu_l": 51, "wl_r": 52, "wl_l": 52, "bs_r": 47, "bs_l": 47}, "aws63": {"wu_r": 14, "wl_r": 14, "wl_l": 14}, "aws65": {"wu_r": 17, "wl_l": 16}}
SAMEZ = [("tof", "tob"), ("tof", "tif_n"), ("tof", "tib_n"), ("tof", "tir_n"), ("lf", "lb"), ("lb", "ls_n"), ("fbot", "obot"), ("fbot", "oclip"), ("wf", "wb")]
SAMEY = [("wf", "wfb"), ("wb", "wbb"), ("tof", "tif_n"), ("tob", "tib_n"), ("tof", "tir_n")]
SAMEX = [("tof", "tob"), ("lf", "lb"), ("tif_n", "tib_n"), ("h1", "h2"), ("h1", "h3"), ("h1", "h4"), ("wu", "wl"), ("wu", "wh"), ("wf", "wb"), ("wf", "wfb"), ("wb", "wbb"),
         ("h1", "pin"), ("sk1_n", "sk2_n")]


def res(v, full=False):
    X = v[:3 * n].reshape(n, 3)
    C = {p: v[3 * n + 9 * i:3 * n + 9 * i + 9] for i, p in enumerate(P)}
    o, per = [], []
    for p in P:
        ks = list(L[p])
        d = cam(C[p], np.array([pt(X, k) for k in ks]), SIZE[p]) - np.array([L[p][k] for k in ks], float)
        w = np.array([SIG[p] * SOFT.get(key(k), 1) for k in ks])
        o.append((d / w[:, None]).ravel())
        per += [(p, k, *np.round(e, 1)) for k, e in zip(ks, d)]
        for k, px in HEADS[p].items():
            z = (R.from_rotvec(C[p][:3]).apply(pt(X, k)) + C[p][3:6] * 100)[2]
            o.append([(C[p][6] * SIZE[p][0] * 4.0 / z - px) / (.06 * px)])
        o.append([(C[p][7] - .5) / .12, (C[p][8] - SIZE[p][1] / SIZE[p][0] / 2) / .12, np.log(C[p][6] / 2.2) / .6])
    for pr, a in ((SAMEX, 0), (SAMEY, 1), (SAMEZ, 2)):
        o.append([((abs(X[ix[s]][a]) - abs(X[ix[t]][a])) if a == 0 else X[ix[s]][a] - X[ix[t]][a]) / .5 for s, t in pr])
    o.append([X[ix["fbot"]][2] / .05, X[ix["fbot"]][1] / .05, (X[ix["wfb"]][2]) / .3, X[ix["wbb"]][2] / .3])
    return per if full else np.concatenate([np.ravel(a) for a in o])


G = {"ftop": (20, -20, 30), "fbot": (20, 0, 0), "otop": (45, -30, 28), "obot": (48, -10, 0), "wu": (7, -15, 24), "wl": (7, -10, 16), "wh": (7, -6, 8),
     "bs": (7, -24, 36), "btop": (12, -24, 40), "h1": (8, -88, 60), "h2": (8, -76, 56), "h3": (8, -60, 50), "h4": (8, -42, 44), "lf": (26, -34, 28),
     "lb": (26, -56, 28), "ls_n": (-22, -56, 28), "tof": (44, -56, 32), "tob": (44, -74, 32), "tif_n": (-24, -56, 32), "tib_n": (-24, -74, 32),
     "tir_n": (24, -56, 32), "rt": (24, -96, 32), "piv": (16, -96, 40), "pin": (8, -92, 52), "sk1_n": (45, -62, 24), "sk2_n": (45, -62, 14),
     "wf": (46, -40, 18), "wb": (46, -82, 18), "wfb": (46, -40, 0), "wbb": (46, -82, 0), "otip": (50, -12, 8), "oclip": (28, -4, 0)}


def look(az, el, d, f, s):
    a, e = np.radians([az, el])
    z = -np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    x = np.cross(z, [0, 0, 1]); x /= np.linalg.norm(x)
    M = np.array([x, np.cross(z, x), z])
    return np.r_[R.from_matrix(M).as_rotvec(), M @ np.array([0, 50, -20]) * .01 + np.array([0, 0, d / 100]), f, .5, s[1] / s[0] / 2]


best = None
for a67, a63, a65 in ((80, 60, 150),):
    for d in (250, 400):
        v = np.r_[np.array([G[k] for k in names], float).ravel()] + 0
        c = {"aws67": look(a67, 35, d, d / 130, SIZE["aws67"]), "aws63": look(a63, 50, d, d / 130, SIZE["aws63"]), "aws65": look(a65, 35, d, d / 130, SIZE["aws65"])}
        s = least_squares(res, np.r_[v, *[c[p] for p in P]], loss="soft_l1", x_scale="jac", max_nfev=300)
        print(a67, d, round(s.cost, 1))
        if best is None or s.cost < best.cost:
            best = s
v = best.x
X = v[:3 * n].reshape(n, 3)
out = {"points": {}, "cameras": {}}
for k in names:
    q = X[ix[k]]
    out["points"][k] = [round(float(q[0] if k[-1] == "n" else abs(q[0])), 1), *[round(float(a), 1) for a in q[1:]]]
    print(k, out["points"][k])
for i, p in enumerate(P):
    c = v[3 * n + 9 * i:3 * n + 9 * i + 9]
    M = R.from_rotvec(c[:3]).as_matrix()
    pos = -M.T @ (c[3:6] * 100)
    w = pos - np.array([0, -50, 20])
    out["cameras"][p] = {"R": M.round(6).tolist(), "t": (c[3:6] * 100).round(3).tolist(), "f": round(c[6] * SIZE[p][0], 1), "pp": [round(c[7] * SIZE[p][0], 1), round(c[8] * SIZE[p][0], 1)]}
    print(p, "az %.1f el %.1f dist %.0f" % (np.degrees(np.arctan2(w[1], w[0])), np.degrees(np.arcsin(w[2] / np.linalg.norm(w))), np.linalg.norm(w)), "f/w %.2f pp %s" % (c[6], c[7:9].round(2)))
for e in res(v, True):
    if np.hypot(e[2], e[3]) > 3 * SIG[e[0]]:
        print("bad", *e)
(H / "solved.json").write_text(json.dumps(out, indent=1))
