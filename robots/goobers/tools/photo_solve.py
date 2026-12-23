"""Joint camera and shape solve for Goobers from the four robot views in the two wiki photos.

Marks are hand-picked pixels in the full-size photos (R = robot right = image left). One left/right symmetric 3D shape and
four pinhole cameras are fitted by least squares; the solve has no absolute scale, so one length is assumed (WHEEL_R).
Run: python3 tools/photo_solve.py  -> prints the shape, writes pose/photo_solve.json.
"""

import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parents[1]
WHEEL_R = 15.0  # mm, sets the scale (see MEASURED.md)
SIZE = {"71": (3460, 1230), "72": (2390, 960)}
# view: photo, origin and scale of the enlarged crop the marks were read from, starting yaw
VIEWS = {"71_robot": ("71", 0, 60, 2000 / 1720, 10), "71_other": ("71", 1530, 0, 2000 / 1930, -30),
         "72_other": ("72", 20, 70, 2000 / 1110, 30), "72_robot": ("72", 1300, 60, 2000 / 1090, -30)}
SIDE = {"R": 1, "L": -1}
POINTS = {  # lip corner, lid front corner, lid side bend, deck outer corner, deck rear corner, screw
    "71_robot": {"lipR": (475, 1235), "lipL": (1758, 1088), "frontR": (410, 885), "frontL": (1735, 768), "bendR": (243, 370),
                 "bendL": (1775, 255), "outerL": (1760, 187), "rearR": (420, 211), "rearL": (1650, 149), "screwR": (370, 263),
                 "screwL": (1627, 183), "pad_outR": (498, 385), "pad_inR": (765, 372), "pad_inL": (1315, 335), "pad_outL": (1562, 335)},
    "71_other": {"lipR": (32, 825), "lipL": (920, 1225), "frontR": (205, 605), "frontL": (1143, 995), "bendR": (398, 240),
                 "bendL": (1610, 597), "outerR": (530, 170), "outerL": (1745, 505), "rearR": (695, 169), "rearL": (1640, 437),
                 "screwR": (623, 187), "screwL": (1646, 488), "pad_outR": (540, 315), "pad_inR": (715, 360),
                 "pad_inL": (1125, 515), "pad_outL": (1352, 567)},
    "72_other": {"lipR": (1018, 1478), "lipL": (1948, 1105), "frontR": (825, 1193), "frontL": (1835, 820), "bendR": (383, 715),
                 "bendL": (1705, 300), "outerR": (262, 600), "outerL": (1612, 203), "rearR": (355, 500), "rearL": (1395, 186),
                 "screwR": (363, 562), "screwL": (1484, 229), "pad_inL": (1335, 472), "pad_outL": (1535, 440)},
    "72_robot": {"lipR": (45, 990), "lipL": (940, 1433), "frontR": (190, 735), "frontL": (1185, 1180), "bendR": (365, 258),
                 "bendL": (1675, 740), "outerR": (500, 179), "outerL": (1735, 620), "rearR": (648, 182), "rearL": (1660, 550),
                 "screwR": (568, 205), "screwL": (1655, 615), "pad_outR": (500, 345), "pad_inR": (712, 432),
                 "pad_inL": (1142, 660), "pad_outL": (1372, 728)}}
LINES = {  # points somewhere on the tub side's top edge (rim) and bottom edge (sill)
    "71_other": {"rimL": [(1690, 625), (1430, 830), (1200, 1030)], "sillL": [(1640, 910), (1425, 1005), (1108, 1145)]},
    "72_other": {"rimR": [(325, 700), (500, 900), (715, 1140)], "sillR": [(350, 1022), (505, 1130), (740, 1290)]},
    "72_robot": {"rimL": [(1650, 805), (1450, 975), (1250, 1155)], "sillL": [(1605, 1070), (1300, 1240), (1100, 1355)]},
    "71_robot": {"sillR": [(220, 680), (270, 770), (350, 960)], "rimL": [(1803, 560), (1780, 830)]}}
