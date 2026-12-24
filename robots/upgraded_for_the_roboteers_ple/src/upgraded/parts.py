"""Upgraded's own parts by name."""
from .arm import arm, axle, pinion
from .hood import hood
from .lid import lid
from .planes import C
from .strips import strip
from .tub import tub

PARTS = {f.__name__: f for f in (tub, lid, hood, arm, pinion, axle)}
PARTS |= {f"strip_{name}": (lambda k=k: strip(k)) for k, name in enumerate(("front", "right", "left"))}
PARTS |= C.wheel_parts()
