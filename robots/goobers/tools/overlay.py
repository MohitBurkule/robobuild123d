"""Draw the CAD edges over every photo through the solved cameras: python3 tools/overlay.py OUT_DIR."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE / "src"), str(HERE / "tools")]
import photo_solve as ps  # noqa: E402
from goobers import lid, params as P, tub, wheel  # noqa: E402
from build123d import Pos, Rot  # noqa: E402

COLOURS = {"tub": (0, 90, 255), "lid": (0, 160, 0), "tyre": (180, 0, 200), "label": (0, 0, 0)}


def bodies():
    yield "tub", tub.tub()
    yield "lid", lid.lid()
    yield "label", lid.label()
    for s in (1, -1):
        yield "tyre", Pos(s * P.WHEEL_X, 0, P.AXLE_Z) * Rot(0, 0, 0 if s > 0 else 180) * wheel.tyre()


def edge_lines(shape):
    for e in shape.edges():
        n = 2 if e.geom_type.name == "LINE" else 40
        yield np.array([tuple(e.position_at(t)) for t in np.linspace(0, 1, n)])


def main(out):
    cams = json.loads((HERE / "pose" / "photo_solve.json").read_text())["cameras"]
    drawn = [(n, list(edge_lines(s))) for n, s in bodies()]
    for photo, size in ps.SIZE.items():
        im = Image.open(HERE / "reference" / f"goobers.aws{photo}.webp").convert("RGB")
        im = Image.blend(im, Image.new("RGB", im.size, "white"), 0.35)
        d = ImageDraw.Draw(im)
        for view, c in cams.items():
            if ps.VIEWS[view][0] != photo:
                continue
            rot, t = Rotation.from_rotvec(c["rotvec"]), np.array(c["t"])
            for name, lines in drawn:
                for pts in lines:
                    q = rot.apply(pts - [0, P.LIP_Y, 0]) + t
                    uv = np.array(size) / 2 + c["f_px"] * q[:, :2] / q[:, 2:]
                    d.line([tuple(p) for p in uv], fill=COLOURS[name], width=3)
        im.save(Path(out) / f"overlay_aws{photo}.jpg", quality=88)


if __name__ == "__main__":
    main(sys.argv[1])
