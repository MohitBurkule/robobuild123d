"""The spec records of what a `Chassis` holds, read off its own fittings: a moved motor or another pack moves its record too.

    from robot.cad.chassis.records import Drive, Held, LidScrews, records
    group = records(CHASSIS, LidScrews(P.LID_SCREWS), Drive(P.WHEEL_X),
                    {"battery": Held(P.BATTERY, "battery", "2S LiPo pack"), "switch": Held.switch(P.SWITCH), ...})
    merge(spec, group)                          # `robot.cad.clamshell.merge`

Each group is {"parts", "fasteners", "connections", "allow_overlap", "teardown", "wires"} -> list, as `merge` takes them; `inserts`,
`motors`, `packs` and `wires` make one kind each. Fasteners are the M2 button heads in heat-set inserts of `robot.cad.clamshell`.
"""

from __future__ import annotations

from dataclasses import dataclass

from robot.cad.bay import Face
from robot.cad.clamshell import INSERT_L, insert, merge, screw
from robot.specgen import rounded

from .bought import DIGITS, QUARTER_TURN, Pack
from .chassis import Chassis

SIDES = (("r", 1), ("l", -1))
INSERT_TURN = {"-z": (0, 0, 0), "+z": (180, 0, 0), "-y": (90, 0, 0), "+y": (-90, 0, 0), "-x": (0, 90, 0), "+x": (0, -90, 0)}
AWG_POWER, AWG_MOTOR = 22, 26
SLACK_POWER, SLACK_MOTOR = 8.0, 6.0     # mm
KINDS = "parts", "fasteners", "connections", "allow_overlap", "teardown", "wires"


@dataclass(frozen=True)
class LidScrews:
    """The lid's screws at (x, y), `length` mm long, each into an insert in the tub."""

    at: tuple
    length: int = 5
    name: str = "lid"


@dataclass(frozen=True)
class Drive:
    """One wheel per motor, on the right at x = `wheel_x`. The motors are named after their seats: "motor_f" gives motor_fr, wheel_fr."""

    wheel_x: float
    color: str = "#26272a"
    material: str = "tpu"
    model: str = "src/build.py"         # it builds the part `wheel`, one print for both sides
    grip: float = 0.1                   # press fit of the bore on the shaft


@dataclass(frozen=True)
class Held:
    """What the spec says of the pack in the bay of this name. `extra` are fields of its part record."""

    pack: Pack
    kind: str
    label: str
    reason: str = "drops into a printed ring on the floor; the pad under the screwed lid closes it from above"
    method: str = "interlock"
    retained: str = "pocket"
    extra: tuple = ()                   # (key, value) pairs
    press: float | None = None          # mm of a press fit, which then holds it instead

    @classmethod
    def switch(cls, pack: Pack, label="slide switch under the lid slot, marked ON / OFF", press=0.05) -> Held:
        """A slide switch between two posts; it is pushed OFF along its long side."""
        off = [0, -1, 0] if pack.yaw % (2 * QUARTER_TURN) else [-1, 0, 0]
        return cls(pack, "switch", label, "both ends of the switch are pushed into snug printed posts and shut in by the screwed lid",
                   "press_fit", "press_fit", (("tool_free", True), ("marked", True), ("off_dir", off)), press)


def _group(**lists) -> dict:
    return {k: lists.get(k, []) for k in KINDS}


def inserts(name: str, heads, towards: str, through: str, host: str, *, grip: float, length: int) -> dict:
    """Screws whose heads bear at the points `heads` and run along `towards` ("-z"), `grip` mm through one part into inserts in another."""
    face, out = Face.parse(towards), _group()
    for i, at in enumerate(heads):
        mid = [c + n * (grip + INSERT_L / 2) for c, n in zip(at, face.normal)]
        part, join, overlap = insert(f"ins_{name}{i}", host, mid, INSERT_TURN[face.name])
        out["parts"].append(part)
        out["connections"].append(join)
        out["allow_overlap"].append(overlap)
        out["fasteners"].append(screw(f"s_{name}{i}", at, face.normal, through, part["id"], length, grip))
    return out


def lid_screws(c: Chassis, s: LidScrews, *, tub="tub", lid="lid") -> dict:
    plate = c.lid_plate
    if plate.tilt:
        raise ValueError("a sloped lid's screws are not upright: write their records with `robot.cad.fastener_catalog`")
    return inserts(s.name, [(x, y, plate.top) for x, y, *_ in s.at], "-z", lid, tub, grip=plate.top - plate.bottom, length=s.length)


