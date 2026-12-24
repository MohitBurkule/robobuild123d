"""Solves both photo cameras (AWS 61 and AWS 63) together with the outer shape, by least squares on clicked points.

Run: python3 robots/smart_ant_5/fit/solve.py     (needs numpy and scipy; prints the misfit of every point in pixels)
Frame: +X robot right, +Y forward, +Z up, floor z = 0, wheel axle y = 0. The photos fix the shape but not the scale. The solve holds the
wheel radius at R_HELD and SCALE turns its units into the millimetres of src/smart_ant/params.py: a wheelbox 100 mm wide.
"""
import numpy as np
from scipy.optimize import least_squares

R_HELD, SCALE = 18.4, 0.765
# door front corner xf yf zf, door rear corner xh yh zh, bend of the door's side xb yb, body's rear corner xc yc zc, strip xl yl0 zl0 yl1 zl1,
# wheel R xi xo, hinge hy hz hr hx, clear sheet's edge ycl xcl, side wall's lower edge zb xs
NAMES = "xf yf zf xh yh zh yb xc yc zc xl yl0 zl0 yl1 zl1 R xi xo hy hz hr hx ycl xcl zb xb xs".split()
START = [44, 75, 8, 22, -8, 38, 22, 34, -10, 36, 46, 75, 8, 88, 2, 14, 36, 46, -13, 38, 3.5, 22, 97, 46, 2, 38, 46]
SIZE = {"61": (862, 940), "63": (586, 476)}
# azimuth, elevation, roll, distance, focal length / width, centre
CAMERA = {"61": [104, 50, -10, 500, 500 / 95, 0, 0], "63": [150, 45, -20, 500, 5, 0, 0]}
# clicked points: + right side, - left side; A, B, H door front, bend, rear; C body rear; L0, L1 strip rear, front; T clear sheet
POINTS = {
    "61": {"+A": (91, 599), "-A": (736, 690), "+B": (198, 284), "-B": (739, 358), "+H": (344, 54), "-H": (687, 96), "+C": (279, 24), "-C": (781, 86),
           "+L0": (70, 597), "-L0": (742, 695), "+L1": (51, 713), "-L1": (731, 815), "+T": (30, 772), "-T": (713, 893)},
    "63": {"-A": (257, 396), "+A": (88, 176), "-B": (396, 270), "+B": (242, 86), "-H": (478, 151), "+H": (381, 38), "-C": (543, 187),
           "-L0": (256, 397), "+L0": (81, 170), "-L1": (206, 437), "+L1": (35, 205)}}
# silhouette limits of the wheels: photo, side, whole wheel or outer face, image axis, which end, pixel
WHEELS = [("61", 1, "all", 0, -1, 187), ("61", 1, "all", 1, -1, 41), ("61", -1, "all", 0, 1, 842), ("61", -1, "all", 1, -1, 119),
          ("63", -1, "face", 0, -1, 484), ("63", -1, "face", 1, 1, 300), ("63", -1, "face", 0, 1, 565), ("63", -1, "face", 1, -1, 226),
          ("63", -1, "all", 1, -1, 205), ("63", 1, "all", 1, -1, 7)]
BARREL = [("63", 1, (392, 17)), ("63", -1, (498, 139)), ("61", 1, (353, 15)), ("61", -1, (691, 58))]        # hinge ends
SOLE = [("63", (300, 397.5), (480, 307.5), 55), ("61", (795, 435), (815, 320), 45)]                        # left wall's lower edge
TURN = np.linspace(0, 2 * np.pi, 145)


def project(camera, points, photo):
    """Pixels of 3D points."""
    a, e, r = np.radians(camera[:3])
    dist, focal, tx, ty = camera[3:]
    width, height = SIZE[photo]
    out = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.array([-np.sin(a), np.cos(a), 0])
    up = np.cross(out, right)
    right, up = right * np.cos(r) + up * np.sin(r), up * np.cos(r) - right * np.sin(r)
    p = np.atleast_2d(points) - np.array([0, 45, 20.0])
    depth = dist - p @ out
    return np.stack([width / 2 + focal * width * (p @ right - tx) / depth, height / 2 - focal * width * (p @ up - ty) / depth], -1)


def corners(d):
    fall = (d["zh"] - d["zf"]) / (d["yh"] - d["yf"])
    right = {"A": (d["xf"], d["yf"], d["zf"]), "B": (d["xb"], d["yb"], d["zf"] + fall * (d["yb"] - d["yf"])), "H": (d["xh"], d["yh"], d["zh"]),
             "C": (d["xc"], d["yc"], d["zc"]), "L0": (d["xl"], d["yl0"], d["zl0"]), "L1": (d["xl"], d["yl1"], d["zl1"]), "T": (d["xcl"], d["ycl"], 0.3)}
    return {f"{'+' if s > 0 else '-'}{k}": (s * x, y, z) for k, (x, y, z) in right.items() for s in (1, -1)}


def circle(x, y, z, r):
    return np.stack([0 * TURN + x, y + r * np.cos(TURN), z + r * np.sin(TURN)], -1)


def misfit(q, show=False):
    n = len(NAMES)
    d, cams = dict(zip(NAMES, q[:n])), {"61": q[n:n + 7], "63": q[n + 7:]}
    shape, out = corners(d), []

    def note(label, error):
        out.extend(np.atleast_1d(error))
        if show:
            print(label, np.round(error, 1))

    for photo, points in POINTS.items():
        for name, pixel in points.items():
            note(f"{photo} {name}", project(cams[photo], shape[name], photo)[0] - pixel)
    for photo, side, part, axis, end, pixel in WHEELS:
        faces = [d["xo"]] if part == "face" else [d["xi"], d["xo"]]
        rim = np.vstack([circle(side * x, 0, d["R"], d["R"]) for x in faces])
        note(f"{photo} wheel", end * (end * project(cams[photo], rim, photo)[:, axis]).max() - pixel)
    for photo, side, pixel in BARREL:
        ring = project(cams[photo], circle(side * d["hx"], d["hy"], d["hz"], d["hr"]), photo)
        note(f"{photo} hinge end", np.linalg.norm(ring - pixel, axis=1).min())
    for photo, a, b, y in SOLE:
        a, along = np.array(a), np.subtract(b, a) / np.linalg.norm(np.subtract(b, a))
        uv = project(cams[photo], [(-d["xs"], y, d["zb"]), (-d["xs"], 20, d["zb"])], photo) - a
        note(f"{photo} lower edge", uv[:, 0] * along[1] - uv[:, 1] * along[0])
    # weak wishes for what two photos cannot fix: strip and sheet near the floor, strip just ahead of the door, and the scale
    wishes = [(d["zl1"] - 1.5) * 4, d["zb"] - 2, (d["hr"] - 4.4) * 4, (d["zl0"] - d["zf"] - 0.8) * 4, d["yl0"] - d["yf"] - 1, (d["xcl"] - d["xl"]) * 2,
              (d["R"] - R_HELD) * 50]
    return np.array(out + wishes)


if __name__ == "__main__":
    start = np.array([v * R_HELD / 14 for v in START] + CAMERA["61"] + CAMERA["63"], float)
    best = least_squares(misfit, start, loss="soft_l1", f_scale=4, x_scale=np.maximum(np.abs(start), 1), max_nfev=150).x
    misfit(best, show=True)
    n = len(NAMES)
    print("mm:", {k: round(float(v) * SCALE, 2) for k, v in zip(NAMES, best)})
    print("camera 61:", np.round(best[n:n + 7], 2), "camera 63:", np.round(best[n + 7:], 2))
