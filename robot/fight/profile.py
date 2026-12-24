"""Per-robot fight description: what the sim needs to know about a robot beyond its CAD.

Read from the spec's optional `sim` block, with derived defaults (each default is reported, so the `sim` check group can
say what a robot still has to declare). Robot frame: the verifier's (mm in the spec, m here), +z up.

spec "sim" block (all optional; see robot/docs/FIGHT.md):
  forward      [x, y]  robot-frame driving direction (default [0, 1])
  drive        {"max_rad_s": 230, "torque_Nm": 0.05}                   wheel motor speed + torque cap
  weapon       {"rpm": 15000, "torque_Nm": 0.12, "spin": 1}          spinner target speed, motor torque, sign
  lifter       {"group": "flipper", "up_rad": 1.2, "down_rad": 0, "torque_Nm": 0.25, "lock": ["horn"]}
  danger       [{"deg": 0, "half_deg": 60, "reach_mm": 80}]           arcs (robot frame, 0 = forward) opponents avoid
  breakable    {"part_id": break_N | {"break_N": .., "material": ..}}  override of the fastener-derived weld limits
  strategy     "spinner" | "lifter" | "pusher" | "flanker"             which brain drives it
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

BREAKABLE_KINDS = ("armor", "wedge", "fork", "plate")
SPINNER_TYPES = ("vertical_spinner", "horizontal_spinner", "drum", "spinner", "undercutter", "eggbeater", "drisk", "bar", "hspin_bar")
LIFTER_TYPES = ("flipper", "lifter")

# Per-fastener pull-out / shear limit (N) when the part is held by screws. Hand values, to be replaced by the OpenRadioss
# table (robot/fight/data/impact_table.json): M2 thread-forming in PLA ~150 N, M2 into brass heat-set ~250 N,
# M3 heat-set ~400 N, through-bolt with nut ~ bolt shear (M2 Al ~400 N, M3 steel ~1500 N).
FASTENER_N = {"M2": 220.0, "M2.5": 300.0, "M3": 400.0, "M4": 700.0}
UNFASTENED_N = 120.0  # glued / clipped / press-fit plate with no fastener through it


@dataclass
class Profile:
    name: str
    robot_type: str
    forward: np.ndarray
    strategy: str
    drive_max: float = 230.0
    drive_torque: float = 0.05
    weapon_omega: float = 0.0
    weapon_torque: float = 0.12
    lifter: dict | None = None
    spinners: list = field(default_factory=list)  # names of the groups that spin (empty: built without a model)
    danger: list = field(default_factory=list)  # [(center rad, half width rad, reach m)] robot frame, 0 = forward
    breakable: dict = field(default_factory=dict)  # part id -> break force N
    can_run_inverted: bool = False
    defaults: list = field(default_factory=list)  # fields filled by a default (reported by the sim check)
    materials: dict = field(default_factory=dict)  # part id -> (material, kind) from the spec
    raw: dict = field(default_factory=dict)  # the spec's sim block as written (motors, battery, wobble)

    @property
    def heading0(self) -> float:
        return math.atan2(self.forward[1], self.forward[0])

    def lifts(self, group: str) -> bool:
        """The lifter servo moves this group."""
        return self.lifter is not None and group in (self.lifter.get("group"), *self.lifter.get("others", []))


def _fastener_limits(spec):
    out = {}
    for f in spec.raw.get("fasteners") or []:
        des = str(f.get("designation") or "M2")
        size = des.split("x")[0]
        n = FASTENER_N.get(size, 250.0)
        for pid in f.get("through") or []:
            out[pid] = out.get(pid, 0.0) + n
    return out


SERVO_S_PER_60 = {"servo_cs07": 0.12, "servo_cs07_no_ears": 0.12, "servo_kst_ds215mg": 0.05, "servo_sb2272mg": 0.032}  # s/60 deg
SERVO_DERATE = 0.8  # rated stall torque is at the nominal voltage on a full pack; hold the lifter at 80%


def _servo_and_range(spec, lf):
    """Lifter torque and slew from the real servos (catalogue stall torque, s/60 deg) and its stroke from the hinge joint's
    min/max. Declared `sim.lifter` fields win."""
    from .. import catalog

    g = lf.get("group")
    servos = [p for p in spec.parts if p.kind == "servo"]
    mine = [p for p in servos if g and (g in p.id)] or servos
    ts, sp = [], []
    for p in mine:
        e = catalog.find(getattr(p, "catalog", None) or "")
        t = (e.props or {}).get("stall_torque_kgcm") if e else None
        if t:
            ts.append(float(t) * 0.0980665 * SERVO_DERATE)
            sp.append(math.radians(60.0) / SERVO_S_PER_60.get(e.id, 0.1))
    if ts:
        lf.setdefault("torque_Nm", round(sum(ts) / len(ts), 4))
        lf.setdefault("speed_rad_s", round(sum(sp) / len(sp), 2))
    hp = next((p for p in spec.parts if p.joint is not None and (p.id == g or p.rotates_with == g)), None)
    if hp is not None:
        j = hp.joint
        lo, hi, df = (math.radians(float(getattr(j, k, d) or 0.0)) for k, d in (("min", 0.0), ("max", 0.0), ("default", 0.0)))
        if hi != lo:
            up = hi if abs(hi - df) >= abs(lo - df) else lo
            lf.setdefault("down_rad", df)
            lf.setdefault("up_rad", up)


def _role(spec, g):
    """"spinner" or "lifter": how the moving weapon group `g` is driven. The joint decides (a full turn spins, a limited stroke
    lifts); the robot type and the weapon's declared kind settle what the joint leaves open."""
    from ..checks.arm_sweep import FULL_TURN_DEG, is_arm
    from ..checks.rotor import spins

    ids = {p.id for p in g.parts}
    kinds = [p.weapon for p in spec.parts if p.id in ids and p.weapon is not None]
    arm, spin = any(map(is_arm, kinds)), any(map(spins, kinds))
    hp = next((p for p in spec.parts if p.joint is not None and (p.id == g.name or p.rotates_with == g.name)), None)
    lo, hi = (getattr(hp.joint, "min", None), getattr(hp.joint, "max", None)) if hp is not None else (None, None)
    full = None if lo is None or hi is None else float(hi) - float(lo) >= FULL_TURN_DEG
    if spec.robot_type in SPINNER_TYPES:
        return "lifter" if arm and not spin and full is False else "spinner"
    if spec.robot_type in LIFTER_TYPES:
        return "spinner" if spin and not arm and full is not False else "lifter"
    if full is None:
        return "lifter" if arm and not spin else "spinner"
    return "spinner" if full else "lifter"


