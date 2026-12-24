"""Metric fastener dimensions from the standards, in one table, so holes are never sized by eye.

Every number a hole needs comes from here: clearance (ISO 273), tap drill (ISO 2306 / common practice), countersunk
head (ISO 10642, M2/M2.5 from ISO 14581 since 10642 starts at M3), button head (ISO 7380-1, M2/M2.5 vendor values),
socket cap (ISO 4762), hex nut (ISO 4032), thin nut (ISO 4035) and heat-set inserts (common "short" brass inserts for
FDM, e.g. Ruthex RX-M3x5.7: bore = recommended hole diameter, not the knurl OD).

Head dimensions are the nominal (maximum) values: a hole cut to them always clears a real head.

A robot's screws are a list of `ScrewRow`: one row cuts its hole in every part it crosses (`drill`) and writes the
spec's fastener record (`spec_records`), so the two cannot disagree. A robot only writes the rows and, where its holes
differ, passes `drill` its own cutter.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field

# d: (clear_close, clear_normal, clear_loose)  ISO 273 fine / medium / coarse
CLEARANCE = {
    1.6: (1.7, 1.8, 2.0), 2.0: (2.2, 2.4, 2.6), 2.5: (2.7, 2.9, 3.1), 3.0: (3.2, 3.4, 3.6),
    4.0: (4.3, 4.5, 4.8), 5.0: (5.3, 5.5, 5.8), 6.0: (6.4, 6.6, 7.0),
}
TAP_DRILL = {1.6: 1.25, 2.0: 1.6, 2.5: 2.05, 3.0: 2.5, 4.0: 3.3, 5.0: 4.2, 6.0: 5.0}
# countersunk 90 deg: (dk theoretical max, k)
CSK = {1.6: (3.0, 0.96), 2.0: (3.8, 1.2), 2.5: (4.7, 1.5), 3.0: (6.0, 1.86), 4.0: (8.96, 2.48), 5.0: (11.2, 3.1),
       6.0: (13.44, 3.72)}
CSK_STD = {d: ("ISO 14581" if d < 3 else "DIN 7991" if d == 3 else "ISO 10642") for d in CSK}   # M3: DIN 7991 (dk 6.0), the head the Revron STEP drills 6.2 for
# button head (dk, k)
BUTTON = {2.0: (3.5, 1.3), 2.5: (4.7, 1.5), 3.0: (5.7, 1.65), 4.0: (7.6, 2.2), 5.0: (9.5, 2.75), 6.0: (10.5, 3.3)}
# socket head cap (dk, k)
CAP = {1.6: (3.0, 1.6), 2.0: (3.8, 2.0), 2.5: (4.5, 2.5), 3.0: (5.5, 3.0), 4.0: (7.0, 4.0), 5.0: (8.5, 5.0),
       6.0: (10.0, 6.0)}
# slotted cheese head (dk, k), ISO 1207
CHEESE = {1.6: (3.0, 1.1), 2.0: (3.8, 1.4), 2.5: (4.5, 1.8), 3.0: (5.5, 2.0), 4.0: (7.0, 2.6), 5.0: (8.5, 3.3), 6.0: (10.0, 3.9)}
# nuts: across flats s, height m
HEX_NUT = {1.6: (3.2, 1.3), 2.0: (4.0, 1.6), 2.5: (5.0, 2.0), 3.0: (5.5, 2.4), 4.0: (7.0, 3.2), 5.0: (8.0, 4.7),
           6.0: (10.0, 5.2)}
THIN_NUT = {2.0: (4.0, 1.2), 2.5: (5.0, 1.6), 3.0: (5.5, 1.8), 4.0: (7.0, 2.2), 5.0: (8.0, 2.7), 6.0: (10.0, 3.2)}
# heat-set insert: (hole diameter, insert length)
INSERT = {2.0: (3.2, 4.0), 2.5: (3.6, 5.7), 3.0: (4.0, 5.7), 4.0: (5.6, 8.1), 5.0: (6.4, 9.5)}

HEADS = {"csk": (CSK, "ISO 10642"), "button": (BUTTON, "ISO 7380-1"), "cap": (CAP, "ISO 4762"), "cheese": (CHEESE, "ISO 1207")}
NUTS = {"hex": (HEX_NUT, "ISO 4032"), "thin": (THIN_NUT, "ISO 4035")}
# spec `head` value (robot.world.fastener_shape) for each head style
SPEC_HEAD = {"csk": "countersunk", "button": "button", "cap": None, "cheese": "cheese"}
# `head` values with a solid of their own in robot.world.fastener_shape; any other one is drawn as the socket cap
SHAPED = ("countersunk", "button", "cheese")


@dataclass(frozen=True)
class Screw:
    d: float
    length: float

    @property
    def designation(self) -> str:
        return f"M{_n(self.d)}x{_n(self.length)}"


def _n(x: float) -> str:
    return f"{x:g}"


def parse(designation: str) -> Screw:
    """'M2x6' / 'm2.5 x 10' -> Screw(2.0, 6.0). Raises ValueError for anything else or a size not in the tables."""
    m = re.fullmatch(r"\s*[Mm]?\s*([0-9.]+)\s*[xX]\s*([0-9.]+)\s*", str(designation or ""))
    if not m:
        raise ValueError(f"fastener designation `{designation}` is not like M2x6")
    s = Screw(float(m.group(1)), float(m.group(2)))
    if s.d not in CLEARANCE:
        raise ValueError(f"M{_n(s.d)} is not in the fastener catalog (have M{', M'.join(_n(k) for k in CLEARANCE)})")
    return s


def _get(table, d, what):
    if d not in table:
        raise ValueError(f"no {what} data for M{_n(d)}")
    return table[d]


def clearance(d: float, fit: str = "normal") -> float:
    return _get(CLEARANCE, d, "clearance")[{"close": 0, "normal": 1, "loose": 2}[fit]]


def tap_drill(d: float) -> float:
    return _get(TAP_DRILL, d, "tap drill")


def head(d: float, style: str) -> tuple[float, float]:
    """(head diameter dk, head height k) for style csk | button | cap."""
    if style not in HEADS:
        raise ValueError(f"head must be one of {sorted(HEADS)}, not `{style}`")
    return _get(HEADS[style][0], d, f"{style} head")


def head_standard(d: float, style: str) -> str:
    return CSK_STD.get(d, "ISO 10642") if style == "csk" else HEADS[style][1]


def nut(d: float, style: str = "hex") -> tuple[float, float]:
    """(across flats s, height m) for style hex | thin."""
    if style not in NUTS:
        raise ValueError(f"nut must be one of {sorted(NUTS)}, not `{style}`")
    return _get(NUTS[style][0], d, f"{style} nut")


def insert(d: float) -> tuple[float, float]:
    """(hole diameter, length) of a heat-set insert."""
    return _get(INSERT, d, "heat-set insert")


# hex socket drive: key size s (across flats) and nominal socket depth t, per head style.
# cap ISO 4762, button ISO 7380-1 (M2/M2.5 vendor), countersunk ISO 10642 (M1.6-M2.5 hex variants of ISO 14581 sizes).
DRIVE_KEY = {
    "cap": {1.6: (1.5, 0.7), 2.0: (1.5, 1.0), 2.5: (2.0, 1.1), 3.0: (2.5, 1.3), 4.0: (3.0, 2.0), 5.0: (4.0, 2.5), 6.0: (5.0, 3.0)},
    "button": {2.0: (1.3, 0.7), 2.5: (1.5, 0.9), 3.0: (2.0, 1.04), 4.0: (2.5, 1.3), 5.0: (3.0, 1.56), 6.0: (4.0, 2.08)},
    "csk": {1.6: (0.9, 0.55), 2.0: (1.3, 0.7), 2.5: (1.5, 0.85), 3.0: (2.0, 1.9), 4.0: (2.5, 1.5), 5.0: (3.0, 1.9), 6.0: (4.0, 2.2)},
    # not a hex: width and depth of the straight slot, ISO 1207
    "cheese": {1.6: (0.4, 0.45), 2.0: (0.5, 0.6), 2.5: (0.6, 0.7), 3.0: (0.8, 0.85), 4.0: (1.2, 1.1), 5.0: (1.2, 1.3), 6.0: (1.6, 1.6)},
}
# robot.world.fastener_shape `head` value -> DRIVE_KEY style
WORLD_HEAD = {"countersunk": "csk", "button": "button", "cheese": "cheese", None: "cap", "cap": "cap", "socket": "cap"}


def drive_key(d: float, style: str) -> tuple[float, float]:
    """(hex key size across flats, socket depth) of the hex socket in a csk | button | cap head. Off-table diameters
    take the nearest smaller tabled size (never a key that would not fit the head)."""
    style = WORLD_HEAD.get(style, style)
    if style not in DRIVE_KEY:
        raise ValueError(f"drive style must be one of {sorted(DRIVE_KEY)}, not `{style}`")
    t = DRIVE_KEY[style]
    if d in t:
        return t[d]
    lower = [k for k in t if k <= d + 1e-9]
    return t[max(lower) if lower else min(t)]


# ---------------------------------------------------------------------------- screw rows

@dataclass(frozen=True)
class ScrewRow:
    """One screw, world or part frame. `at` is where the head bears, or the part surface above it when the head sits
    in a counterbore given as `opts["cbore"]`; with `sunk`, `at` is the bearing face and the surface is `sunk` above it."""

    id: str
    size: str               # designation, "M2x8"
    at: tuple
    axis: tuple             # head -> tip
    through: tuple          # ids of the clamped parts, head side first
    into: str               # id of the part, nut or insert that takes the thread
    grip: float             # `at` -> joint face of the threaded part
    thread: str = "tapped"  # robot.cad.holes `into`: through | tapped | insert | nut
    head: str = "button"
    tool: str = ""          # default: the hex key of this size and head
    reason: str = ""
    before: tuple = ()      # parts fitted after this screw is driven (spec `access_before`)
    sunk: float = 0.0
    opts: Mapping = field(default_factory=dict)   # more robot.cad.holes arguments: cbore, csk_clear, fit, nut ...
    extra: Mapping = field(default_factory=dict)  # more spec keys: lock, rotates_with, grade ...

    @property
    def diameter(self) -> float:
        return parse(self.size).d

    @property
    def length(self) -> float:
        return parse(self.size).length

    @property
    def key(self) -> str:
        return self.tool or f"hex{_n(drive_key(self.diameter, self.head)[0])}"

    def point(self, depth: float) -> tuple:
        """The point `depth` along the screw from `at`."""
        return tuple(a + depth * d for a, d in zip(self.at, self.axis))

    def _head_frame(self) -> tuple[tuple, dict]:
        return (self.point(-self.sunk), {**self.opts, "cbore": self.sunk}) if self.sunk else (tuple(self.at), dict(self.opts))

    def cutter(self, lap: float = 0.0):
        """The whole hole; `lap` ends the clearance hole that far short of the joint, so no sliver step is left there."""
        from .holes import hole_tool

        at, opts = self._head_frame()
        return hole_tool(at, self.axis, self.size, self.head, self.thread, grip=self.grip - lap, **opts)[0]

    def head_cutter(self, grip: float | None = None):
        """Head recess and clearance hole only, `grip` deep (default: through everything)."""
        from .holes import hole_tool

        at, opts = self._head_frame()
        return hole_tool(at, self.axis, self.size, self.head, "through", side="head", grip=grip, **opts)[0]

    def thread_cutter(self, start: float | None = None, engage: float | None = None):
        """The threaded side only, from `start` along the screw (default: the joint face) and `engage` deep (default:
        to the screw's tip)."""
        from .holes import hole_tool

        start = self.grip if start is None else start
        if engage is None:
            engage = self.opts.get("cbore", 0.0) + self.length - start
        return hole_tool(self.point(start), self.axis, self.size, self.head, self.thread, side="thread", engage=engage)[0]

    def record(self, grip: float | None = None):
        """robot.cad.holes.FastenerRecord of this screw, without building any solid."""
        from .holes import hole_plan

        at, opts = self._head_frame()
        return hole_plan(at, self.axis, self.size, self.head, self.thread, grip=self.grip if grip is None else grip, **opts)[1]

    def insert_centre(self, length: float | None = None) -> tuple:
        """Middle of the heat-set insert (catalog `length` by default), its rim flush with the joint face."""
        return self.point(self.grip + (insert(self.diameter)[1] if length is None else length) / 2)

    def to_spec(self, record=None, **more) -> dict:
        """The spec's `fasteners[]` entry. `record` replaces `self.record()`, `more` adds to or replaces keys."""
        keys = {"through": list(self.through), "threads_into": self.into, "tool": self.key, "removable": True}
        if self.reason:
            keys["reason"] = self.reason
        if self.before:
            keys["access_before"] = list(self.before)
        return (record or self.record()).to_spec(self.id, **{**keys, **self.extra, **more})


def drill(solid, part: str, rows: Iterable[ScrewRow], hosted=(), passing: Callable = ScrewRow.cutter,
          threaded: Callable = ScrewRow.thread_cutter, hosting: Callable = ScrewRow.cutter):
    """Cut every hole `rows` ask for in `part`. `passing`, `threaded` and `hosting` turn a row into the cutter for a part
    the screw passes, one that takes its thread, and one that holds its insert (`hosted`: ids of the part's inserts)."""
    for s in rows:
        cutter = passing if part in s.through else threaded if part == s.into else hosting if s.into in hosted else None
        if cutter is not None:
            solid = solid - cutter(s)
    return solid


def spec_records(rows: Iterable[ScrewRow]) -> list[dict]:
    return [s.to_spec() for s in rows]


def bolt_circle(radius: float, n: int, phase: float = 0.0, centre=(0.0, 0.0)) -> list[tuple[float, float]]:
    """`n` hole centres evenly round `centre`, the first at `phase` degrees."""
    turns = [math.radians(phase + 360 * i / n) for i in range(n)]
    return [(centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a)) for a in turns]