RIMS = {  # wheel outlines: o = outer face circle, i = inner face circle
    "71_robot": {"oR": [(62, 200), (50, 290), (50, 400), (60, 560), (85, 670)], "iR": [(237, 270), (222, 200)],
                 "oL": [(1890, 90), (1925, 180), (1945, 260), (1955, 400), (1945, 530)], "iL": [(1737, 150), (1745, 85)]},
    "71_other": {"oR": [(215, 290), (225, 220), (270, 120), (340, 55), (225, 380)], "iR": [(555, 130), (530, 72)],
                 "oL": [(1967, 520), (1962, 640), (1935, 765), (1880, 890), (1825, 990)], "iL": [(1642, 870), (1645, 750), (1700, 580)]},
    "72_other": {"oR": [(48, 600), (50, 690), (85, 860), (130, 985), (215, 1093)], "iR": [(350, 960), (338, 1040)],
                 "oL": [(1860, 220), (1898, 310), (1898, 470)], "iL": [(1567, 130), (1567, 180), (1590, 100)]},
    "72_robot": {"oR": [(160, 420), (165, 330), (200, 240), (270, 130), (340, 70)], "iR": [(505, 120), (480, 80)],
                 "oL": [(1920, 660), (1900, 810), (1835, 985), (1780, 1100)], "iL": [(1605, 1000), (1610, 900), (1650, 780)]}}
NAMES = ["lip", "front", "bend", "outer", "rear", "screw", "pad_out", "pad_in"]
# +x robot right, +y forward, z up, y = 0 at the lip; starting shape
START = {"lip": (38, 0, 0), "front": (37, -13, 9), "bend": (45, -44, 25), "outer": (42, -52, 26), "rear": (34, -58, 26),
         "screw": (36, -50, 26), "pad_out": (32, -38, 22), "pad_in": (17, -38, 22)}
EXTRA = [46, 24, 42, 1, -48, 17, 55, 47, 17]  # rim x, z; sill x, z (all at the bend's y); axle y, z; wheel outer x, inner x, radius


def full(view, uv):
    _, x0, y0, s, _ = VIEWS[view]
    return np.array([x0 + uv[0] / s, y0 + uv[1] / s])


def unpack(v):
    shape = dict(zip(NAMES, v[:24].reshape(8, 3)))
    extra = v[24:33]
    focal = dict(zip(SIZE, v[-len(SIZE):]))  # one focal length per photo
    cams = {n: np.r_[v[33 + 6 * i:39 + 6 * i], focal[VIEWS[n][0]]] for i, n in enumerate(VIEWS)}
    return shape, extra, cams


def project(cam, photo, p):
    rot, t, f = Rotation.from_rotvec(cam[:3]), cam[3:6] * 100, cam[6] * 1000
    q = rot.apply(np.atleast_2d(p)) + t
    return np.array(SIZE[photo]) / 2 + f * q[:, :2] / q[:, 2:]


def sided(p, side):
    return np.asarray(p) * (SIDE[side], 1, 1)


def poly_dist(pts, poly):
    a, b = poly[:-1], poly[1:]
    d = b - a
    t = np.clip(((pts[:, None] - a) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-9), 0, 1)
    return np.linalg.norm(pts[:, None] - a - t[..., None] * d, axis=-1).min(1)


def circle(extra, face, side):
    a = np.linspace(0, 2 * np.pi, 73)
    x = extra[6] if face == "o" else extra[7]
    return sided(np.c_[np.full(73, x), extra[4] + extra[8] * np.cos(a), extra[5] + extra[8] * np.sin(a)], side)


