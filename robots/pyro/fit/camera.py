"""Fits the event photo's camera to the finished model and prints how far each landmark lands from the photo.

python robots/pyro/fit/camera.py            # writes camera.json
Landmarks (landmarks.json) are pixels read by eye; "-name" is the same point mirrored to the robot's left side.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import pyro as K  # noqa: E402

HEAD = 2.0   # height of a pan head
# Result of the full solve (camera and shape together, 60+ marks along the outlines); only small corrections are allowed here.
START = {"f": 4579.0, "cx": 842.0, "cy": 507.0, "azimuth": 62.4, "elevation": 31.4, "roll": 0.64, "distance": 316.0, "tx": 0.0, "ty": 0.0, "tz": 18.0}
STEP = {"f": 100.0, "cx": 10.0, "cy": 10.0, "azimuth": 1.0, "elevation": 1.0, "roll": 0.5, "distance": 5.0, "tx": 3.0, "ty": 3.0, "tz": 3.0}


def model_points():
    """Landmarks in robot coordinates, straight from the model's own sizes."""
    half = K.FORK_W / 2
    return {
        "pod_inner": (K.SLOT_X, K.POD_Y1, K.BELLY),
        "fork_outer": (K.FORK_X + half, K.FORK_TIP, K.FORK_LOW), "fork_inner": (K.FORK_X - half, K.FORK_TIP, K.FORK_LOW),
        "rail_screw": (*K.RAIL_SCREW, K.RAIL_TOP + HEAD), "crease": (K.SLOT_X, K.CREASE_Y, K.CREASE_Z),
        "deck_front": (K.DECK_X, K.DECK_Y1, K.DECK_Z), "deck_rear": (K.TAIL_X, K.TAIL_Y, K.DECK_Z),
        "axle_right": (K.CAP_X, K.AXIS_Y, K.AXIS_Z),
    }


def project(c, points):
    """Pinhole picture of the points; azimuth from +x towards +y, elevation above the floor (degrees)."""
    a, e, r = np.radians([c["azimuth"], c["elevation"], c["roll"]])
    out = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.array([-np.sin(a), np.cos(a), 0.0])
    up = np.cross(out, right)
    right, up = right * np.cos(r) + up * np.sin(r), up * np.cos(r) - right * np.sin(r)
    d = points - (np.array([c["tx"], c["ty"], c["tz"]]) + out * c["distance"])
    z = -d @ out
    return np.stack([c["cx"] + c["f"] * (d @ right) / z, c["cy"] - c["f"] * (d @ up) / z], 1)


def main():
    marks = json.loads((HERE / "landmarks.json").read_text())["points"]
    known = model_points()
    pts = np.array([np.array(known[k.lstrip("-")]) * ((-1, 1, 1) if k[0] == "-" else 1) for k, _ in marks.values()])
    uv = np.array([p for _, p in marks.values()], float)
    x0, step = np.array(list(START.values())), np.array(list(STEP.values()))

    def miss(v):
        return np.concatenate([.2 * (project(dict(zip(START, v)), pts) - uv).ravel(), (v - x0) / step])

    fit = least_squares(miss, x0, x_scale=step)
    cam = dict(zip(START, map(float, fit.x)))
    off = np.hypot(*(project(cam, pts) - uv).T)
    for name, d in zip(marks, off):
        print(f"{d:5.1f} px  {name}")
    print(f"mean {off.mean():.1f} px, worst {off.max():.1f} px;", {k: round(v, 2) for k, v in cam.items()})
    (HERE / "camera.json").write_text(json.dumps({**{k: round(v, 3) for k, v in cam.items()}, "mean_px": round(float(off.mean()), 1)}, indent=1) + "\n")


if __name__ == "__main__":
    main()
