"""Recycler's tub and lid (tub.py), their numbers (params.py) and the corner rounding of its other prints (blend.py)."""

from . import tub

PARTS = {"chassis": tub.tub, "lid": tub.lid}


def build(part):
    return PARTS[part]()