def motor_ids(c: Chassis) -> list[tuple]:
    """(motor's id, wheel's id, seat, side) of every motor."""
    out = []
    for m in c.motors:
        name = m.name.replace(" ", "_")
        wheel = name.replace("motor", "wheel") if "motor" in name else f"{name}_wheel"
        out += [(name + tag, wheel + tag, m, side) for tag, side in SIDES if side in m.sides]
    return out


def motors(c: Chassis, d: Drive, *, tub="tub") -> dict:
    """The gearmotors in their seats, and a wheel on each."""
    out = _group()
    for mid, wid, m, side in motor_ids(c):
        turn = rounded(m.motor.spec_rot(side))
        out["parts"] += [
            {"id": mid, "kind": "motor", "catalog": m.motor.id, "at": rounded((side * m.x, m.y, m.z)), "rot": turn,
             "retained": "press_fit", "label": "gearmotor in its printed cradle, clamped by the lid pad"},
            {"id": wid, "kind": "wheel", "material": d.material, "process": "fdm", "print_orientation": "+x",
             "at": rounded((side * d.wheel_x, m.y, m.z)), "rot": turn, "color": d.color, "label": "one-piece TPU wheel, D bore on the motor shaft",
             "shape": {"type": "model", "file": d.model, "params": {"part": "wheel"}}}]
        out["connections"] += [
            {"a": mid, "b": wid, "method": "press_fit", "interference_mm": d.grip, "mechanical_key": True,
             "reason": "TPU D bore stretched over the 3 mm D shaft: the flat carries the drive torque and the grip keeps the wheel on"},
            {"a": mid, "b": tub, "method": "interlock", "mechanical_key": True,
             "reason": "cradle ribs, rails and rear stop hold the motor on five sides, the screwed lid closes the top"}]
        out["allow_overlap"].append({"a": mid, "b": wid, "max_depth_mm": round(m.motor.shaft_r - m.motor.flat + d.grip, DIGITS),
                                     "reason": "the wheel turns with the shaft: a full-turn sweep of the D bore crosses the standing D shaft"})
        out["teardown"].append({"parts": [mid, wid], "dir": [0, 0, 1]})
    return out


def packs(c: Chassis, held: dict, *, tub="tub") -> dict:
    """The packs, boards and the switch, each where the bay or the loose box of its name is."""
    out, boxes = _group(), c.boxes()
    for name, h in held.items():
        if name not in boxes:
            raise KeyError(f"no bay `{name}` in the chassis: it has {', '.join(boxes)}")
        out["parts"].append({"id": name, "kind": h.kind, "catalog": h.pack.id, "at": rounded(boxes[name].center), "rot": list(h.pack.spec_rot),
                             "retained": h.retained, **dict(h.extra), "label": h.label})
        how = {"mechanical_key": True} if h.press is None else {"interference_mm": h.press}
        out["connections"].append({"a": name, "b": tub, "method": h.method, **how, "reason": h.reason})
    return out


def wires(c: Chassis, held: dict, *, battery="battery", switch="switch", esc="esc", channels=("m1", "m2")) -> dict:
    """Battery to switch to ESC, and the ESC's two `channels` to the motors on the right and on the left."""
    line = lambda i, a, b, awg, kind, slack: {"id": i, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": slack}  # noqa: E731
    power = AWG_POWER, "power", SLACK_POWER
    out = [line("w_bat_sw", f"{battery}.{held[battery].pack.port}", f"{switch}.in", *power), line("w_sw_esc", f"{switch}.out", f"{esc}.{held[esc].pack.port}", *power)]
    for mid, _, _, side in motor_ids(c):
        out.append(line(f"w_m_{mid.removeprefix('motor_')}", f"{esc}.{channels[side < 0]}", f"{mid}.terminals", AWG_MOTOR, "motor", SLACK_MOTOR))
    return _group(wires=out)


def records(c: Chassis, screws: LidScrews, drive: Drive, held: dict, *, front=None, tub="tub", lid="lid", **ports) -> dict:
    """All of it, in this order: lid screws, `front` (a group of the robot's own, such as `inserts(...)` for its wedge), motors and
    wheels, packs, wires. `ports` go to `wires`."""
    return merge(_group(), lid_screws(c, screws, tub=tub, lid=lid), front or {}, motors(c, drive, tub=tub), packs(c, held, tub=tub), wires(c, held, **ports))
