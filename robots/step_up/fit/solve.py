"""Solve the three photo cameras and the main sizes of Step Up together. Writes solved.json.

Frame: +X robot right, +Y forward (scoop end), floor Z = 0, Y = 0 midway between the axles. Scale: the kit wheel is 34 x 6.5 mm.
"""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R

HERE = Path(__file__).parent
WHEEL_R, WHEEL_W, BEVEL = 17.0, 6.5, 1.2
SIZE = {"aws72": (1294, 1428), "aws64": (1147, 1055), "aws65": (763, 729)}
START = {"aws72": (-60, 45), "aws64": (15, 50), "aws65": (92, 60)}          # azimuth, elevation of the camera
# tyre outlines [left, right, top, bottom] in pixels; None = hidden
TYRES = {"aws72": {"RL": (45, 240, 768, 1076), "FL": (297, 455, 533, None), "RR": (885, 1045, 996, 1344), "FR": (1093, 1235, 738, 1040)},
         "aws64": {"RR": (12, 230, 510, 730), "FR": (326, 543, 672, 893), "FL": (None, 953, 266, None)},
         "aws65": {"FR": (37, None, 417, 648), "RR": (30, None, 182, 407), "RL": (635, 692, 143, 365), "FL": (None, 733, 376, 607)}}
HUBS = {"aws72": {"FR": (1197, 890), "RR": (1004, 1170)}, "aws64": {"RR": (103, 633), "FR": (415, 803)}, "aws65": {}}
MARKS = {"aws72": {"plate_l_hi": (112, 893), "plate_r_hi": (880, 1112), "plate_r_lo": (858, 1330), "plate_l_lo": (108, 1098),
                   "pad_a_lo": (706, 516), "pad_b_lo": (970, 537), "pad_b_hi": (1060, 66), "pad_a_hi": (780, 32),
                   "scoop_l": (482, 556), "scoop_r": (1252, 778), "tip_1": (719, 546), "tip_0": (712, 576)},
         "aws64": {"plate_r_hi": (52, 480), "pad_a_lo": (790, 400), "pad_b_lo": (612, 520), "pad_b_hi": (346, 162), "pad_a_hi": (506, 26),
                   "base_r": (607, 857), "base_l": (943, 490), "tip_1": (757, 452), "tip_0": (772, 475)},
         "aws65": {"plate_r_hi": (80, 150), "plate_l_hi": (617, 112), "pad_a_lo": (551, 445), "pad_b_lo": (305, 428), "pad_b_hi": (303, 28), "pad_a_hi": (551, 18),
                   "base_l": (670, 626), "tip_1": (505, 472), "tip_0": (503, 499)}}
NAMES = {"track": 38, "axle": 27, "plate_l": -33, "plate_r": 33, "plate_y": -44, "plate_lean": 0, "plate_lo": 5, "plate_hi": 27,
         "pivot_y": 30, "pivot_z": 18, "pad_x0": -14, "pad_x1": 21, "pad_u0": 22, "pad_u1": 75, "pad_v": 2,
         "tip_x": -8, "tip_u0": 18, "tip_u1": 23,
         "roll_aws72": 0, "roll_aws64": 0, "roll_aws65": 0, "yaw_aws72": 0, "yaw_aws64": 0, "yaw_aws65": 0,
         "scoop_l": -40, "scoop_r": 40, "scoop_y": 47, "scoop_z": 22, "base_x": 36, "base_y": 45, "base_z": 6,
         "ang_aws72": 100, "ang_aws64": 160, "ang_aws65": 130}
KEYS = list(NAMES)
PRIOR = {"plate_lean": (0, 3), "scoop_z": (20, 4), "base_z": (6, 2), "pivot_y": (43.3, .1), "pivot_z": (17.5, .5), "pad_v": (2, 4),
         **{f"{k}_{p}": (0, 5) for k in ("roll", "yaw") for p in SIZE}}                        # the thin paddle is bent a little


def cam(c, X):
    q = R.from_rotvec(c[:3]).apply(X) + c[3:6] * 100
    return c[6] * 1000 * q[:, :2] / q[:, 2:] + c[7:9] * 1000


def tyre(g, name):
    x = g["track"] * (1 if name[1] == "R" else -1)
    y = g["axle"] * (1 if name[0] == "F" else -1)
    a = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    rings = [(WHEEL_R - BEVEL, WHEEL_W / 2), (WHEEL_R, WHEEL_W / 2 - BEVEL), (WHEEL_R, -WHEEL_W / 2 + BEVEL), (WHEEL_R - BEVEL, -WHEEL_W / 2)]
    return np.concatenate([np.c_[np.full(72, x + dx), y + r * np.cos(a), WHEEL_R + r * np.sin(a)] for r, dx in rings])


