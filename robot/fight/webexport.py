"""Export robots for the browser fight game (web/fight): rigid groups with true mass/inertia/hulls + fight profile.

    python -m robot.fight.webexport robots/revron/spec.json ... --out web/fight/robots

Masses: wheels/tyres the catalogue gives no mass get 3 g; every non-weapon group of a robot under the 150 g class limit is
then scaled up to it (the CAD model omits electronics/wiring mass). Weapon mass stays as modelled, and a robot over the limit
keeps its real mass: `mass_raw_g` and `mass_scale` say what was done.
A robot the game cannot run (`problems`) is not written, and the command exits 1.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np

from .. import catalog
from .. import spec as spec_mod
from ..sim import model as model_mod
from ..sim.model import solid_verts
from . import hazards, materials, physics, profile, wobble
from .arena import _prep, sector_pieces

TOTAL_KG = 0.150
FAST = False
N10_GCM_RPM = 150.0 * 2200.0  # stall torque x speed of the catalogue's 1 A-stall N10; same motor, other gearbox -> torque ~ 1/rpm


def _shuffle(sp, m):
    """Cam-and-foot (shuffle) drive: turn each camshaft and its feet into moving groups instead of letting them ride on the chassis.

    By part id: `cam_<side><i>` turns inside `foot_<side><i>`; `guide_<side>` (part or fastener) is the fixed pin in the feet's slots;
    `drive_<side>` is the gearmotor, optionally geared to the camshaft (spec `gears`, `gear_<side>` on the shaft). Returns
    [{group, guide, motor, feet: [{group, center}]}] (m) or [] when any piece is missing (the game then uses its stand-in drive).
    """
    if sp.locomotion not in ("walker", "shuffler"):
        return []
    parts = {p.id: p for g in m.groups for p in g.parts}
    owner = {p.id: g for g in m.groups for p in g.parts}
    spec_parts = {p.id: p for p in sp.parts}
    out = []
    for side in sorted({i[4] for i in parts if re.fullmatch(r"cam_[a-z]\d+", i)}):
        ids = sorted(i[4:] for i in parts if re.fullmatch(rf"cam_{side}\d+", i))
        shaft = owner[f"cam_{ids[0]}"]
        fast = next((f for f in sp.raw.get("fasteners") or [] if f.get("id") == f"guide_{side}"), None)
        if f"guide_{side}" in parts:
            v = parts[f"guide_{side}"].verts
            guide = (v.min(axis=0) + v.max(axis=0)) / 2
        elif fast:
            guide = np.asarray(fast["at"], float) * 1e-3
        else:
            return []
        entry = catalog.find(getattr(spec_parts.get(f"drive_{side}"), "catalog", None) or "")
        props = (entry.props or {}) if entry else {}
        if shaft.axis is None or any(f"foot_{i}" not in parts or owner[f"foot_{i}"].axis is None for i in ids) or not props.get("rpm_nominal"):
            return []
        v_nom, rpm = float(props.get("nominal_v", 6.0)), float(props["rpm_nominal"])
        stall = float(props.get("stall_torque_gcm") or N10_GCM_RPM / rpm) * 9.80665e-5
        for gr in sp.raw.get("gears") or []:
            if owner.get(gr.get("b")) is shaft:
                n = gr["teeth_b"] / gr["teeth_a"]
                rpm, stall = rpm / n, stall * n
        feet = []
        for i in ids:
            v = parts[f"cam_{i}"].verts  # the hull of a cam disc is a cylinder: its centre is the journal centre
            feet.append({"group": owner[f"foot_{i}"].name, "center": np.round((v.min(axis=0) + v.max(axis=0)) / 2, 6).tolist()})
        motor = physics.drive_motor({"drive": {"motor": {"no_load_rad_s": rpm * 2 * np.pi / 60, "stall_Nm": stall}}}, shaft.name, v_nom=v_nom)
        out.append({"group": shaft.name, "guide": np.round(guide, 6).tolist(), "motor": motor, "feet": feet})
    for c in out:  # only once every side is complete
        m.group(c["group"]).kind = "cam"
        for f in c["feet"]:
            m.group(f["group"]).kind = "foot"
    return out


def problems(doc) -> list:
    """What would crash or cripple this robot in the game: [text]."""
    out = []
    groups = doc["groups"]
    names = [g["name"] for g in groups]
    out += [f"two groups are named `{n}`" for n in sorted({n for n in names if names.count(n) > 1})]
    ids = [p["id"] for g in groups for p in g["parts"]]
    out += [f"two hulls are named `{n}`" for n in sorted({n for n in ids if ids.count(n) > 1})]
    moving = {g["name"] for g in groups if g["pivot"] is not None}
    lf = doc["lifter"]
    lifts = {lf["group"], *lf.get("others", [])} if lf else set()
    out += [f"lifter group `{n}` does not move" for n in sorted(lifts - moving)]
    spin = [g["name"] for g in groups if g["kind"] == "weapon" and g["name"] not in lifts]
    if spin and not doc["weapon"]:
        out.append(f"weapon `{spin[0]}` has neither a speed nor a lifter")
    if doc["weapon"] and not spin:
        out.append("weapon speed without a spinning weapon")
    out += [f"`{g['name']}` has no motor" for g in groups if (g["kind"] == "wheel" or g["name"] in spin) and g["name"] not in doc["motors"]]
    nw = sum(g["kind"] == "wheel" for g in groups)
    if nw < 2 and doc["locomotion"] not in ("walker", "shuffler"):
        out.append(f"only {nw} wheel joint(s), so it cannot drive")
    for g in groups:
        nums = [g["mass"], *g["com"], *g["inertia"], *(g["pivot"] or []), *(g["axis"] or [])]
        if not np.isfinite(nums).all() or g["mass"] <= 0:
            out.append(f"group `{g['name']}` has no usable mass or place")
    return out


def light_wheels(model, kg=3e-3):
    """A wheel group the catalogue gives (almost) no mass weighs `kg`, and its inertia grows with it."""
    for g in model.groups:
        if g.kind == "wheel" and g.mass < 1e-3:
            for p in g.parts:
                new = kg / len(g.parts)
                p.inertia = p.inertia * (new / p.mass) if p.mass > 0 else p.inertia
                p.mass = new


def export(spec_path, out_dir):
    sp = spec_mod.load(spec_path)
    m = model_mod.load(spec_path, fast=FAST)
    prof = profile.build(sp, m)
    shuffle = _shuffle(sp, m)
    m = _prep(m, prof)
    if prof.lifter:
        prof.lifter = dict(prof.lifter, lock=list(prof.lifter.get('lock', [])))
    light_wheels(m)
    raw_g = sum(g.mass for g in m.groups) * 1000
    wm = sum(g.mass for g in m.groups if g.kind == "weapon")
    rest = sum(g.mass for g in m.groups if g.kind != "weapon")
    k = max(1.0, (TOTAL_KG - wm) / rest) if rest > 0 else 1.0  # up only: an overweight robot stays overweight
    groups = []
    for g in m.groups:
        s = k if g.kind != "weapon" else 1.0
        com, I = g.com, g.inertia * s
        pieces = []
        for p in g.parts:
            ps = [p]
            if g.kind == "weapon":
                ps = sector_pieces(p, g.pivot, g.axis)
            mname, pkind = prof.materials.get(p.id, (None, p.kind))
            mu, e = materials.props(mname, pkind)
            for q in ps:
                pieces.append({"id": q.id, "part": p.id, "kind": q.kind, "mu": mu, "e": e, "com": np.round(p.com, 5).tolist(), "verts": np.round(solid_verts(q.verts), 5).ravel().tolist()})
        groups.append({"name": g.name, "kind": g.kind, "mass": g.mass * s, "com": com.round(6).tolist(),
                       "inertia": [I[0, 0], I[1, 1], I[2, 2], I[0, 1], I[0, 2], I[1, 2]],
                       "pivot": None if g.pivot is None else np.asarray(g.pivot).round(6).tolist(),
                       "axis": None if g.axis is None else np.asarray(g.axis).round(6).tolist(),
                       "parts": pieces, "break_N": prof.breakable.get(g.name) if g.kind == "loose" else None})
    lo, hi = m.bounds()
    raw = prof.raw or {}
    motors = {}
    for g in m.groups:
        if g.kind == "wheel":
            mo = physics.drive_motor(raw, g.name)
        elif g.kind == "cam":
            mo = next(c["motor"] for c in shuffle if c["group"] == g.name)
        elif g.kind == "weapon":
            mo = physics.weapon_motor(raw, g.name)
        else:
            continue
        motors[g.name] = {"ke": mo.ke, "r20": mo.r20, "i_max": mo.i_max, "c_th": mo.c_th, "r_th": mo.r_th, "t_cut": mo.t_cut}
    bat = physics.battery(raw)
    wob, _ = wobble.params(sp)
    coms = {p.id: p.com for g in m.groups for p in g.parts}
    kinds = {p.id: p.kind for g in m.groups for p in g.parts}
    wires = []
    for w in sp.raw.get("wires") or []:
        a, b = str(w.get("from", "")).split(".")[0], str(w.get("to", "")).split(".")[0]
        if a in coms and b in coms:
            pts = [coms[a]] + [np.asarray(v, float) * 1e-3 for v in (w.get("via") or [])] + [coms[b]]
            wires.append({"id": w.get("id"), "ends": [a, b], "kinds": [kinds.get(a, ""), kinds.get(b, "")],
                          "pts": np.round(np.asarray(pts), 5).tolist()})
    hz = hazards.params(prof)
    name = Path(spec_path).parent.name
    doc = {"id": name, "name": (sp.name or name).split(" (")[0], "robot_type": prof.robot_type,
           "forward": [float(v) for v in prof.forward], "strategy": prof.strategy, "locomotion": sp.locomotion,
           "drive": {"max_rad_s": prof.drive_max, "torque_Nm": prof.drive_torque},
           "weapon": {"omega": prof.weapon_omega, "torque_Nm": prof.weapon_torque} if prof.weapon_omega else None,
           "lifter": prof.lifter, "can_run_inverted": prof.can_run_inverted,
           "bounds": [lo.round(5).tolist(), hi.round(5).tolist()], "groups": groups,
           "motors": motors, "battery": {"cells": bat.cells, "mah": bat.mah, "r_int": bat.r_int},
           "wobble": wob, "blade_tc": float((raw.get("weapon") or {}).get("blade_tc", 4e-4)),
           "danger": [list(map(float, d)) for d in prof.danger], "hazards": hz, "wires": wires,
           "switches": {pid: np.round(coms[pid], 5).tolist() for pid, k in kinds.items() if k == "switch"},
           "part_kinds": kinds, "part_coms": {k: np.round(v, 5).tolist() for k, v in coms.items()},
           "mass_g": round(sum(g["mass"] for g in groups) * 1000, 1), "mass_raw_g": round(raw_g, 1), "mass_scale": round(k, 3)}
    if shuffle:
        doc["shuffle"] = [{k: v for k, v in c.items() if k != "motor"} for c in shuffle]
    bad = problems(doc)
    if bad:
        raise ValueError("; ".join(bad))
    out = Path(out_dir) / f"{name}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, separators=(",", ":")))
    return out, doc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("specs", nargs="+")
    ap.add_argument("--out", default="web/fight/robots")
    a = ap.parse_args()
    failed = 0
    for s in a.specs:
        try:
            o, d = export(s, a.out)
            print(o, d["mass_g"], "g", [(g["name"], g["kind"], len(g["parts"])) for g in d["groups"]], o.stat().st_size // 1024, "KB")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(s, "FAILED", type(e).__name__, str(e)[:200])
    raise SystemExit(1 if failed else 0)
