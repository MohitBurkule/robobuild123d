"""Shared record builders for the robots' `make_spec.py` generators.

A generator is mostly calls to small helpers (`made`, `cots`, `join`, `wire`, ...) that each write one spec record. Those helpers
differ between robots only in which fields are positional, the field order in the JSON, the rounding and a few constants, so they
are built here from exactly those settings:

    parts, connections, wires, overlaps, screws = [], [], [], [], []
    made = maker("src/build_x.py", "model", "at", into=parts)      # made("tub", "structure", material="petg", ...)
    cots = buyer("at", "rot", into=parts)                          # cots("esc", "esc", "malenki_nano", [0, 10, 4])
    join = connector(into=connections)                             # join("esc", "tub", "adhesive", "foam tape")
    wire = wirer(into=wires)                                       # wire("w_bat", "battery.xt30", "switch.in", "power", 22)
    allow = overlapper(into=overlaps)                              # allow("hub", "motor", 0.3, "D bore on the D shaft")
    screw = screwer(into=screws, head="button", tool="ph1")        # screw("s0", "M2x6", at, (0, 0, -1), ["lid"], "ins_0")
    insert = inserter(cots, join, allow)                           # insert("ins_0", "tub", [10, 0, 5])
    write_spec(HERE, {"name": "X", "parts": parts, ...}, holes=True)   # holes: measured `hole` records on the screws

Every helper returns its record; `into` also appends it to that list. A field given as None is left out of the record.
`order` is a string of field names, "*" standing for every field that is not named. It exists so that a generator can move onto
this module without changing one byte of its committed spec.json (tools/specgen_check.py checks that); new robots leave it alone.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

Record = dict[str, Any]
Helper = Callable[..., Record]
Format = Callable[[Any], Any]

DIGITS = 4                                    # decimals kept in a spec, in mm and degrees
ORIGIN = (0, 0, 0)
X_AXIS = (1, 0, 0)
FULL_TURN = 360
SLACK_MM = 8.0                                # spare length of a wire run
UP, DOWN = [0, 0, 1], [0, 0, -1]
PRINTED = "fdm"                               # the process whose parts carry a print orientation
REST = "*"                                    # in an `order`: the fields it does not name

MODEL_LAST = "id kind at rot * shape"
MODEL_FIRST = "id kind material process shape at rot color label * print_orientation"
LABEL_FIRST = "id kind material process color label shape at rot *"
COTS_ORDER = "id kind catalog at rot *"
CONNECTION_ORDER = "a b method reason *"
OVERLAP_ORDER = "a b max_depth_mm reason *"
FASTENER_ORDER = "id designation at dir through threads_into head tool removable material *"
WIRE_ORDER = "id from to kind awg slack_mm * via"
ALIASES = {"model": "part", "up": "orient", "slack": "slack_mm", "depth": "max_depth_mm",
           "pos": "at", "origin": "at"}     # spellings the generators use

INSERT_ID = "heatset_m2"
INSERT_HOLD = "M2 brass heat-set insert melted into a 2.9 mm bore; the knurl holds it against pull-out"
INSERT_MELT = "3.2 mm insert melted into its 2.9 mm bore"
INSERT_GRIP_MM = 0.15                         # interference of the knurl in the bore
INSERT_MELT_MM = 0.2                          # overlap allowed between the insert and its host


# ------------------------------------------------------------------------------------------------ numbers
def rounded(values: Iterable[Any], digits: int = DIGITS) -> list[Any]:
    """The values as rounded floats; a list of points stays a list of points."""
    return [rounded(v, digits) if isinstance(v, (list, tuple)) else round(float(v), digits) for v in values]


def tidy(values: Iterable[float], digits: int = DIGITS) -> list[float]:
    """Rounded like `rounded`, but whole numbers given as int stay int."""
    return [round(v, digits) for v in values]


def floats(values: Iterable[float]) -> list[float]:
    """The values as floats, not rounded."""
    return [float(v) for v in values]


def shifted(origin: Sequence[float], form: Format = tidy) -> Callable[..., list[float]]:
    """`at(x, y, z)` or `at(point)` for positions given in a frame whose origin sits at `origin` in the spec's frame."""
    def at(*xyz: Any) -> list[float]:
        return form(a + o for a, o in zip(xyz[0] if len(xyz) == 1 else xyz, origin, strict=True))

    return at


