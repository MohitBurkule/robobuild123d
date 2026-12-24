"""Shell, fittings and lid put together, and the test that everything that goes in has its own place."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import combinations

from robot.cad.bay import AXIS_NAMES, BayError, Box3
from robot.cad.parts_lib import rect
from robot.shapes import one, pair

from .fittings import Clamp, swept_up
from .shell import OPEN, Lid, Shell

TOUCH = 0.01            # mm of overlap that is only rounding
MIN_SKIN = 0.8          # mm of wall, two printed lines, that must stay outside a part


class ChassisUnfit(BayError):
    """The chosen parts do not fit the chosen tub. `problems` says what is short, and by how much."""

    def __init__(self, problems: Iterable[str]):
        self.problems = tuple(problems)
        super().__init__("the parts do not fit the tub: " + "; ".join(self.problems))


def _mirrored(b: Box3) -> Box3:
    return Box3((-b.hi[0], *b.lo[1:]), (-b.lo[0], *b.hi[1:]))


def _overlap(a: Box3, b: Box3) -> tuple:
    return tuple(min(ah, bh) - max(al, bl) for al, ah, bl, bh in zip(a.lo, a.hi, b.lo, b.hi))


@dataclass(frozen=True)
class Chassis:
    """`motors`: right-hand `MotorSeat`s, mirrored. `bays`: `Cradle`s and `Rails` on the floor. `presses`: lid ribs.
    `loose`: {name: Box3} of parts that lie in the tub without a fitting of their own; they only take part in the check."""

    shell: Shell
    lid_plate: Lid
    motors: tuple = ()
    bays: tuple = ()
    presses: tuple = ()
    clamp: Clamp | None = None
    loose: tuple = ()

    # ------------------------------------------------------------------------------------------------ does it fit
    def boxes(self) -> dict[str, Box3]:
        """Every bought part's box, by name."""
        out = {}
        for m in self.motors:
            out |= {f"{m.name} right": m.room, f"{m.name} left": _mirrored(m.room)}
        return out | {b.name: b.body for b in self.bays} | dict(self.loose)

    def problems(self) -> list[str]:
        boxes, shell = self.boxes(), self.shell
        out = []
        inside = shell.plan.sketch(MIN_SKIN)
        for name, b in boxes.items():
            if shell.floor - b.lo[2] > TOUCH:
                out.append(f"{name} is {shell.floor - b.lo[2]:.2f} mm into the floor")
            if b.hi[2] - self.lid_plate.bottom > TOUCH:
                out.append(f"{name} stands {b.hi[2] - self.lid_plate.bottom:.2f} mm into the lid")
            over = rect(b.lo[0], b.hi[0], b.lo[1], b.hi[1]) - inside
            if over is not None and sum(f.area for f in over.faces()) > TOUCH:
                out.append(f"{name} passes the wall")
        posts = {f"post at ({p.x:g}, {p.y:g})": self._post_box(p) for p in shell.posts}
        pairs = [*combinations(boxes.items(), 2), *((a, b) for a in boxes.items() for b in posts.items())]
        for (a, box_a), (b, box_b) in pairs:
            deep = _overlap(box_a, box_b)
            if min(deep) > TOUCH:
                axis = deep.index(min(deep))
                out.append(f"{a} and {b} overlap {deep[axis]:.2f} mm in {AXIS_NAMES[axis]}")
        return out

    def _post_box(self, post) -> Box3:
        """Box inside a post; of a round one, the square that surely is plastic."""
        k = post.r if post.square else post.r / 2 ** 0.5
        return Box3((post.x - k, post.y - k, self.shell.floor), (post.x + k, post.y + k, self.lid_plate.bottom))

    def check(self) -> Chassis:
        if problems := self.problems():
            raise ChassisUnfit(problems)
        return self

    # ------------------------------------------------------------------------------------------------ parts
    @property
    def _open(self) -> float:
        return max(self.shell.top, self.lid_plate.top) + OPEN

    def tub(self, adds=(), cuts=()):
        """The tub. `adds` and `cuts` are the robot's own solids: adds go on before the bought parts' ways out are cut."""
        self.check()
        shell, top = self.shell, self._open
        solids = [s for bay in self.bays for s in bay.solids(shell.floor)]
        solids += [s for m in self.motors for half in m.solids(shell.floor) for s in pair(half)]
        body = shell.block() - shell.hollows(top) + [shell.within(s) for s in solids] + list(adds)
        if self.lid_plate.bottom < shell.top:
            body = body - self.lid_plate.recess(shell.top)
        out = [swept_up(b.body, top) for b in self.bays]
        out += [s for m in self.motors for half in m.cuts(shell.plan.half_width(m.y), top) for s in pair(half)]
        return one(body - out - list(cuts))

    def lid(self, adds=(), cuts=()):
        """The lid with its ribs. `adds` and `cuts` are the robot's own solids."""
        self.check()
        lid = self.lid_plate
        solids = [s for p in self.presses for s in p.solids(lid)]
        if self.clamp:
            solids += [s for m in self.motors for half in self.clamp.solids(m, lid, self.shell.plan.half_width(m.y)) for s in pair(half)]
        body = lid.plate()
        body = body + solids + list(adds) if solids or adds else body
        return one(body - list(cuts) if cuts else body)
