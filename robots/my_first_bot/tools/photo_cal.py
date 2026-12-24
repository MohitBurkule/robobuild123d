"""Solve camera and body size of a My First Bot photo from picked points (full-size photo pixels). Width of the body = 100.

Frame: +X robot right, +Y forward, floor Z = 0, front edge of the wedge at y = 0. Deck: one plane from the front edge to
the rounded rear. Run: python tools/photo_cal.py  -> pose/photo_cal.json
"""
import json
import os

import numpy as np
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = {"aws67": (2016, 1836), "aws71": (2055, 1855)}
HW = 50.0


def project(P, cam, size):
    """cam = azimuth, elevation, roll (deg), distance, focal / image width, target x offset px, y offset px."""
    az, el, ro, dist, foc, ox, oy = cam
    a, e, r = np.radians([az, el, ro])
    pos = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.array([-np.sin(a), np.cos(a), 0])
    up = np.cross(pos, right)
    right, up = right * np.cos(r) + up * np.sin(r), up * np.cos(r) - right * np.sin(r)
    q = np.atleast_2d(P) - np.array([0, -50, 15])
    d = dist - q @ pos
    f = foc * size[0]
    return np.stack([size[0] / 2 + ox * 100 + f * (q @ right) / d, size[1] / 2 + oy * 100 - f * (q @ up) / d], 1)


class Body:
    """Named geometry unknowns: slope (rise per mm), length, rear height, and deck features."""

    def __init__(self, v):
        self.v = v

    def deck(self, x, y, h=0.0):
        s = np.arctan(self.v["slope"])
        return [x, y + h * np.sin(s), self.v["nose"] - y * self.v["slope"] + h * np.cos(s)]


def circle(b, x, y, r, n=48):
    s = np.arctan(b.v["slope"])
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    u, w = r * np.cos(t), r * np.sin(t)
    return np.array([b.deck(x + a, y + c * np.cos(s)) for a, c in zip(u, w)])


# start values of the geometry, then rows (kind, args, pixel)
G71 = dict(slope=.33, nose=1., length=100., seam=-38., groove=-88., erx=25., ery=-62., er=13., elx=-25., ely=-62., el=13.,
           sax=40., say=-42., sbx=40., sby=-62., scx=-40., scy=-42., sdx=-40., sdy=-62., slotx0=2., slotx1=-6., sloty0=-42., sloty1=-66., dome=12.,
           ax=0., ay=-60., az=85., m0x=30., m0y=-20., m4x=-30., m4y=-20., p1x=15., p1y=-60., p1z=85., p2x=-15., p2y=-60., p2z=85.)
R71 = [
    ("p", lambda b: [-HW, 0, 0], (860, 1800)), ("p", lambda b: [HW, 0, 0], (65, 960)),
    ("p", lambda b: [-HW, -b.v["length"], 0], (1980, 1130)),
    ("p", lambda b: b.deck(-HW, b.v["seam"]), (1290, 1437)), ("p", lambda b: [-HW, b.v["seam"], 0], (1280, 1562)),
    ("p", lambda b: b.deck(HW, b.v["seam"]), (415, 703)),
    ("p", lambda b: b.deck(-HW, b.v["groove"]), (1915, 880)), ("p", lambda b: b.deck(HW, b.v["groove"]), (937, 312)),
    ("p", lambda b: b.deck(b.v["sax"], b.v["say"], 1), (527, 672)), ("p", lambda b: b.deck(b.v["sbx"], b.v["sby"], 1), (708, 541)),
    ("p", lambda b: b.deck(b.v["scx"], b.v["scy"], 1), (1315, 1290)), ("p", lambda b: b.deck(b.v["sdx"], b.v["sdy"], 1), (1525, 1102)),
    ("p", lambda b: b.deck(b.v["slotx0"], b.v["sloty0"]), (865, 908)), ("p", lambda b: b.deck(b.v["slotx1"], b.v["sloty0"]), (932, 952)),
    ("p", lambda b: b.deck(b.v["slotx1"], b.v["sloty1"]), (1127, 793)),
    ("e", lambda b: circle(b, b.v["erx"], b.v["ery"], b.v["er"]), (708, 1019, 700)),
    ("e", lambda b: circle(b, b.v["elx"], b.v["ely"], b.v["el"]), (1187, 1576, 1089)),
    ("p", lambda b: b.deck(b.v["elx"], b.v["ely"], b.v["dome"]), (1346, 836)), ("p", lambda b: b.deck(b.v["erx"], b.v["ery"], b.v["dome"]), (826, 483)),
    ("p", lambda b: b.deck(b.v["m0x"], b.v["m0y"]), (445, 890)), ("p", lambda b: b.deck(b.v["m4x"], b.v["m4y"]), (950, 1345)),
]
G67 = dict(slope=.33, nose=1., length=100., front=15., rear=-88., erx=25., ery=-62., er=13., elx=-25., ely=-62., el=13., dome=12.,
           s1x=40., s1y=-55., s2x=0., s2y=-30., s3x=-40., s3y=-60., s4x=20., s4y=-12., s5x=-20., s5y=5., s6x=-35., s6y=-20., platey=-20., blade=55., ax=0., holey=-35.)
