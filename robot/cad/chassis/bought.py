"""What a tub needs to know of a bought part, measured once from its catalogue solid, so a swap is a new catalogue id."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import build123d as bd

from robot import shapes, xform
from robot.cad.bay import Box3, Face, part_envelope

FAR = 100.0             # mm, past any part
DIGITS = 4              # a kernel measures 9.999999 for 10
SKIM = 0.1              # mm, how far from a face a section is taken
QUARTER_TURN = 90
ORIGIN = (0, 0, 0)
TAB_ZONE = 0.25         # share of the height, either side of the middle, where solder tabs leave the can


def _box(solid) -> Box3:
    b = solid.bounding_box()
    return Box3(tuple(b.min), tuple(b.max))


def _between(solid, axis, lo, hi) -> Box3 | None:
    """Bounding box of the part of `solid` that lies between two limits on one axis (0..2); None if nothing does."""
    a, b = [-FAR] * 3, [FAR] * 3
    a[axis], b[axis] = lo, hi
    cut = solid & Box3(tuple(a), tuple(b)).solid()
    return _box(cut) if cut is not None and cut.solids() else None


@dataclass(frozen=True)
class Gearmotor:
    """A gearmotor in its own frame: shaft along +X on the axis y = z = 0. `roll` turns it about its shaft."""

    id: str
    face: float         # x of the gearbox face
    tail: float         # x of the can's back, without its solder tabs
    back: float         # x of the end of the tabs
    tip: float          # x of the shaft end
    width: float        # across, in Y once rolled
    height: float       # in Z once rolled
    collar_r: float     # bushing round the shaft, the shaft's own radius if there is none
    shaft_r: float
    flat: float         # shaft axis to its D flat
    tab_gap: float      # free width between the solder tabs
    roll: int = 0
    mounts: tuple = ()  # (y, z) of the tapped holes in the gearbox face, once rolled
    tab_out: float = 0.0            # shaft axis to the outer edge of the solder tabs, 0 without
    tab_t: float = 0.0              # thickness of the tabs
    tab_low: float | None = None    # z of the lowest tab of an upright motor: one lies over the other then

    @classmethod
    def of(cls, part_id: str, lying=True, roll=-QUARTER_TURN, upright=False) -> Gearmotor:
        """The catalogue motor; `lying` turns it, if need be by `roll`, until its broad side is down, `upright` until its narrow
        side is, for a tub that is short but tall."""
        m = _measured(part_id)
        if m.width > m.height if upright else lying and m.height > m.width:
            turn = roll // QUARTER_TURN
            mounts = tuple((-turn * z, turn * y) for y, z in m.mounts)
            tabs = {"tab_gap": 0.0, "tab_low": -m.tab_out} if upright and m.tab_out else {}
            return cls(**{**m.__dict__, "width": m.height, "height": m.width, "roll": roll, "mounts": mounts, **tabs})
        return m

    @property
    def length(self) -> float:
        return self.face - self.tail

    def spec_rot(self, side: int) -> tuple:
        """Its `rot` in the spec, for the motor on the right (1) or the left (-1)."""
        return self.roll * side, 0, 0 if side > 0 else 2 * QUARTER_TURN

    def d_bore(self, x0, x1, y, z, ease=0.0):
        """Cutter for a hub on the shaft of the right motor: round, with its flat where the rolled shaft has it."""
        r = self.shaft_r + ease
        rod = shapes.rod_x(r, x0, x1)
        rod = rod - shapes.box(x0, x1, -r, r, self.flat + ease, 2 * r)
        return bd.Pos(0, y, z) * bd.Rot(self.roll, 0, 0) * rod


@lru_cache(maxsize=None)
def _measured(part_id: str) -> Gearmotor:
    from robot.catalog import find

    entry = find(part_id)
    if not entry.shaft or tuple(entry.shaft["dir"]) != (1, 0, 0):
        raise ValueError(f"`{part_id}` is no gearmotor with its shaft along +x")
    solid = shapes.to_solid(entry.shape)
    env = part_envelope(entry)
    face, shaft_r = entry.shaft["at"][0], entry.shaft["dia"] / 2
    width, height = env.body.size[1], env.body.size[2]
    can = _between(solid, 2, height * TAB_ZONE, FAR)                       # above the tabs
    collar = _between(solid, 0, face + SKIM, face + 2 * SKIM)
    shaft = _between(solid, 0, env.full.hi[0] - 2 * SKIM, env.full.hi[0] - SKIM)
    tail, back = can.lo[0], env.body.lo[0]
    tab = solid & Box3((back, 0.0, -FAR), (tail - SKIM, FAR, FAR)).solid() if back < tail - 2 * SKIM else None
    tabbed = tab is not None and tab.solids()
    free = 2 * _box(tab).lo[1] if tabbed else width
    tab_out, tab_t = (round(v, DIGITS) for v in (_box(tab).hi[1], _box(tab).size[2])) if tabbed else (0.0, 0.0)
    collar_r = max(collar.hi[2], collar.hi[1], shaft_r)
    mounts = tuple((y, z) for _, y, z in entry.props.get("mount_holes_mm", ()))
    return Gearmotor(part_id, *(round(v, DIGITS) for v in (face, tail, back, env.full.hi[0], width, height, collar_r, shaft_r, shaft.hi[2], free)),
                     mounts=mounts, tab_out=tab_out, tab_t=tab_t)


@dataclass(frozen=True)
class Pack:
    """A flat bought part (battery, board) lying on its broad side, turned by `yaw` (0, 90, 180 or 270 degrees), or any way
    round with the `rot` it has in the spec."""

    id: str
    size: tuple
    port: str           # its first lead, as named in the catalogue
    yaw: int = 0
    drawn: Box3 | None = None    # a lead that the catalogue draws beyond the body, from the middle of the part
    rot: tuple | None = None

    @classmethod
    def of(cls, part_id: str, yaw=0, rot=None, on_edge=False) -> Pack:
        """The catalogue part; `on_edge` stands it on its long edge, `rot` turns it at will, in quarter turns."""
        from robot.catalog import find

        entry = find(part_id)
        env = part_envelope(entry)
        rot = (QUARTER_TURN, 0, yaw) if on_edge else rot
        turn = bd.Rot(0, 0, yaw) if rot is None else shapes.location(xform.pose(ORIGIN, rot))
        body = _box(turn * env.body.solid())
        lead = _box(turn * _lead(env).solid()) if _lead(env) else None
        return cls(part_id, tuple(round(v, DIGITS) for v in body.size), next(iter(entry.ports), ""), yaw, lead, rot if rot is None else tuple(rot))

    @property
    def spec_rot(self) -> tuple:
        return (0, 0, self.yaw) if self.rot is None else self.rot

    def at(self, x, y, z0) -> Box3:
        """Its box, standing on z0 with its middle at (x, y)."""
        a, b, c = self.size
        return Box3((x - a / 2, y - b / 2, z0), (x + a / 2, y + b / 2, z0 + c))

    def leads(self, name: str, body: Box3) -> tuple:
        """`Chassis.loose` entries for the lead of the pack that lies at `body`: the tub keeps its room free."""
        return ((f"{name} lead", self.drawn.moved(body.center)),) if self.drawn else ()


def _lead(env) -> Box3 | None:
    """What of the solid sticks out of the pack's body, across its long side."""
    full, body = env.full, env.body
    if full.hi[1] - body.hi[1] > SKIM:
        return Box3((full.lo[0], body.hi[1], full.lo[2]), full.hi)
    return None


