"""Part builders shared by the robots: solids given by their limits, extruded profiles, mirror pairs, and small parts.

WHY: every robot had its own copy of the same box, rod, profile, tyre, wheel, insert bore and fence. A fix or a new
option had to be made dozens of times. A robot now keeps its master numbers in params.py and passes them here.

Coordinates are the robots' own: X right, Y forward, Z up. Limits may be given in either order.

  span, rod_x, rod_y, rod_z                 box and cylinders from their limits
  rod_along, x_rod                          cylinder from a point along a direction
  side_profile, front_profile, plan_profile (y, z), (x, z) and (x, y) outlines extruded between two limits
  extrude_z, rect, hull_yz                  sketches
  mirrored, both, on_side, mirror_of        the left / right pair
  one, single, total                        exactly one solid out; the union of many
  polar, polar_at, catalog_size             numbers for params modules
  Tyre, DShaftWheel, BlindBore, Fence, SwitchSeat    parts given by a few master numbers and `.build()` or `.at()`
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import build123d as bd

BASE = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
OVERRUN = 1.0           # mm a cutter reaches past the face that it opens
HULL_SEAM_DEG = 200.0   # turns each circle's seam vertex off the tangent points of a hull


class SolidCountError(AssertionError, ValueError):
    """A part came out as no solid or as several."""


# ------------------------------------------------------------------------------------------------ solids by limits
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    """Cylinder along X from x0 to x1."""
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_y(r, y0, y1, x=0.0, z=0.0):
    """Cylinder along Y from y0 to y1."""
    return bd.Pos(x, (y0 + y1) / 2, z) * bd.Rot(90, 0, 0) * bd.Cylinder(r, abs(y1 - y0))


def rod_z(r, z0, z1, x=0.0, y=0.0):
    """Cylinder along Z from z0 to z1."""
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, abs(z1 - z0))


def rod_along(at, direction, r, length, back=0.0):
    """Cylinder from `back` before the point `at`, running `length` past it along the unit vector `direction`."""
    d = bd.Vector(*direction)
    return bd.Plane(origin=bd.Vector(*at) - d * back, z_dir=d) * bd.Cylinder(r, length + back, align=BASE)


def x_rod(x0, x1, yz, r):
    """Cylinder along X round the point `yz`; the argument order of a pin: from, to, where, radius."""
    x0, x1 = sorted((x0, x1))
    return rod_along((x0, *yz), (1, 0, 0), r, x1 - x0)


# ------------------------------------------------------------------------------------------------ extruded profiles
def side_profile(points, x0, x1):
    """Closed (y, z) outline extruded from x0 to x1."""
    x0, x1 = sorted((x0, x1))
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def front_profile(points, y0, y1):
    """Closed (x, z) outline extruded from y0 to y1."""
    y0, y1 = sorted((y0, y1))
    return bd.Pos(0, y1, 0) * bd.extrude(bd.Plane.XZ * bd.make_face(bd.Polyline(*points, close=True)), y1 - y0)


def plan_profile(points, z0, z1):
    """Closed (x, y) outline extruded from z0 to z1."""
    return extrude_z(bd.make_face(bd.Polyline(*points, close=True)), z0, z1)


def extrude_z(sketch, z0, z1):
    """An (x, y) sketch extruded from z0 to z1."""
    z0, z1 = sorted((z0, z1))
    return bd.Pos(0, 0, z0) * bd.extrude(sketch, z1 - z0, dir=(0, 0, 1))


def rect(x0, x1, y0, y1):
    """Rectangle sketch from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rectangle(abs(x1 - x0), abs(y1 - y0))


def hull_yz(circles, x0, x1):
    """Convex hull of (y, z, r) circles, extruded from x0 to x1: links, horns and lugs."""
    x0, x1 = sorted((x0, x1))
    sketch = bd.Sketch() + [bd.Pos(y, z) * bd.Rot(0, 0, HULL_SEAM_DEG) * bd.Circle(r) for y, z, r in circles]
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_hull(sketch.edges()), x1 - x0, dir=(1, 0, 0))


# ------------------------------------------------------------------------------------------------ left and right
def mirrored(shape):
    """The shape on the other side of the robot."""
    return bd.mirror(shape, bd.Plane.YZ)


def both(shape):
    """The shape and its mirror image in one."""
    return shape + mirrored(shape)


def on_side(shape, side):
    """A right-hand shape for side > 0, else its mirror image."""
    return shape if side > 0 else shape.mirror(bd.Plane.YZ)


def mirror_of(builder):
    """Builder of the mirror image of the one solid that `builder` makes."""
    return lambda: one(mirrored(builder()))


# ------------------------------------------------------------------------------------------------ solid counts
def single(shape):
    """The only solid of a shape, as built."""
    solids = shape.solids()
    if len(solids) != 1:
        raise SolidCountError(f"expected one solid, got {len(solids)}: {[(round(s.volume, 2), s.center()) for s in solids]}")
    return solids[0]


def one(shape):
    """The only solid of a shape, with coplanar faces merged."""
    return single(shape.clean())


def total(items):
    """Union of all items."""
    first, *rest = items
    for item in rest:
        first += item
    return first


# ------------------------------------------------------------------------------------------------ numbers
def polar(r, deg):
    """Point at radius r and angle deg."""
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a)


def polar_at(u, v, r, deg):
    """Point at radius r and angle deg round (u, v)."""
    du, dv = polar(r, deg)
    return u + du, v + dv


