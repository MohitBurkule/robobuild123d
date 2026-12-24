"""Camera and size solve of the three RBMK photos from hand-picked landmarks (landmarks.json).

One set of robot dimensions, one pinhole camera per photo and one angle per bar and photo are fitted together, because the
photos are close-ups (164-300 mm away) with the free-spinning bars parked differently in each. `python3 landmark_fit.py`
refits and prints the solution; `--score` overlays the CAD through the solved cameras, bars turned to the photo's angles.
The motor is known: 23 mm bell, 4 M2 on a 9 mm circle on top and 18.5 mm tall is the BBB BE1806. Its bell and height set the scale.
Frame as in gen_spec.py.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "landmarks.json").read_text())
CAMERA = ("azimuth_deg", "elevation_deg", "roll_deg", "distance_mm", "shift_x_mm", "shift_y_mm", "focal_px")
DIMS, PHOTOS, SIDES = list(DATA["dims_mm"]), list(DATA["photos"]), (("R", 1), ("L", -1))
BELL_R = 11.5
MOTOR_TOP = 18.5 + 2.5                                    # BE1806 body plus the bar: the photos alone leave the height +-2 mm open
MOTOR_OUT = 11.9                                          # least wing overhang at which the bell and its leads clear the sloped wall
WING_FOLD = 14.5                                          # least fold (deg) that lifts the motor screw heads 1 mm off the floor; photos alone: 12-14
RIGID = 300
SOFT_PX, BELL_WEIGHT, DIM_PRIOR, FOCAL_PRIOR = 8, 2, 3, (3000, 300)
CIRCLE = np.linspace(0, 2 * np.pi, 48, endpoint=False)
TINT = 110                                                # overlay opacity of 255
MASK_PX = 2                                               # raster step of the overlay, photo px


def project(cam, pts):
    """World points (mm) to photo pixels; cam in CAMERA order."""
    az, el, roll = np.radians(cam[:3])
    dist, shift_x, shift_y, focal = cam[3:]
    look = -np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    right = np.cross(look, [0, 0, 1])
    right /= np.linalg.norm(right)
    up = np.cross(right, look)
    right, up = right * np.cos(roll) + up * np.sin(roll), up * np.cos(roll) - right * np.sin(roll)
    pts = np.atleast_2d(pts)
    depth = pts @ look + dist
    cx, cy = DATA["image"]["centre_px"]
    return np.stack([cx + focal * (pts @ right + shift_x) / depth, cy - focal * (pts @ up + shift_y) / depth], -1)


class Model:
    """Landmark positions of the robot for one set of dimensions g (names as in landmarks.json)."""

    def __init__(self, values):
        self.g = g = dict(zip(DIMS, values))
        self.cos, self.sin = np.cos(np.radians(g["wa"])), np.sin(np.radians(g["wa"]))
        self.points = pts = {}
        for side, s in SIDES:
            pts["sf" + side], pts["sr" + side] = [s * g["sx"], g["sf"], g["zt"] + 1.5], [s * g["sx"], g["sr"], g["zt"] + 1.5]
            pts["tf" + side], pts["bf" + side] = [s * g["W"], g["yf"], g["zt"]], [s * g["Wb"], g["yf"] + g["dyf"], g["zb"]]
            pts["tr" + side] = [s * g["W"], g["yr"], g["zt"]]
            for name, x, z in (("r0", "rw", "rz0"), ("rs", "rw", "rs"), ("rz", "rt", "rz")):       # corners of the rear plate
                pts[name + side] = [s * g[x], g["ry"] - (g[z] - g["rz0"]) * g["rtan"], g[z]]
            for corner in "ABCDE":                                                                # corners of the wing
                pts[corner + side] = self.wing(g[corner + "u"], g[corner + "v"], 0, s)
            pts["hub" + side] = self.wing(g["mu"], g["my"], g["mh"], s)
            pts["pl" + side] = [s * g["dxp"], g["ry2"], g["rz2"] - g["rr"] - 1]

    def wing(self, out, fwd, height, s):
        return np.array([s * (self.g["Wb"] + out * self.cos + height * self.sin), fwd, self.g["wz"] - out * self.sin + height * self.cos])

    def bar(self, s, yaw, along, across):
        """Point on the bar whose T end points `yaw` degrees round from world +x."""
        y = np.radians(yaw)
        ex, ey = np.array([self.cos, 0, -s * self.sin]), np.array([0, 1.0, 0])
        hub = self.wing(self.g["mu"], self.g["my"], self.g["mh"], s)
        return hub + along * (np.cos(y) * ex + np.sin(y) * ey) + across * (np.cos(y) * ey - np.sin(y) * ex)

    def bell(self, s):
        ex, ey = np.array([s * self.cos, 0, -self.sin]), np.array([0, 1.0, 0])
        return self.wing(self.g["mu"], self.g["my"], self.g["bz"], s) + BELL_R * (np.outer(np.cos(CIRCLE), ex) + np.outer(np.sin(CIRCLE), ey))


def unpack(x):
    n, k = len(DIMS), len(DIMS) + len(PHOTOS) * len(CAMERA)
    return x[:n], x[n:k].reshape(-1, len(CAMERA)), x[k:].reshape(-1, 2)


def pixel_errors(x):
    dims, cams, yaws = unpack(x)
    m, out = Model(dims), []
    for photo, cam, yaw in zip(DATA["photos"].values(), cams, yaws):
        for name, uv in photo["landmarks_px"].items():
            if uv:
                out += list(project(cam, m.points[name])[0] - uv)
        for (side, s), y in zip(SIDES, yaw):
            reach, half, tail = m.g["LT"], m.g["TW"], m.g["LS"]
            for (along, across), uv in zip(((reach, 0), (-tail, 0), (reach, half), (reach, -half)), photo["bar_landmarks_px"][side]):
                if uv:                                   # the two T corners look alike: take the nearer one
                    out += min((list(project(cam, m.bar(s, y, along, a))[0] - uv) for a in {across, -across}), key=np.linalg.norm)
            u = project(cam, m.bell(s))[:, 0]
            out += [BELL_WEIGHT * (q - v) for v, q in zip(photo["bell_edges_px"][side], (u.min(), u.max())) if v is not None]
    return np.array(out)


def saved():
    photos = DATA["photos"].values()
    return np.r_[list(DATA["dims_mm"].values()), np.ravel([[p["camera"][c] for c in CAMERA] for p in photos]),
                 np.ravel([[p["bar_yaw_deg"][s] for s, _ in SIDES] for p in photos])]


def refit(x0):
    from scipy.optimize import least_squares

    dims0 = unpack(x0)[0]
    width = np.maximum(4, np.abs(dims0) * 0.3)

    def cost(x):
        dims, cams, _ = unpack(x)
        g = dict(zip(DIMS, dims))                         # the wing is one bent sheet: it starts at the box's bottom edge
        known = RIGID * np.array([g["mh"] - MOTOR_TOP, g["mu"] - MOTOR_OUT, g["wz"] - g["zb"] + 0.05, g["wa"] - WING_FOLD])
        return np.r_[pixel_errors(x), known, DIM_PRIOR * (dims - dims0) / width, (cams[:, 6] - FOCAL_PRIOR[0]) / FOCAL_PRIOR[1], 2 * cams[:, 2]]

    scale = np.r_[np.full(len(DIMS), 3), np.tile([5, 5, 2, 30, 5, 5, 300], len(PHOTOS)), np.full(2 * len(PHOTOS), 20)]
    return least_squares(cost, x0, loss="soft_l1", f_scale=SOFT_PX, x_scale=scale, max_nfev=500).x


def score(x, spec_path):
    """Silhouette IoU of the CAD against each photo mask through that photo's solved camera."""
    import trimesh
    from PIL import Image, ImageDraw

    from robot.checks import reference
    from robot.checks.wire_review import rotor_groups
    from robot.spec import load
    from robot.world import World, resolve

    spec = load(spec_path)
    world = World.build(resolve(spec))
    rotors = {ids[0]: (pivot, axis, ids) for _, pivot, axis, ids, _ in rotor_groups(spec, world)}
    _, cams, yaws = unpack(x)
    for name, cam, yaw in zip(PHOTOS, cams, yaws):
        meshes = {b.id: b.mesh for b in world.bodies if not b.is_wire and not b.id.startswith("lock_pin")}
        for (side, _), y in zip(SIDES, yaw):
            pivot, axis, ids = next(r for r in rotors.values() if f"weapon_{side.lower()}" in r[2])
            bar = meshes[f"weapon_{side.lower()}"]
            tail = bar.vertices[np.argsort(bar.vertices[:, 1])[:4]].mean(0)      # the CAD bar is parked with its tail to the rear
            rest = np.degrees(np.arctan2(pivot[1] - tail[1], pivot[0] - tail[0]))
            turn = trimesh.transformations.rotation_matrix(np.radians(y - rest), axis, pivot)
            for i in ids:
                meshes[i] = meshes[i].copy().apply_transform(turn)
        uv = [(project(cam, q.vertices), q.faces) for q in meshes.values()]
        lo = np.min([p.min(0) for p, _ in uv], 0)
        size = np.ptp(np.concatenate([p for p, _ in uv]), 0) / MASK_PX + 2
        im = Image.new("1", tuple(int(v) for v in size))
        draw = ImageDraw.Draw(im)
        for p, faces in uv:
            for tri in ((p - lo) / MASK_PX)[faces]:
                draw.polygon([tuple(v) for v in tri], fill=1)
        mask = reference.load_mask(HERE.parent / "reference" / f"{name}_mask.png")
        out = HERE / f"{name}.solved_overlay.png"
        photo = Image.open(HERE.parent / "reference" / f"{name}.webp").convert("RGB")
        width = DATA["image"]["width_px"]
        photo = photo.resize((width, round(photo.height * width / photo.width)))
        tint = Image.new("L", im.size)
        tint.paste(im, None)
        shape = Image.new("L", photo.size)
        shape.paste(tint.resize((im.width * MASK_PX, im.height * MASK_PX)), tuple(int(v) for v in lo))
        photo.paste((230, 40, 40), None, shape.point(lambda v: v * TINT // 255))
        photo.save(out)
        print(f"{name}: IoU {reference.compare(np.array(im), mask)[0]['iou']:.2f} through the solved camera, red = CAD in {out.name}")


if __name__ == "__main__":
    x = saved()
    if "--score" in sys.argv:
        score(x, HERE.parent / "spec.json")
    else:
        x = refit(x)
        dims, cams, yaws = unpack(x)
        print({k: round(float(v), 1) for k, v in zip(DIMS, dims)})
        for name, cam, yaw in zip(PHOTOS, cams, yaws):
            print(name, dict(zip(CAMERA, cam.round(1).tolist())), "bars", yaw.round().tolist())
        print(f"rms {np.sqrt(np.mean(pixel_errors(x) ** 2)):.1f} px of {DATA['image']['width_px']}")
