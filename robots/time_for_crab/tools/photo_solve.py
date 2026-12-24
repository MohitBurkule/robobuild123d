"""Where the three cameras stood and how big the robot is: one least squares fit over hand-picked landmarks.

    python3 robots/time_for_crab/tools/photo_solve.py

Every landmark is a point of the robot seen in two or three photos (mirrored left and right), so the photos have to agree
on one shape. The arms turn about their pivot screws, by their own angle in each photo. Printed: the shape (mm, z = 0 on
the lid), the arm angles, the cameras and the leftover error per landmark in pixels of a 1400 px wide photo.
The result is the source of the outline numbers in src/crab/params.py and of `elevation_source` in REFERENCE.json.
"""
import numpy as np
from scipy.optimize import least_squares

SIZE = {67: (1400, 960), 71: (1400, 936), 73: (639, 517)}   # pixels the landmarks were picked at
PHOTOS = tuple(SIZE)
LID_W = 78.0          # assumed; the 5.7 mm M3 heads then set the final scale (x 1.05)

# landmark: {photo: (u, v)}. The sign is the side of the robot, + is its right.
SEEN = {
    "screw+": {67: (238, 283), 71: (183, 251), 73: (498, 203)}, "screw-": {67: (1052, 174), 71: (988, 188), 73: (165, 262)},
    "hole+": {67: (263, 210), 71: (216, 181), 73: (507, 260)}, "hole-": {67: (957, 115), 71: (900, 126), 73: (205, 317)},
    "hatch": {67: (663, 241), 71: (598, 242), 73: (332, 209)},
    "rear+": {67: (147, 143), 71: (122, 112), 73: (571, 325)}, "rear-": {67: (985, 40), 71: (930, 55), 73: (183, 408)},
    "clamp+": {67: (250, 516), 71: (181, 488), 73: (440, 121)}, "clamp-": {67: (1176, 374), 71: (1157, 382), 73: (109, 178)},
    "top+": {67: (580, 490), 71: (503, 480), 73: (318, 28)}, "top-": {67: (1018, 398), 71: (1072, 428), 73: (175, 30)},
    "tip+": {67: (605, 892), 71: (522, 878)}, "tip-": {67: (1005, 803), 71: (1065, 840)},
    "belly-": {73: (183, 455)},
}
SHAPE0 = {"screw_x": 32, "screw_y": 8, "hole_x": 32, "hole_y": -8, "hatch_y": 8, "rear_y": -24, "pivot_x": 33, "pivot_y": 8,
          "clamp_x": 42, "clamp_y": 34, "clamp_z": -6, "top_x": 20, "top_y": 52, "top_z": 2, "tip_x": 18, "tip_y": 60,
          "tip_z": -28, "belly_z": -24}
CAM0 = ((75, 30, 0, 4, 0.3, 0, 15), (75, 30, 0, 4, 0.3, 0, 15), (-110, 45, 0, 8, 0.8, 0, 15))
CAM_SCALE = (5, 5, 5, 0.5, 0.2, 5, 5)
N, ARMS, CAM = len(SHAPE0), 2 * len(PHOTOS), len(CAM_SCALE)


def project(cam, points, photo):
    """Pinhole camera: azimuth, elevation, roll (deg), distance (100 mm), log focal length, aim point on the lid."""
    az, el, roll = np.radians(cam[:3])
    dist, log_f, tx, ty = cam[3:]
    w, h = SIZE[photo]
    f = np.exp(log_f) * w
    ahead = -np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    right = np.cross(ahead, [0, 0, 1])
    right /= np.linalg.norm(right)
    up = np.cross(right, ahead)
    right, up = right * np.cos(roll) + up * np.sin(roll), up * np.cos(roll) - right * np.sin(roll)
    p = points - np.array([tx, ty, 0])
    depth = p @ ahead + dist * 100
    return np.c_[w / 2 + f * (p @ right) / depth, h / 2 - f * (p @ up) / depth]


def landmarks(shape, arms, i):
    """Every landmark in robot coordinates for photo number i."""
    v = dict(zip(SHAPE0, shape))
    out = {"hatch": (0, v["hatch_y"], 0)}
    for s, side in ((1, "+"), (-1, "-")):
        out["screw" + side] = (s * v["screw_x"], v["screw_y"], 0)
        out["hole" + side] = (s * v["hole_x"], v["hole_y"], 0)
        out["rear" + side] = (s * LID_W / 2, v["rear_y"], 0)
        out["belly" + side] = (s * LID_W / 2, v["rear_y"], v["belly_z"])
        a = -s * np.radians(arms[2 * i + (s < 0)])
        pivot = np.array([s * v["pivot_x"], v["pivot_y"]])
        turn = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        for k in ("clamp", "top", "tip"):
            xy = pivot + turn @ (np.array([s * v[k + "_x"], v[k + "_y"]]) - pivot)
            out[k + side] = (*xy, v[k + "_z"])
    return out


def split(x):
    return x[:N], x[N:N + ARMS], x[N + ARMS:].reshape(len(PHOTOS), CAM)


def errors(x):
    """[(photo, landmark, du, dv)], in pixels of a 1400 px wide photo; the small photo counts a little less."""
    shape, arms, cams = split(x)
    rows = []
    for i, photo in enumerate(PHOTOS):
        where = landmarks(shape, arms, i)
        names = [k for k in SEEN if photo in SEEN[k]]
        uv = project(cams[i], np.array([where[k] for k in names], float), photo)
        e = (uv - np.array([SEEN[k][photo] for k in names])) * 1400 / SIZE[photo][0] * (0.6 if photo == 73 else 1.0)
        rows += [(photo, k, *d) for k, d in zip(names, e)]
    return rows


def residuals(x):
    shape, arms, cams = split(x)
    v = dict(zip(SHAPE0, shape))
    # weak priors: photo 67 defines arm angle 0, the arms turn about the lid screws, ordinary focal lengths
    soft = [arms[0], arms[1], v["pivot_x"] - v["screw_x"], v["pivot_y"] - v["screw_y"], *(3 * (c[4] - 0.4) for c in cams)]
    return np.array([d for row in errors(x) for d in row[2:]] + soft)


def solve():
    scale = np.r_[np.full(N, 5), np.full(ARMS, 3), np.tile(CAM_SCALE, len(PHOTOS))]
    best = None
    for az in (65, 75, 85):
        for el in (30, 42):
            cams = np.array(CAM0, float)
            cams[:2, 0], cams[:2, 1] = az, el
            x0 = np.r_[list(SHAPE0.values()), np.zeros(ARMS), cams.ravel()]
            s = least_squares(residuals, x0, loss="soft_l1", f_scale=8, x_scale=scale, max_nfev=600)
            best = s if best is None or s.cost < best.cost else best
    return best.x


if __name__ == "__main__":
    x = solve()
    shape, arms, cams = split(x)
    print("shape", {k: round(float(v), 1) for k, v in zip(SHAPE0, shape)})
    for i, photo in enumerate(PHOTOS):
        print(f"aws{photo}: azimuth {cams[i][0]:.0f}, elevation {cams[i][1]:.0f}, arms open {arms[2 * i]:.1f} / {arms[2 * i + 1]:.1f} deg")
    for photo, k, du, dv in errors(x):
        print(f"  aws{photo} {k:8s} {du:+6.1f} {dv:+6.1f} px")
