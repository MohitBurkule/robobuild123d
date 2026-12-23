"""Solve one pinhole camera per reference photo plus the robot dimensions they share, from hand-picked points.

    python3 tools/photo_cal.py        (writes pose/photo_cal.json, prints dimensions and cameras)

Points are pixels in each photo (AWS 71 was picked on a 2000 px wide copy, factor `k`). The shared unknowns are the
dimensions in NAMES (mm, scale fixed by body half width W = 32: N10 motors and a 15 to 20 mm slide switch fit there).
The likeness score is not an input. Frame: +x robot right, +y front, +z up, z = 0 floor.
"""

import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R

k = 2184 / 2000
# s = sign of the visible side in x ; points: name->(px)
P = {}
P["71"] = dict(
    s=-1,
    k=k,
    c=(1092, 731),
    tips=[(48, 912), (275, 1030), (530, 1165), (805, 1303)],
    brt=[(215, 742), (443, 848), (700, 960), (970, 1085)],
    holes=[(395, 690), (640, 770), (893, 870), (1130, 1005)],
    lid=dict(rf=(1068, 112), rn=(1800, 290), fn=(1395, 563)),
    scr=[(1113, 125), (1712, 270)],
    rw=(1885, 480),
    fw=(1625, 750),
    rrim=[(1935, 262), (1968, 370), (1815, 728), (1760, 560)],
    frim=[(1650, 560), (1686, 640), (1558, 918), (1530, 790)],
    plb=dict(far=(300, 740), near=(1115, 1130), rear=(1428, 965)),
    apex=(820, 200),
)
P["72"] = dict(
    s=1,
    k=1,
    c=(646, 478),
    tips=[(880, 903), (1005, 818), (1128, 730), (1240, 640)],
    brt=[(775, 790), (905, 708), (1028, 625), (1143, 545)],
    holes=[(660, 752), (770, 657), (895, 580), (1022, 520)],
    lid=dict(rf=(535, 97), rn=(172, 256), fn=(500, 480)),
    scr=[(517, 112), (190, 252)],
    rw=(120, 400),
    fw=(350, 578),
    rrim=[(90, 260), (42, 350), (170, 542), (217, 470)],
    frim=[(325, 468), (289, 540), (385, 680), (430, 620)],
    plb=dict(far=(1075, 530), near=(680, 815), rear=(462, 712)),
    apex=(830, 243),
    sw=[(565, 328), (685, 268)],
)
P["69"] = dict(
    s=-1,
    k=1,
    c=(710, 566),
    tips=[(88, 738), (298, 880), (525, 1040)],
    brt=[(200, 620), (405, 765), (630, 912)],
    holes=[(322, 578), (553, 697), (755, 855)],
    lid=dict(rf=(825, 93), rn=(1292, 308), fn=(960, 580)),
    scr=[(851, 117), (1241, 298)],
    rw=(1303, 482),
    fw=(1087, 665),
    rrim=[(1345, 315), (1393, 390), (1240, 637), (1200, 570)],
    frim=[(1120, 545), (1165, 600), (1035, 787), (1005, 740)],
)
NAMES = [
    "W",
    "yr",
    "yf",
    "zt",
    "xw",
    "ywr",
    "Rr",
    "ywf",
    "Rf",
    "zf",
    "p4",
    "p3",
    "ytip",
    "ybrt",
    "zbrt",
    "yhole",
    "zhole",
    "px",
    "pyf",
    "pyb",
    "apy",
    "apz",
    "sins",
    "ytip3",
    "ybrt3",
    "yhole3",
]
x0 = [32, -38, 32, 28, 42, -26, 18, 16, 13, 13, 20, 24, 85, 64, 8, 48, 6, 36, 46, 34, 42, 32, 4, 85, 64, 48]


