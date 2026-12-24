"""Solve both photo cameras, the mirror-symmetric chassis corners and the lifter fin together. Writes solved.json.

Frame: +X robot right (image left), +Y forward, Z = 0 floor. Names starting with @ lie on the fin, which turns about PV by
`angle` between the photos (0 in aws71). Suffix r / l / c = right, left, centre; i = inner face of the fin, o = nut or horn outside it. Photos carry no
scale: it is set by HALF, half the width at the widest point of the body.
"""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R

HALF, FIN_T = 50.0, 2.0
H = Path(__file__).parent
L = json.loads((H / "landmarks.json").read_text())
SIZE = {"aws71": (1719, 1209), "aws69": (916, 985)}
AZ = {"aws71": 55, "aws69": 115}
P = list(SIZE)
body = sorted({k.split("_")[0] for p in P for k in L[p] if k[0] != "@"})
fin = sorted({k.split("_")[0] for p in P for k in L[p] if k[0] == "@"})
B, F = {n: i for i, n in enumerate(body)}, {n: i for i, n in enumerate(fin)}
NB, NF = 3 * len(body), 2 * len(fin)
N = NB + NF + 5                         # + horn's offset, front plate's sideways offset, fin x right, left, angle


def cam(c, X):
    q = R.from_rotvec(c[:3]).apply(X) + c[3:6] * 100
    return c[6] * 1000 * q[:, :2] / q[:, 2:] + c[7:9] * 1000


def pts(v, p):
    X, Y = v[:NB].reshape(-1, 3), v[NB:NB + NF].reshape(-1, 2)
    xr, xl, ang = v[N - 3:N]
    a = 0 if p == "aws71" else ang
    M = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    pv, out = Y[F["@PV"]], []
    for k in L[p]:
        n, s = k.split("_")
        if n[0] == "@":
            x = (1 if s[0] == "r" else -1) * ((xr if s[0] == "r" else xl) + {"i": -FIN_T, "o": v[N - 5]}.get(s[1:], 0))
            out.append([x, *(pv + M @ (Y[F[n]] - pv))])
        else:
            out.append(X[B[n]] * [{"r": 1, "l": -1, "c": 0}[s], 1, 1] + [v[N - 4] if n[0] == "P" else 0, 0, 0])
    return np.array(out)


def res(v, full=False):
    X = {n: v[3 * i:3 * i + 3] for n, i in B.items()}
    o, per = [], []
    for i, p in enumerate(P):
        c, (w, h) = v[N + 9 * i:N + 9 * i + 9], SIZE[p]
        s = .0025 * max(w, h)
        d = cam(c, pts(v, p)) - np.array(list(L[p].values()))
        per += [(p, k, *np.round(e, 1)) for k, e in zip(L[p], d) if np.hypot(*e) > 2.5 * s]
        o += [d.ravel() / s, (c[7:9] * 1000 - [w / 2, h / 2]) / (.08 * w), [np.log(max(c[6], .1) * 1000 / (1.4 * w)) / .6]]
    top = [X[n][2] for n in ("Ts", "Ti", "Tc", "Td")]
    o += [(np.array(top) - np.mean(top)) / .3]
    d = X["Pb"] - X["Pt"]
    d = d / np.hypot(d[1], d[2])
    o += [[((X[n][1] - X["Pt"][1]) * d[2] - (X[n][2] - X["Pt"][2]) * d[1]) / .3] for n in ("Ps", "Ph")]
    o += [[(X["Pb"][2] - 1) / .5], [(X["M"][2] - 1.5) / .5], [(X["F"][2] - 1.5) / .5], [(X["M"][0] - HALF) / .02], [X["Pb"][1] / .01], [X["Ph"][0] / .01], [(v[N - 5] - 4) / 2]]
    o += [[(X["RC"][2] - X["RD"][2]) / 2], [(X["Sc"][2] - 1.5) / .5], [(X["Pt"][2] - np.mean(top) - 1) / .5], [(X["Tt"][2] - np.mean(top) - 1) / 1.5]]
    return per if full else np.concatenate([np.ravel(a) for a in o])


