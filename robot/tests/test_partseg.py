"""robot partseg: the pure helpers (polygon raster, merge groups, grid overlay) and the CLI wiring."""
import json

import numpy as np

from robot import partseg


def test_raster_segments_polygon_and_hole():
    seg = {"polygon": [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
           "holes": [[[0.25, 0.25], [0.75, 0.25], [0.75, 0.75], [0.25, 0.75]]]}
    (m,) = partseg.raster_segments([seg], (40, 40))
    assert m.shape == (40, 40)
    assert m[2, 2] and not m[20, 20]
    assert 0.6 < m.mean() < 0.85


def test_raster_segments_crop_maps_fractions_of_full_photo():
    seg = {"polygon": [[0.5, 0.5], [1.0, 0.5], [1.0, 1.0], [0.5, 1.0]]}
    (m,) = partseg.raster_segments([seg], (20, 20), crop=(0.5, 0.5, 1.0, 1.0))
    assert m.mean() > 0.9  # the crop is exactly the polygon


def test_load_segments_and_merge(tmp_path):
    p = tmp_path / "x.json"
    p.write_text(json.dumps({"photo": "a.jpg", "segments": [
        {"id": "s1", "label": "wheel", "kind": "wheel", "polygon": [[0, 0], [1, 0], [1, 1]]},
        {"id": "s2", "label": "tyre", "kind": "wheel", "polygon": [[0, 0], [0, 1], [1, 1]]},
        {"id": "s3", "label": "bar", "kind": "weapon", "polygon": [[0, 0], [1, 1], [0, 1]]}],
        "merge": {"left wheel": ["s1", "s2"]}}))
    d = partseg.load_segments(p)
    out = partseg.merged(d)
    ids = [s["id"] for s in out]
    assert ids == ["s3", "s1+s2"]
    assert out[1]["label"] == "left wheel" and len(out[1]["polygons"]) == 2
    assert partseg.load_segments(_empty(tmp_path))["segments"] == []


def _empty(tmp_path):
    p = tmp_path / "e.json"
    p.write_text(json.dumps({"photo": "a.jpg"}))
    return p


def test_grid_writes_overlay(tmp_path):
    from PIL import Image

    src = tmp_path / "photo.png"
    Image.fromarray(np.full((50, 80, 3), 200, np.uint8)).save(src)
    out = partseg.grid(str(src))
    assert out.endswith(".grid.png")
    im = np.asarray(Image.open(out))
    assert im.shape[:2] == (50, 80)
    assert (im != 200).any()  # lines drawn


def test_cli_registered():
    import argparse

    ap = argparse.ArgumentParser()
    partseg.add_cli(ap.add_subparsers(dest="cmd"))
    ns = ap.parse_args(["partseg", "grid", "x.png"])
    assert ns.cmd == "partseg"
