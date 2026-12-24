"""Electrical and weapon numbers: tip speed, stored energy, ESC and battery limits (port of power.rs)."""

from __future__ import annotations

import math

import numpy as np

from .. import xform
from ..finding import BLOCKER, WARNING, fail, ok
from . import rotor
from .arm_sweep import SPIN_WEAPONS, is_arm

G = "power"


def spin_axis(w, r, i):
    """(origin, unit axis) of a weapon body in the world: its placement origin and `weapon.spin_axis` (default local Z)."""
    b = w.bodies[i]
    if b.part_idx is None:
        return None
    wd = r.parts[b.part_idx].part.weapon
    if wd is None:
        return None
    local = np.asarray(wd.spin_axis if wd.spin_axis is not None else [0.0, 0.0, 1.0], float)
    return b.M[:3, 3].copy(), xform.norm(xform.apply_dir(b.M, local))


def rim_radius(body, origin, axis) -> float:
    q = body.mesh.vertices - origin
    perp = q - np.outer(q @ axis, axis)
    return float(np.linalg.norm(perp, axis=1).max()) if len(q) else 0.0


def esc_of(r, motor_id):
    """The ESC wired to a motor (resolved part), or None."""
    escs = {q.part.id: q for q in r.parts if q.part.kind == "esc"}
    for wi in r.spec.wires:
        ends = [str(e or "").split(".")[0] for e in (wi.__dict__.get("from"), wi.to)]
        if motor_id in ends:
            other = ends[1 - ends.index(motor_id)]
            if other in escs:
                return escs[other]
    return None


ARM_MIN_REDUCTION = 10.0  # a brushless motor drives an arm only through a gearbox at least this ratio


def arm_actuator(r, rp):
    """power.weapon_motor for a hinged weapon (lifter, flipper, axe, hammer): it needs an actuator that can hold and
    push, not a kV. `weapon.motor` (else the part's `actuated_by`) must name a catalog servo, a geared DC motor, or a
    brushless motor behind `weapon.reduction` >= ARM_MIN_REDUCTION. Returns (finding, stall amps | "unknown" | None)."""
    pid, wd = rp.part.id, rp.part.weapon
    aid = wd.motor or rp.part.actuated_by
    act = next((m for m in r.parts if aid is not None and m.part.id == aid), None)
    what = f"{wd.kind} `{pid}`"
    fix = ("Add a catalog servo (e.g. `servo_cs07`) or geared motor and name it in `weapon.motor` (or `actuated_by`); "
           "a brushless motor needs `weapon.reduction` >= " + f"{ARM_MIN_REDUCTION:g}.")
    if act is None:
        why = f"names actuator {aid!r}, which is not a part" if aid else "has no actuator (`weapon.motor` / `actuated_by`)"
        return fail("power.weapon_motor", G, BLOCKER, "Hinged weapon has no actuator", f"{what} {why}.").on(pid).fix(fix), None
    if act.cat is None:
        return (fail("power.weapon_motor", G, BLOCKER, "Hinged weapon actuator is not a catalog part",
                     f"{what} is driven by `{act.part.id}`, which has no catalog entry, so its torque and current are unknown.")
                .on(pid, act.part.id).fix(fix), None)
    props, kind = act.cat.props, act.cat.kind
    red = float(wd.reduction if wd.reduction is not None else 1.0)
    if kind == "ram":   # pneumatic: needs gas and a valve, and no part may see more than its rated pressure
        train = {m.cat.kind: m for m in r.parts if m.cat is not None}
        miss = [k for k in ("gas_tank", "valve") if k not in train]
        if miss:
            return (fail("power.weapon_motor", G, BLOCKER, "Pneumatic weapon has no complete gas train",
                         f"{what} is driven by ram `{act.part.id}` but the robot has no " + ", ".join(miss) + ".")
                    .on(pid, act.part.id).fix("Add a catalog gas tank and valve."), None)
        source = train.get("regulator")
        bar = float((source.cat.props.get("out_bar") if source else train["gas_tank"].cat.props.get("pressure_bar")) or 0)
        weak = [m for m in (act, train["valve"]) if bar > float(m.cat.props.get("max_bar") or 0)]
        if weak:
            return (fail("power.weapon_motor", G, BLOCKER, "Gas pressure is above a part's rating",
                         f"{what} runs at {bar:g} bar; " + ", ".join(f"`{m.part.id}` takes {m.cat.props.get('max_bar')} bar" for m in weak) + ".")
                    .on(pid, *[m.part.id for m in weak]).fix("Fit a regulator or fill the tank to less."), None)
        force = math.pi * (float(props.get("bore_mm") or 0) / 2) ** 2 * bar * 0.1
        return ok("power.weapon_motor", G, "Hinged weapon has a pneumatic ram",
                  f"{what} is driven by `{act.part.id}` ({act.cat.id}, {force:.0f} N at {bar:g} bar).").on(pid, act.part.id), None
    if kind == "servo" or (kind == "motor" and props.get("kv") is None):
        sc = props.get("stall_current_a")
        f = ok("power.weapon_motor", G, "Hinged weapon has a servo or gearmotor",
               f"{what} is driven by `{act.part.id}` ({act.cat.id}, {kind}).").on(pid, act.part.id)
        return f, (float(sc) if kind == "servo" and sc is not None else ("unknown" if sc is None else None))
    if props.get("kv") is not None and red >= ARM_MIN_REDUCTION:
        return ok("power.weapon_motor", G, "Hinged weapon has a geared motor",
                  f"{what} is driven by `{act.part.id}` through a {red:g}:1 reduction.").on(pid, act.part.id), None
    return (fail("power.weapon_motor", G, BLOCKER, "Hinged weapon needs a servo or gearmotor",
                 f"{what} is driven by `{act.part.id}` ({act.cat.id}, {kind}"
                 + (f", {red:g}:1" if props.get("kv") is not None else "") + "); a lifter or flipper needs a servo, a geared DC "
                 f"motor or a brushless motor behind a >= {ARM_MIN_REDUCTION:g}:1 gearbox to hold and push.")
            .on(pid, act.part.id).fix(fix), None)