def mark(g, name, photo):
    p = name.split("_")
    if p[0] == "plate":
        return [g["plate_" + p[1]], g["plate_y"] + (g["plate_lean"] if p[2] == "hi" else 0), g["plate_" + p[2]]]
    if p[0] == "scoop":
        return [g[name], g["scoop_y"], g["scoop_z"]]
    if p[0] == "base":
        return [g["base_x"] * (1 if p[1] == "r" else -1), g["base_y"], g["base_z"]]
    a = np.radians(g["ang_" + photo])
    if p[0] == "tip":
        x, u, v = g["tip_x"], g["tip_u" + p[1]], 0
    else:
        u, v, x = g["pad_u0" if p[2] == "lo" else "pad_u1"], g["pad_v"], g["pad_x0" if p[1] == "a" else "pad_x1"]
        off = [x - g["pad_x0"], v, u - g["pad_u0"]]
        x, v, u = np.array([g["pad_x0"], 0, g["pad_u0"]]) + R.from_euler("yz", [g["roll_" + photo], g["yaw_" + photo]], degrees=True).apply(off)
    return [x, g["pivot_y"] + u * np.cos(a) + v * np.sin(a), g["pivot_z"] + u * np.sin(a) - v * np.cos(a)]


def unpack(v):
    n = len(KEYS)
    return dict(zip(KEYS, v[:n] * 10)), {p: v[n + 9 * i:n + 9 * i + 9] for i, p in enumerate(SIZE)}


def residuals(v, report=False):
    g, cams = unpack(v)
    out, rows = [], []
    for p, (w, h) in SIZE.items():
        s = 0.003 * w * (1 if p == "aws72" else 1.6)
        for name, box in TYRES[p].items():
            q = cam(cams[p], tyre(g, name))
            for got, want in zip((q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max()), box):
                if want is not None:
                    out.append((got - want) / s)
                    rows.append((p, name, round(got - want, 1)))
        pts = [(n, [g["track"] * (1 if n[1] == "R" else -1) + 2, g["axle"] * (1 if n[0] == "F" else -1), WHEEL_R], q) for n, q in HUBS[p].items()]
        pts += [(n, mark(g, n, p), q) for n, q in MARKS[p].items()]
        d = cam(cams[p], np.array([a[1] for a in pts], float)) - np.array([a[2] for a in pts])
        out += list(d.ravel() / s)
        rows += [(p, a[0], *np.round(e, 1)) for a, e in zip(pts, d)]
        out += list((cams[p][7:9] * 1000 - [w / 2, h / 2]) / (0.12 * w)) + [np.log(cams[p][6] * 1000 / (1.5 * w)) / 0.6]
    out += [(g[k] - m) / s for k, (m, s) in PRIOR.items()]
    return rows if report else np.array(out)


def look(photo, dist, twist=0):
    w, h = SIZE[photo]
    a, e = np.radians(START[photo])
    c = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    x = np.cross(-c, [0, 0, 1])
    x /= np.linalg.norm(x)
    m = R.from_euler("z", twist, degrees=True).as_matrix() @ np.array([x, np.cross(-c, x), -c])
    return np.r_[R.from_matrix(m).as_rotvec(), (m @ [0, 0, -25] + [0, 0, dist]) / 100, 1.5 * w / 1000, w / 2000, h / 2000]


if __name__ == "__main__":
    best = None
    for dist in (250,):
        for twist in (0, 20):
            v0 = np.r_[[NAMES[k] / 10 for k in KEYS], look("aws72", dist), look("aws64", dist, twist), look("aws65", dist)]
            s = least_squares(residuals, v0, loss="soft_l1", x_scale="jac", max_nfev=300)
            print(dist, twist, round(s.cost, 1))
            best = s if best is None or s.cost < best.cost else best
    g, cams = unpack(best.x)
    out = {"scale": "wheel 34 x 6.5 mm", "sizes": {k: round(float(x), 2) for k, x in g.items()}, "cameras": {}}
    for p, c in cams.items():
        m = R.from_rotvec(c[:3]).as_matrix()
        eye = -m.T @ (c[3:6] * 100)
        d = eye - [0, 0, 25]
        out["cameras"][p] = {"R": m.round(6).tolist(), "t": (c[3:6] * 100).round(3).tolist(), "f": round(c[6] * 1000, 1), "pp": (c[7:9] * 1000).round(1).tolist(),
                             "azimuth": round(float(np.degrees(np.arctan2(d[1], d[0]))), 1), "elevation": round(float(np.degrees(np.arcsin(d[2] / np.linalg.norm(d)))), 1),
                             "distance": round(float(np.linalg.norm(d)))}
        print(p, {k: x for k, x in out["cameras"][p].items() if k not in "Rt"})
    print(out["sizes"])
    print(*residuals(best.x, True), sep="\n")
    (HERE / "solved.json").write_text(json.dumps(out, indent=1))
