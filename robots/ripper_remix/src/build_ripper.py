"""Geometry entry point of robots/ripper_remix/spec.json: build(part=...) returns one solid in its own print frame."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from ripper.parts import PARTS, local  # noqa: E402


def build(part="shell", **_kw):
    if part not in PARTS:
        raise KeyError(f"unknown Ripper Remix part `{part}`; one of {sorted(PARTS)}")
    return local(part)
