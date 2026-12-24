"""The robot description an LLM (or a person) writes: parts, fasteners, wires, connections and claims.

The JSON schema is the same as the Rust `cadcraft-robot` crate, so specs move between the two tools unchanged.
Everything is read into light attribute objects with defaults. A value of the wrong JSON type is an error that names its
part and field (`_typed`); a key no check knows is kept and reported (`validity.unknown_key`).
"""

from __future__ import annotations

import json
import math
import numbers
from pathlib import Path

ELECTRONIC = {"motor", "weapon_motor", "battery", "esc", "receiver", "servo", "switch"}
STRUCTURAL = {"structure", "armor", "wedge", "plate"}
PART_KINDS = {
    "structure", "armor", "wedge", "motor", "weapon_motor", "wheel", "battery", "esc", "receiver", "servo", "switch",
    "connector", "weapon", "locking_bar", "insert", "nut", "bearing", "plate", "fork", "tyre", "pulley", "belt",
    "shaft", "pin", "spring", "other", "wedgelet", "skirt", "hub", "caster", "skid", "spacer", "standoff", "axle",
}
# common wrong kinds -> the kind the checks key on (a silent unknown kind disables checks, e.g. drive_motor gets no
# rotor link to its wheel)
KIND_ALIASES = {"drive_motor": "motor", "gearmotor": "motor", "brushless": "weapon_motor", "outrunner": "weapon_motor",
                "chassis": "structure", "tub": "structure", "lid": "structure", "panel": "plate", "blade": "weapon",
                "bar": "weapon", "disc": "weapon", "lipo": "battery", "rx": "receiver", "tire": "tyre", "ball": "caster",
                "foot": "skid"}
ROBOT_TYPES = {"wedge", "horizontal_spinner", "vertical_spinner", "drum", "lifter", "flipper", "other"}
TYPE_ALIASES = {"hspin": "horizontal_spinner", "hspin_bar": "horizontal_spinner", "vspin": "vertical_spinner", "vspin_drisk": "vertical_spinner",
                "drum_spinner": "drum", "pusher": "wedge", "grabber": "other"}
LOCOMOTION = {"roller", "wheels", "wheeled", "wheel", "tracks", "tracked", "treads", "walker", "shuffler"}
JOINT_KINDS = {"revolute", "prismatic", "fixed"}
SPINNER_TYPES = {"horizontal_spinner", "vertical_spinner", "drum"}


class Obj:
    """Attribute access over a dict with defaults."""

    def __init__(self, data: dict | None, defaults: dict):
        data = dict(data or {})
        for k, v in defaults.items():
            val = data.get(k, None)
            if val is None:
                val = v() if callable(v) else v
            setattr(self, k, val)
        self._extra = {k: v for k, v in data.items() if k not in defaults}

    def to_dict(self) -> dict:
        out = {}
        for k, v in self.__dict__.items():
            if k == "_extra":
                continue
            out[k] = _plain(v)
        out.update(self._extra)
        return out


def _plain(v):
    if isinstance(v, Obj):
        return v.to_dict()
    if isinstance(v, list):
        return [_plain(x) for x in v]
    if isinstance(v, dict):
        return {k: _plain(x) for k, x in v.items()}
    return v


def _obj(defaults):
    return lambda d: None if d is None else Obj(d, defaults)


Joint = _obj({"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": [0.0, 0.0, 0.0], "min": 0.0, "max": 0.0, "default": 0.0})
Tensioner = _obj({"kind": "none", "adjustable": False, "anchors": list})
Belt = _obj({"pulleys": list, "kind": "o_ring", "length_mm": None, "width_mm": 0.0, "thickness_mm": 0.0})
Weapon = _obj({
    "kind": "none", "motor": None, "cells": None, "reduction": None, "spin_axis": None,
    "supported_both_ends": False, "locking_bar": None,
    "spin_dir": None,  # "cw"/"ccw" (or -1/+1) about spin_axis by the right-hand rule: ccw/+1 = positive rotation
})