# ------------------------------------------------------------------------------------------------ records
def ordered(fields: Mapping[str, Any], order: str) -> Record:
    """The fields in the given order; the ones it does not name go where its "*" stands."""
    names = order.split()
    rest = [k for k in fields if k not in names]
    keys = [k for name in names for k in (rest if name == REST else [name])]
    return {k: fields[k] for k in keys if fields.get(k) is not None}


def recorder(*positional: str, order: str, into: list[Record] | None = None, formats: Mapping[str, Format] | None = None,
             finish: Callable[[Record], Record] | None = None, **defaults: Any) -> Helper:
    """A helper that takes `positional` fields (then any field by keyword) and returns one record.

    `defaults` fill what a call leaves out, `formats` turn a field into what JSON should hold, `finish` may rewrite the fields
    before they are put in order. A default may be a function of the call's fields. A positional field without a default is required.
    """
    names = [ALIASES.get(name, name) for name in positional]
    base = {ALIASES.get(k, k): v for k, v in defaults.items()}
    forms = dict(formats or {})

    def record(*args: Any, **kw: Any) -> Record:
        if len(args) > len(names):
            raise TypeError(f"takes {len(names)} positional fields ({', '.join(names)}), got {len(args)}")
        given = dict(zip(names, args))
        named = {ALIASES.get(k, k): v for k, v in kw.items()}
        if twice := sorted(given.keys() & named.keys()):
            raise TypeError(f"given twice: {', '.join(twice)}")
        fields = {**{k: v for k, v in base.items() if v is not None}, **given, **named}
        if missing := [n for n in names if n not in fields and n not in base]:
            raise TypeError(f"missing: {', '.join(missing)}")
        fields |= {k: v(fields) for k, v in base.items() if callable(v) and fields[k] is v}
        fields |= {k: form(fields[k]) for k, form in forms.items() if fields.get(k) is not None}
        out = ordered(finish(fields) if finish else fields, order)
        if into is not None:
            into.append(out)
        return out

    return record


def modeller(file: str) -> Callable[..., Record]:
    """`model(part, **params)`: the shape of a part drawn by the model function in `file`."""
    return lambda part, **params: {"type": "model", "file": file, "params": {"part": part, **params}}


def maker(file: str, *positional: str, order: str = MODEL_LAST, into: list[Record] | None = None, at_as: Format = rounded,
          rot_as: Format = rounded, params: Mapping[str, Any] | None = None, param_fields: Sequence[str] = (),
          when_printed: Mapping[str, Any] | None = None, **defaults: Any) -> Helper:
    """`made(id, kind, *positional, **fields)`: a part we make, drawn by the model function in `file`.

    `part` (or `model`) names the model when it is not the part's own id, `orient` (or `up`) the print orientation, which only a
    printed part gets, along with the `when_printed` fields. `params` go to every model call; the call's `param_fields` go there too.
    """
    model = modeller(file)

    def finish(fields: Record) -> Record:
        part = fields.pop("part", None) or fields["id"]
        call = dict(params or {}) | {k: v for k in param_fields if (v := fields.pop(k, None)) is not None}
        orient = fields.pop("orient", None)
        fields["shape"] = model(part, **call)
        if fields.get("process") == PRINTED:
            fields |= {**({"print_orientation": orient} if orient else {}), **(when_printed or {})}
        return fields

    optional = {"part": None, "orient": None, "at": ORIGIN, "rot": ORIGIN}
    return recorder("id", "kind", *positional, order=order, into=into, formats={"at": at_as, "rot": rot_as}, finish=finish,
                    **{**optional, **defaults})


def buyer(*positional: str, order: str = COTS_ORDER, into: list[Record] | None = None, at_as: Format = rounded,
          rot_as: Format = rounded, **defaults: Any) -> Helper:
    """`cots(id, kind, catalog, *positional, **fields)`: a bought part from the catalogue."""
    return recorder("id", "kind", "catalog", *positional, order=order, into=into, formats={"at": at_as, "rot": rot_as},
                    **{"rot": ORIGIN, **defaults})


def connector(order: str = CONNECTION_ORDER, into: list[Record] | None = None, **defaults: Any) -> Helper:
    """`join(a, b, method, reason, **fields)`: how part a is held to part b."""
    return recorder("a", "b", "method", "reason", order=order, into=into, **defaults)


def overlapper(into: list[Record] | None = None, note: str = "") -> Helper:
    """`allow(a, b, depth, reason)`: an overlap of two parts that is meant to be there; `note` ends every reason."""
    return recorder("a", "b", "max_depth_mm", "reason", order=OVERLAP_ORDER, into=into, formats={"reason": lambda text: text + note})


