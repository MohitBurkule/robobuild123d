"""What stands on a tub's floor or hangs from its lid to hold the bought parts. Each fitting is a few numbers round a part's box,
and gives plain boxes (`Box3`), so that one can be tested against, and give way to, another part without the kernel."""

from __future__ import annotations

from dataclasses import dataclass, field

import build123d as bd

from robot.cad.bay import Box3, Face
from robot.shapes import box, one, rod_x

from .bought import FAR, Gearmotor, Servo
from .plan import SAME
from .shell import OPEN, Lid

TAB_ROOM = 0.3          # mm beside a solder tab
GROOVE_R = 1.05         # mm, round the end of a shaft's groove: no crack starts there
ROOT = 0.2              # mm a fitting is sunk into the floor, so that it is one print with it


def span(x0, x1, y0, y1, z0, z1) -> Box3:
    """Box from its limits, in either order."""
    return Box3(*zip(*(sorted(v) for v in ((x0, x1), (y0, y1), (z0, z1)))))


def give_way(boxes: list[Box3], parts: list[Box3], least: float) -> list[Box3]:
    """`boxes` with the room that each of `parts` needs, and the way up out of it, taken off. Of a box that a part cuts into,
    the thickest slab beside the part stays if it is at least `least` thick: what would be a sliver goes altogether."""
    for part in parts:
        kept = []
        for b in boxes:
            into = [min(bh, ph) - max(bl, pl) for bl, bh, pl, ph in zip(b.lo[:2], b.hi[:2], part.lo, part.hi)]
            if min(into) <= SAME or b.hi[2] <= part.lo[2]:
                kept.append(b)
                continue
            beside = [(part.lo[a] - b.lo[a], b.with_coord(Face(a, 1), part.lo[a])) for a in (0, 1)]
            beside += [(b.hi[a] - part.hi[a], b.with_coord(Face(a, -1), part.hi[a])) for a in (0, 1)]
            if part.lo[2] > b.lo[2]:
                kept.append(b.with_coord(Face(2, 1), part.lo[2]))
            thick, slab = max(beside, key=lambda t: t[0])
            if thick >= least:
                kept.append(slab)
        boxes = kept
    return boxes


def swept_up(body: Box3, top: float, gap=0.0, under=0.0):
    """The way out: the part's box with its clearance, open to `top`."""
    (x0, y0, z0), (x1, y1, _) = body.lo, body.hi
    return box(x0 - gap, x1 + gap, y0 - gap, y1 + gap, z0 - under, top)


@dataclass(frozen=True)
class Stop:
    """Post against one end (+1 or -1 along X, or along Y with `axis` 1) of a part, `half` wide each way, `up` high above
    the part's underside, `off` beside the part's middle."""

    end: int
    half: float
    t: float
    up: float
    play: float = 0.0
    off: float = 0.0
    axis: int = 0

    @classmethod
    def behind(cls, motor: Gearmotor, t: float, up: float, play: float) -> Stop:
        """Post behind a gearmotor's can, clear of its terminals: between its tabs, or behind the rear half if it has none."""
        if motor.back < motor.tail:
            return cls(-1, motor.tab_gap / 2 - TAB_ROOM, t, motor.height / 2 + up, play)
        return cls(-1, motor.width / 4, t, motor.height / 2 + up, play, -motor.width / 4)

    def block(self, body: Box3, floor: float) -> Box3:
        face = body.coord(Face(self.axis, self.end)) + self.end * self.play
        mid = body.center[1 - self.axis] + self.off
        along, across = (face, face + self.end * self.t), (mid - self.half, mid + self.half)
        x, y = (across, along) if self.axis else (along, across)
        return span(*x, *y, floor - ROOT, body.lo[2] + self.up)


class Bay:
    """What a fitting on the floor tells of its part. One whose part is more than a single box has its own of these."""

    def boxes(self) -> dict[str, Box3]:
        return {self.name: self.body}

    def ways(self, top: float) -> list:
        """Cutters for the way out."""
        return [swept_up(b, top) for b in self.boxes().values()]

    def cuts(self, bottom: float, floor: float) -> list:
        """What goes through the tub's outside."""
        return []