PART_DEFAULTS = {
    "id": "", "kind": "structure", "catalog": None, "material": None, "process": None, "shape": None,
    # New in the build123d port: a Python model file (relative to the spec) whose `build(**params)` returns a build123d solid.
    "model": None, "params": dict,
    "at": lambda: [0.0, 0.0, 0.0], "rot": lambda: [0.0, 0.0, 0.0], "parent": None, "joint": None,
    "mass_g": None, "slicer_mass_g": None, "scale_mass_g": None, "solid_fraction": None, "color": None, "label": None,
    "marked": False, "tool_free": False, "sharp": False, "cover": None, "retained": None, "fused_with": None,
    "weapon": None, "tensioner": None, "belt": None, "tyre_of": None, "no_tyre_reason": None, "actuation": None,
    "tethered": False, "actuated_by": None, "ports": dict,
    # Motion group (kinematics checks): `rotates_with` names a rotating group (any label, usually the jointed part id);
    # `fixed: true` declares the part static. Both inferred when absent.
    "rotates_with": None, "fixed": None,
}


def Part(d: dict) -> Obj:
    p = Obj(d, PART_DEFAULTS)
    p.joint = Joint(p.joint) if isinstance(p.joint, dict) else p.joint
    p.tensioner = Tensioner(p.tensioner) if isinstance(p.tensioner, dict) else p.tensioner
    p.belt = Belt(p.belt) if isinstance(p.belt, dict) else p.belt
    p.weapon = Weapon(p.weapon) if isinstance(p.weapon, dict) else p.weapon
    return p


Fastener = _obj({
    "id": "", "designation": "", "at": lambda: [0.0, 0.0, 0.0], "dir": lambda: [0.0, 0.0, -1.0], "through": list,
    "threads_into": None, "tool": None, "removable": False, "head": None,
    "waive": dict,  # {"<check id or prefix>": "<reason citing RVRN/RVnn/FSn>"}: see checks/waiver.py
})
Wire = _obj({"id": "", "from": "", "to": "", "awg": None, "kind": "signal", "slack_mm": None, "via": list})   # via: waypoints [[x,y,z],...] the route passes in order
Electronics = _obj({"failsafe": False, "weapon_remote_disable": False, "radio": None, "cells": None})
Connection = _obj({"a": "", "b": "", "method": "", "reason": "", "interference_mm": None, "mechanical_key": False})
AllowOverlap = _obj({"a": "", "b": "", "max_depth_mm": None, "reason": ""})
Claim = _obj({"id": "", "text": "", "metric": "", "op": "<=", "value": 0.0})


def _name_tyres(parts):
    """A rim of kind `wheel` with a part of kind `tyre` on it: the tyre is what touches the floor, so it is the wheel every
    check looks for and the rim is its hub. Both spellings of one robot are then judged alike."""
    kind = {p.id: p for p in parts}
    for p in parts:
        rim = kind.get(p.tyre_of)
        if str(p.kind).lower() in ("tyre", "tire") and rim is not None:
            p.kind = "wheel"
            if rim.kind == "wheel":
                rim.kind = "wheel_hub"


# top-level keys the checks read from the raw spec, beside the fields of `Spec`
TOP_KEYS = ("overlay", "params", "reference_copy", "proven_design", "requirements", "gears", "linkages", "cluster", "weapon_lock", "archetype",
            "archetype_params", "photos", "reference_cad", "reference_bom", "reference_doc", "harness", "review", "targets", "generator")
LISTS = ("parts", "fasteners", "wires", "connections", "allow_overlap", "claims", "teardown")
TABLES = ("electronics", "start_pose", "calibration", "sim")


def schema_keys() -> dict:
    """{section: its field names} of a spec."""
    kinds = {"parts": Part, "fasteners": Fastener, "wires": Wire, "connections": Connection, "allow_overlap": AllowOverlap, "claims": Claim,
             "electronics": Electronics, "joint": Joint, "weapon": Weapon, "belt": Belt, "tensioner": Tensioner}
    out = {k: {f for f in make({}).__dict__ if f != "_extra"} for k, make in kinds.items()}
    return {**out, "spec": {*Spec({}).to_dict(), "teardown", "sim", *TOP_KEYS}}


def _shaped(d):
    """The sections have the JSON type the fields are read as; says which one does not."""
    if not isinstance(d, dict):
        raise ValueError("the spec must be a JSON object")
    for k in LISTS:
        v = d.get(k)
        if v is not None and not (isinstance(v, list) and all(isinstance(x, dict) for x in v)):
            raise ValueError(f"`{k}` must be a list of objects: [{{...}}, {{...}}]")
    for k in TABLES:
        if d.get(k) is not None and not isinstance(d[k], dict):
            raise ValueError(f"`{k}` must be an object")