@dataclass(frozen=True)
class Servo:
    """A servo by its body and the two ends of its ear plate, turned by the `rot` it has in the spec, from the middle of the part."""

    id: str
    body: Box3
    ears: tuple         # (Box3, Box3): what of the ear plate stands out of the body, the lower coordinate first
    rot: tuple = ORIGIN

    @classmethod
    def of(cls, part_id: str, rot=ORIGIN) -> Servo:
        """The catalogue servo; ValueError if it has no ears to hold it by."""
        return cls(part_id, *_servo(part_id, tuple(rot)), tuple(rot))

    @property
    def long(self) -> int:
        """Axis (0..2) from ear to ear."""
        return next(a for a in range(3) if abs(self.ears[0].center[a] - self.ears[1].center[a]) > self.body.size[a])

    def at(self, x, y, z) -> dict[str, Box3]:
        """Its boxes with its middle at (x, y, z)."""
        names = ("", " ear low", " ear high")
        return {n: b.moved((x, y, z)) for n, b in zip(names, (self.body, *self.ears))}


@lru_cache(maxsize=None)
def _servo(part_id: str, rot: tuple) -> tuple:
    from robot.catalog import find

    solid = shapes.place(shapes.to_solid(find(part_id).shape), xform.pose(ORIGIN, rot))
    full = _box(solid)
    long = max(range(3), key=lambda a: full.size[a])
    ears = [_between(solid, long, *lim) for lim in ((-FAR, full.lo[long] + SKIM), (full.hi[long] - SKIM, FAR))]
    thin = min(range(3), key=lambda a: ears[0].size[a] if a != long else FAR)
    clear = _between(solid, thin, *((ears[0].hi[thin] + SKIM, FAR) if ears[0].center[thin] < 0 else (-FAR, ears[0].lo[thin] - SKIM)))
    if clear is None or clear.size[long] > full.size[long] - 2 * SKIM:
        raise ValueError(f"`{part_id}` has no mounting ears")
    body = Box3(*(tuple(c if a == long else f for a, (c, f) in enumerate(zip(*ends))) for ends in ((clear.lo, full.lo), (clear.hi, full.hi))))
    low, high = ears[0].with_coord(Face(long, 1), body.lo[long]), ears[1].with_coord(Face(long, -1), body.hi[long])
    neat = lambda b: Box3(tuple(round(v, DIGITS) for v in b.lo), tuple(round(v, DIGITS) for v in b.hi))  # noqa: E731
    return neat(body), (neat(low), neat(high))
