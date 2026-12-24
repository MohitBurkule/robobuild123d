"""Writes the photos of Alsoran alone: AWS 68 and AWS 65 with the partner robot painted white.

The two bots overlap in x and y there, so no crop box holds Alsoran whole and the partner not at all. Nothing on Alsoran is
touched: only the connected non-white blobs whose centre lies on the partner's side of the photo are erased.

AWS 68 is also turned level. Alsoran lies in the corner of that photo, 23 degrees off the camera's axis (fit/camera_fit.py), so its
uprights lean 36 degrees from the picture's; seen by a camera aimed at the robot itself, that lean is plain camera roll, and turning
the picture undoes it. The picture is turned as a whole, never stretched."""
import os

import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reference")
WHITE, THR = 255, 12
PARTNER = {"termite_cluster.aws68": lambda x, y: x < 0.5, "termite_cluster.aws65": lambda x, y: y < 0.55}      # share of width, height
LEVEL = {"termite_cluster.aws68": 36.0}           # degrees, counter-clockwise

for name, other in PARTNER.items():
    photo = np.array(Image.open(os.path.join(HERE, name + ".webp")).convert("RGB"))
    high, wide = photo.shape[:2]
    blobs, n = nd.label((WHITE - photo.min(axis=2)) > THR)
    for i, (y, x) in enumerate(nd.center_of_mass(blobs > 0, blobs, range(1, n + 1)), 1):
        if other(x / wide, y / high):
            photo[nd.binary_dilation(blobs == i, iterations=2)] = WHITE
    photo[(WHITE - photo.min(axis=2)) <= THR] = WHITE          # what is left of the partner is fainter than the mask threshold
    alone = Image.fromarray(photo)
    if name in LEVEL:
        alone = alone.rotate(LEVEL[name], Image.Resampling.BICUBIC, expand=True, fillcolor=(WHITE,) * 3)
    alone.save(os.path.join(HERE, name + "_alsoran.png"))
