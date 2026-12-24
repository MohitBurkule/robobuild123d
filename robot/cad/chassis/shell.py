"""The printed box itself: floor, walls and rounded rooms, the screw posts left standing in them, and the lid."""

from __future__ import annotations

from dataclasses import dataclass

import build123d as bd

from robot.cad.parts_lib import extrude_z, rect
from robot.cad.bay import Box3, Face
from robot.cad.rounding import round_notches
from robot.shapes import box, prism_x

from .plan import Plan, inset_ring

OPEN = 1.0              # mm a cutter passes the face that it opens
MIN_GAP = 1.6           # mm: a narrower gap between a post and a wall is filled (it would print badly and clog)
MIN_ROOM = 20.0         # mm2: a smaller pocket stays solid


@dataclass(frozen=True)
class Post:
    """Screw post from the floor to the lid. Where a wall is close, the post runs into it; `square` posts have flat sides."""

    x: float
    y: float
    r: float
    square: bool = False
    min_gap: float = MIN_GAP

    def spans(self, plan: Plan, wall: float) -> tuple:
        """(x0, x1, y0, y1) of the post, out to the outline on the sides where it touches a wall, and on to a corner of the
        room that is hardly past it, so that no small step is left there."""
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

    def sketch(self, plan: Plan, wall: float):
        spans = self.spans(plan, wall)
        free = (self.x - self.r, self.x + self.r, self.y - self.r, self.y + self.r)
        if self.square or spans != free:
            return rect(*spans)
        return bd.Pos(self.x, self.y) * bd.Circle(self.r)


@dataclass(frozen=True)
class Bracket:
    """Screw block on the right wall that hangs from the tub's rim and leaves the floor under it free; mirrored.
    `spans` are (x0, x1, y0, y1), `lean` names the wall ("+x", "-y", ...) that a 45 degree underside runs down to, so that
    it prints without support; without it the block is flat below."""

    spans: tuple
    bottom: float
    lean: str = ""

    @classmethod
    def at_wall(cls, plan: Plan, wall: float, x: float, y: float, r: float, bottom: float, lean="") -> Bracket:
        """Round a screw at (x, y), out to the walls it is close to."""
        return cls(Post(x, y, r, square=True).spans(plan, wall), bottom, lean)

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

    def rooms(self):
        s = self.plan.sketch(self.wall)
        for post in self.posts:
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
            out = [c.fillet(self.floor_r, c.edges().group_by(bd.Axis.Z)[0]) for c in out]
        return out

    def within(self, solid):
        """What of `solid` lies inside the outline and above the underside."""
        z1 = max(solid.bounding_box().max.Z, self.top) + OPEN
        inside = solid & extrude_z(self.plan.sketch(), self.bottom, z1)
        return inside & self.side.prism(self._reach) if self.side else inside


@dataclass(frozen=True)
class Lid:
    """Flat plate on the tub. One that lies below the tub's top edge sinks between its walls."""

    plan: Plan
    bottom: float
    top: float
    play: float = 0.0       # gap to the walls it sinks between
    seat_r: float = 0.0     # inside corner radius of a sunk lid's seat along its left and right edge
    relief: tuple = ()      # (in, up) of a bevel under those edges of the plate that clears the round corner

    @property
    def root(self) -> float:
        """Height that ribs under the lid run up to, inside the plate."""
        return (self.bottom + self.top) / 2

    def plate(self):
        plate = extrude_z(self.plan.sketch(self.play), self.bottom, self.top)
        if not self.relief:
            return plate
        under = plate.faces().sort_by(bd.Axis.Z)[0]
        return bd.chamfer(under.edges().filter_by(bd.Axis.Y), *self.relief, reference=under)

    def recess(self, top: float):
        """Cutter for a sunk lid's seat."""
        seat = extrude_z(self.plan.sketch(), self.bottom, top + OPEN)
        return bd.fillet(seat.edges().filter_by(bd.Axis.Y).group_by(bd.Axis.Z)[0], self.seat_r) if self.seat_r else seat