@dataclass(frozen=True)
class Cradle(Bay):
    """Ribs across a part: they carry it off the floor and their cheeks grip its long sides.

    `ribs` are (x0, x1) in the robot's frame. `cheek` 0 leaves plain pads. `grip` is the cheeks' height above the underside.
    `seat` is the width of the ribs under the part, for one whose cheeks have round feet; without it they run from cheek to cheek.
    `lifts` False: the part comes out tilted, and what the robot puts over its edge stays.
    `walls` (x0, x1) makes the cheeks one wall on each side over that length, whatever the ribs are."""

    name: str
    body: Box3
    ribs: tuple
    cheek: float = 0.0
    grip: float = 0.0
    gap: float = 0.0
    under: float = 0.0
    stops: tuple = ()
    seat: float | None = None
    lifts: bool = True
    walls: tuple | None = None

    def ways(self, top: float) -> list:
        return super().ways(top) if self.lifts else []

    def blocks(self, floor: float) -> list[Box3]:
        (_, y0, z0), (_, y1, _) = self.body.lo, self.body.hi
        near, far, root = self.gap, self.gap + self.cheek if self.cheek else 0.0, floor - ROOT
        over = far if self.seat is None else (self.seat - self.body.size[1]) / 2
        out = [span(a, b, y0 - over, y1 + over, root, z0 - self.under) for a, b in self.ribs]
        if self.cheek:
            out += [span(a, b, *side, root, z0 + self.grip) for a, b in ([self.walls] if self.walls else self.ribs)
                    for side in ((y0 - far, y0 - near), (y1 + near, y1 + far))]
        return out + [s.block(self.body, floor) for s in self.stops]


@dataclass(frozen=True)
class Rails(Bay):
    """Four low walls round a part that lies on the floor, open at the corners for its leads.
    `share`: how much of each side has a wall, or (of the sides across X, of those across Y); `skip` = faces without one, such as
    "+x". With `lap` the walls stand round the corners instead, that far along each side; "ring" closes them round the part.
    `lifts` False: the part goes in from beside, under a sloped roof, or from below, so nothing over it is cut away."""

    name: str
    body: Box3
    t: float
    up: float
    gap: float = 0.0
    share: float | tuple = 0.5
    lap: float | str = 0.0
    skip: tuple = ()
    lifts: bool = True

    def ways(self, top: float) -> list:
        return super().ways(top) if self.lifts else []

    def blocks(self, floor: float) -> list[Box3]:
        (x, y, _), (sx, sy, _) = self.body.center, self.body.size
        hx, hy = sx / 2 + self.gap, sy / 2 + self.gap
        if self.lap:
            z, ends = (floor - ROOT, floor + self.up), [(i, j) for i in (-1, 1) for j in (-1, 1)]
            lx, ly = (hx, hy) if self.lap == "ring" else (self.lap, self.lap)
            out = [span(x + i * hx, x + i * (hx + self.t), y + j * (hy - ly), y + j * (hy + self.t), *z) for i, j in ends]
            return out + [span(x + i * (hx - lx), x + i * (hx + self.t), y + j * hy, y + j * (hy + self.t), *z) for i, j in ends]
        kx, ky = self.share if isinstance(self.share, tuple) else (self.share, self.share)
        z, lx, ly = (floor - ROOT, floor + self.up), hx * ky, hy * kx
        out = {Face(0, s): span(x + s * hx, x + s * (hx + self.t), y - ly, y + ly, *z) for s in (-1, 1)}
        out |= {Face(1, s): span(x - lx, x + lx, y + s * hy, y + s * (hy + self.t), *z) for s in (-1, 1)}
        return [b for face, b in out.items() if face.name not in self.skip]