G = {"Pt": (38, -30, 28), "Pb": (38, 0, 1), "Ps": (33, -20, 20), "Ph": (0, -22, 22), "Ts": (36, -58, 28), "Ti": (30, -65, 28), "Tt": (28, -85, 28), "Tc": (42, -50, 28),
     "Td": (40, -35, 28), "M": (50, -45, 1), "F": (42, -5, 1), "RC": (42, -105, 22), "RD": (36, -108, 24), "RE": (28, -108, 27), "Sa": (45, -100, 20), "Sb": (48, -60, 22),
     "Sc": (50, -58, 1), "S1": (45, -98, 17), "S2": (49, -62, 14)}
GF = {"@PV": (-85, 38), "@H1": (-78, 38), "@H2": (-72, 38), "@BB": (-65, 40), "@SL": (-60, 38), "@L1": (-62, 33), "@L2": (-32, 31), "@L3": (-8, 10), "@TP": (-3, 5), "@U3": (0, 9),
      "@U2": (-28, 38), "@RT": (-90, 60), "@NK": (-80, 45)}


def look(az, el, d, p):
    a, e = np.radians([az, el])
    c = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    x = np.cross(-c, [0, 0, 1])
    x /= np.linalg.norm(x)
    M = np.array([x, np.cross(-c, x), -c])
    w, h = SIZE[p]
    return np.r_[R.from_matrix(M).as_rotvec(), (M @ [0, 50, -15] + [0, 0, d]) / 100, d * w / 120 / 1000, w / 2000, h / 2000]


if __name__ == "__main__":
    best = None
    for el in (40,):
        for d in (250,):
            v0 = np.r_[np.array([G[n] for n in body], float).ravel(), np.array([GF[n] for n in fin], float).ravel(), 4, 0, 22, 22, np.radians(95), *[look(AZ[p], el, d, p) for p in P]]
            s = least_squares(res, v0, loss="soft_l1", x_scale="jac", max_nfev=400)
            print(el, d, round(s.cost, 1))
            best = s if best is None or s.cost < best.cost else best
    v = best.x
    out = {"scale": f"half width {HALF}", "points": {n: v[3 * i:3 * i + 3].round(1).tolist() for n, i in B.items()},
           "fin": {n[1:]: v[NB + 2 * i:NB + 2 * i + 2].round(1).tolist() for n, i in F.items()},
           "horn_out": round(float(v[N - 5]), 1), "plate_dx": round(float(v[N - 4]), 2), "fin_x": v[N - 3:N - 1].round(2).tolist(), "angle": round(float(np.degrees(v[N - 1])), 1), "cameras": {}}
    for i, p in enumerate(P):
        c = v[N + 9 * i:N + 9 * i + 9]
        M = R.from_rotvec(c[:3]).as_matrix()
        q = -M.T @ (c[3:6] * 100) - [0, -50, 15]
        out["cameras"][p] = {"R": M.round(5).tolist(), "t": (c[3:6] * 100).round(2).tolist(), "f": round(c[6] * 1000, 1), "pp": (c[7:9] * 1000).round(1).tolist(),
                             "azimuth": round(float(np.degrees(np.arctan2(q[1], q[0]))), 1), "elevation": round(float(np.degrees(np.arcsin(q[2] / np.linalg.norm(q)))), 1), "distance": round(float(np.linalg.norm(q)))}
        print(p, {k: x for k, x in out["cameras"][p].items() if k not in "Rt"})
    print({k: out[k] for k in ("points", "fin", "plate_dx", "fin_x", "angle")})
    print(*res(v, True), sep="\n")
    (H / "solved.json").write_text(json.dumps(out, indent=1))
