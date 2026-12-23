"""Writes reference/termite_cluster.aws68_defiant.png: the AWS 68 photo with the second bot (Alsoran) painted white.

The two bots overlap in x and y there, so no crop box holds Defiant whole and Alsoran not at all. Nothing on Defiant is
touched: only the connected non-white blob whose centre lies in the right half of the photo is erased."""
import os

import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reference")
WHITE, THR = 255, 12

photo = np.array(Image.open(os.path.join(HERE, "termite_cluster.aws68.webp")).convert("RGB"))
blobs, n = nd.label((WHITE - photo.min(axis=2)) > THR)
for i, (_, x) in enumerate(nd.center_of_mass(blobs > 0, blobs, range(1, n + 1)), 1):
    if x > photo.shape[1] / 2:
        photo[nd.binary_dilation(blobs == i, iterations=2)] = WHITE
Image.fromarray(photo).save(os.path.join(HERE, "termite_cluster.aws68_defiant.png"))
