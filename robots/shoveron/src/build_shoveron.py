"""Geometry entry point: spec.json shapes call build(part=...). Every part is built in the robot frame at rest except
the wheels and hubs, which are built on their own axle, so the spec places everything else at the origin."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from shoveron import parts  # noqa: E402


def build(part="chassis"):
    return parts.PARTS[part]()