def build(spec, model=None) -> Profile:
    sim = dict(spec.raw.get("sim") or {})
    dflt = []

    def get(k, v):
        if k in sim:
            return sim[k]
        dflt.append(k)
        return v

    rt = spec.robot_type
    moving = [g for g in (model.groups if model is not None else []) if g.pivot is not None and g.kind != "wheel"]
    roles = {g.name: _role(spec, g) for g in moving if g.kind == "weapon"}
    main = max((g for g in moving if g.name in roles), key=lambda g: g.mass, default=None)
    by_joint = roles[main.name] if main is not None and rt not in SPINNER_TYPES and rt not in LIFTER_TYPES else None
    fwd = np.asarray(get("forward", [0.0, 1.0]), float)
    fwd = fwd / (np.linalg.norm(fwd) or 1.0)
    strategy = get("strategy", "spinner" if rt in SPINNER_TYPES or by_joint == "spinner" else "lifter" if rt in LIFTER_TYPES or by_joint == "lifter" else "pusher")
    drive = get("drive", {})
    p = Profile(spec.name or "robot", rt, fwd, strategy, float(drive.get("max_rad_s", 230.0)),
                float(drive.get("torque_Nm", 0.05)), can_run_inverted=bool(spec.can_run_inverted))
    p.spinners = [n for n, role in roles.items() if role == "spinner"]
    if rt in SPINNER_TYPES or p.spinners:
        w = get("weapon", {})
        p.weapon_omega = float(w.get("rpm", 15000.0)) * 2 * math.pi / 60 * float(w.get("spin", 1))
        p.weapon_torque = float(w.get("torque_Nm", 0.12))
    if rt in LIFTER_TYPES or "lifter" in roles.values():
        lf = dict(get("lifter", {}))
        mv = [g for g in moving if g.name not in p.spinners]
        cand = [g for g in mv if g.kind == "weapon"] or mv  # the lifting surface is the part marked weapon, else any mover
        if cand and lf.get("group") not in [g.name for g in mv]:  # declared/default name names no moving group: take the mover
            lf["group"] = max(cand, key=lambda g: g.mass).name
        if cand:  # siblings (two hoops, twin arms) swing together with the lifting group
            lf.setdefault("others", [g.name for g in cand if g.name != lf.get("group")])
        _servo_and_range(spec, lf)
        lf.setdefault("group", "flipper")
        lf.setdefault("up_rad", 1.2)
        lf.setdefault("down_rad", 0.0)
        lf.setdefault("torque_Nm", 0.25)
        lf.setdefault("lock", [])
        if model is None or cand:
            p.lifter = lf
        else:  # nothing on it can move: it has no lifter to right itself with
            dflt.append("lifter.group")
    dz = get("danger", None)
    if dz is None:
        half = {"spinner": 70, "lifter": 40, "pusher": 30}.get(strategy, 40)
        reach = {"spinner": 0.09, "lifter": 0.07}.get(strategy, 0.05)
        dz = [{"deg": 0.0, "half_deg": half, "reach_mm": reach * 1000}]
    p.danger = [(math.radians(d.get("deg", 0.0)), math.radians(d.get("half_deg", 45.0)), d.get("reach_mm", 80.0) / 1000)
                for d in dz]
    lim = _fastener_limits(spec)
    over = sim.get("breakable") or {}
    if "breakable" not in sim:
        dflt.append("breakable")
    for part in spec.parts:
        if part.kind in BREAKABLE_KINDS or part.id in over:
            o = over.get(part.id)
            if isinstance(o, dict):
                o = o.get("break_N")
            p.breakable[part.id] = float(o if o is not None else lim.get(part.id, UNFASTENED_N))
    p.defaults = dflt
    p.raw = sim
    p.materials = {pt.id: ((pt.raw.get("material") if hasattr(pt, "raw") else getattr(pt, "material", None)), pt.kind)
                   for pt in spec.parts}
    return p