@dataclass(frozen=True)
class Strap(Bay):
    """A part that lies on the floor under a cable tie along X (or along Y with `axis` 1), which goes through two slots in the
    floor. `half` is half the tie's width, `t` its thickness with play, `out` how far beside the part it goes down; `at` moves
    it along the part."""

    name: str
    body: Box3
    half: float
    t: float
    out: float
    gap: float = 0.0
    stops: tuple = ()
    at: float = 0.0
    axis: int = 0

    def blocks(self, floor: float) -> list[Box3]:
        return [s.block(self.body, floor) for s in self.stops]

    def cuts(self, bottom: float, floor: float) -> list:
        a, z = self.axis, (bottom - OPEN, floor + OPEN)
        mid = self.body.center[1 - a] + self.at
        across, out = (mid - self.half, mid + self.half), []
        for s, edge in ((-1, self.body.lo[a] - self.out), (1, self.body.hi[a] + self.out)):
            along = (edge, edge + s * self.t)
            out.append(span(*(across + along if a else along + across), *z).solid())
        return out


@dataclass(frozen=True)
class Window(Bay):
    """A part held by the fitting `of` that slides out through a window in the side wall at `face` ("+x", "-x") instead of lifting
    out, so what stands over it may stay. The window is `side` wider at each end and `over` higher above and below."""

    of: Bay
    face: str
    side: float
    over: float

    @property
    def name(self) -> str:
        return self.of.name

    @property
    def gap(self) -> float:
        return self.of.gap

    def boxes(self) -> dict[str, Box3]:
        return self.of.boxes()

    def blocks(self, floor: float) -> list[Box3]:
        return self.of.blocks(floor)

    def ways(self, top: float) -> list:
        return []

    @property
    def way(self) -> Box3:
        """From the middle of the part out through the wall."""
        face, body = Face.parse(self.face), self.of.body
        (_, y0, z0), (_, y1, z1) = body.lo, body.hi
        out = body.with_coord(face.opposite, body.center[face.axis]).extended(face, FAR)
        return Box3((out.lo[0], y0 - self.side, z0 - self.over), (out.hi[0], y1 + self.side, z1 + self.over))

    def cuts(self, bottom: float, floor: float) -> list:
        return [self.way.solid(), *self.of.cuts(bottom, floor)]


@dataclass(frozen=True)
class ServoSeat(Bay):
    """A servo lying on its side: a post at each end with a slot that its ear drops into, and a sill under the ear.

    `t` = printed thickness before and behind the ear plate, `end` past its end (0 leaves the slot open there),
    `up` = height of the posts above the servo's underside, `under` = clearance there."""

    name: str
    servo: Servo
    at: tuple
    t: tuple
    up: float
    gap: float
    under: float
    end: float = 0.0

    @property
    def body(self) -> Box3:
        return self.boxes()[self.name]

    def boxes(self) -> dict[str, Box3]:
        return {self.name + part: b for part, b in self.servo.at(*self.at).items()}

    def blocks(self, floor: float) -> list[Box3]:
        body, *ears = self.boxes().values()
        along = self.servo.long
        across, (before, behind), sill, top = 1 - along, self.t, body.lo[2] - self.under, body.lo[2] + self.up
        if 2 in (along, across) or ears[0].size[across] > ears[0].size[2]:
            raise ValueError(f"{self.name}: a servo seat needs the ear plate upright, from ear to ear along x or y")
        out = []
        for ear, sign in zip(ears, (-1, 1)):
            root, tip = body.coord(Face(along, sign)) + sign * self.gap, ear.coord(Face(along, sign)) + sign * self.gap
            lo, hi = ear.lo[across] - self.gap, ear.hi[across] + self.gap
            for a, b, end, z in ((lo - before, lo, self.end, top), (hi, hi + behind, self.end, top), (lo, hi, self.end, sill)):
                out.append((a, b, root, tip + sign * end, z))
            if self.end:
                out.append((lo, hi, tip, tip + sign * self.end, top))
        flat = [((a, b, c, d) if across == 0 else (c, d, a, b), z) for a, b, c, d, z in out if z > floor]
        return [span(*sides, floor - ROOT, z) for sides, z in flat]

    def ways(self, top: float) -> list:
        return [swept_up(b, top, self.gap, self.under) for b in self.boxes().values()]


