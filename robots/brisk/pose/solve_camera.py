"""Solve the camera of both Brisk photos on points of the finished model and print how far each one lands from its pixel.

`python3 robots/brisk/pose/solve_camera.py`. The sizes in params.py were found with the same points, both cameras and
the sizes free at once, and then held to AWS 76, the sharp photo (AWS 78 is a 248 px thumbnail, enlarged six times here,
of a plate whose corners are cut a little further: expect a few of its own pixels there). The scale (which photos cannot show) is the 100 mm width that fitted the old 4 inch cube rule.
"""
import os
import sys

import numpy as np
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))

from brisk import params as P  # noqa: E402
from brisk.shapes import plate_point  # noqa: E402

W, L = P.PLATE_W / 2, P.PLATE_L
SCREW_1, SCREW_2 = P.PLATE_SCREWS
AIM = (0.0, 5.0, 15.0)

# name: (point on the model, pixel in AWS 76, pixel in AWS 78 or None), photos enlarged to the sizes in CENTRE
MARKS = {
    "plate front right": (plate_point(W, 0), (575, 914), (452, 1176)),
    "plate front left": (plate_point(-W, 0), (1528, 546), (1404, 735)),
    "plate side corner right": (plate_point(W, L - P.CORNER_V), (319, 462), (268, 700)),
    "plate side corner left": (plate_point(-W, L - P.CORNER_V), (1252, 207), (1212, 410)),
    "plate rear corner right": (plate_point(W - P.CORNER_U, L), (408, 244), (345, 378)),
    "plate rear corner left": (plate_point(P.CORNER_U - W, L), (1018, 102), (925, 220)),
    "upper screw right": (plate_point(SCREW_1[0], SCREW_1[1]), (519, 310), (418, 474)),
    "upper screw left": (plate_point(-SCREW_1[0], SCREW_1[1]), (1018, 183), (963, 305)),
    "lower screw right": (plate_point(SCREW_2[0], SCREW_2[1]), (597, 434), (482, 612)),
    "lower screw left": (plate_point(-SCREW_2[0], SCREW_2[1]), (1098, 294), (1030, 420)),
    "tray front corner, bottom": ((P.OUT_X, P.NOSE_Y, P.GROUND), (348, 730), (275, 830)),
    "hole between the wheels": ((P.OUT_X, *P.BIG_HOLE[:2]), (198, 533), None),
    "front axle pin": ((P.OUT_X, P.FRONT_Y, P.AXLE_Z), (277, 600), None),
    "link pivot": ((P.KNUCKLES[0][1], *P.A), (560, 141), (492, 265)),
}
CENTRE = {"AWS 76": (784, 481), "AWS 78": (744, 615)}
START = (0.9, 0.5, 0.0, 0.0, 0.0, 400.0, 3000.0)      # azimuth, elevation, roll, shift x and y, distance, focal length


def project(cam, points, centre):
    az, el, roll, sx, sy, far, focal = cam
    toward = np.array([np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el)])
    right = np.cross(-toward, [0, 0, 1])
    right /= np.linalg.norm(right)
    down = np.cross(-toward, right)
    u, v = right * np.cos(roll) + down * np.sin(roll), down * np.cos(roll) - right * np.sin(roll)
    rel = np.asarray(points, float) - AIM
    depth = far - rel @ toward
    return np.c_[(rel @ u + sx) / depth, (rel @ v + sy) / depth] * focal + centre


def solve(photo, column):
    names = [k for k, m in MARKS.items() if m[column]]
    points, pixels = [MARKS[k][0] for k in names], np.array([MARKS[k][column] for k in names], float)
    fit = least_squares(lambda c: (project(c, points, CENTRE[photo]) - pixels).ravel(), START, x_scale=[0.1, 0.1, 0.1, 5, 5, 50, 500], loss="soft_l1", f_scale=10)
    miss = np.linalg.norm(project(fit.x, points, CENTRE[photo]) - pixels, axis=1)
    az, el, roll = np.degrees(fit.x[:3])
    print(f"{photo}: azimuth {az:.0f}, elevation {el:.0f}, roll {roll:+.0f}, {fit.x[5]:.0f} mm away; median miss {np.median(miss):.0f} px of {2 * CENTRE[photo][0]}")
    for k, m in zip(names, miss):
        print(f"  {k:28s} {m:5.1f} px")


if __name__ == "__main__":
    solve("AWS 76", 1)
    solve("AWS 78", 2)
