"""The printed box itself: floor, walls and rounded rooms, the screw posts left standing in them, and the lid."""

from __future__ import annotations

import math
from dataclasses import dataclass

import build123d as bd

from robot.cad.parts_lib import extrude_z, rect
from robot.cad.bay import Box3, Face
from robot.cad.rounding import round_notches
from robot.shapes import box, prism_x

from .plan import SAME, Plan, inset_ring

OPEN = 1.0              # mm a cutter passes the face that it opens
MIN_GAP = 1.6           # mm: a narrower gap between a post and a wall is filled (it would print badly and clog)
MIN_ROOM = 20.0         # mm2: a smaller pocket stays solid
SHRUNK = 0.05           # mm: a body that has lost more of its size than this to a fillet has lost a wall


class FilletLost(ValueError):
    """The kernel called a fillet a success, but it took a wall or a corner of the part with it."""


def unshrunk(before, after, what: str, spare=SHRUNK, axes="XYZ"):
    """`after`, if it is as large as `before`, but for `spare`: a fillet that fails without a word leaves a lower or a narrower body."""
    a, b = before.bounding_box(), after.bounding_box()
    lost = {f"{sign}{name}": d for name in axes for sign, d in (("-", getattr(b.min, name) - getattr(a.min, name)), ("+", getattr(a.max, name) - getattr(b.max, name)))
            if d > spare}
    if lost:
        raise FilletLost(f"{what} took a piece of the part: " + ", ".join(f"{d:.2f} mm at {side.lower()}" for side, d in lost.items()))
    return after


@dataclass(frozen=True)
class Post:
    """Screw post from the floor to the lid. Where a wall is close, the post runs into it; `square` posts have flat sides, and
    their free corners the radius `corner_r`. A post whose middle lies outside the plan stands beside the tub, from its
    underside to its top, and runs into the wall it is close to."""

    x: float
    y: float
    r: float
    square: bool = False
    min_gap: float = MIN_GAP
    corner_r: float = 0.0

    def outside(self, plan: Plan) -> bool:
        return not plan.holds(self.x, self.y)

    def spans(self, plan: Plan, wall: float) -> tuple:
        """(x0, x1, y0, y1) of the post, out to the outline on the sides where it touches a wall, and on to a corner of the
        room that is hardly past it, so that no small step is left there."""
        if self.outside(plan):
            return self._beside(plan, wall)
        out, walls = [], 0
        for axis, c in ((0, self.x), (1, self.y)):
            for sign in (-1, 1):
                d = plan.reach(self.x, self.y, axis, sign)
                touches = d - wall - self.r < self.min_gap
                walls += touches
                out.append(c + sign * (d if touches else self.r))
        x0, x1, y0, y1 = out
        if not walls:
            return x0, x1, y0, y1
        g = self.min_gap
        near = [(x, y) for x, y, _ in plan.corners(wall) if x0 - g < x < x1 + g and y0 - g < y < y1 + g]
        xs, ys = zip((x0, y0), (x1, y1), *near)
        return min(xs), max(xs), min(ys), max(ys)

    def _beside(self, plan: Plan, wall: float) -> tuple:
        """Spans of a post outside the plan: on the sides where the tub is close it goes through to the wall's inside."""
        ways = [(c, sign, plan.gap_to(self.x, self.y, axis, sign)) for axis, c in ((0, self.x), (1, self.y)) for sign in (-1, 1)]
        if all(d - self.r >= self.min_gap for _, _, d in ways):
            raise ValueError(f"the post at ({self.x:g}, {self.y:g}) stands outside the plan and touches no wall")
        return tuple(c + sign * (d + wall if d - self.r < self.min_gap else self.r) for c, sign, d in ways)

    def sketch(self, plan: Plan, wall: float):
        spans = self.spans(plan, wall)
        free = (self.x - self.r, self.x + self.r, self.y - self.r, self.y + self.r)
        if self.square or spans != free:
            s = rect(*spans)
            alone = [v for v in s.vertices() if any(abs(v.X - x) < SAME for x in free[:2]) and any(abs(v.Y - y) < SAME for y in free[2:])]
            return bd.fillet(alone, self.corner_r) if self.corner_r and alone else s
        return bd.Pos(self.x, self.y) * bd.Circle(self.r)


