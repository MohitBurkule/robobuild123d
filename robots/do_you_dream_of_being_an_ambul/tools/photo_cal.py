"""Solve the camera and the robot's own sizes from the AWS 71 photo.

One pinhole camera and the main dimensions are fitted together (least squares) to landmarks read off the 1706 x 1187 photo and
to the outermost points of the wheels; the 34 mm wheel sets the scale. Prints the sizes params.py is built from.

    python3 tools/photo_cal.py
"""

import numpy as np
from scipy.optimize import least_squares

N = [
    "az",
    "el",
    "roll",
    "D",
    "f",
    "tx",
    "ty",
    "xo",
    "ww",
    "yf",
    "yr",
    "L",
    "lx",
    "ly1",
    "ly0",
    "sx",
    "sy1",
    "sy0",
    "smy",
    "wy",
    "zs",
    "sp",
    "bz",
    "bx",
    "ty_",
    "tz_",
    "tx_out",
    "tx_in",
    "py",
    "pz",
    "px",
]
P0 = [
    140,
    38,
    0,
    330,
    3500,
    0,
    0,
    47,
    7,
    20,
    -25,
    24,
    36,
    33,
    -38,
    32,
    28,
    -33,
    -33,
    40,
    13,
    11,
    4,
    36,
    70,
    2,
    36,
    18,
    40,
    24,
    37,
]
R = 17.0


def proj(p, X):
    a, e, r = np.radians(p[:3])
    D, f, tx, ty = p[3:7]
    pos = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.array([-np.sin(a), np.cos(a), 0])
    up = np.cross(pos, right)
    ri = right * np.cos(r) + up * np.sin(r)
    u = up * np.cos(r) - right * np.sin(r)
    X = np.atleast_2d(X) - np.array([0, 5, 14.0])
    d = D - X @ pos
    return np.stack([853 + f * (X @ ri - tx) / d, 593 - f * (X @ u - ty) / d], -1)


def pts(d):
    t = np.linspace(0, 2 * np.pi, 181)
    circ = lambda x, y: np.stack([0 * t + x, y + R * np.cos(t), R + R * np.sin(t)], -1)
    P = [
        ((-d["lx"], d["ly1"], d["L"]), (716, 748), 1),
        ((d["lx"], d["ly1"], d["L"]), (395, 272), 1),
        ((d["lx"], d["ly0"], d["L"]), (1108, 122), 1),
        ((d["sx"], d["sy1"], d["L"] + 0.7), (455, 283), 1),
        ((-d["sx"], d["sy1"], d["L"] + 0.7), (747, 700), 1),
        ((d["sx"], d["sy0"], d["L"] + 0.7), (943, 177), 1),
        ((-d["sx"], d["sy0"], d["L"] + 0.7), (1322, 540), 1),
        ((0, d["smy"], d["L"] + 0.7), (1243, 307), 1),
        ((d["sp"], d["wy"] + 0.8, d["zs"]), (364, 455), 1),
        ((0, d["wy"] + 0.8, d["zs"]), (440, 574), 1),
        ((-d["sp"], d["wy"] + 0.8, d["zs"]), (522, 707), 1),
        ((-d["xo"], d["yf"], R), (941, 848), 0.7),
        ((-d["xo"], d["yr"], R), (1533, 665), 0.7),
        ((-d["bx"], -1.5, d["bz"]), (1123, 803), 0.5),
        ((d["tx_out"], d["ty_"], d["tz_"]), (28, 505), 1),
        ((d["tx_in"], d["ty_"], 0.3), (85, 612), 1),
        ((-d["tx_in"], d["ty_"], d["tz_"]), (262, 985), 1),
        ((-d["tx_out"], d["ty_"], 0.3), (328, 1143), 1),
        ((d["px"], d["py"], d["pz"]), (330, 242), 1),
        ((-d["px"], d["py"], d["pz"]), (708, 795), 1),
        ((-d["px"], d["py"], 0.3), (737, 1030), 1),
    ]
    E = [
        (circ(-d["xo"], d["yf"]), 1, 1, 1022),
        (circ(-d["xo"], d["yf"]), 0, 1, 1121),
        (circ(-d["xo"], d["yr"]), 1, 1, 822),
        (circ(-d["xo"], d["yr"]), 0, 1, 1690),
        (circ(-d["xo"], d["yr"]), 1, -1, 462),
        (circ(d["xo"] - d["ww"], d["yr"]), 1, -1, 22),
        (circ(d["xo"], d["yr"]), 1, -1, 22),
        (circ(d["xo"] - d["ww"], d["yr"]), 0, 1, 1146),
        (circ(d["xo"], d["yf"]), 1, -1, 122),
        (circ(-d["xo"] + d["ww"], d["yf"]), 1, -1, 628),
        (circ(-d["xo"], d["yf"]), 0, -1, 738),
    ]
    return P, E


def res(p, v=0):
    d = dict(zip(N, p))
    P, E = pts(d)
    r = []
    q = proj(p, np.array([a[0] for a in P]))
    for a, b in zip(P, q):
        r += list((b - np.array(a[1])) * a[2])
    for c, ax, s, val in E:
        u = proj(p, c)[:, ax]
        r.append(((u * s).max() * s - val))
    r[2 * len(P) + 6] = 0
    r[2 * len(P) + 4] = 0  # rear-right outer rim and rear-left top are hidden or misread
    pri = [(d["tz_"] - 0.8) * 20, (d["ww"] - 6.5) * 8, (d["bx"] - d["lx"]) * 3, (d["px"] - d["tx_out"]) * 1.0]
    if v:
        for a, b in zip(P, q):
            print(a[1], np.round(b - np.array(a[1]), 1))
        print(np.round(r[2 * len(P) :], 1))
    return np.array(r + pri)


if __name__ == "__main__":
    best = None
    for az in (125, 140, 155):
        for D in (250, 400):
            p = list(P0)
            p[0] = az
            p[3] = D
            p[4] = D * 11
            s = least_squares(res, p, loss="soft_l1", f_scale=5, x_scale=np.maximum(np.abs(P0), 1), max_nfev=600)
            print(az, D, round(s.cost, 1), np.round(s.x[:7], 1))
            if best is None or s.cost < best.cost:
                best = s
    res(best.x, 1)
    for n, v in zip(N, best.x):
        print(n, round(v, 2), end="; ")
    print()