@dataclass(frozen=True)
class Placed:
    """Right-hand gearmotor across the robot, its shaft towards the side wall. `sides`: the right (1) and the left (-1) one;
    name one side only where the two motors do not sit opposite each other."""

    name: str
    motor: Gearmotor
    x: float                # the motor's own origin
    y: float
    z: float                # shaft axis
    sides: tuple = field(default=(1, -1), kw_only=True)

    @staticmethod
    def x_at_wall(motor: Gearmotor, outside: float, skin: float, slip: float) -> float:
        """Motor origin that leaves `skin` of wall and `slip` of play in front of the gearbox."""
        return outside - skin - slip - motor.face

    def _box(self, x0, x1) -> Box3:
        m = self.motor
        return Box3((self.x + x0, self.y - m.width / 2, self.z - m.height / 2), (self.x + x1, self.y + m.width / 2, self.z + m.height / 2))

    @property
    def body(self) -> Box3:
        """Gearbox and can."""
        return self._box(self.motor.tail, self.motor.face)

    @property
    def room(self) -> Box3:
        """Body and solder tabs."""
        return self._box(self.motor.back, self.motor.face)

    @property
    def short(self) -> float:
        """How much further apart the left and the right motor have to be, so that one can slide past its place."""
        return self.out - 2 * self.room.lo[0]


@dataclass(frozen=True)
class MotorSeat(Placed):
    """Saddles up to the motor's axis, and a slot in the side wall, so motor and shaft drop in."""

    ribs: tuple             # (x0, x1) of each saddle
    cheek: float
    gap: float              # printed pocket clearance, sideways
    slip: float = 0.0       # and underneath and at the ends
    stop: Stop | None = None
    slot_gap: float | None = None   # round the shaft's collar; default `gap`
    grip: float | None = None       # height of the cheeks above the underside; default up to the shaft axis
    under: float | None = None      # clearance underneath; default `slip`
    way: float | None = None        # room round the motor on its way out; default `gap` and `slip`. 0 for a tub whose
                                    # inside corners are rounded into that clearance
    out: float = 0.0                # with `rise`: how far the motor slides inwards before it can lift out,
    rise: float = 0.0               # and how high its shaft tip then rises in a groove, for a wall that stays closed over it
    seat: float | None = None       # width of the saddles under the motor, see `Cradle`
    walls: tuple | None = None      # (x0, x1) of one long cheek on each side instead of one at every saddle
    tab_half: float | None = None   # the solder tabs' way out ends this far from the shaft axis, so that the robot's own
                                    # stops may stand outside them; default the full width of the motor

    @property
    def slot_half(self) -> float:
        return self.motor.collar_r + (self.gap if self.slot_gap is None else self.slot_gap)

    @property
    def _under(self) -> float:
        return self.slip if self.under is None else self.under

    def blocks(self, floor: float) -> list[Box3]:
        grip = self.motor.height / 2 if self.grip is None else self.grip
        saddle = Cradle(self.name, self.body, self.ribs, self.cheek, grip, self.gap, self._under,
                        (self.stop,) if self.stop else (), seat=self.seat, walls=self.walls)
        return saddle.blocks(floor)

    def cuts(self, outside: float, top: float) -> list:
        """The way out for the motor and, through the wall, for its shaft."""
        m, h = self.motor, self.slot_half
        gap, slip, under = (self.gap, self.slip, self._under) if self.way is None else (self.way,) * 3
        (x0, y0, z0), (x1, y1, _) = self.body.lo, self.body.hi
        inner, outer = x1 - self.slip, outside + OPEN
        out = [box(x0 - slip, x1 + slip, y0 - gap, y1 + gap, z0 - under, top)]
        back = self.room.lo[0] - slip
        if m.tab_low is not None:                       # one tab over the other: a stop may stand under or beside them
            half = m.tab_t / 2 + gap
            out.append(box(back, x0, self.y - half, self.y + half, self.z + m.tab_low - gap, top))
        elif m.back < m.tail:                           # beside each other: a stop may stand between them, or under both
            low = self.z - m.tab_t / 2 - gap
            under_tabs = self.stop is not None and self.stop.axis == 0 and z0 + self.stop.up <= low
            beside = y1 + gap if self.tab_half is None else self.y + self.tab_half
            tabs = box(back, x0, self.y + m.tab_gap / 2 - min(gap, TAB_ROOM), beside, low if under_tabs else z0 - under, top)
            out += [tabs, tabs.mirror(bd.Plane.XZ.offset(-self.y))]
        bore = rod_x(h, inner, outer, self.y, self.z)
        if not self.rise:
            return [*out, bore, box(inner, outer, self.y - h, self.y + h, self.z, top)]
        end, up = self.x + m.tip - self.out + (h - m.collar_r), self.z + self.rise
        if end <= inner:                                # the tip is clear of the wall before it rises
            return [*out, bore]
        ends = [rod_x(h, inner, end, self.y, z) for z in (self.z, up)]
        groove = one(ends[0] + box(inner, end, self.y - h, self.y + h, self.z, up) + ends[1], "last")
        return [*out, bore, groove.fillet(GROOVE_R, groove.edges().group_by(bd.Axis.X)[-1])]


