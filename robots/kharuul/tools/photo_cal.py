"""Solve one pinhole camera and the robot's main sizes from hand-picked points of the AWS 67 photo.

    python3 tools/photo_cal.py        (writes pose/photo_cal.json, prints sizes, camera and residuals)

Pixels of the 1892 x 1600 photo. Frame: +x robot right, +y front (plate), +z up, z = 0 floor. The front faces the
camera, so the image's right side is the robot's LEFT (-x). Scale: the wheels are Pololu 32 x 7 mm (5 spokes, ribbed
tyre, hub boss outboard on a 3 mm D-shaft), R = 16. Assumed: left/right symmetric shell and wheels, wheels and front
lip on the floor. The likeness score is not an input.
"""

import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

CENTRE = np.array((946.0, 800.0))  # the cut-out is cropped, so the true optical centre is free, held loosely
CENTRE_SPREAD = 60.0  # px of centre shift that cost as much as one px of misfit
WHEEL_R, WHEEL_W = 16.0, 7.0
OUT = Path(__file__).resolve().parents[1] / "pose" / "photo_cal.json"

# name: start value (mm; angle in rad)
SIZES = {
    "top": 30.0,  # deck height
    "deck_hx": 32.0,  # half width between the wheel notches
    "flap_hx": 45.0,  # outer face of the side flaps
    "band_hx": 40.0,  # half width of the shell below the front notches
    "rear_y": -45.0,
    "rear_drop": 1.0,  # the rear edge curls down this much
    "flap_y0": -10.0,
    "flap_y1": 10.0,
    "flap_z": 8.0,  # lower edge of the side flap
    "band_y": 45.0,  # front end of the front notches
    "band_z": 16.0,
    "wheel_rear": -28.0,
    "wheel_front": 28.0,
    "wheel_out": 48.0,
    "hub_boss": 2.0,  # hub boss past the outer face
    "shell_dx": 0.0,  # the shell sits this far off the wheels' middle
    "lip_y": 95.0,
    "slope": 0.45,
    "plate_s0": 6.0,  # along the slope, from the lip
    "plate_s1": 40.0,
    "plate_l": -45.0,
    "plate_r": 45.0,
    "lip_l": -45.0,
    "lip_r": 45.0,
    "plate_yaw": 0.0,  # the plate and the lip are fitted by hand, each a little askew
    "lip_yaw": 0.0,
    "scr_l": -28.0,
    "scr_r": 28.0,
    "scr_y": 0.0,
}

L, R = -1, 1  # robot left (image right), robot right (image left)


def points(d):
    """(label, robot point, pixel, weight)"""

    def on_slope(x, s):
        s = s + x * d["plate_yaw"]
        return (x, d["lip_y"] - s * np.cos(d["slope"]), s * np.sin(d["slope"]))

    dx = d["shell_dx"]
    z, hx, y0, y1 = d["top"], d["deck_hx"], d["flap_y0"], d["flap_y1"]
    rear = z - d["rear_drop"]
    return [
        ("rear L", (dx + L * hx, d["rear_y"], rear), (1733, 272), 1),
        ("rear R", (dx + R * hx, d["rear_y"], rear), (985, 107), 1),
        ("notch rL", (dx + L * hx, y0, z), (1628, 392), 1),
        ("notch rR", (dx + R * hx, y0, z), (840, 207), 1),
        ("notch fL", (dx + L * hx, y1, z), (1555, 545), 1),
        ("notch fR", (dx + R * hx, y1, z), (680, 310), 0.5),
        ("band L", (dx + L * hx, d["band_y"], d["band_z"]), (1385, 872), 1),
        ("band R", (dx + R * hx, d["band_y"], d["band_z"]), (480, 585), 1),
        ("band oL", (dx + L * d["band_hx"], d["band_y"], d["band_z"]), (1503, 935), 0.7),
        ("band oR", (dx + R * d["band_hx"], d["band_y"], d["band_z"]), (378, 572), 0.7),
        ("flap fL", (dx + L * d["flap_hx"], y1, d["flap_z"]), (1667, 835), 1),
        ("flap bL", (dx + L * d["flap_hx"], y0, d["flap_z"]), (1762, 680), 0.3),
        ("screw L", (d["scr_l"], d["scr_y"], z), (1570, 437), 1),
        ("screw R", (d["scr_r"], d["scr_y"], z), (868, 257), 1),
        ("plate tR", on_slope(d["plate_r"], d["plate_s1"]), (292, 660), 1),
        ("plate tL", on_slope(d["plate_l"], d["plate_s1"]), (1500, 985), 1),
        ("plate bR", on_slope(d["plate_r"], d["plate_s0"]), (125, 1030), 1),
        ("plate bL", on_slope(d["plate_l"], d["plate_s0"]), (1352, 1405), 1),
        ("lip R", (d["lip_r"], d["lip_y"] + d["lip_r"] * d["lip_yaw"], 0), (85, 1090), 1),
        ("lip L", (d["lip_l"], d["lip_y"] + d["lip_l"] * d["lip_yaw"], 0), (1288, 1531), 1),
        ("hub fL", (L * (d["wheel_out"] + d["hub_boss"]), d["wheel_front"], WHEEL_R), (1600, 830), 0.7),
        ("hub rL", (L * (d["wheel_out"] + d["hub_boss"]), d["wheel_rear"], WHEEL_R), (1828, 430), 0.7),
    ]


