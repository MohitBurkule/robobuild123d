"""Photo beside the model seen from the solved camera direction: python3 robots/pla_st_is_a_perfectly_legitima/fit/compare.py"""
import io
import sys
from math import cos, radians, sin
from pathlib import Path

import numpy as np
from PIL import Image

ROBOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROBOT.parents[1]))
from robot import checks, render, spec  # noqa: E402

CAMERAS = {"aws67": (76, 32), "aws63": (58, 54), "aws65": (152, 35)}        # azimuth from +x, elevation: fit/solved.json
HEIGHT = 700

loaded = spec.load(str(ROBOT / "spec.json"))
world, _, _ = render.world_for(loaded, checks.Options(deep=True, fast=False, only=["wiring"]))
rows = []
for name, (az, el) in CAMERAS.items():
    a, e = radians(az), radians(el)
    look = -np.array([cos(a) * cos(e), sin(a) * cos(e), sin(e)])
    view = render.View(name, look, np.array([0.0, 0.0, 1.0]), None, 1100, 0.0)
    model = Image.open(io.BytesIO(render.render_png(world, view))).convert("RGB")
    photo = Image.open(next((ROBOT / "reference").glob(f"*.{name}.webp"))).convert("RGB")
    rows.append([im.resize((round(im.width * HEIGHT / im.height), HEIGHT)) for im in (photo, model)])
sheet = Image.new("RGB", (max(sum(im.width for im in r) for r in rows), HEIGHT * len(rows)), "white")
for i, r in enumerate(rows):
    x = 0
    for im in r:
        sheet.paste(im, (x, i * HEIGHT))
        x += im.width
(ROBOT / "compare").mkdir(exist_ok=True)
sheet.save(ROBOT / "compare" / "photos_vs_model.png")
