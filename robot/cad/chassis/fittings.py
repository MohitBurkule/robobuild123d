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

    def lid_cuts(self, lid: Lid) -> list:
        """What goes through the lid."""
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
class RailSide:
    """What one wall of `Rails` has of its own, on the part's `face` ("+x", "-y"); what is None is as on the other sides.
    `at` moves the wall along the part, from the middle of its side."""

    face: str
    gap: float | None = None
    up: float | None = None
    t: float | None = None
    share: float | None = None
    at: float = 0.0


@dataclass(frozen=True)
class Rails(Bay):
    """Four low walls round a part that lies on the floor, open at the corners for its leads.
    `share`: how much of each side has a wall, or (of the sides across X, of those across Y); `skip` = faces without one, such as
    "+x". With `lap` the walls stand round the corners instead, that far along each side; "ring" closes them round the part.
    `lifts` False: the part goes in from beside, under a sloped roof, or from below, so nothing over it is cut away.
    `sides`: `RailSide`s, for a wall with a gap, a height, a thickness, a length or a place of its own."""

    name: str
    body: Box3
    t: float
    up: float
    gap: float = 0.0
    share: float | tuple = 0.5
    lap: float | str = 0.0
    skip: tuple = ()
    lifts: bool = True
    sides: tuple = ()

    def ways(self, top: float) -> list:
        return super().ways(top) if self.lifts else []

    def _own_sides(self, floor: float) -> list[Box3]:
        """The walls when some have numbers of their own."""
        own, out = {Face.parse(s.face): s for s in self.sides}, []
        plain = self.share if isinstance(self.share, tuple) else (self.share, self.share)
        pick = lambda face, name, value: value if getattr(own.get(face), name, None) is None else getattr(own[face], name)  # noqa: E731
        gap = {f: pick(f, "gap", self.gap) for f in (Face(a, s) for a in (0, 1) for s in (-1, 1))}
        for face in gap:
            if face.name in self.skip:
                continue
            along, t = 1 - face.axis, pick(face, "t", self.t)
            low, high = (self.body.coord(Face(along, s)) + s * gap[Face(along, s)] for s in (-1, 1))
            if self.lap:
                lap = high - low if self.lap == "ring" else self.lap
                run = [(low - pick(Face(along, -1), "t", self.t), low + lap), (high - lap, high + pick(Face(along, 1), "t", self.t))]
            else:
                mid, half = self.body.center[along] + pick(face, "at", 0.0), (high - low) / 2 * pick(face, "share", plain[face.axis])
                run = [(mid - half, mid + half)]
            wall = self.body.coord(face) + face.sign * gap[face]
            for ends in run:
                across = wall, wall + face.sign * t
                x, y = (across, ends) if face.axis == 0 else (ends, across)
                out.append(span(*x, *y, floor - ROOT, floor + pick(face, "up", self.up)))
        return out

    def blocks(self, floor: float) -> list[Box3]:
        if self.sides:
            return self._own_sides(floor)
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
class SwitchPosts(Bay):
    """Two posts carry the ends of a slide switch right under the lid and grip it up to its top; its tags hang free between them.
    `t` is their wall, `ledge` how far they reach under the switch. `slot` (x0, x1, y0, y1), from the middle of the switch, is
    the opening in the lid for its slider."""

    name: str
    body: Box3
    t: float
    gap: float
    ledge: float
    slot: tuple | None = None

    def blocks(self, floor: float) -> list[Box3]:
        turned = self.body.size[1] > self.body.size[0]
        swap = (lambda b: Box3((b.lo[1], b.lo[0], b.lo[2]), (b.hi[1], b.hi[0], b.hi[2]))) if turned else lambda b: b
        body = swap(self.body)
        (x0, y0, _), (x1, y1, _), up = body.lo, body.hi, body.size[2] + self.gap
        ends = tuple(Stop(s, (y1 - y0) / 2 + self.gap + self.t, self.t, up, self.gap) for s in (-1, 1))
        posts = Cradle(self.name, body, ((x0 - self.gap, x0 + self.ledge), (x1 - self.ledge, x1 + self.gap)), self.t, up, self.gap, stops=ends)
        return [swap(b) for b in posts.blocks(floor)]

    def lid_cuts(self, lid: Lid) -> list:
        if not self.slot:
            return []
        (x, y, _), (x0, x1, y0, y1) = self.body.center, self.slot
        return [span(x + x0, x + x1, y + y0, y + y1, lid.under(y + y0, y + y1)[0] - OPEN, lid.peak + OPEN).solid()]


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

    def lid_cuts(self, lid: Lid) -> list:
        return self.of.lid_cuts(lid)