# {what the value must be: the fields that hold it}, per section. Not listed: the fields `validity` itself judges
# (at, rot, dir, joint) and free ones (shape, params, ports).
_TYPES = {
    "spec": {"text": "name profile robot_type locomotion", "true or false": "can_run_inverted", "a number": "ground_z"},
    "parts": {"text": "id kind catalog material process model parent color label retained fused_with tyre_of cover no_tyre_reason actuated_by rotates_with",
              "a number": "mass_g slicer_mass_g scale_mass_g solid_fraction", "true or false": "marked tool_free sharp tethered fixed",
              "an object": "weapon belt tensioner", "three numbers": "actuation"},
    "weapon": {"text": "kind motor locking_bar", "a number": "cells reduction", "true or false": "supported_both_ends", "three numbers": "spin_axis"},
    "belt": {"text": "kind", "a number": "length_mm width_mm thickness_mm", "a list of texts": "pulleys"},
    "tensioner": {"text": "kind", "true or false": "adjustable"},
    "fasteners": {"text": "id designation threads_into tool head", "true or false": "removable", "a list of texts": "through", "three numbers": "at",
                  "an object": "waive"},
    "wires": {"text": "id from to kind", "a number": "awg slack_mm"},
    "electronics": {"true or false": "failsafe weapon_remote_disable", "text": "radio", "a number": "cells"},
    "connections": {"text": "a b method reason", "a number": "interference_mm", "true or false": "mechanical_key"},
    "allow_overlap": {"text": "a b reason", "a number": "max_depth_mm"},
    "claims": {"text": "id text metric op", "a number": "value"},
}


def _number(v) -> bool:
    return isinstance(v, numbers.Real) and not _bool(v)


def _bool(v) -> bool:
    return type(v).__name__ in ("bool", "bool_")  # numpy's too


_IS = {
    "text": lambda v: isinstance(v, str), "a number": _number, "true or false": _bool, "an object": lambda v: isinstance(v, (dict, Obj)),
    "three numbers": lambda v: not isinstance(v, (str, dict)) and hasattr(v, "__len__") and len(v) == 3 and all(_number(x) for x in v),
    "a list of texts": lambda v: isinstance(v, (list, tuple)) and all(isinstance(x, str) for x in v),
}


def _typed(d):
    """Every field has the type it is read as. A wrong one used to crash a check, or to count as true: `"failsafe": "false"`."""
    def look(x, section, where):
        for want, names in _TYPES[section].items():
            for k in names.split():
                v = x.get(k)
                if v is not None and not _IS[want](v):
                    raise ValueError(f"{where}`{k}` must be {want}, not {v!r}")

    look(d, "spec", "")
    look(d.get("electronics") or {}, "electronics", "electronics: ")
    for section in ("parts", "fasteners", "wires", "connections", "allow_overlap", "claims"):
        for i, x in enumerate(d.get(section) or []):
            where = f"{section}[{i}]" + (f" (`{x['id']}`)" if isinstance(x.get("id"), str) else "")
            look(x, section, f"{where}: ")
            for sub in ("weapon", "belt", "tensioner") if section == "parts" else ():
                if isinstance(x.get(sub), dict):
                    look(x[sub], sub, f"{where} {sub}: ")