def residuals(v, detail=False):
    shape, extra, cams = unpack(v)
    out = []
    for n, (photo, _, _, s, _) in VIEWS.items():
        k = 1000 / SIZE[photo][0]
        for name, uv in POINTS[n].items():
            r = (project(cams[n], photo, sided(shape[name[:-1]], name[-1]))[0] - full(n, uv)) * k
            out.append((n, name, r))
        for name, uvs in LINES[n].items():
            i = 0 if name.startswith("rim") else 2
            far = np.array([extra[i], shape["bend"][1], extra[i + 1]])
            line = project(cams[n], photo, sided(np.array([shape["lip"], far + 0.25 * (far - shape["lip"])]), name[-1]))
            out.append((n, name, poly_dist(np.array([full(n, u) for u in uvs]), line) * k))
        for name, uvs in RIMS[n].items():
            loop = project(cams[n], photo, circle(extra, name[0], name[1]))
            out.append((n, "wheel_" + name, poly_dist(np.array([full(n, u) for u in uvs]), loop) * k))
    # frame: lip at y 0, deck level, wheels on the floor, scale from the wheel; pad base and deck are flat
    gauge = [shape["lip"][1], shape["lip"][2] - 0.5, extra[5] - extra[8], extra[8] - WHEEL_R]
    out.append(("frame", "gauge", 20 * np.array(gauge)))
    out.append(("frame", "screw on deck", np.array([shape["screw"][2] - (shape["outer"][2] + shape["rear"][2]) / 2])))
    out.append(("frame", "pad along x", np.array([shape["pad_in"][1] - shape["pad_out"][1], shape["pad_in"][2] - shape["pad_out"][2]])))
    return out if detail else np.concatenate([r for *_, r in out])


def start():
    v = [np.array([START[n] for n in NAMES], float).ravel(), np.array(EXTRA, float)]
    base = Rotation.from_matrix([[-1, 0, 0], [0, 0, -1], [0, -1, 0]])  # camera in front of the robot, looking at -y
    for n, (photo, x0, y0, s, yaw) in VIEWS.items():
        r = Rotation.from_euler("x", 35, degrees=True) * base * Rotation.from_euler("z", yaw, degrees=True)
        f = 1.3 * SIZE[photo][0]
        lip = (full(n, POINTS[n]["lipR"]) + full(n, POINTS[n]["lipL"])) / 2
        width = np.linalg.norm(full(n, POINTS[n]["lipR"]) - full(n, POINTS[n]["lipL"]))
        depth = f * 76 / width
        uv = (lip - np.array(SIZE[photo]) / 2) * depth / f
        v.append(np.r_[r.as_rotvec(), uv[0] / 100, uv[1] / 100, depth / 100])
    return np.concatenate(v + [[1.3 * w / 1000 for w, _ in SIZE.values()]])


def main():
    fit = least_squares(residuals, start(), loss="soft_l1", x_scale="jac", max_nfev=60)
    fit = least_squares(residuals, fit.x, loss="soft_l1", f_scale=1.5, x_scale="jac", max_nfev=60)
    shape, extra, cams = unpack(fit.x)
    print("rms (px at 1000 px photo width)", round(float(np.sqrt(np.mean(residuals(fit.x) ** 2))), 2))
    for n, name, r in residuals(fit.x, True):
        if np.abs(r).max() > 4:
            print("  worst", n, name, np.round(r, 1))
    for n, p in shape.items():
        print(f"{n:8s}", np.round(p, 1))
    keys = ["rim_x", "rim_z", "sill_x", "sill_z", "axle_y", "axle_z", "wheel_out", "wheel_in", "wheel_r"]
    print({k: round(float(e), 1) for k, e in zip(keys, extra)})
    data = {"shape": {n: np.round(p, 2).tolist() for n, p in shape.items()},
            "wheels": {k: round(float(e), 2) for k, e in zip(keys, extra)}, "cameras": {}}
    for n, c in cams.items():
        rot = Rotation.from_rotvec(c[:3])
        eye = -rot.inv().apply(c[3:6] * 100)
        data["cameras"][n] = {"rotvec": np.round(c[:3], 5).tolist(), "t": np.round(c[3:6] * 100, 2).tolist(),
                              "f_px": round(float(c[6] * 1000), 1), "eye": np.round(eye, 1).tolist()}
        d = eye - np.array([0, -30, 12])
        print(n, "f/width", round(c[6] * 1000 / SIZE[n[:2]][0], 2), "azimuth from front", round(float(np.degrees(np.arctan2(d[0], d[1]))), 1),
              "elevation", round(float(np.degrees(np.arctan2(d[2], np.hypot(d[0], d[1])))), 1), "distance", round(float(np.linalg.norm(d))))
    (HERE / "pose" / "photo_solve.json").write_text(json.dumps(data, indent=1) + "\n")


if __name__ == "__main__":
    main()