def catalog_size(part_id):
    """(x, y, z) size of a catalog part."""
    from robot import shapes
    from robot.catalog import find

    size = shapes.to_solid(find(part_id).shape).bounding_box().size
    return size.X, size.Y, size.Z


# ------------------------------------------------------------------------------------------------ parts
@dataclass(frozen=True)
class Tyre:
    """Tyre round the X axis, centred on X = 0.

    Plain by default. `ribs` cross ribs stand `rib_h` proud of the band and fill half of the circumference; with
    `rows=2` the two halves of the width have their ribs staggered. `edge_r` rounds the outer edges of a plain one."""

    radius: float
    width: float
    bore_r: float
    rib_h: float = 0.0
    ribs: int = 0
    rows: int = 1
    edge_r: float = 0.0

    @property
    def rib_w(self):
        return math.pi * self.radius / self.ribs

    def build(self):
        half = self.width / 2
        body = self._ribbed() if self.ribs else rod_x(self.radius, -half, half)
        if self.edge_r:
            body = body.solids()[0].fillet(self.edge_r, body.edges().filter_by(bd.GeomType.CIRCLE))
        return one(body - rod_x(self.bore_r, -half - OVERRUN, half + OVERRUN))

    def _ribbed(self):
        half, row_w = self.width / 2, self.width / self.rows
        envelope = rod_x(self.radius, -half, half)
        body = rod_x(self.radius - self.rib_h, -half, half)
        for row in range(self.rows):
            x1 = half - row * row_w
            rib = envelope & span(x1 - row_w, x1, -self.rib_w / 2, self.rib_w / 2, self.radius - 2 * self.rib_h, self.radius)
            for k in range(self.ribs):
                body += bd.Rot(360 * (k + row / self.rows) / self.ribs, 0, 0) * rib
        return body


@dataclass(frozen=True)
class DShaftWheel:
    """One-piece wheel on a D-shaft: round the X axis from X = 0 to `width`, the shaft's flat up (+Z).

    `shaft_fit` is added to the shaft's radius (negative presses). `flat` is how much the D is ground down. Optional ring
    of round `holes`, and `teeth` slots `tooth_gap` wide and `tooth_d` deep in the rim."""

    radius: float
    width: float
    shaft_d: float
    flat: float
    shaft_fit: float = 0.0
    holes: int = 0
    hole_r: float = 0.0
    hole_pcr: float = 0.0
    teeth: int = 0
    tooth_d: float = 0.0
    tooth_gap: float = 0.0

    def sketch(self):
        d = self.shaft_d
        face = bd.Circle(self.radius)
        if self.teeth:
            face -= bd.PolarLocations(self.radius, self.teeth) * bd.Rectangle(2 * self.tooth_d, self.tooth_gap)
        if self.holes:
            face -= bd.PolarLocations(self.hole_pcr, self.holes) * bd.Circle(self.hole_r)
        return face - (bd.Circle(d / 2 + self.shaft_fit) & bd.Pos(0, -self.flat) * bd.Rectangle(2 * d, d))

    def build(self):
        return bd.extrude(bd.Plane.YZ * self.sketch(), amount=self.width)


@dataclass(frozen=True)
class BlindBore:
    """Cutter for a blind hole, such as a heat-set insert's, with its end rounded by `end_r` so that it is no notch."""

    radius: float
    depth: float
    end_r: float
    lead: float = OVERRUN    # how far the cutter starts before the opening

    def at(self, point, direction):
        """The cutter that enters at `point` and runs along `direction`."""
        cutter = bd.Cylinder(self.radius, self.depth + self.lead, align=BASE)
        cutter = bd.fillet(cutter.edges().sort_by(bd.Axis.Z)[-1], self.end_r)
        return bd.Plane(origin=point, z_dir=direction) * bd.Pos(0, 0, -self.lead) * cutter


@dataclass(frozen=True)
class Fence:
    """Rectangular wall that keeps a component in place: `gap` round it, `wall` thick, sunk `root` into the floor."""

    gap: float
    wall: float
    root: float

    def at(self, x, y, floor_z, size_x, size_y, height):
        """The fence round a size_x by size_y component centred on (x, y)."""
        inner = size_x + 2 * self.gap, size_y + 2 * self.gap
        frame = bd.Rectangle(*(v + 2 * self.wall for v in inner)) - bd.Rectangle(*inner)
        return bd.extrude(bd.Pos(x, y, floor_z - self.root) * frame, amount=height + self.root)


@dataclass(frozen=True)
class SwitchSeat:
    """Raised pad for a slide switch, and the window through the floor for its slider and its legs.

    `slot` is the slider's (x, y) opening. `relief` is (length, margin) of the pocket at the +X end of the body."""

    length: float
    width: float
    slot: tuple
    relief: tuple
    lift: float
    root: float
    margin: float = OVERRUN    # pad beyond the switch body

    def at(self, x, y, floor_z, cut_from=0.0):
        """(pad to add, window to cut) for a switch at (x, y); the window starts at height `cut_from`."""
        half_l, half_w, top = self.length / 2, self.width / 2, floor_z + self.lift
        run, edge = self.relief
        (sx, sy), end = (v / 2 for v in self.slot), half_l + edge
        pad = span(-half_l - self.margin, half_l + self.margin, -half_w - self.margin, half_w + self.margin, floor_z - self.root, top)
        window = span(-sx, sx, -sy, sy, cut_from, top + OVERRUN)
        window += span(end - run, end, -half_w - edge, half_w + edge, cut_from, top + OVERRUN)
        here = bd.Pos(x, y, 0)
        return here * pad, here * window
