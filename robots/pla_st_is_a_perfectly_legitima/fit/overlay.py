"""Model outlines over each photo through the solved cameras: `python3 fit/overlay.py out_dir`."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

H = Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H.parents[2])]
from back import project  # noqa: E402

from robot import spec as spec_mod, world as world_mod  # noqa: E402

NAME = "pla-st_is_a_perfectly_legitimate_choice_of_material"


def main(out):
    s = spec_mod.load(str(H.parent / "spec.json")) if hasattr(spec_mod, "load") else None
    w = world_mod.build(s)
    for p in ("aws67", "aws63", "aws65"):
        im = Image.open(H.parent / "reference" / f"{NAME}.{p}.webp").convert("RGB")
        k = 1 if im.width > 1000 else 2.4
        im = im.resize((int(im.width * k), int(im.height * k)))
        d = ImageDraw.Draw(im)
        for b in w.bodies:
            if getattr(b, "is_wire", False) or b.mesh is None:
                continue
            m = b.mesh
            sharp = m.face_adjacency_edges[m.face_adjacency_angles > .5]
            uv = project(p, m.vertices) * k
            c = {"wedge": (255, 0, 0), "body": (0, 255, 255), "arm": (255, 255, 0)}.get(b.id, (255, 0, 255) if b.id[:3] in ("whe", "hub") else (0, 255, 0))
            for i, j in sharp:
                d.line([tuple(uv[i]), tuple(uv[j])], fill=c)
        im.save(Path(out) / f"overlay_{p}.jpg", quality=85)


if __name__ == "__main__":
    main(sys.argv[1])
