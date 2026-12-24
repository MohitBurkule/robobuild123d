"""Overlay the model on both photos through the solved cameras. Run from the repo root: python robots/infernal/fit/photo_match.py

Writes compare/photo_match.png and prints how well the opaque body covers the photo mask (clear fins and guards are drawn as outlines only).
"""
import json
import math
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROBOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ROBOT, "src"), os.path.join(ROBOT, "..", "..")]
from infernal import params as P  # noqa: E402
from infernal import parts as G  # noqa: E402

SOLVED = json.load(open(os.path.join(HERE, "solved.json")))
LIFT = {"aws71": 0.0, "aws69": P.PHOTO_LIFT}
SWING = {"fin_r", "fin_l", "beam", "horn"}
CLEAR = {"fin_r", "fin_l", "guard_r", "guard_l"}
SKIP = {"washer", "pad", "patch", "eye_r", "eye_l"}
HEIGHT = 900


def triangles(name):
    if name == "servo":
        shape = G.box(-P.SERVO_LEN / 2, P.SERVO_LEN / 2, P.SERVO_Y0, P.SERVO_Y1, P.SERVO_Z - P.SERVO_W / 2, P.SERVO_Z + P.SERVO_W / 2)
    else:
        shape = G.PARTS[name]()
    v, t = shape.tessellate(0.1)
    return np.array([tuple(p) for p in v])[np.array(t)]


def lifted(tri, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    y, z = tri[..., 1] - P.PIVOT[0], tri[..., 2] - P.PIVOT[1]
    return np.stack([tri[..., 0], P.PIVOT[0] + c * y - s * z, P.PIVOT[1] + s * y + c * z], -1)


def shadow(tri, cam, size):
    q = tri @ np.array(cam["R"]).T + cam["t"]
    uv = cam["f"] * q[..., :2] / q[..., 2:] + cam["pp"]
    m = np.zeros(size, np.uint8)
    for t in uv.round().astype(np.int32):
        cv2.fillConvexPoly(m, t, 255)
    return m


def main():
    mesh = {n: triangles(n) for n in [*(set(G.PARTS) - SKIP), "servo"]}
    out = []
    for photo, deg in LIFT.items():
        im = cv2.imread(os.path.join(ROBOT, "reference", f"infernal.{photo}.webp"))
        mask = cv2.imread(os.path.join(ROBOT, "reference", f"infernal.{photo}_mask.png"), 0)
        body, clear = np.zeros(im.shape[:2], np.uint8), np.zeros(im.shape[:2], np.uint8)
        for n, tri in mesh.items():
            s = shadow(lifted(tri, deg) if n in SWING else tri, SOLVED["cameras"][photo], im.shape[:2])
            if n in CLEAR:
                clear |= s
            else:
                body |= s
        mask = cv2.resize(mask, body.shape[::-1], interpolation=cv2.INTER_NEAREST) > 0
        b, only = body > 0, (clear > 0) & (body == 0)
        print(photo, "opaque body against mask, clear parts left out of both: IoU", round(((b & mask & ~only).sum()) / (((b | mask) & ~only).sum()), 3))
        view = im.copy()
        for m, colour in ((clear, (255, 200, 0)), (body, (0, 0, 255))):
            cv2.drawContours(view, cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, colour, 3)
        out += [cv2.resize(view, (im.shape[1] * HEIGHT // im.shape[0], HEIGHT))]
    os.makedirs(os.path.join(ROBOT, "compare"), exist_ok=True)
    cv2.imwrite(os.path.join(ROBOT, "compare", "photo_match.png"), np.hstack(out))


if __name__ == "__main__":
    main()