class Spec:
    def __init__(self, d: dict, base_dir: str | Path | None = None):
        d = d if d is not None else {}
        _shaped(d)
        d = dict(d)
        if d.get("overlay"):  # declarative settings overlay (robot/overlay.py): a variant robot without code edits
            from . import overlay as _ov

            d = _ov.apply(d, d["overlay"], base_dir=base_dir)
        if d.get("params"):  # {"P": "src/x/params.py"}: `at`/`rot` entries may be expressions of model params
            d = _eval_exprs(d, base_dir)
        if any(isinstance(p, dict) and p.get("mate") for p in (d.get("parts") or [])):
            from .cad import mates  # parts placed by constraints (robot/cad/mates.py)

            d = mates.apply(d)
        _typed(d)
        self.raw = d
        self.base_dir = Path(base_dir) if base_dir else Path.cwd()
        self.name = d.get("name") or ""
        self.profile = d.get("profile") or ""
        self.robot_type = TYPE_ALIASES.get(d.get("robot_type"), d.get("robot_type") or "wedge")
        self.locomotion = d.get("locomotion") or "roller"
        self.parts = [Part(p) for p in (d.get("parts") or [])]
        _name_tyres(self.parts)
        self.fasteners = [Fastener(f) for f in (d.get("fasteners") or [])]
        self.wires = [Wire(w) for w in (d.get("wires") or [])]
        self.electronics = Electronics(d.get("electronics") or {})
        self.can_run_inverted = bool(d.get("can_run_inverted") or False)
        self.allow_overlap = [AllowOverlap(a) for a in (d.get("allow_overlap") or [])]
        self.connections = [Connection(c) for c in (d.get("connections") or [])]
        self.claims = [Claim(c) for c in (d.get("claims") or [])]
        self.start_pose = dict(d.get("start_pose") or {})
        self.ground_z = d.get("ground_z")
        self.calibration = dict(d.get("calibration") or {})
        self.sim = dict(d.get("sim") or {})  # fight-sim description (robot/fight/profile.py)
        # declared teardown moves: [{"parts": [ids], "dir": [x, y, z], "reason": ...}] - parts that come off together
        # (a fork pinned in a wedgelet slot) in the real service order; the assembly check tries them as one move.
        # "path": [[dx, dy, dz] mm, ..., [x, y, z] way out] instead of "dir" for a part that leaves in several straight moves
        self.teardown = [dict(t) for t in (d.get("teardown") or [])]

    def part(self, pid):
        for p in self.parts:
            if p.id == pid:
                return p
        return None

    @property
    def is_spinner(self) -> bool:
        return self.robot_type in SPINNER_TYPES

    def to_dict(self) -> dict:
        known = {
            "name": self.name, "profile": self.profile, "robot_type": self.robot_type, "locomotion": self.locomotion,
            "parts": [p.to_dict() for p in self.parts], "fasteners": [f.to_dict() for f in self.fasteners],
            "wires": [w.to_dict() for w in self.wires], "electronics": self.electronics.to_dict(),
            "can_run_inverted": self.can_run_inverted, "allow_overlap": [a.to_dict() for a in self.allow_overlap],
            "connections": [c.to_dict() for c in self.connections], "claims": [c.to_dict() for c in self.claims],
            "start_pose": self.start_pose, "ground_z": self.ground_z, "calibration": self.calibration,
            **({"teardown": self.teardown} if self.teardown else {}),
            **({"sim": self.sim} if self.sim else {}),
        }
        # checks also read keys of `raw` that have no field here (weapon_lock, reference_copy, cluster ...); expressions,
        # overlays and mates are already worked into the parts, so their instructions must not run again
        rest = {k: v for k, v in self.raw.items() if k not in known and k not in ("overlay", "params")}
        return {**json.loads(json.dumps(rest)), **known}

    def copy(self) -> "Spec":
        return Spec(json.loads(json.dumps(self.to_dict())), self.base_dir)


def _no_constant(name):
    raise ValueError(f"{name} is not a number a spec may hold")


def load(path: str | Path) -> Spec:
    path = Path(path)
    try:
        data = json.loads(path.read_text(), parse_constant=_no_constant)
    except (OSError, ValueError) as e:
        raise ValueError(f"{path} is not a valid spec: {e}") from e
    if not isinstance(data, dict):
        raise ValueError(f"{path} is not a JSON object")
    from . import profile

    s = Spec(data, path.parent)
    profile.named(s.profile)  # an unknown rules profile is an error of the file, said before any work is done
    s.path = path
    return s


def finite(v) -> bool:
    try:
        return all(math.isfinite(float(x)) for x in v)
    except (TypeError, ValueError):
        return False


def _eval_exprs(d, base_dir):
    """Evaluate string entries of parts[].at / rot / fasteners[].at / dir against the spec's `params` modules
    ({"alias": "path/params.py"}), with robot.params_override active, so a part placed by `"P.switch_y()"` moves
    together with the pocket and holes the model code derives from the same master."""
    import copy
    from . import params_override as po

    d = copy.deepcopy(d)
    base = Path(base_dir) if base_dir else Path.cwd()
    ns = {"math": math}
    for alias, f in d["params"].items():
        fp = Path(f)
        ns[alias] = po.load_file(fp if fp.is_absolute() else base / fp)

    def ev(v, where):
        if isinstance(v, str):
            try:
                return float(eval(v, {"__builtins__": {}}, ns))  # noqa: S307  spec author's own expression
            except Exception as e:  # noqa: BLE001
                raise ValueError(f"{where}: cannot evaluate `{v}`: {e}") from e
        return v

    for key in ("parts", "fasteners"):
        for p in d.get(key) or []:
            if not isinstance(p, dict):
                continue
            for k in ("at", "rot", "dir"):
                if isinstance(p.get(k), list):
                    p.setdefault("_expr", {})[k] = list(p[k])
                    p[k] = [ev(v, f"{p.get('id')}.{k}") for v in p[k]]
    return d