def run(ctx):
    r, w = ctx.r, ctx.world
    out = []
    cells = r.spec.electronics.cells
    if cells is None:
        cells = next((rp.cat.props.get("cells") for rp in r.parts if rp.cat is not None and rp.cat.kind == "battery"
                      and rp.cat.props.get("cells") is not None), None)
    cells = float(cells if cells is not None else 2.0)
    weapon_current, counted = 0.0, set()
    stored = set()  # rotors whose energy is in `spinups`: two weapon parts on one rotor are spun up once
    actuator_current = 0.0  # servos driving hinged weapons (gearmotors are counted with the drive motors below)
    spinups = []  # (part id, stored energy J at fighting speed, typical current A) per weapon, for the runtime estimate
    missing_current = []  # motors whose current draw is unknown: the peak is then a lower bound, never a pass
    for rp in r.parts:
        if rp.part.kind != "weapon" or rp.part.weapon is None:
            continue
        pid, wd = rp.part.id, rp.part.weapon
        i = w.index(pid)
        if i is None:
            ctx.not_checked.append(f"Weapon `{pid}` tip speed and energy: it has no body in the world")
            continue
        if is_arm(wd):
            f, amps = arm_actuator(r, rp)
            out.append(f)
            if amps == "unknown":
                missing_current.append(f.parts[-1] if f.parts else pid)
            elif amps:
                actuator_current += amps
            continue
        motor = next((m for m in r.parts if wd.motor is not None and m.part.id == wd.motor), None)
        kv = motor.cat.props.get("kv") if motor is not None and motor.cat is not None else None
        if kv is None:
            out.append(fail("power.weapon_motor", G, BLOCKER, "Weapon has no motor with a known kV",
                            f"`{pid}` names motor {wd.motor!r}; it must be a catalog brushless motor so speed can be computed.")
                       .on(pid).fix("Set `weapon.motor` to a `weapon_motor` part that uses a catalog entry with kV."))
            continue
        mc = motor.cat.props.get("max_current_a")
        if motor.cat.props.get("max_current_assumed"):
            ctx.not_checked.append(f"`{motor.part.id}`: its maker gives no maximum current; {mc:g} A is assumed")
        if mc is None:
            missing_current.append(motor.part.id)
        elif motor.part.id not in counted:
            weapon_current += float(mc)
        first = motor.part.id not in counted  # two weapons geared to one motor share its current
        counted.add(motor.part.id)
        ratio = max(float(wd.reduction if wd.reduction is not None else 1.0), 0.01)
        wcells = float(wd.cells if wd.cells is not None else cells)
        rpm = r.profile.max_cell_v * wcells * float(kv) / ratio  # AWS 5e: no-load speed
        rot = rotor.of(ctx, rp)
        if rot is None:
            ctx.not_checked.append(f"Weapon `{pid}` tip speed: no spin axis")
            continue
        axis, rmax = rot.axis, rot.radius
        tip = rpm * (2.0 * rmax) * math.pi * 60.0 / 1_609_344.0
        ctx.metrics[f"tip_speed_mph.{pid}"] = tip
        ctx.metrics[f"weapon_rpm.{pid}"] = rpm
        if tip > ctx.metrics.get("tip_speed_mph", 0.0):
            ctx.metrics["tip_speed_mph"] = tip
        ctx.metrics.setdefault("weapon_rpm", rpm)
        # a declared archetype names the spinner family (combat_ground.FAMILIES): "vspin" / "hspin" tell the
        # impact group which trade-offs apply (gyro lift, hop); an undeclared spec keeps the measured-axis name
        # ("vertical" = spin axis vertical, i.e. a horizontal spinner; unknown/tilted axes fail closed downstream).
        from .combat_ground import family
        _fam = family(r.spec)[0]
        orientation = _fam if _fam in ("vspin", "hspin") else ("vertical" if abs(float(axis[2])) > 0.7 else "horizontal")
        ctx.metrics.setdefault("weapon_orientation", orientation)
        limit = r.profile.max_tip_speed_mph
        if tip > limit:
            out.append(fail("power.tip_speed", G, BLOCKER, "Weapon tip is too fast",
                            f"{rpm:.0f} rpm at {2 * rmax:.0f} mm diameter gives {tip:.0f} mph at the tip; the limit is {limit:.0f} mph.")
                       .on(pid).expect(f"<= {limit:.0f} mph", f"{tip:.0f} mph")
                       .fix("Add a reduction (`weapon.reduction` above 1), fit a lower kV motor, use fewer cells or a smaller disc."))
        else:
            out.append(ok("power.tip_speed", G, "Tip speed is legal", f"{rpm:.0f} rpm at {2 * rmax:.0f} mm diameter is {tip:.0f} mph (limit {limit:.0f})."))
        iner = rot.inertia
        if iner is None:
            ctx.not_checked.append(f"Weapon `{pid}` stored energy: no material density")
            continue
        if rot.unknown:
            ctx.not_checked.append(f"Weapon `{pid}` stored energy leaves out {', '.join(rot.unknown)}: no material density")
        omega = rpm * rotor.FIGHT_SPEED * 2.0 * math.pi / 60.0
        energy = 0.5 * iner * omega * omega
        ctx.metrics[f"weapon_energy_j.{pid}"] = energy
        ctx.metrics[f"weapon_inertia_kgm2.{pid}"] = iner
        if energy > ctx.metrics.get("weapon_energy_j", 0.0):      # with two weapons the numbers are the stronger one's
            ctx.metrics.update(weapon_energy_j=energy, weapon_inertia_kgm2=iner, weapon_rpm=rpm, weapon_orientation=orientation,
                               weapon_main=pid)
        turning = frozenset(rot.ids)
        spinups.append((pid, 0.0 if turning in stored else energy, motor.cat.props.get("typ_current_a", mc) if first else 0.0))
        stored.add(turning)
        if energy < 3.0:
            out.append(fail("power.weapon_energy", G, WARNING, "Weapon stores very little energy",
                            f"About {energy:.1f} J at 85% of no-load speed; competitive ant spinners store 10 to 50 J. It will bounce off armour.")
                       .on(pid).fix("Make the weapon heavier toward the rim, larger, or spin it faster (within the tip speed limit)."))
        else:
            out.append(ok("power.weapon_energy", G, "Weapon stores useful energy", f"About {energy:.1f} J at 85% of no-load speed."))
    bat_rp = next((rp for rp in r.parts if rp.part.kind == "battery"), None)
    if bat_rp is not None and bat_rp.cat is None:
        ctx.not_checked.append(f"Battery `{bat_rp.part.id}` current rating: not a catalog battery")
    if bat_rp is not None and bat_rp.cat is not None:
        bp = bat_rp.cat.props
        mah, c = float(bp.get("capacity_mah", 0.0) or 0.0), float(bp.get("c_rating", 0.0) or 0.0)
        max_a = mah / 1000.0 * c
        # Peak = every drive motor stalled (pushing match, wheels blocked) plus the weapon at its rated maximum.
        drive = 0.0
        for rp in r.parts:
            if rp.part.kind != "motor":
                continue
            sc = rp.cat.props.get("stall_current_a") if rp.cat is not None else None
            if sc is None:
                missing_current.append(rp.part.id)
            else:
                drive += float(sc)
        peak = drive + weapon_current + actuator_current
        ctx.metrics["peak_current_a"] = peak
        if missing_current:
            ids = ", ".join(f"`{x}`" for x in missing_current)
            out.append(fail("power.current_unknown", G, WARNING, "Motor current draw unknown",
                            f"{ids} {'has' if len(missing_current) == 1 else 'have'} no stall or maximum current in the catalog; "
                            f"the {peak:.1f} A peak leaves {'it' if len(missing_current) == 1 else 'them'} out.")
                       .on(*missing_current).fix("Use catalog motors with a stall current (drive) or max current (weapon)."))
            ctx.not_checked.append(f"Battery peak current: no current data for {', '.join(missing_current)}")
        if max_a > 0 and peak > max_a:
            out.append(fail("power.battery", G, WARNING, "Battery may sag under peak load",
                            f"Estimated peak {peak:.1f} A against a {max_a:.1f} A rating ({_n(mah)} mAh x {_n(c)} C); the voltage will collapse in a hit.")
                       .fix("Use a bigger or higher-C pack, or a motor that draws less."))
        elif max_a > 0 and not missing_current:
            out.append(ok("power.battery", G, "Battery covers peak current", f"Peak {peak:.1f} A within the {max_a:.1f} A rating."))
        elif max_a <= 0:
            ctx.not_checked.append(f"Battery `{bat_rp.part.id}` current rating: catalog has no capacity or C rating")
    out += runtime(ctx, bat_rp, cells, spinups)
    return out


