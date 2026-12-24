"""Where the master sizes in params.py come from: one body, three photos, solved together (bundle solve).

Hand-picked corner pixels in aws69 / aws70 / aws71 + a pinhole camera per photo -> body sizes in mm. Scale: the rear is
set to 100 mm across the clear plates (the black M2/M3 screw heads then measure about 5 mm).
Run: python3 robots/queen_sarah_denning/tools/solve_photos.py
"""
import numpy as np
from scipy.optimize import least_squares

NAMES = ["wA", "wB", "yB", "wC", "yC", "zC", "wD", "yD", "zD", "eH", "fr", "ff", "yG", "zG"]
K = 1617 / 750  # aws71 picks were made on a 750 px copy
# A deck rear corner, B deck/slope edge, C slope foot, D scoop front, E/F/G flipper rear/knee/front; +/- = side
PICKS = {
    71: ((1617, 1527), {k: (x * K, y * K) for k, (x, y) in {
        "A+": (63, 40), "A-": (655, 37), "B+": (49, 98), "B-": (693, 93), "C+": (107, 450), "C-": (677, 449), "D+": (95, 660),
        "D-": (697, 655), "E+": (253, 27), "E-": (458, 27), "F+": (253, 98), "F-": (477, 98), "G+": (253, 415), "G-": (522, 412)}.items()}),
    70: ((327, 358), {
        "A+": (36, 20), "A-": (296, 23), "B+": (40, 82), "B-": (306, 82), "C+": (79, 246), "C-": (284, 247), "D+": (79, 331),
        "D-": (284, 331), "E+": (123, 13), "E-": (214, 15), "F+": (127, 82), "F-": (222, 82), "G+": (131, 238), "G-": (227, 238),
        "b+": (29, 155), "c+": (73, 287)}),  # b, c: floor points under B and C on the clear plate
    69: ((722, 734), {
        "A+": (35, 248), "A-": (478, 18), "B+": (97, 372), "B-": (545, 133), "C+": (316, 593), "C-": (627, 398), "D+": (382, 700),
        "D-": (690, 507), "E+": (180, 172), "E-": (330, 96), "F+": (248, 285), "F-": (395, 197)}),
}


def points(g):
    d = dict(zip(NAMES, g))
    top = d["zD"] + d["eH"]
    return {"A": (d["wA"], 0, d["zD"]), "B": (d["wB"], d["yB"], d["zD"]), "C": (d["wC"], d["yC"], d["zC"]), "D": (d["wD"], d["yD"], 0),
            "E": (d["fr"], 0, top), "F": ((d["fr"] + d["ff"]) / 2, d["yB"], top), "G": (d["ff"], d["yG"], d["zG"]),
            "b": (d["wB"] + 1.5, d["yB"], 1), "c": (d["wC"] + 1.5, d["yC"], 1)}


def project(cam, X, width):
    az, el, roll, dist, f, cx, cy = cam
    a, e, r = np.radians([az, el, roll])
    fwd = -np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.cross(fwd, [0, 0, 1])
    right /= np.linalg.norm(right)
    down = np.cross(fwd, right)
    R = np.array([right * np.cos(r) + down * np.sin(r), -right * np.sin(r) + down * np.cos(r), fwd])
    c = (np.asarray(X, float) - [0, 50, 15]) @ R.T
    c[:, 2] += dist
    return f * width * c[:, :2] / c[:, 2:] + [cx, cy]


def residuals(p):
    out = [[(p[0] - 50) * 5, (p[8] - 36) * 0.1]]  # scale; weak prior on height
    P = points(p[:14])
    for i, ((w, _), picks) in enumerate(PICKS.values()):
        cam = p[14 + 7 * i:21 + 7 * i]
        X = [(P[k[0]][0] * (1 if k[1] == "+" else -1), *P[k[0]][1:]) for k in picks]
        out += [((project(cam, X, w) - np.array(list(picks.values()))) / w * 400).ravel(), [np.log(cam[4] / 1.6) * 3]]
    return np.concatenate(out)


def main():
    lo = [45, 35, 12, 30, 50, 4, 30, 70, 22, 0, 12, 12, 45, 4, 60, 20, -15, 120, .7, 300, 300, 60, 20, -15, 150, .7, 60, 60, 50, 55, -60, 150, .7, 150, 150]
    hi = [55, 60, 45, 55, 110, 28, 55, 150, 60, 6, 25, 25, 105, 30, 120, 85, 15, 900, 6, 1300, 1200, 120, 85, 15, 1500, 6, 270, 300, 130, 89.5, 60, 1500, 6, 600, 600]
    best = None
    for e70 in (45, 60):
        x0 = [50, 50, 22, 42, 75, 14, 42, 100, 38, 2, 18, 20, 72, 16, 90, 30, 0, 300, 1.5, 800, 760, 90, e70, 0, 500, 1.8, 163, 180, 90, 72, -32, 400, 1.5, 361, 367]
        s = least_squares(residuals, np.array(x0, float), bounds=(lo, hi), x_scale="jac", loss="soft_l1", max_nfev=300)
        best = s if best is None or s.cost < best.cost else best
    print({k: round(float(v), 1) for k, v in zip(NAMES, best.x)})
    for i, n in enumerate(PICKS):
        print(f"aws{n}: azimuth {best.x[14 + 7 * i]:.1f} elevation {best.x[15 + 7 * i]:.1f} distance {best.x[17 + 7 * i]:.0f} mm")


if __name__ == "__main__":
    main()