@dataclass(frozen=True)
class Bracket:
    """Screw block on the right wall that hangs from the tub's rim and leaves the floor under it free; mirrored.
    `spans` are (x0, x1, y0, y1), `lean` names the wall ("+x", "-y", ...) that a 45 degree underside runs down to, so that
    it prints without support; without it the block is flat below."""

    spans: tuple
    bottom: float
    lean: str = ""
    outside: bool = False   # it hangs on the outside of the wall

    @classmethod
    def at_wall(cls, plan: Plan, wall: float, x: float, y: float, r: float, bottom: float, lean="") -> Bracket:
        """Round a screw at (x, y), out to the walls it is close to, from inside the tub or from outside."""
        post = Post(x, y, r, square=True)
        return cls(post.spans(plan, wall), bottom, lean, post.outside(plan))

    def body(self, top: float) -> Box3:
        x0, x1, y0, y1 = self.spans
        return Box3((x0, y0, self.bottom), (x1, y1, top))

    def solid(self, top: float):
        b = self.body(top)
        if not self.lean:
            return b.solid()
        wall = Face.parse(self.lean)
        deep = b.size[wall.axis]
        far, near = b.coord(wall.opposite), b.coord(wall)
        low = b.with_coord(Face(2, 1), self.bottom).with_coord(Face(2, -1), self.bottom - deep)
        side = 1 - wall.axis
        flat = [(far, self.bottom), (near, self.bottom), (near, self.bottom - deep)]
        points = [bd.Vector(*((c, low.lo[1]) if wall.axis == 0 else (low.lo[0], c)), z) for c, z in flat]
        wedge = bd.Solid.extrude(bd.Face(bd.Wire.make_polygon(points, close=True)), bd.Vector(*(b.size[side] * (a == side) for a in range(3))))
        return b.solid() + wedge


@dataclass(frozen=True)
class Side:
    """A tub that is no plain box from the side. `outline`: its (y, z) corners, counter-clockwise from the lower rear one.
    Up to y = `open_to` the rooms are open at the top; ahead of it a roof one wall thick follows the outline, and no room
    is higher than `ceiling`, so that a step in the roof stays solid."""

    outline: tuple
    open_to: float
    ceiling: float

    def prism(self, half: float, inset=0.0):
        return prism_x([p for p, _ in inset_ring(list(self.outline), inset)], -half, half)


@dataclass(frozen=True)
class Shell:
    """Tub without fittings. Heights are absolute; `keep` are rectangles (x0, x1, y0, y1) that stay solid beside the posts."""

    plan: Plan
    wall: float
    bottom: float           # underside
    floor: float            # top of the floor; at or below `bottom` the shell is a frame, open below, for a floor plate that is screwed on
    top: float              # top of the walls
    posts: tuple = ()
    keep: tuple = ()
    corner_r: float = 1.0   # upright inside corners of the rooms; 0 leaves them to a robot that rounds the finished tub
    notch_r: float = 1.0    # inside corners where a post meets a wall
    floor_r: float = 0.0    # between the floor and the walls
    side: Side | None = None

    @property
    def _reach(self) -> float:
        """Half width that takes in the whole plan."""
        return max(x for x, _, _ in self.plan.half) + OPEN

    def block(self):
        b = extrude_z(self.plan.sketch(), self.bottom, self.top)
        return b & self.side.prism(self._reach) if self.side else b

    def beside(self) -> list:
        """The posts that stand outside the plan, from the underside to the top of the walls."""
        return [extrude_z(p.sketch(self.plan, self.wall), self.bottom, self.top) for p in self.posts if p.outside(self.plan)]

    def rooms(self):
        s = self.plan.sketch(self.wall)
        for post in (p for p in self.posts if not p.outside(self.plan)):
            s = s - post.sketch(self.plan, self.wall)
        for spans in self.keep:
            s = s - rect(*spans)
        s = bd.Sketch() + [f for f in s.faces() if f.area > MIN_ROOM]
        s = round_notches(s, self.corner_r, notch=False) if self.corner_r else s
        return round_notches(s, self.notch_r) if self.notch_r else s

    def hollows(self, top: float) -> list:
        """One cutter per room, from the floor up to `top`."""
        out = [extrude_z(face, self.floor, top) for face in self.rooms().faces()]
        if self.side:
            half, ys = self._reach, [y for _, y, _ in self.plan.half]
            under = self.side.prism(half, self.wall) & box(-half, half, min(ys), max(ys), self.floor, self.side.ceiling)
            under = under + box(-half, half, min(ys), self.side.open_to, self.floor, top)
            out = [c & under for c in out]
        if self.floor_r:
            out = [unshrunk(c, c.fillet(self.floor_r, c.edges().group_by(bd.Axis.Z)[0]), "the fillet along the floor") for c in out]
        return out

    def within(self, solid):
        """What of `solid` lies inside the outline and above the underside."""
        z1 = max(solid.bounding_box().max.Z, self.top) + OPEN
        inside = solid & extrude_z(self.plan.sketch(), self.bottom, z1)
        return inside & self.side.prism(self._reach) if self.side else inside