R67 = [
    ("p", lambda b: [b.v["blade"], b.v["front"], 0], (758, 1746)), ("p", lambda b: [-b.v["blade"], b.v["front"], 0], (1957, 1163)),
    ("p", lambda b: b.deck(HW, b.v["rear"]), (120, 640)), ("p", lambda b: b.deck(-HW, b.v["rear"]), (1235, 330)),
    ("p", lambda b: b.deck(HW, b.v["platey"]), (490, 1280)), ("p", lambda b: b.deck(-HW, b.v["platey"]), (1610, 782)),
    ("p", lambda b: [HW, -b.v["length"], 0], (95, 860)),
    ("e", lambda b: circle(b, b.v["erx"], b.v["ery"], b.v["er"]), (373, 722, 903)),
    ("e", lambda b: circle(b, b.v["elx"], b.v["ely"], b.v["el"]), (968, 1277, 695)),
    ("p", lambda b: b.deck(b.v["erx"], b.v["ery"], b.v["dome"]), (556, 668)), ("p", lambda b: b.deck(b.v["elx"], b.v["ely"], b.v["dome"]), (1147, 474)),
    ("p", lambda b: b.deck(b.v["s1x"], b.v["s1y"], 1), (337, 872)), ("p", lambda b: b.deck(b.v["s2x"], b.v["s2y"], 1), (820, 1003)),
    ("p", lambda b: b.deck(b.v["s3x"], b.v["s3y"], 1), (1326, 544)), ("p", lambda b: b.deck(b.v["s4x"], b.v["s4y"], 2), (755, 1250)),
    ("p", lambda b: b.deck(b.v["s5x"], b.v["s5y"], 2), (1341, 1292)), ("p", lambda b: b.deck(b.v["s6x"], b.v["s6y"], 2), (1489, 888)),
    ("p", lambda b: b.deck(b.v["ax"], b.v["holey"]), (1000, 990)),
]


def solve(name, geo, rows, az, extra=()):
    keys = list(geo)
    g0 = np.array([geo[k] for k in keys])
    c0 = np.array([az, 40, 0, 350, 1.2, 0, 0], float)
    span = np.where(np.abs(g0) > 2, 25.0, np.where(g0 == geo["slope"], 0.15, 3.0))

    def split(z):
        return c0 + z[:7] * np.array([20, 15, 5, 150, .5, 3, 3]), Body(dict(zip(keys, g0 + z[7:] * span)))

    def res(z):
        cam, b = split(z)
        r = []
        for kind, fn, px in rows:
            q = project(np.array(fn(b)), cam, SIZE[name])
            r += list(q[0] - px) if kind == "p" else [q[:, 0].min() - px[0], q[:, 0].max() - px[1], q[:, 1].max() - px[2]]
        return np.concatenate([np.array(r) / 6, 0.15 * z, *[np.atleast_1d(e(b)) for e in extra]])
    best = min((least_squares(res, np.r_[np.random.default_rng(i).normal(0, .5, 7), np.zeros(len(keys))], max_nfev=400) for i in range(4)), key=lambda s: s.cost)
    cam, b = split(best.x)
    n = sum(2 if k == "p" else 3 for k, _, _ in rows)
    rms = 6 * np.sqrt(np.mean(best.fun[:n] ** 2))
    print(name, "rms px", round(rms, 1), "camera", np.round(cam, 2))
    print("  ", {k: round(float(v), 2) for k, v in b.v.items()})
    return {"camera": [round(float(c), 3) for c in cam], "rms_px": round(rms, 2), "geometry": {k: round(float(v), 2) for k, v in b.v.items()}}


if __name__ == "__main__":
    out = {"aws71": solve("aws71", {k: v for k, v in G71.items() if k not in ("ax", "ay", "az", "p1x", "p1y", "p1z", "p2x", "p2y", "p2z")}, R71, 135,
                          [lambda b: (b.v["er"] - b.v["el"]) * 3]),
           "aws67": solve("aws67", G67, R67, 60, [lambda b: (b.v["er"] - b.v["el"]) * 3])}
    json.dump(out, open(os.path.join(HERE, "..", "pose", "photo_cal.json"), "w"), indent=1)
