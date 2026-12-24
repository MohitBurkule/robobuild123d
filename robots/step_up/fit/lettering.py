"""Trace the hand-written "Step up" of the AWS 72 photo onto the skin. Writes src/stepup/lettering.json (x, y in mm)."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE.parents[2])]
from stepup import params as P  # noqa: E402

PHOTO = "aws72"
STROKES = {
    "S": [[(396, 766), (370, 752), (346, 765), (360, 780), (369, 800), (360, 815), (335, 822), (310, 820)]],
    "t": [[(470, 762), (395, 830), (402, 847), (422, 847)], [(430, 777), (477, 787)]],
    "e": [[(464, 829), (510, 829), (553, 812), (555, 800), (530, 797), (490, 802), (467, 820), (460, 842), (475, 860), (510, 862), (540, 847)]],
    "p": [[(625, 810), (550, 905)], [(610, 830), (650, 812), (685, 822), (688, 850), (665, 875), (620, 885), (585, 870)]],
    "u": [[(795, 868), (762, 905), (772, 920), (800, 920), (838, 905), (875, 900)], [(875, 900), (830, 952)]],
    "p2": [[(920, 920), (855, 1000)], [(925, 922), (955, 935), (965, 970), (955, 1005), (935, 1037), (915, 1035), (890, 1010), (882, 975)]],
}


def on_skin(cam, px):
    """Where the ray through a pixel meets the skin's outer face."""
    m, t = np.array(cam["R"]), np.array(cam["t"])
    eye = -m.T @ t
    d = m.T @ np.array([(px[0] - cam["pp"][0]) / cam["f"], (px[1] - cam["pp"][1]) / cam["f"], 1])
    z0, slope = P.lid_top(0), P.lid_top(1) - P.lid_top(0)
    k = (z0 + slope * eye[1] - eye[2]) / (d[2] - slope * d[1])
    x, y = (eye + k * d)[:2]
    edge = P.BODY_HW - P.INK_W - P.EPS                        # the tape is wrinkled there, the skin is not: keep the last p on it
    return [round(float(min(x, edge)), 2), round(float(y), 2)]


cam = json.loads((HERE / "solved.json").read_text())["cameras"][PHOTO]
out = {letter: [[on_skin(cam, p) for p in line] for line in lines] for letter, lines in STROKES.items()}
(HERE.parent / "src/stepup/lettering.json").write_text(json.dumps(out, indent=1))
print(out)
