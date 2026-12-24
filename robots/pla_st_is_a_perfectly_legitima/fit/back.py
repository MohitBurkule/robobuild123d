"""Back-project photo pixels onto a plane: `python3 back.py aws65 x=-10 "300,250 310,240"` prints robot-frame points (mm)."""
import json
import sys
from pathlib import Path

import numpy as np

S = json.loads((Path(__file__).parent / "solved.json").read_text())["cameras"]


def back(photo, axis, val, px):
    c = S[photo]
    M, t = np.array(c["R"]), np.array(c["t"])
    o = -M.T @ t
    d = M.T @ np.array([(px[0] - c["pp"][0]) / c["f"], (px[1] - c["pp"][1]) / c["f"], 1])
    a = "xyz".index(axis)
    return (o + d * (val - o[a]) / d[a]).round(1)


def project(photo, W):
    c = S[photo]
    q = np.atleast_2d(W) @ np.array(c["R"]).T + np.array(c["t"])
    return c["f"] * q[:, :2] / q[:, 2:] + np.array(c["pp"])


if __name__ == "__main__":
    for a in range(2, len(sys.argv), 2):
        ax, v = sys.argv[a].split("=")
        for p in sys.argv[a + 1].split():
            print(sys.argv[1], sys.argv[a], p, *back(sys.argv[1], ax, float(v), tuple(map(float, p.split(",")))))