def requirements(spec) -> list:
    """[(field, problem)] for things a fight sim cannot run without or must not guess. Used by checks/sim.py."""
    sim = spec.raw.get("sim")
    if sim is None:
        return [("sim", "no `sim` block: forward, drive, weapon/lifter and danger arcs are all guessed")]
    out = []
    rt = spec.robot_type
    if "forward" not in sim:
        out.append(("sim.forward", "driving direction not declared"))
    if rt in SPINNER_TYPES and not (sim.get("weapon") or {}).get("rpm"):
        out.append(("sim.weapon.rpm", "spinner without a target weapon speed"))
    if rt in LIFTER_TYPES:
        lf = sim.get("lifter") or {}
        for k in ("group", "up_rad"):
            if k not in lf:
                out.append((f"sim.lifter.{k}", "lifter group / stroke not declared"))
        g = lf.get("group")
        if g and not any(pp.rotates_with == g for pp in spec.parts):
            out.append(("sim.lifter.group", f"no part rotates_with '{g}'"))
    for pid in (sim.get("breakable") or {}):
        if spec.part(pid) is None:
            out.append((f"sim.breakable.{pid}", "unknown part id"))
    for k, v in (sim.get("breakable") or {}).items():
        n = v.get("break_N") if isinstance(v, dict) else v
        if not isinstance(n, (int, float)) or n <= 0:
            out.append((f"sim.breakable.{k}", "break_N must be a positive number"))
    return out