@dataclass(frozen=True)
class MotorFace(Placed):
    """Gearmotor bolted to the inside of the side wall by the taps in its gearbox face. It slides in from the middle of the
    robot, so the wall has holes and no slot. `hole` is the screws' clearance diameter, `sink` the diameter and depth of
    their 90 degree countersink on the outside."""

    gap: float              # round the shaft's collar
    hole: float
    sink: tuple
    out: float = 0.0        # how far it slides inwards before it can lift out

    def blocks(self, floor: float) -> list[Box3]:
        return []

    def cuts(self, outside: float, top: float) -> list:
        inner, outer, (d, deep) = self.body.hi[0] - OPEN, outside + OPEN, self.sink
        out = [rod_x(self.motor.collar_r + self.gap, inner, outer, self.y, self.z)]
        for dy, dz in self.motor.mounts:
            seat = bd.Plane(origin=(outside, self.y + dy, self.z + dz), z_dir=(-1, 0, 0))
            out.append(rod_x(self.hole / 2, inner, outer, self.y + dy, self.z + dz))
            out.append(seat * bd.Cone(d / 2, d / 2 - deep, deep, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)))
        return out


@dataclass(frozen=True)
class Clamp:
    """What the lid adds over a motor: a rib on its back if there is room, a finger behind the can between the solder tabs,
    and a tab that closes the shaft slot."""

    t: float                # finger; 0 leaves it out, for a motor that a `Stop` on the floor holds
    half: float             # half width of finger and rib
    reach: float = 0.0      # how far below the shaft axis the finger goes, as a share of the motor's height
    min_rib: float = 0.5    # mm: with less room than this over the motor, the lid itself holds it
    over: float | None = None       # room between the tab and the shaft's collar; default the seat's `gap`

    def blocks(self, seat: MotorSeat, lid: Lid, outside: float) -> list[Box3]:
        m, body, slip = seat.motor, seat.body, max(seat.slip, ROOT / 2)
        half = min(self.half, m.tab_gap / 2 - seat.gap) if self.t else self.half
        y0, y1, back = seat.y - half, seat.y + half, body.lo[0] - slip
        out = [span(back - self.t, back, y0, y1, seat.z - self.reach * m.height, lid.root)] if self.t else []
        if lid.bottom - body.hi[2] >= self.min_rib:
            out.append(span(back - self.t, max(b for _, b in seat.ribs), y0, y1, body.hi[2] + slip, lid.root))
        w = seat.slot_half - slip
        tab = span(body.hi[0] + 2 * slip, outside - slip, seat.y - w, seat.y + w, seat.z + m.collar_r + (seat.gap if self.over is None else self.over), lid.root)
        return [*out, tab]


@dataclass(frozen=True)
class Press:
    """Two lid ribs that hold a part down: `t` thick, `length` long, `spread` (share of its width) from its middle."""

    name: str
    body: Box3
    t: float
    length: float
    slip: float
    spread: float = 0.25

    def blocks(self, lid: Lid) -> list[Box3]:
        x, y, _ = self.body.center
        z, off = self.body.hi[2] + self.slip, self.spread * self.body.size[0]
        if z >= lid.bottom:
            return []
        return [span(x + s * off - self.t / 2, x + s * off + self.t / 2, y - self.length / 2, y + self.length / 2, z, lid.root) for s in (-1, 1)]