def res(v, full=False):
    d = dict(zip(NAMES, v[: len(NAMES)]))
    o = len(NAMES)
    out = []
    lab = []
    for n, q in P.items():
        rv = v[o : o + 3]
        t = v[o + 3 : o + 6]
        f = np.exp(v[o + 6])
        th = v[o + 7 : o + 15]
        o += 15
        M = R.from_rotvec(rv).as_matrix()
        s = q["s"]
        c = np.array(q["c"])

        def pr(X):
            Y = M @ np.array(X, float) + t
            return f * Y[:2] / Y[2] + c

        def add(l, X, px, w=1):
            out.extend(w * (pr(X) - np.array(px) * q["k"]) / q["c"][0] * 1000)
            lab.append((n, l))

        m = len(q["tips"])
        p = d["p4"] if m == 4 else d["p3"]
        e = "" if m == 4 else "3"
        # list order: for s=-1 image-left first = +x..-x ; s=+1 nearest first = +x..-x
        for i in range(m):
            x = ((m - 1) / 2 - i) * p
            add("tip%d" % i, (x, d["ytip" + e], 0.5), q["tips"][i])
            add("brt%d" % i, (x, d["ybrt" + e], d["zbrt"]), q["brt"][i])
            add("hole%d" % i, (x, d["yhole" + e], d["zhole"]), q["holes"][i])
        W = d["W"]
        add("lidrf", (-s * W, d["yr"], d["zt"]), q["lid"]["rf"])
        add("lidrn", (s * W, d["yr"], d["zt"]), q["lid"]["rn"])
        add("lidfn", (s * W, d["yf"], d["zt"]), q["lid"]["fn"], 0.5)
        i = d["sins"]
        add("scrf", (-s * (W - i), d["yr"] + i, d["zt"] + 1), q["scr"][0])
        add("scrn", (s * (W - i), d["yr"] + i, d["zt"] + 1), q["scr"][1])
        add("rw", (s * d["xw"], d["ywr"], d["Rr"]), q["rw"])
        add("fw", (s * d["xw"], d["ywf"], d["zf"]), q["fw"])
        for j in range(4):
            a = th[j]
            add("rr%d" % j, (s * d["xw"], d["ywr"] + d["Rr"] * np.cos(a), d["Rr"] + d["Rr"] * np.sin(a)), q["rrim"][j])
            a = th[4 + j]
            add("fr%d" % j, (s * d["xw"], d["ywf"] + d["Rf"] * np.cos(a), d["zf"] + d["Rf"] * np.sin(a)), q["frim"][j])
        if "plb" in q:
            add("plfar", (-s * d["px"], d["pyf"], 1), q["plb"]["far"], 0.5)
            add("plnear", (s * d["px"], d["pyf"], 1), q["plb"]["near"], 0.5)
            add("apex", (0, d["apy"], d["apz"]), q["apex"], 0.3)
    out.append((d["W"] - 32) * 10)
    if full:
        return out, lab
    return np.array(out)


def init(s, az, el):
    a = np.radians(az)
    e = np.radians(el)
    D = 400
    C = D * np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    z = -C / D
    x = np.cross(z, [0, 0, 1])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    M = np.array([x, y, z])
    return np.r_[R.from_matrix(M).as_rotvec(), -M @ C]


v = list(x0)
for n, (az, el) in {"71": (130, 28), "72": (45, 35), "69": (125, 40)}.items():
    s = P[n]["s"]
    v += [*init(s, az, el), np.log(P[n]["c"][0] * 7), 1.6, 3.0, -1.6, 0.1, 1.6, 3.0, -1.6, 0.1]
r = least_squares(res, v, loss="soft_l1", f_scale=5, x_scale="jac", max_nfev=600)
d = dict(zip(NAMES, r.x))
print({a: round(b, 1) for a, b in d.items()}, r.cost)
o = len(NAMES)
for n in P:
    q = r.x[o : o + 15]
    o += 15
    M = R.from_rotvec(q[:3]).as_matrix()
    C = -M.T @ q[3:6]
    L = np.linalg.norm(C)
    print(
        n,
        "dist %.0f az %.0f el %.0f fov %.0f"
        % (
            L,
            np.degrees(np.arctan2(C[1], C[0])),
            np.degrees(np.arcsin(C[2] / L)),
            2 * np.degrees(np.arctan(P[n]["c"][0] / np.exp(q[6]))),
        ),
    )
    if "sw" in P[n]:
        # intersect with lid plane z=zt+4
        for s in P[n]["sw"]:
            ray = M.T @ np.array([*((np.array(s) * P[n]["k"] - P[n]["c"]) / np.exp(q[6])), 1])
            t = (d["zt"] + 3 - C[2]) / ray[2]
            print("sw", (C + t * ray).round(1))
out, lab = res(r.x, True)
bad = [(l, np.round(out[2 * i : 2 * i + 2], 0)) for i, l in enumerate(lab) if np.hypot(*out[2 * i : 2 * i + 2]) > 12]
print(bad)
cams = {}
o = len(NAMES)
for n in P:
    q = r.x[o : o + 15]
    o += 15
    M = R.from_rotvec(q[:3]).as_matrix()
    cams[f"immovable_object.aws{n}.webp"] = {
        "R_world_to_cam": M.round(6).tolist(),
        "t_mm": q[3:6].round(3).tolist(),
        "f_px": round(float(np.exp(q[6])), 1),
        "c_px": list(P[n]["c"]),
        "points": {a: b for a, b in P[n].items() if a not in ("s", "k", "c")},
        "point_scale": P[n]["k"],
    }
out = {"dims_mm": {a: round(float(b), 2) for a, b in d.items()}, "cameras": cams}
(Path(__file__).resolve().parents[1] / "pose" / "photo_cal.json").write_text(json.dumps(out, indent=1) + "\n")
