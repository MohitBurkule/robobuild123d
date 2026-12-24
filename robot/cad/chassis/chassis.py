"""Shell, fittings and lid put together, and the test that everything that goes in has its own place."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import combinations

from robot.cad.bay import AXIS_NAMES, BayError, Box3
from robot.cad.parts_lib import extrude_z, rect
from robot.shapes import one, pair

from .fittings import Clamp, MotorFace, Window, give_way, swept_up
from .shell import OPEN, Lid, Shell, unshrunk

TOUCH = 0.01            # mm of overlap that is only rounding
MIN_SKIN = 0.9          # mm of wall that stays outside every part: the verifier's least printed wall
CORNER = 0.1            # mm2 of a part's square corner may lie in a rounded wall corner: bought parts have blunt corners
SIDE_NAMES = {1: "right", -1: "left"}
CRUMB = 1.0             # mm3 of a part's square corner may lie in a rounded corner of a robot's own room
SEAT_TURNS = "first", "last", "both"
MIN_RIB = 1.0           # mm: what another part leaves of a rib or a cheek stands if it is this thick


class ChassisUnfit(BayError):
    """The chosen parts do not fit the chosen tub. `problems` says what is short, and by how much."""

    def __init__(self, problems: Iterable[str]):
        self.problems = tuple(problems)
        super().__init__("the parts do not fit the tub: " + "; ".join(self.problems))


def _mirrored(b: Box3) -> Box3:
    return Box3((-b.hi[0], *b.lo[1:]), (-b.lo[0], *b.hi[1:]))


def _on_sides(m, right: Box3) -> list[Box3]:
    """A box of the right-hand motor `m`, on every side that has one."""
    return [right if side > 0 else _mirrored(right) for side in m.sides]


def _halves(m, solid) -> list:
    return [half for half, side in zip(pair(solid), (1, -1)) if side in m.sides]


def _overlap(a: Box3, b: Box3) -> tuple:
    return tuple(min(ah, bh) - max(al, bl) for al, ah, bl, bh in zip(a.lo, a.hi, b.lo, b.hi))


@dataclass(frozen=True)
class Chassis:
    """`motors`: right-hand `MotorSeat`s or `MotorFace`s, mirrored to the `sides` that they name. `bays`: `Cradle`s, `Rails`, `Strap`s and
    `Window`s.
    `presses`: lid ribs. `loose`: (name, Box3) of what lies in the tub without a fitting of its own, such as a stiff lead:
    its room stays free. `brackets`: right-hand screw blocks under the rim, mirrored."""

    shell: Shell
    lid_plate: Lid
    motors: tuple = ()
    bays: tuple = ()
    presses: tuple = ()
    clamp: Clamp | None = None
    loose: tuple = ()
    brackets: tuple = ()

    # ------------------------------------------------------------------------------------------------ does it fit
    def boxes(self) -> dict[str, Box3]:
        """Every bought part's box, by name."""
        out = {}
        for m in self.motors:
            out |= {f"{m.name} {SIDE_NAMES[side]}": b for side, b in zip(m.sides, _on_sides(m, m.room))}
        for b in self.bays:
            out |= b.boxes()
        return out | dict(self.loose)

    def problems(self) -> list[str]:
        boxes, shell = self.boxes(), self.shell
        doors, lid = self._doors(), self.lid_plate
        out = shell.plan.problems(shell.wall) + [f"lid: {p}" for p in lid.plan.problems(lid.play)]
        if out:
            return out
        if lid.tilt and (short := lid.under(*(f(y for _, y, _ in shell.plan.half) for f in (min, max)))[1] + lid.rim - shell.top) > TOUCH:
            out.append(f"the walls end {short:.2f} mm under the sloped lid")
        inside = shell.plan.sketch(MIN_SKIN)
        for name, b in boxes.items():
            if shell.floor - b.lo[2] > TOUCH:
                out.append(f"{name} is {shell.floor - b.lo[2]:.2f} mm into the floor")
            if (deep := b.hi[2] - lid.under(b.lo[1], b.hi[1])[0]) > TOUCH:
                out.append(f"{name} stands {deep:.2f} mm into the lid")
            door = doors.get(name)
            over = rect(b.lo[0], b.hi[0], b.lo[1], b.hi[1]) - (inside + rect(door.lo[0], door.hi[0], door.lo[1], door.hi[1]) if door else inside)
            if over is not None and sum(f.area for f in over.faces()) > CORNER:
                out.append(f"{name} passes the wall")
        posts = {f"post at ({p.x:g}, {p.y:g})": self._post_box(p) for p in shell.posts}
        bolted = [m for m in self.motors if isinstance(m, MotorFace)]
        out += [f"{m.name}: `{m.motor.id}` has no screw holes in its face" for m in bolted if not m.motor.mounts]
        out += [f"{m.name} lacks {m.short:.2f} mm in x to slide out of the wall" for m in self.motors if m.out and m.short > TOUCH]
        if shell.side:
            out += [f"{name} lies {b.hi[1] - shell.side.open_to:.2f} mm under the roof" for name, b in boxes.items()
                    if b.hi[1] - shell.side.open_to > TOUCH and not any(name.startswith(m.name) for m in self.motors)]
        for i, b in enumerate(self.brackets):
            right = b.body(shell.top)
            posts |= {f"bracket {i} right": right, f"bracket {i} left": _mirrored(right)}
        for m in self.motors:
            for side, way in zip(m.sides, _on_sides(m, m.way_out) if m.way_out else ()):
                own = f"{m.name} {SIDE_NAMES[side]}"
                out += [f"{n} stands in the way out of the {own}" for n, b in {**boxes, **posts}.items() if n != own and min(_overlap(way, b)) > TOUCH]
        pairs = [*combinations(boxes.items(), 2), *((a, b) for a in boxes.items() for b in posts.items())]
        for (a, box_a), (b, box_b) in pairs:
            deep = _overlap(box_a, box_b)
            if min(deep) > TOUCH:
                axis = deep.index(min(deep))
                out.append(f"{a} and {b} overlap {deep[axis]:.2f} mm in {AXIS_NAMES[axis]}")
        for name, finger in self._fingers().items():
            out += [f"the lid's finger behind the {name} hits the {other}" for other, b in boxes.items()
                    if other != name and min(_overlap(finger, b)) > TOUCH]
        return out

    def _fingers(self) -> dict[str, Box3]:
        """The lid's end stop of every motor on one side: without it the motor could slide in."""
        if not (self.clamp and self.clamp.t):
            return {}
        return {f"{m.name} {SIDE_NAMES[m.sides[0]]}": _on_sides(m, self.clamp.blocks(m, self.lid_plate, self._outside(m))[0])[0] for m in self.motors}

    def _outside(self, seat) -> float:
        """x of the outer face of the wall that the motor's shaft passes."""
        return self.shell.plan.half_width(seat.y) if seat.wall_x is None else seat.wall_x

    def _post_box(self, post) -> Box3:
        """Box inside a post; of a round one, or one with round corners, the square that surely is plastic."""
        k = post.r - (post.corner_r if post.square else post.r) * (1 - 1 / 2 ** 0.5)
        y = post.y - k, post.y + k
        return Box3((post.x - k, y[0], self.shell.floor), (post.x + k, y[1], self.lid_plate.under(*y)[1]))

    def check(self) -> Chassis:
        if problems := self.problems():
            raise ChassisUnfit(problems)
        return self

    # ------------------------------------------------------------------------------------------------ parts
    @property
    def _open(self) -> float:
        return max(self.shell.top, self.lid_plate.peak) + OPEN

    def fitted(self) -> list[Box3]:
        """Every rib, cheek, rail and stop on the floor, each less the room of the parts that it does not hold."""
        rooms = {b.name: [box.grown(b.gap) for box in b.boxes().values()] for b in self.bays} | {n: [b] for n, b in self.loose}
        rooms |= {m.name: _on_sides(m, m.room.grown(m.gap)) for m in self.motors}
        blocks = [(b.name, b.blocks(self.shell.floor)) for b in self.bays]
        for m in self.motors:
            blocks.append((m.name, [b for right in m.blocks(self.shell.floor) for b in _on_sides(m, right)]))
        out = []
        for name, own in blocks:
            others = [r for n, rs in rooms.items() if n != name for r in rs]
            out += give_way(own, others, MIN_RIB)
        return out

    def _doors(self) -> dict[str, Box3]:
        """The ways of the parts that slide out through a window: there they may stand in the wall."""
        return {b.name: b.way for b in self.bays if isinstance(b, Window)}

    def _outside_of(self, room) -> list[str]:
        """The parts that stand out of a robot's own room, a solid that bounds the hollow of the tub."""
        out, doors = [], self._doors()
        for name, b in self.boxes().items():
            over = b.solid() - room - (doors[name].solid() if name in doors else [])
            if over is not None and over.volume > CRUMB:
                out.append(f"{name} passes the slope of the tub by {over.volume:.0f} mm3")
        return out

    def tub(self, adds=(), cuts=(), block=None, room=None, finish=None, seat="first", trims=False):
        """The tub. `adds` and `cuts` are the robot's own solids: adds go on before the bought parts' ways out are cut.
        `block` replaces the plain outside, for one with feet or a nose that the rooms are to be cut from as well;
        `room` bounds the rooms, for a nose or a deck that slopes.
        `finish(body)` rounds the corners, before anything is cut that a fillet must not grow into; `FilletLost` if the tub is
        lower afterwards, unless it `trims` the tub on purpose. `seat`: whether a sunk lid's seat is cut "first", so that `finish` sees its corners, "last",
        so that no filler of `finish` stands in it, or "both"."""
        if seat not in SEAT_TURNS:
            raise ValueError(f"seat must be one of {', '.join(SEAT_TURNS)}, not {seat!r}")
        self.check()
        if room is not None and (problems := self._outside_of(room)):
            raise ChassisUnfit(problems)
        shell, top, lid = self.shell, self._open, self.lid_plate
        if lid.tilt:                                    # the walls and all that stands on the floor end under the slope
            block = lid.walls_end(block or shell.block())
        hollows = shell.hollows(top) if room is None else [h & room for h in shell.hollows(top)]
        body = (block or shell.block()) - hollows + [shell.within(s) if block is None else s & block for s in self._grown()] + self._outer() + list(adds)
        sunk = lid.sunk(shell.top)
        if sunk and seat != "last":
            body = body - lid.recess(shell.top)
        if finish:
            body, plain = finish(body), body
            body = body if trims else unshrunk(plain, body, "`finish`", axes="Z")
        if sunk and seat != "first":
            body = body - lid.recess(shell.top)
        core, room = (extrude_z(shell.plan.sketch(d), shell.bottom, top + OPEN) for d in (MIN_SKIN, shell.wall))
        out = [way & core for way in (*(w for bay in self.bays for w in bay.ways(top)), *(swept_up(b, top) for _, b in self.loose))]
        for m in self.motors:
            for half in m.cuts(self._outside(m), top):
                out += _halves(m, half & room if self._only_nicks(half) else half)
        for b in self.bays:
            out += b.cuts(shell.bottom, shell.floor)
        return one(body - out - list(cuts))

    def _grown(self) -> list:
        """What stands on the floor or hangs from the rim."""
        return [b.solid() for b in self.fitted()] + [s for b in self.brackets if not b.outside for s in pair(b.solid(self.shell.top))]

    def _outer(self) -> list:
        """The screw posts and blocks that stand beside the tub."""
        out = self.shell.beside() + [s for b in self.brackets if b.outside for s in pair(b.solid(self.shell.top))]
        return [self.lid_plate.walls_end(s) for s in out] if self.lid_plate.tilt else out

    def _only_nicks(self, cutter) -> bool:
        """True when the cutter would take no more than a crumb off a rounded wall corner: that leaves splinter edges."""
        b = cutter.bounding_box()
        over = rect(b.min.X, b.max.X, b.min.Y, b.max.Y) - self.shell.plan.sketch(self.shell.wall)
        return sum(f.area for f in over.faces()) < CORNER if over is not None else True

    def lid(self, adds=(), cuts=(), finish=None):
        """The lid with its ribs. `adds` and `cuts` are the robot's own solids, `finish(body)` rounds it before the cuts."""
        self.check()
        lid = self.lid_plate
        solids = [b.solid() for p in self.presses for b in p.blocks(lid)]
        if self.clamp:
            solids += [s for m in self.motors for half in self.clamp.blocks(m, lid, self._outside(m)) for s in _halves(m, half.solid())]
        solids = [lid.ribs_end(s) for s in solids] if lid.tilt else solids
        cuts = [*(c for b in self.bays for c in b.lid_cuts(lid)), *cuts]
        body = lid.plate()
        body = body + solids + list(adds) if solids or adds else body
        body = finish(body) if finish else body
        return one(body - cuts if cuts else body)
