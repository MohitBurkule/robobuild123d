"""Solve both photo cameras and the robot's main dimensions together from hand-picked landmarks.

    python3 robots/nightwish/calibration/solve.py      # landmarks.json -> cameras.json

Pinhole cameras (rotation, translation, focal length; principal point at the photo centre). Scale is fixed by the
prior on the wheel radius (26 mm micro crawler tyre). `score.py` compares the CAD with the traced outlines.
"""
import itertools
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
PHOTOS = HERE.parent / "reference"
CAM = 7  # rotation vector, translation, focal length in 1000 px


def project(P, cam, centre):
    X = Rotation.from_rotvec(cam[:3]).apply(np.asarray(P, float)) + cam[3:6]
    return 1000 * cam[6] * X[:, :2] / X[:, 2:] + centre


def look(az, el, dist, focal, target=(0, 0, 20)):
    """Camera at azimuth / elevation (deg) looking at the target."""
    a, e = np.radians([az, el])
    z = -np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    x = np.cross(z, [0, 0, 1])
    x /= np.linalg.norm(x)
    M = np.array([x, np.cross(z, x), z])
    return np.r_[Rotation.from_matrix(M).as_rotvec(), [0, 0, dist] - M @ np.asarray(target, float), focal]


def centre_of(photo, zoom):
    return np.array(Image.open(PHOTOS / photo).size) * zoom / 2


def main():
    data = json.loads((HERE / "landmarks.json").read_text())
    names = list(data["unknowns"])
    prior, sigma = np.array(list(data["unknowns"].values()), float).T
    shots = data["photos"]
    centres = [centre_of(p, data["zoom"]) for p in shots]
    code = [[[compile(str(c), p, "eval") for c in lm["point"]] for lm in s["landmarks"]] for p, s in shots.items()]
    seen = [np.array([lm["px"] for lm in s["landmarks"]], float) for s in shots.values()]
    n = CAM * len(shots)

    def errors(v):
        q = dict(zip(names, v[n:]))
        return [project([[eval(c, {}, q) for c in P] for P in pts], v[i * CAM:(i + 1) * CAM], centres[i]) - seen[i]  # noqa: S307
                for i, pts in enumerate(code)]

    def residual(v):
        out = [(v[n:] - prior) / sigma]
        for i, (e, s) in enumerate(zip(errors(v), shots.values())):
            out += [np.clip(e.ravel() / s["landmark_sigma_px"], -1e3, 1e3),
                    [np.log(abs(v[i * CAM + 6]) / s["focal"]) / 0.4]]
        return np.concatenate(out)

    best = None
    for start in itertools.product(*(s["start"] for s in shots.values())):
        v0 = np.concatenate([look(*ae, s["distance"], s["focal"]) for ae, s in zip(start, shots.values())] + [prior])
        r = least_squares(residual, v0, loss="soft_l1", max_nfev=150)
        if best is None or r.cost < best.cost:
            best = r
    out = {"zoom": data["zoom"], "cost": round(float(best.cost), 2), "photos": {}}
    for i, (p, e) in enumerate(zip(shots, errors(best.x))):
        cam = best.x[i * CAM:(i + 1) * CAM]
        C = -Rotation.from_rotvec(cam[:3]).inv().apply(cam[3:6])
        miss = np.linalg.norm(e, axis=1)
        out["photos"][p] = {
            "camera": [round(float(c), 6) for c in cam],
            "azimuth_deg": round(float(np.degrees(np.arctan2(C[1], C[0]))), 1),
            "elevation_deg": round(float(np.degrees(np.arcsin(C[2] / np.linalg.norm(C)))), 1),
            "median_miss_px": round(float(np.median(miss)), 1), "max_miss_px": round(float(miss.max()), 1)}
    out["dimensions_mm"] = {k: round(float(x), 1) for k, x in zip(names, best.x[n:])}
    (HERE / "cameras.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