# support lines of the wheel outlines: (side, axle, image direction, max of direction . pixel)
H = 0.5**0.5
OUTLINES = [
    (L, "wheel_front", (1, 0), 1643),
    (L, "wheel_front", (0, 1), 1033),
    (L, "wheel_front", (0, -1), -612),
    (L, "wheel_rear", (0, -1), -242),
    (L, "wheel_rear", (1, 0), 1861),
    (R, "wheel_rear", (0, -1), -41),
    (R, "wheel_rear", (-H, -H), -930 * H),
    (R, "wheel_front", (-H, -H), -920 * H),
    (R, "wheel_front", (-1, 0), -458),
]


N_CAM = 9  # rotation 3, position 3, log focal, optical centre 2


def camera(v):
    m, t, f = Rotation.from_rotvec(v[:3]).as_matrix(), v[3:6], np.exp(v[6])

    def project(p):
        c = np.atleast_2d(p) @ m.T + t
        return f * c[:, :2] / c[:, 2:] + CENTRE + v[7:9]

    return project


def residuals(v, labels=False):
    d = dict(zip(SIZES, v[N_CAM:]))
    project = camera(v)
    out, names = [], []
    for name, p, px, w in points(d):
        out += list(w * (project(p)[0] - px))
        names += [name + " u", name + " v"]
    a = np.linspace(0, 2 * np.pi, 90)
    for side, axle, u, reach in OUTLINES:
        rim = [
            np.c_[np.full_like(a, side * x), d[axle] + WHEEL_R * np.cos(a), WHEEL_R + WHEEL_R * np.sin(a)]
            for x in (d["wheel_out"], d["wheel_out"] - WHEEL_W)
        ]
        out.append((project(np.vstack(rim)) @ np.array(u)).max() - reach)
        names.append(f"{axle} {side} {u}")
    out += [*(v[7:9] / CENTRE_SPREAD), d["wheel_front"] + d["wheel_rear"]]  # y = 0 midway between the axles
    out += [d["shell_dx"], 30 * d["plate_yaw"], 30 * d["lip_yaw"]]
    names += ["centre u", "centre v", "origin", "shell dx", "yaw", "lip yaw"]
    return (np.array(out), names) if labels else np.array(out)


def start(azimuth, elevation, dist, focal):
    """Camera looking at the robot's middle; azimuth from +y towards -x."""
    away = np.array(
        (-np.sin(azimuth) * np.cos(elevation), np.cos(azimuth) * np.cos(elevation), np.sin(elevation))
    )
    fwd = -away
    right = np.cross(fwd, (0, 0, 1.0))
    right /= np.linalg.norm(right)
    m = np.array((right, np.cross(fwd, right), fwd))
    t = -m @ (away * dist + np.array((0, 15.0, 10.0)))
    return np.r_[Rotation.from_matrix(m).as_rotvec(), t, np.log(focal), 0, 0]


def main():
    best = None
    for az in (0.2, 0.5, 0.8):
        for el in (0.5, 0.8):
            for dist in (200.0, 350.0):
                v0 = np.r_[start(az, el, dist, dist * 12), list(SIZES.values())]
                r = least_squares(residuals, v0, loss="soft_l1", f_scale=8, x_scale="jac", max_nfev=150)
                if best is None or r.cost < best.cost:
                    best = r
    v = best.x
    res, names = residuals(v, labels=True)
    d = dict(zip(SIZES, (round(float(x), 2) for x in v[N_CAM:])))
    m = Rotation.from_rotvec(v[:3]).as_matrix()
    eye = -m.T @ v[3:6]
    cam = {
        "rotvec": v[:3].tolist(),
        "t": v[3:6].tolist(),
        "centre_px": (CENTRE + v[7:9]).round(1).tolist(),
        "focal_px": float(np.exp(v[6])),
        "position_mm": eye.round(1).tolist(),
    }
    rms = float(np.sqrt((res**2).mean()))
    OUT.write_text(json.dumps({"sizes_mm": d, "camera": cam, "rms_px": round(rms, 2)}, indent=1) + "\n")
    print(json.dumps(d, indent=1), cam, "rms", rms, "slope deg", np.degrees(d["slope"]))
    for n, r in zip(names, res):
        if abs(r) > 6:
            print(f"{n:24s} {r:7.1f}")


if __name__ == "__main__":
    main()