@dataclass(frozen=True)
class ServoSeat(Bay):
    """A servo held by its ears. Lying on its side: a post at each end with a slot that its ear drops into, and a sill under the
    ear. Upright, its ear plate level: the ears rest on the posts, which run up round them if `up` is higher than that.

    `t` = printed thickness before and behind the ear plate, `end` past its end (0 leaves the slot open there),
    `up` = height of the posts above the servo's underside, `under` = clearance there, `hold` = the ends that get a post: the
    lower (-1) and the higher (1) coordinate."""

    name: str
    servo: Servo
    at: tuple
    t: tuple
    up: float
    gap: float
    under: float
    end: float = 0.0
    hold: tuple = (-1, 1)

    @property
    def body(self) -> Box3:
        return self.boxes()[self.name]

    def boxes(self) -> dict[str, Box3]:
        return {self.name + part: b for part, b in self.servo.at(*self.at).items()}

    def blocks(self, floor: float) -> list[Box3]:
        body, *ears = self.boxes().values()
        along = self.servo.long
        across, (before, behind), sill, top = 1 - along, self.t, body.lo[2] - self.under, body.lo[2] + self.up
        if along == 2:
            raise ValueError(f"{self.name}: a servo seat needs the ears beside the servo, along x or y; `ServoFrame` holds one that stands on end")
        if ears[0].size[across] > ears[0].size[2]:
            sill = ears[0].lo[2] - self.under
        out = []
        for ear, sign in ((e, s) for e, s in zip(ears, (-1, 1)) if s in self.hold):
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
class ServoFrame(Bay):
    """Window frame that a servo standing on end, one ear above the other, slides into along the way that its ear plate faces;
    both ears screw on to the frame's `face`, a coordinate on that axis, and the frame is `t` thick behind it. `legs` are the
    widths of the leg at the lower and at the higher coordinate, `root` how deep the legs are sunk into the floor."""

    name: str
    servo: Servo
    at: tuple
    face: float
    t: float
    legs: tuple
    gap: float
    root: float = ROOT

    @property
    def body(self) -> Box3:
        return self.boxes()[self.name]

    def boxes(self) -> dict[str, Box3]:
        return {self.name + part: b for part, b in self.servo.at(*self.at).items()}

    def ways(self, top: float) -> list:
        return []

    def blocks(self, floor: float) -> list[Box3]:
        body, _, ear = self.boxes().values()
        if self.servo.long != 2:
            raise ValueError(f"{self.name}: a servo frame needs one ear above the other")
        through = 0 if ear.size[0] < ear.size[1] else 1
        window, (low, high), back = body.grown(self.gap), self.legs, self.face - self.t if ear.center[through] > self.face else self.face + self.t
        (a, b), (z0, z1) = ((window.lo[i], window.hi[i]) for i in (1 - through, 2))
        foot, top = floor - self.root, ear.hi[2]
        out = []
        for c0, c1, low_z, high_z in ((a - low, a, foot, top), (b, b + high, foot, top), (a - low, b + high, foot, z0), (a - low, b + high, z1, top)):
            depth, wide = (back, self.face), (c0, c1)
            x, y = (depth, wide) if through == 0 else (wide, depth)
            out.append(span(*x, *y, low_z, high_z))
        return out


@dataclass(frozen=True)
class Placed:
    """Right-hand gearmotor across the robot, its shaft towards the side wall. `sides`: the right (1) and the left (-1) one;
    name one side only where the two motors do not sit opposite each other. `wall_x`: the outer face of the wall that the shaft
    passes, where that is a bulkhead further in (a wheel well, a gear tower) and not the side of the tub."""

    name: str
    motor: Gearmotor
    x: float                # the motor's own origin
    y: float
    z: float                # shaft axis
    sides: tuple = field(default=(1, -1), kw_only=True)
    wall_x: float | None = field(default=None, kw_only=True)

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

    @property
    def way_out(self) -> Box3 | None:
        """Where a motor passes that leaves through the front or the rear of the tub; None for one that lifts out."""
        return None