def screwer(*positional: str, order: str = FASTENER_ORDER, into: list[Record] | None = None, at_as: Format = rounded,
            dir_as: Format = rounded, **defaults: Any) -> Helper:
    """`screw(id, designation, at, dir, through, threads_into, *positional, **fields)`: one screw, steel and removable unless told."""
    return recorder("id", "designation", "at", "dir", "through", "threads_into", *positional, order=order, into=into,
                    formats={"at": at_as, "dir": dir_as}, **{"removable": True, "material": "steel", **defaults})


def wirer(*positional: str, order: str = WIRE_ORDER, into: list[Record] | None = None, via_as: Format = rounded,
          **defaults: Any) -> Helper:
    """`wire(id, from, to, *positional, **fields)`: one wire run; positional fields are kind, awg, via unless given."""
    return recorder("id", "from", "to", *(positional or ("kind", "awg", "via")), order=order, into=into,
                    formats={"via": lambda path: via_as(path) if path else None}, **{"slack_mm": SLACK_MM, "via": None, **defaults})


def inserter(cots: Helper, join: Helper, allow: Helper | None = None, *, catalog: str = INSERT_ID, hold: str = INSERT_HOLD,
             grip_mm: float = INSERT_GRIP_MM, melt: str = INSERT_MELT, melt_mm: float = INSERT_MELT_MM,
             into: list[Record] | None = None) -> Helper:
    """`insert(id, host, at, rot, **fields)`: a heat-set insert, its press fit in the host and the overlap that comes with it.

    Pass `into` when `cots` only returns its record.
    """
    def insert(pid: str, host: str, at: Sequence[float], rot: Sequence[float] = ORIGIN, **kw: Any) -> Record:
        part = cots(pid, "insert", catalog, at, rot, retained="press_fit", **kw)
        if into is not None:
            into.append(part)
        join(pid, host, "press_fit", hold, interference_mm=grip_mm)
        if allow:
            allow(pid, host, melt_mm, melt)
        return part

    return insert


def revolute(pivot: Sequence[float], axis: Sequence[float] = X_AXIS, low: float = 0, high: float = FULL_TURN, default: float = 0,
             pivot_as: Format = rounded) -> Record:
    """A hinge or a spinning axle, a full turn unless limited."""
    return {"kind": "revolute", "axis": list(axis), "pivot": pivot_as(pivot), "min": low, "max": high, "default": default}


# ------------------------------------------------------------------------------------------------ output
def summary(spec: Mapping[str, Any]) -> str:
    return ", ".join(f"{len(spec.get(k, ()))} {k}" for k in ("parts", "fasteners", "connections", "wires"))


def with_holes(spec: Mapping[str, Any], records: Mapping[str, Record], fixes: Mapping[str, Mapping[str, Any]]) -> Record:
    """The spec with a `hole` record on every fastener in `records`; `fixes` = {fastener id: fields that replace measured ones}."""
    if unknown := sorted(fixes.keys() - records.keys()):
        raise ValueError(f"hole fixes for screws without a measured hole: {', '.join(unknown)}")
    screws = [{**f, "hole": {**records[f["id"]], **fixes.get(f["id"], {})}} if f["id"] in records else f for f in spec["fasteners"]]
    return {**spec, "fasteners": screws}


def surface_nut(depth: float) -> Record:
    """A hole fix for a nut that sits on the outside of the last wall, `depth` behind the screw head, without a pocket."""
    return {"into": "nut", "nut_fit": "surface", "nut_z": round(depth, 3)}


def write_spec(folder: str | Path, spec: Mapping[str, Any], name: str = "spec.json", end: str = "", holes: bool = False,
               hole_fixes: Mapping[str, Mapping[str, Any]] | None = None) -> Path:
    """Write the spec next to its generator and print what is in it.

    With `holes`, every fastener without a `hole` record gets the one measured on the built parts (as `robot fasteners --fill` does),
    corrected by `hole_fixes`. That builds the parts in worker processes, so call it under `if __name__ == "__main__":`.
    """
    path = Path(folder) / name
    write = lambda s: path.write_text(json.dumps(s, indent=1) + end, encoding="utf-8")  # noqa: E731
    write(spec)
    if holes:
        from .fasten_fill import measured

        write(with_holes(spec, measured(path), hole_fixes or {}))
    print(f"{path.name}: {summary(spec)}")
    return path