# Match duty cycle (per motor) for the runtime estimate. Drive: pushing or stalled 15% of the time, cruising at about a
# third of stall current 50%, idle the rest. Weapon: one full spin-up from rest every SPINUP_EVERY_S (each big hit or
# flip dumps most of the stored energy), held at speed against windage and bearing drag at HOLD_FRAC of its typical
# current while powered, coasting with the throttle off WEAPON_COAST of the match. Spin-up charge comes from the stored
# energy, not a current guess: Q = E / (eta * V).
# Calibrated against a real fighting robot (2026-10 reference audit): RVRN/Revron, 150 g BE1806 drisk + 2x N10, wins
# 3 min UK antweight fights on a 2S 180 mAh pack. The old weapon hold (40% of the motor's 8 A typical current, throttle on
# 80% of the match) alone came to ~130 mAh, which said that robot cannot finish a fight. Measured antweight practice: a
# 1806-class outrunner holding a ~30 g rotor at speed draws ~1.5 A (windage + bearings, = 20% of typical current), and
# drivers have the weapon off or coasting about half the match (after self-hits, while repositioning, pinned, between
# exchanges). Drive and spin-up terms were already in line with logged antweight packs and are kept.
DRIVE_PUSH, DRIVE_CRUISE, DRIVE_CRUISE_FRAC = 0.15, 0.50, 0.35
SPINUP_EVERY_S, SPINUP_EFF, HOLD_FRAC, WEAPON_COAST = 10.0, 0.6, 0.2, 0.5
ELEC_A = 0.1  # receiver, ESC logic, LED
USABLE = 0.8  # never run a LiPo below about 20% left


