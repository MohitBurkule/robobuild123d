"""Joint solve of the three photo cameras and the mirror-symmetric landmarks of landmarks.json. Frame: deck top Z = 0,
hinge bolts Y = 0, +X robot right, +Y forward. Scale: the two switch screws are 15 mm apart (BBB ant switch). Writes solved.json."""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot

HERE = Path(__file__).parent
L = json.loads((HERE / "landmarks.json").read_text())
SIZE = {"aws70": (1832, 1351), "aws74": (1329, 951), "aws73": (866, 784)}
SWITCH_PITCH, HEAD = 15.0, 1.2
GUESS = {"lid_r": (26, 4, 9), "lid_s": (18, 36, 10), "arm_s": (25, 20, 4), "hb": (38, 0, 6), "hn": (10, 0, 6), "cs": (0, 2, 1),
         "sw_f": (32, 28, 1), "sw_r": (32, 13, 1), "ds": (43, 48, 1), "dk_r": (40, -8, 0), "nt_i": (40, 22, 0), "rp_t": (40, -10, 0),
         "pn_tr": (52, -12, 2), "pn_br": (52, -10, -18), "pn_cb": (52, 0, -28), "pn_bf": (52, 80, -28), "pn_tf": (52, 48, 2),
         "ps_r": (53, 25, -10), "ps_f": (53, 55, -15), "fl_t": (47, 48, 12), "fl_b": (47, 85, -28), "fs": (18, 65, -5)}
SAME_X = [("sw_f", "sw_r"), ("fl_t", "fl_b"), ("pn_tr", "pn_br"), ("pn_tr", "pn_cb"), ("pn_tr", "pn_bf"), ("pn_tr", "pn_tf"),
          ("ps_r", "ps_f"), ("dk_r", "nt_i"), ("dk_r", "rp_t")]
SAME_Z = [("pn_cb", "pn_bf"), ("pn_tr", "pn_tf"), ("hb", "hn")]
FLAT = {"ds": HEAD, "sw_f": HEAD, "sw_r": HEAD, "cs": HEAD, "dk_r": 0, "nt_i": 0}
NAMES = sorted(GUESS)
IX = {n: i for i, n in enumerate(NAMES)}
N = len(NAMES)


ON_ARM = ("lid_r", "lid_s", "arm_s", "fl_t", "fl_b", "fs")     # the arm rests at a slightly different angle in each photo


def point(X, key, lift=0.0):
    name, side = key.rsplit("_", 1)
    p = X[IX[name]].copy()
    if name in ON_ARM:
        hinge_z, s, c = X[IX["hb"]][2], np.sin(lift), np.cos(lift)
        y, z = p[1], p[2] - hinge_z
        p[1:] = y * c - z * s, y * s + z * c + hinge_z
    p[0] = {"r": abs(p[0]), "l": -abs(p[0]), "c": 0}[side]
    return p


def project(c, W):
    q = Rot.from_rotvec(c[:3]).apply(W) + c[3:6] * 100
    return c[6] * 1000 * q[:, :2] / q[:, 2:] + c[7:9] * 1000


def residuals(v, detail=False):
    X, C = v[:3 * N].reshape(N, 3), v[3 * N:3 * N + 27].reshape(-1, 9)
    lifts = [0, *v[3 * N + 27:]]
    out, table = [], []
    for c, lift, (photo, marks) in zip(C, lifts, L.items()):
        w, h = SIZE[photo]
        d = project(c, np.array([point(X, k, lift) for k in marks])) - np.array(list(marks.values()))
        out.append(d.ravel() / (w / 500))
        out.append([(c[7] * 1000 - w / 2) / (w / 6), (c[8] * 1000 - h / 2) / (h / 6), np.log(max(c[6], .01) * 1000 / w / 1.4)])
        table += [(photo, k, *np.round(e, 1)) for k, e in zip(marks, d)]
    if detail:
        return table
    out += [[(X[IX[a]][i] - X[IX[b]][i]) / .3] for i, pairs in ((0, SAME_X), (2, SAME_Z)) for a, b in pairs]
    out += [[(X[IX[n]][2] - z) / .2] for n, z in FLAT.items()]
    out += [[(X[IX["sw_f"]][1] - X[IX["sw_r"]][1] - SWITCH_PITCH) / .02, X[IX["hb"]][1] / .01, X[IX["hn"]][1] / .05, X[IX["cs"]][0]]]
    return np.concatenate([np.ravel(o) for o in out])


def look(az, el, dist, size):
    a, e = np.radians([az, el])
    z = -np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    x = np.cross(z, [0, 0, 1])
    x /= np.linalg.norm(x)
    M = np.array([x, np.cross(z, x), z])
    t = M @ -np.array([0, 40, -10]) + [0, 0, dist]
    return np.r_[Rot.from_matrix(M).as_rotvec(), t / 100, size[0] * 1.4 / 1000, size[0] / 2000, size[1] / 2000]


best = None
for dist in (170, 260):
    start = np.r_[np.array([GUESS[n] for n in NAMES], float).ravel(), look(140, 38, dist, SIZE["aws70"]),
                  look(65, 38, dist, SIZE["aws74"]), look(140, 60, dist, SIZE["aws73"]), 0, 0]
    s = least_squares(residuals, start, loss="soft_l1", x_scale="jac", max_nfev=600)
    print(dist, s.cost)
    best = s if best is None or s.cost < best.cost else best
X, C = best.x[:3 * N].reshape(N, 3), best.x[3 * N:3 * N + 27].reshape(-1, 9)
print("arm lift against aws70, deg:", np.degrees(best.x[3 * N + 27:]).round(1))
out = {"points": {n: [round(float(abs(p[0])), 1), *(round(float(a), 1) for a in p[1:])] for n, p in zip(NAMES, X)}, "cameras": {}}
for c, photo in zip(C, L):
    M = Rot.from_rotvec(c[:3]).as_matrix()
    pos = -M.T @ (c[3:6] * 100)
    out["cameras"][photo] = {"R": M.round(6).tolist(), "t": (c[3:6] * 100).round(3).tolist(), "f": round(c[6] * 1000, 1),
                             "pp": (c[7:9] * 1000).round(1).tolist(), "pos": pos.round(1).tolist()}
    v = pos - [0, 35, -12]
    print(photo, "azimuth", np.degrees(np.arctan2(v[1], v[0])).round(1), "elevation",
          np.degrees(np.arcsin(v[2] / np.linalg.norm(v))).round(1), "distance", np.linalg.norm(v).round(), out["cameras"][photo]["f"], out["cameras"][photo]["pp"])
for n, p in out["points"].items():
    print(n, p)
print(*[r for r in residuals(best.x, True) if abs(r[2]) + abs(r[3]) > SIZE[r[0]][0] / 150], sep="\n")
(HERE / "solved.json").write_text(json.dumps(out, indent=1) + "\n")
