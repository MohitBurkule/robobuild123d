"""A whole chassis from a few choices: how big, which motor, battery and board, where the wheels are.

    chassis = Intent(motor="bbb_n10_1000rpm", battery="lipo_2s_180", board="bbb_malenki_nano",
                     wheels=((-25.0, 16.0), (22.0, 16.0)), rear=-42.0, front=38.0, half_width=40.0).chassis()
    tub, lid = chassis.tub(), chassis.lid()

The motors stand at the wheels, the screw posts in the corners. The battery, then the board, take the free spot nearest the
middle, either way round. Heights and, if not given, the width come from what has to go in.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from robot.cad import fastener_catalog as fc
from robot.cad.bay import Box3

from .bought import QUARTER_TURN, Gearmotor, Pack
from .chassis import Chassis, ChassisUnfit
from .fittings import Clamp, MotorSeat, Press, Rails
from .plan import Plan
from .shell import Lid, Post, Shell

STEP = 1.0              # mm between the spots that are tried, and between the widths
MAX_WIDTH = 150.0       # AWS floor square
SADDLE_SHARE = (0.25, 0.8)      # where the two saddles stand along the motor, from its tail
CLAMP_REACH = 0.25


@dataclass(frozen=True)
class Intent:
    motor: str
    battery: str
    board: str
    wheels: tuple                   # (y, radius) of each axle; the shaft is one radius above the ground
    rear: float
    front: float
    half_width: float | None = None     # None: the narrowest body that takes everything
    clearance: float = 4.0          # ground to the underside
    wall: float = 1.6
    floor_t: float = 1.4
    lid_t: float = 1.6
    corner_r: float = 2.0
    screw: str = "M2x6"
    gap: float = 0.25               # printed clearance sideways
    slip: float = 0.1               # and in height
    rib: float = 2.0                # saddles, and their cheeks
    rail_t: float = 1.2
    rail_h: float = 5.0

    # ------------------------------------------------------------------------------------------------ relations
    @property
    def floor(self) -> float:
        return self.clearance + self.floor_t

    @property
    def post_r(self) -> float:
        """Heat-set insert with a wall round it."""
        return fc.insert(fc.parse(self.screw).d)[0] / 2 + self.wall

    def seam(self) -> float:
        """Underside of the lid: over the motors and the packs."""
        m, tallest = Gearmotor.of(self.motor), max(Pack.of(i).size[2] for i in (self.battery, self.board))
        return max(self.floor + tallest, *(r + m.height / 2 for _, r in self.wheels)) + 2 * self.slip

    def _seats(self, half: float) -> tuple:
        m = Gearmotor.of(self.motor)
        x = MotorSeat.x_at_wall(m, half, self.wall, self.slip)
        ribs = tuple((c - self.rib / 2, c + self.rib / 2) for c in (x + m.tail + k * m.length for k in SADDLE_SHARE))
        return tuple(MotorSeat(f"motor {i}", m, x, y, r, ribs, self.rib, self.gap, self.slip) for i, (y, r) in enumerate(self.wheels))

    def _posts(self, half: float) -> tuple:
        inset = self.wall + self.post_r
        return tuple(Post(s * (half - inset), y, self.post_r, square=True) for s in (-1, 1) for y in (self.rear + inset, self.front - inset))

    def _spots(self, pack_id: str, taken: list[Box3], half: float) -> np.ndarray:
        """Every free place for a part with its rails: rows of (x, y, half x, half y, yaw)."""
        keep, inner = self.rail_t + self.gap, half - self.wall
        grid = np.stack(np.meshgrid(np.arange(-half, half, STEP), np.arange(self.rear, self.front, STEP)), -1).reshape(-1, 2)
        rows = []
        for yaw in (0, QUARTER_TURN):
            a, b = (v / 2 + keep for v in Pack.of(pack_id, yaw).size[:2])
            x, y = grid.T
            free = (abs(x) + a <= inner) & (y - b >= self.rear + self.wall) & (y + b <= self.front - self.wall)
            for t in taken:
                free &= (x - a >= t.hi[0]) | (x + a <= t.lo[0]) | (y - b >= t.hi[1]) | (y + b <= t.lo[1])
            rows += [np.column_stack([grid[free], np.tile((a, b, yaw), (int(free.sum()), 1))])]
        spots = np.concatenate(rows)
        if not len(spots):
            raise ChassisUnfit([f"no free floor for `{pack_id}` in a body {2 * half:g} mm wide"])
        return spots

    def _places(self, taken: list[Box3], half: float) -> list[tuple]:
        """[(name, pack, box)] of battery and board: of all pairs of places that go together, the nearest to the middle."""
        mid = (self.rear + self.front) / 2
        ids = {"battery": self.battery, "board": self.board}
        first, second = (self._spots(i, taken, half) for i in ids.values())
        far = lambda s: s[..., 0] ** 2 + (s[..., 1] - mid) ** 2  # noqa: E731
        best = None
        for spot in first[np.argsort(far(first), kind="stable")]:
            if best and far(spot) >= best[0]:
                break
            clear = (abs(second[:, :2] - spot[:2]) >= second[:, 2:4] + spot[2:4]).any(axis=1)
            cost = np.where(clear, far(second), np.inf) + far(spot)
            k = int(cost.argmin())
            if cost[k] < (best[0] if best else np.inf):
                best = cost[k], spot, second[k]
        if not best:
            raise ChassisUnfit([f"`{self.battery}` and `{self.board}` do not fit side by side in a body {2 * half:g} mm wide"])
        packs = [Pack.of(i, int(s[4])) for i, s in zip(ids.values(), best[1:])]
        return [(n, p, p.at(float(s[0]), float(s[1]), self.floor)) for n, p, s in zip(ids, packs, best[1:])]

    # ------------------------------------------------------------------------------------------------ result
    def chassis(self) -> Chassis:
        """The chassis, checked. Raises `ChassisUnfit` when the parts have no room."""
        if self.half_width is not None:
            return self._at(self.half_width)
        half, last = self.wall + Gearmotor.of(self.motor).length, None
        while 2 * half <= MAX_WIDTH:
            try:
                return self._at(half)
            except ChassisUnfit as e:
                half, last = half + STEP, e
        raise last

    def _at(self, half: float) -> Chassis:
        seam, plan = self.seam(), Plan.rect(half, self.rear, self.front, self.corner_r)
        seats, posts = self._seats(half), self._posts(half)
        shell = Shell(plan, self.wall, self.clearance, self.floor, seam, posts)
        lid = Lid(plan, seam, seam + self.lid_t)
        bare = Chassis(shell, lid, seats).check()
        cheek = self.gap + self.rib
        taken = [b.grown(cheek) for b in bare.boxes().values()]
        taken += [Box3((x0, y0, self.floor), (x1, y1, seam)) for x0, x1, y0, y1 in (p.spans(plan, self.wall) for p in posts)]
        bays, presses = [], []
        for name, pack, body in self._places(taken, half):
            bays.append(Rails(name, body, self.rail_t, min(self.rail_h, pack.size[2]), self.gap))
            presses.append(Press(name, body, self.rail_t, pack.size[1] / 2, self.slip))
        return Chassis(shell, lid, seats, tuple(bays), tuple(presses), Clamp(self.rib, self.rib / 2, CLAMP_REACH)).check()