def runtime(ctx, bat_rp, cells, spinups):
    r = ctx.r
    fight = float(r.profile.fight_s)
    need = fight * float(r.profile.runtime_margin)
    if bat_rp is None:
        ctx.not_checked.append("Battery runtime: no battery part")
        return []
    mah = float((bat_rp.cat.props.get("capacity_mah") if bat_rp.cat is not None else None) or 0.0)
    if mah <= 0:
        ctx.not_checked.append(f"Battery runtime: `{bat_rp.part.id}` has no catalog capacity")
        return [fail("power.runtime", G, WARNING, "Not checked: battery runtime", f"`{bat_rp.part.id}` has no capacity (mAh) in the catalog.")
                .on(bat_rp.part.id).fix("Use a catalog battery with `capacity_mah`.")]
    v = 3.7 * cells
    unknown = []
    drive_a = 0.0
    for rp in r.parts:
        if rp.part.kind != "motor":
            continue
        pr = rp.cat.props if rp.cat is not None else {}
        sc = pr.get("stall_current_a")
        if sc is None:
            unknown.append(rp.part.id)
            continue
        nl = float(pr.get("no_load_current_a") or 0.0)
        drive_a += DRIVE_PUSH * float(sc) + DRIVE_CRUISE * max(DRIVE_CRUISE_FRAC * float(sc), nl)
    weapon_c = 0.0  # coulombs per fight
    for pid, energy, typ in spinups:
        if typ is None:
            unknown.append(pid)
            continue
        weapon_c += (fight / SPINUP_EVERY_S) * energy / (SPINUP_EFF * v)
        weapon_c += HOLD_FRAC * float(typ) * fight * (1.0 - WEAPON_COAST)
    for rp in r.parts:  # a weapon whose energy could not be computed is not in spinups
        if rp.part.kind == "weapon" and rp.part.weapon is not None and rp.part.weapon.kind in SPIN_WEAPONS \
                and rp.part.id not in {s[0] for s in spinups} and rp.part.id not in unknown:
            unknown.append(rp.part.id)
    if unknown:
        ctx.not_checked.append(f"Battery runtime: no current or energy data for {', '.join(unknown)}")
        return [fail("power.runtime", G, WARNING, "Not checked: battery runtime",
                     f"No current or stored-energy figure for {', '.join(f'`{x}`' for x in unknown)}, so the match draw is unknown.")
                .on(bat_rp.part.id, *unknown).fix("Use catalog motors with stall/typical current and give the weapon a material.")]
    used_c = drive_a * fight + weapon_c + ELEC_A * fight
    usable_c = mah / 1000.0 * 3600.0 * USABLE
    run_s = usable_c / used_c * fight
    ctx.metrics["runtime_min"] = run_s / 60.0
    used_mah = used_c / 3.6
    detail = (f"{_n(mah)} mAh x {USABLE:.0%} usable lasts about {run_s / 60:.1f} min of fighting "
              f"(per {fight / 60:g} min fight: drive {drive_a * fight / 3.6:.0f} mAh, weapon spin-ups and hold {weapon_c / 3.6:.0f} mAh, "
              f"electronics {ELEC_A * fight / 3.6:.0f} mAh = {used_mah:.0f} mAh).")
    if run_s < need:
        return [fail("power.runtime", G, BLOCKER, "Battery does not last the fight",
                     detail + f" A fight is {fight / 60:g} min and the pack must cover it with {r.profile.runtime_margin - 1:.0%} margin.")
                .on(bat_rp.part.id).expect(f">= {need / 60:.2f} min", f"{run_s / 60:.2f} min")
                .fix(f"Fit a pack of at least {used_mah * r.profile.runtime_margin / USABLE:.0f} mAh, or lower the load (smaller weapon, lower kV).")]
    return [ok("power.runtime", G, "Battery lasts the fight", detail)]


def _n(x):
    """Rust's f64 Display: integers print without a decimal point."""
    return str(int(x)) if float(x).is_integer() else repr(float(x))