@dataclass(frozen=True)
class Lid:
    """Plate on the tub. One that lies below the tub's top edge sinks between its walls. With `tilt` it slopes, up towards +Y by
    that many degrees: `bottom` is then its underside at y = `pivot`, `top` - `bottom` its thickness, and the tub's walls end
    at its underside, or `rim` above it."""

    plan: Plan
    bottom: float
    top: float
    play: float = 0.0       # gap to the walls it sinks between
    seat_r: float = 0.0     # inside corner radius of a sunk lid's seat along its left and right edge
    relief: tuple | float = ()      # under those edges of the plate, to clear the round corner: (in, up) of a bevel, or a radius
    all_round: bool = False         # seat_r and relief also along the front and the rear edge
    tilt: float = 0.0
    pivot: float = 0.0
    rim: float = 0.0

    @property
    def root(self) -> float:
        """Height that ribs under the lid run up to, inside the plate."""
        return (self.bottom + self.top) / 2

    # ------------------------------------------------------------------------------------------------ heights of a sloped lid
    @property
    def _slope(self) -> float:
        return math.tan(math.radians(self.tilt))

    def _rise(self, up: float) -> float:
        """Height above the underside of what lies `up` above it, square to the plate."""
        return up / math.cos(math.radians(self.tilt))

    def under(self, y0: float, y1: float) -> tuple[float, float]:
        """(lowest, highest) underside between two y."""
        if not self.tilt:
            return self.bottom, self.bottom
        return tuple(sorted(self.bottom + (y - self.pivot) * self._slope for y in (y0, y1)))

    def root_over(self, y0: float, y1: float) -> float:
        """Height that a rib between two y has to reach to be one with the plate; `Chassis.lid` trims it to a slope."""
        return self.under(y0, y1)[1] + self._rise(self.top - self.bottom) / 2 if self.tilt else self.root

    @property
    def peak(self) -> float:
        """Highest point of the plate."""
        y = [y for _, y, _ in self.plan.half]
        return self.under(min(y), max(y))[1] + self._rise(self.top - self.bottom) if self.tilt else self.top

    def sunk(self, top: float) -> bool:
        """True when the walls, up to `top`, stand up beside the plate."""
        return self.rim > 0 if self.tilt else self.bottom < top

    def _slab(self, low: float, high: float):
        """All between two heights over the underside, square to the plate."""
        size = 2 * (max(abs(c) for corner in self.plan.half for c in corner[:2]) + abs(self.pivot) + max(abs(low), abs(high)) + OPEN)
        flat = bd.Pos(0, 0, low) * bd.Box(2 * size, 2 * size, high - low, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        return bd.Pos(0, self.pivot, self.bottom) * bd.Rot(self.tilt, 0, 0) * flat

    def _deep(self) -> float:
        """More than anything under or over a sloped plate reaches."""
        low, high = self.under(*(f(y for _, y, _ in self.plan.half) for f in (min, max)))
        return high - low + abs(self.bottom) + self.peak + OPEN

    def walls_end(self, block):
        """The outside of the tub cut off under a sloped lid, or at its rim."""
        return block & self._slab(-self._deep(), self.rim)

    def ribs_end(self, rib):
        """A rib cut off inside a sloped plate."""
        return rib & self._slab(-self._deep(), (self.top - self.bottom) / 2)

    # ------------------------------------------------------------------------------------------------ solids
    def _rim(self, solid):
        """(underside, its edges that get a radius or a bevel)."""
        down, along = bd.Vector(0, 0, -1).rotate(bd.Axis.X, self.tilt), bd.Vector(0, 1, 0).rotate(bd.Axis.X, self.tilt)
        under = max(solid.faces(), key=lambda f: bd.Vector(f.center()).dot(down))
        return under, under.edges() if self.all_round else under.edges().filter_by(bd.Axis((0, 0, 0), along))

    def _round(self, solid, r: float, what: str):
        """The edges round the underside filleted; a sloped plate may lose its lowest corner to that."""
        return unshrunk(solid, bd.fillet(self._rim(solid)[1], r), what, max(r, SHRUNK) if self.tilt else SHRUNK)

    def plate(self):
        if self.tilt:
            low, high = self.under(*(f(y for _, y, _ in self.plan.half) for f in (min, max)))
            plate = extrude_z(self.plan.sketch(self.play), low - OPEN, self.peak + OPEN) & self._slab(0, self.top - self.bottom)
        else:
            plate = extrude_z(self.plan.sketch(self.play), self.bottom, self.top)
        if not self.relief:
            return plate
        if isinstance(self.relief, (int, float)):
            return self._round(plate, self.relief, "the lid's rounded edge")
        under, edges = self._rim(plate)
        return bd.chamfer(edges, *self.relief, reference=under)

    def recess(self, top: float):
        """Cutter for a sunk lid's seat."""
        if self.tilt:
            deep = self._deep()
            seat = extrude_z(self.plan.sketch(), self.bottom - deep, self.bottom + deep) & self._slab(0, self.rim + OPEN)
        else:
            seat = extrude_z(self.plan.sketch(), self.bottom, top + OPEN)
        return self._round(seat, self.seat_r, "the round foot of the lid's seat") if self.seat_r else seat