@dataclass(frozen=True)
class MotorSeat(Placed):
    """Saddles up to the motor's axis, and a slot in the side wall, so motor and shaft drop in. With `exit` "-y" or "+y" the motor
    slides out through the rear or the front instead, and what stands over it stays: the cheek on the other side is its stop,
    and what closes the way behind it is the robot's own."""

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
    exit: str = "+z"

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

    @property
    def way_out(self) -> Box3 | None:
        face = Face.parse(self.exit)
        if face.axis == 2 and face.sign > 0:
            return None
        if face.axis != 1:
            raise ValueError(f"{self.name}: a motor leaves its seat by +z, +y or -y, not by {self.exit}")
        gap, slip, under = (self.gap, self.slip, self._under) if self.way is None else (self.way,) * 3
        (x0, y0, z0), (x1, y1, z1) = self.room.lo, self.room.hi
        return Box3((x0 - slip, y0 - gap, z0 - under), (x1 + slip, y1 + gap, z1 + slip)).extended(face, FAR)

    def cuts(self, outside: float, top: float) -> list:
        """The way out for the motor and, through the wall, for its shaft."""
        m, h = self.motor, self.slot_half
        if way := self.way_out:
            face, x = Face.parse(self.exit), (self.body.hi[0] - self.slip, outside + OPEN)
            slot = span(*x, self.y, way.coord(face), self.z - h, self.z + h)
            return [way.solid(), rod_x(h, *x, self.y, self.z), slot.solid()]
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
    and a tab that closes the shaft slot. `bridge`: how far the tab's root reaches into a lid that is sunk between the walls;
    0 for one that covers them."""

    t: float                # finger; 0 leaves it out, for a motor that a `Stop` on the floor holds
    half: float             # half width of finger and rib
    reach: float = 0.0      # how far below the shaft axis the finger goes, as a share of the motor's height
    min_rib: float = 0.5    # mm: with less room than this over the motor, the lid itself holds it
    over: float | None = None       # room between the tab and the shaft's collar; default the seat's `gap`
    bridge: float = 0.0
    bridge_play: tuple | None = None    # of that root: (beside it in the slot, to the outside of the wall); default the seat's `slip`

    def blocks(self, seat: MotorSeat, lid: Lid, outside: float) -> list[Box3]:
        m, body, slip = seat.motor, seat.body, max(seat.slip, ROOT / 2)
        half = min(self.half, m.tab_gap / 2 - seat.gap) if self.t else self.half
        y0, y1, back = seat.y - half, seat.y + half, body.lo[0] - slip
        root = lid.root_over(y0, y1)
        out = [span(back - self.t, back, y0, y1, seat.z - self.reach * m.height, root)] if self.t else []
        if lid.under(y0, y1)[0] - body.hi[2] >= self.min_rib:
            out.append(span(back - self.t, max(b for _, b in seat.ribs), y0, y1, body.hi[2] + slip, root))
        if seat.way_out:                                # its slot is open to the rear or the front, not to the lid
            return out
        w = seat.slot_half - slip
        tab = span(body.hi[0] + 2 * slip, outside - slip, seat.y - w, seat.y + w, seat.z + m.collar_r + (seat.gap if self.over is None else self.over),
                   lid.root_over(seat.y - w, seat.y + w))
        return [*out, tab, *self._bridges(seat, lid, outside, slip)]

    def _bridges(self, seat: MotorSeat, lid: Lid, outside: float, slip: float) -> list[Box3]:
        """The tab's root: a tongue of the plate through the slot."""
        if not self.bridge:
            return []
        beside, short = self.bridge_play or (slip, slip)
        w = seat.slot_half - beside
        y = seat.y - w, seat.y + w
        edge = min(lid.plan.half_width(v) for v in y) - lid.play
        return [span(edge - self.bridge, outside - short, *y, lid.under(*y)[0], lid.root_over(*y) if lid.tilt else lid.top)]


@dataclass(frozen=True)
class Press:
    """Lid ribs that hold a part down: two, `t` thick, `length` long, `spread` (share of its width) from its middle. Or `ribs`,
    each (offset from the middle, thickness, length) in mm. They run along Y, or along X with `axis` 0."""

    name: str
    body: Box3
    t: float
    length: float
    slip: float
    spread: float = 0.25
    ribs: tuple = ()
    axis: int = 1

    def blocks(self, lid: Lid) -> list[Box3]:
        z, off, out = self.body.hi[2] + self.slip, self.spread * self.body.size[1 - self.axis], []
        for shift, t, length in self.ribs or ((s * off, self.t, self.length) for s in (-1, 1)):
            mid = self.body.center[1 - self.axis] + shift, self.body.center[self.axis]
            across, along = ((c - size / 2, c + size / 2) for c, size in zip(mid, (t, length)))
            x, y = (across, along) if self.axis else (along, across)
            if z < lid.under(*y)[1]:
                out.append(span(*x, *y, z, lid.root_over(*y)))
        return out
