"""Solve the camera of the AWS 66 photo from picked points, then read lid, guard and picture positions off it.

The tub outline and the rear middle lid screw fix the camera; the body size comes from params.py, so everything else is
measured against it. Run: python robots/pantherk/tools/photo_cal.py  -> pose/aws66_points.json
"""
import json
import os
import sys

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, "..", "..", ".."), os.path.join(HERE, "..", "src")):
    sys.path.insert(0, os.path.abspath(_p))
from pantherk import params as P  # noqa: E402

CENTRE = np.array([228.0, 240.0])          # middle of the 457 x 479 photo
TOP = P.TUB_Z1
FIX = [((P.TUB_HX, -P.TUB_HY, TOP), (118, 31)), ((-P.TUB_HX, -P.TUB_HY, TOP), (402, 41)), ((P.TUB_HX, P.TUB_HY, TOP), (82, 255)),
       ((-P.TUB_HX, P.TUB_HY, TOP), (390, 264)), ((0.0, -P.LID_BY, TOP + P.HEAD_H), (258, 49))]
READ = {                                   # name: (pixel, height the point is taken to be at)
    "side_screw_r": ((131, 82), TOP), "side_screw_l": ((376, 92), TOP), "front_screw_r": ((113, 228), TOP), "front_screw_l": ((362, 239), TOP),
    "picture_rear_r": ((134, 48), TOP), "picture_front_l": ((373, 225), TOP), "slot_r": ((149, 236), TOP), "slot_l": ((336, 250), TOP),
    "guard_rear_r": ((68, 90), TOP), "guard_rear_l": ((435, 99), TOP), "guard_tip_r": ((26, 455), P.FLOOR_Z + 1), "guard_tip_l": ((430, 442), P.FLOOR_Z + 1),
}


def project(v, points):
    q = np.atleast_2d(points) @ Rotation.from_rotvec(v[:3]).as_matrix().T + [v[3], v[4], 100 * v[5]]
    return 100 * v[6] * q[:, :2] / q[:, 2:] + CENTRE


def solve():
    xyz, px = (np.array(c, float) for c in zip(*FIX))
    el = np.radians(60)
    back = np.array([0, np.cos(el), np.sin(el)])
    right = np.array([-1.0, 0, 0])
    start = Rotation.from_matrix(np.stack([right, -np.cross(back, right), -back])).as_rotvec()
    return least_squares(lambda v: np.r_[(project(v, xyz) - px).ravel(), 0.3 * (v[6] - 9)], np.r_[start, 0, 0, 2.5, 9])


if __name__ == "__main__":
    fit = solve()
    turn = Rotation.from_rotvec(fit.x[:3]).as_matrix()
    eye = -turn.T @ [fit.x[3], fit.x[4], 100 * fit.x[5]]
    out = {"photo": "pantherk_ii.aws66.webp", "elevation": round(float(np.degrees(np.arctan2(eye[2], np.hypot(*eye[:2])))), 1),
           "rms_px": round(float(np.sqrt(np.mean(fit.fun[:-1] ** 2))), 2), "camera_mm": np.round(eye, 1).tolist(),
           "camera": np.round(fit.x, 5).tolist(), "read": {}}
    for name, (px, z) in READ.items():
        xy = least_squares(lambda q, px=px, z=z: project(fit.x, [q[0], q[1], z])[0] - px, [0, 0]).x
        out["read"][name] = np.round(xy, 1).tolist()
    json.dump(out, open(os.path.join(HERE, "..", "pose", "aws66_points.json"), "w"), indent=1)
    print(json.dumps(out))
