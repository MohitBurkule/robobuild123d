"""Pinhole camera and real sizes of Shoveron from the AWS 71 photo: python3 robots/shoveron/tools/photo_cal.py

Each landmark is seen on the robot's right and left, so every pair gives four pixel numbers for three unknowns
(x, y, z); the camera is solved together with them. Scale comes from the pods: 80 mm between their lower inner front
corners, which makes the rear wheels 28 mm. Results went into src/shoveron/params.py.
"""
import numpy as np
from scipy.optimize import least_squares

CENTRE = np.array([894.5, 670.0])          # photo is 1789 x 1340 px
# name: (right px, left px, first guess in mm)
LANDMARKS = {
    "fork tip": ((103, 975), (800, 1298), (33, 35, 0)),
    "pod seam low": ((115, 780), (1120, 1185), (40, 0, 4)),
    "pod seam top": ((168, 634), (1190, 985), (40, -5, 15)),
    "block inner low": ((350, 869), (815, 1070), (22, 0, 4)),
    "shovel lip": ((288, 1022), (612, 1165), (17, 20, 0)),
    "shovel first bend": ((430, 870), (757, 985), (17, 0, 5)),
    "shovel crest": ((760, 205), (1105, 290), (17, -60, 30)),
    "rear tyre outer top": ((715, 107), (1672, 362), (42, -65, 28)),
    "rear tyre inner top": ((822, 130), (1565, 338), (32, -65, 28)),
    "front tyre outer top": ((290, 510), (1272, 860), (42, -12, 17)),
    "front tyre inner top": ((352, 521), (1180, 830), (32, -12, 17)),
    "cheek front": ((440, 821), (808, 985), (20, -5, 4)),
}
ON_FLOOR = ("fork tip", "shovel lip")
TYRE_TOP = {"rear": 28.0, "front": 17.0}    # stock tyre sizes that agree with the photo
SAME_X = (("shovel lip", "shovel first bend"), ("shovel crest", "shovel first bend"))
NAMES = list(LANDMARKS)
GUESS = np.array([LANDMARKS[n][2] for n in NAMES], float)
MIRROR = np.array([-1, 1, 1])
LOW, HIGH = (95, 12, -25, 90, 800, -500, -500), (150, 60, 25, 900, 9000, 500, 500)
STEP = (10, 10, 5, 50, 1000, 200, 200)
# azimuth, elevation, roll (deg), distance (mm), focal length (px), optical centre off the middle (px; the photo is cropped)
START = (115.0, 38.0, 0.0, 200.0, 2140.0, 0.0, 0.0)


def project(cam, pts):
    az, el, roll = np.radians(cam[:3])
    back = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    right = np.array([-np.sin(az), np.cos(az), 0])
    up = np.cross(back, right)
    axes = np.array([np.cos(roll) * right + np.sin(roll) * up, np.cos(roll) * up - np.sin(roll) * right, back])
    q = pts @ axes.T
    depth = cam[3] - q[..., 2]
    return np.stack([CENTRE[0] + cam[5] + cam[4] * q[..., 0] / depth, CENTRE[1] + cam[6] - cam[4] * q[..., 1] / depth], -1)


def pixel_error(p):
    pts = p[7:].reshape(-1, 3)
    right = np.array([LANDMARKS[n][0] for n in NAMES])
    left = np.array([LANDMARKS[n][1] for n in NAMES])
    return np.concatenate([project(p[:7], pts) - right, project(p[:7], pts * MIRROR) - left])


def residual(p):
    at = dict(zip(NAMES, p[7:].reshape(-1, 3)))
    seam, inner = at["pod seam low"], at["block inner low"]
    out = [*pixel_error(p).ravel(), (seam[0] - 40) * 50, seam[1] * 50, *(4 * (seam - inner)[1:])]
    out += [50 * at[n][2] for n in ON_FLOOR] + [8 * (at[a][0] - at[b][0]) for a, b in SAME_X]
    for axle, top in TYRE_TOP.items():
        a, b = at[f"{axle} tyre outer top"], at[f"{axle} tyre inner top"]
        out += [6 * (a[2] - top), 6 * (b[2] - top), 4 * (a[1] - b[1])]
    weak = [(p[0] - 120) / 3, (p[1] - 35) / 3, p[2] / 6, (p[3] - 250) / 100, p[5] / 500, p[6] / 500]    # keeps the solve off mirror solutions
    return np.array([*out, *weak, *(0.05 * (p[7:] - GUESS.ravel()))])


if __name__ == "__main__":
    # camera first on the guessed points, then both together; plain least squares from START ends up in a wrong valley
    free = np.full(GUESS.size, 60.0)
    first = least_squares(lambda c: residual(np.r_[c, GUESS.ravel()]), START, bounds=(LOW, HIGH), x_scale=STEP, max_nfev=300)
    fit = least_squares(residual, np.r_[first.x, GUESS.ravel()], bounds=(np.r_[LOW, GUESS.ravel() - free], np.r_[HIGH, GUESS.ravel() + free]),
                        x_scale=np.r_[STEP, np.full(GUESS.size, 10.0)], max_nfev=500)
    az, el, roll, dist, focal = fit.x[:5]
    rms = np.sqrt(np.mean(pixel_error(fit.x) ** 2))
    print(f"azimuth {az:.1f}, elevation {el:.1f}, roll {roll:.1f} deg, distance {dist:.0f} mm, focal length {focal:.0f} px, rms {rms:.1f} px")
    for name, xyz in zip(NAMES, fit.x[7:].reshape(-1, 3)):
        print(f"{name:22s} x {xyz[0]:6.1f}  y {xyz[1]:6.1f}  z {xyz[2]:6.1f}")
