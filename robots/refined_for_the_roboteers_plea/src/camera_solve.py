"""Solve the real cameras of photos aws74 and aws76 together with the robot's main dimensions.

Every named point below was picked by hand in the cut-out photos (pixels). `L` = the robot's left, `R` = its right. The solve
finds one set of dimensions (mm, z = 0 on the floor, +y forward) and one pinhole camera per photo that explain all picks.
Azimuth is measured from the front towards the robot's left. Run: python src/camera_solve.py -> src/cameras.json
"""

import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

# param: start values of the unknown dimensions, read off the photos by proportion
START = {"lip_x": 40, "lip_y": 55, "lip_z": 1, "hip_x": 48, "hip_y": 38, "hip_z0": 1, "hip_z1": 12, "rear_y": -15, "rear_z1": 14,
         "rim_x": 38, "rim_y": 28, "rim_z": 30, "s1_y": 20, "s2_y": 8, "s3_y": -38, "s12_x": 36, "s3_x": 30, "screw_z": 27,
         "wheel_x": 46, "wheel_y": -32, "wheel_r": 13, "gear_y": 8, "gear_z": 32, "gear_x": 8, "fork_y": -38, "fork_x": 5,
         "fork_z": 38, "lid_x": 34, "lid_y": -44}
# param: picked pixels
PICKS = {
    "aws74": {"lipL": (205, 1270), "lipR": (163, 935), "hip0L": (425, 1325), "hip1L": (430, 1248), "rear0L": (897, 1300),
              "rear1L": (885, 1200), "rimL": (512, 1050), "rimR": (405, 735), "s1L": (690, 1070), "s2L": (857, 1080),
              "s3L": (1090, 1025), "s1R": (540, 758), "s3R": (903, 747), "wheelL": (1047, 1185), "wheel_botL": (1040, 1281),
              "wheel_topL": (1050, 1060), "wheel_backL": (1158, 1175), "wheel_frontL": (935, 1190), "gearL": (697, 905),
              "forkL": (1018, 860), "forkR": (988, 815), "lidL": (1124, 1048)},
    "aws76": {"lipL": (670, 1472), "lipR": (97, 1195), "hip0L": (945, 1412), "hip1L": (943, 1298), "rear0L": (1265, 1190),
              "rear1L": (1270, 1080), "rimL": (945, 1040), "rimR": (295, 868), "s1L": (1058, 1022), "s2L": (1190, 975),
              "s3L": (1292, 862), "s1R": (432, 835), "s2R": (527, 782), "wheelL": (1405, 1030), "wheel_botL": (1370, 1185),
              "wheel_topL": (1425, 880), "gearL": (857, 880), "forkL": (1047, 752), "forkR": (952, 730)}}
# param: end
LENGTH = 100.0                                    # lip to wheel back (mm): photos give no absolute size, this sets the scale
TARGET = np.array([0, 5, 15])                     # point the cameras orbit
CAM_KEYS = ("azimuth", "elevation", "distance", "focal", "cx", "cy")
CAM_UNIT = np.array([1, 1, 100, 1000, 1000, 1000])


def points(d):
    half = {"lip": (d["lip_x"], d["lip_y"], d["lip_z"]), "hip0": (d["hip_x"], d["hip_y"], d["hip_z0"]),
            "hip1": (d["hip_x"], d["hip_y"], d["hip_z1"]), "rear0": (d["hip_x"], d["rear_y"], d["hip_z0"]),
            "rear1": (d["hip_x"], d["rear_y"], d["rear_z1"]), "rim": (d["rim_x"], d["rim_y"], d["rim_z"]),
            "s1": (d["s12_x"], d["s1_y"], d["screw_z"]), "s2": (d["s12_x"], d["s2_y"], d["screw_z"]),
            "s3": (d["s3_x"], d["s3_y"], d["screw_z"]), "gear": (d["gear_x"], d["gear_y"], d["gear_z"]),
            "fork": (d["fork_x"], d["fork_y"], d["fork_z"]), "lid": (d["lid_x"], d["lid_y"], d["screw_z"])}
    x, y, r = d["wheel_x"], d["wheel_y"], d["wheel_r"]
    half |= {"wheel": (x, y, r), "wheel_bot": (x, y, 0), "wheel_top": (x, y, 2 * r), "wheel_front": (x, y + r, r),
             "wheel_back": (x, y - r, r)}
    return {n + side: np.array([s * p[0], p[1], p[2]]) for n, p in half.items() for side, s in (("L", 1), ("R", -1))}


def project(cam, xyz):
    az, el, dist, focal, cx, cy = cam
    a, e = np.radians([az, el])
    toward = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])
    right = np.array([np.cos(a), -np.sin(a), 0])
    up = np.cross(toward, right)
    up = -up if up[2] < 0 else up
    v = xyz - TARGET
    depth = dist - v @ toward
    return np.stack([cx + focal * (v @ right) / depth, cy - focal * (v @ up) / depth], 1)


def errors(dims, cams):
    pts = points(dims)
    return {n: project(c, np.array([pts[k] for k in PICKS[n]])) - np.array(list(PICKS[n].values())) for n, c in cams.items()}


def solve():
    names, start = list(START), np.array(list(START.values()), float)
    n = len(names)

    def unpack(p):
        return dict(zip(names, p)), {"aws74": p[n:n + 6] * CAM_UNIT, "aws76": p[n + 6:] * CAM_UNIT}

    def residual(p):
        dims, cams = unpack(p)
        scale = dims["lip_y"] - dims["wheel_y"] + dims["wheel_r"] - LENGTH
        weak = [5 * scale, .5 * (dims["hip_z0"] - 1.5), .5 * (dims["lip_z"] - .5)]
        return np.concatenate([e.ravel() / 10 for e in errors(dims, cams).values()] + [weak, .03 * (p[:n] - start)])

    fits = [least_squares(residual, np.r_[start, a, 30, 3, 3, .7, .95, b, 35, 3, 4, .8, 1.0], loss="soft_l1", max_nfev=400)
            for a in (70, 80) for b in (35, 50)]
    return unpack(min(fits, key=lambda s: s.cost).x)


if __name__ == "__main__":
    dims, cams = solve()
    rms = {n: round(float(np.sqrt((e ** 2).sum(1).mean())), 1) for n, e in errors(dims, cams).items()}
    out = {"dims_mm": {k: round(float(v), 1) for k, v in dims.items()}, "rms_px": rms, "target_mm": TARGET.tolist(),
           "cameras": {n: {k: round(float(v), 2) for k, v in zip(CAM_KEYS, c)} for n, c in cams.items()}}
    Path(__file__).with_name("cameras.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
