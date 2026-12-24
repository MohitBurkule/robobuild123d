"""The verification pipeline: one module per group of checks, all feeding one Report.

Each group module exposes `run(ctx) -> list[Finding]`. A group that is missing or raises is fail-closed: it becomes a
blocker finding (`checks.crashed`) or a warning (`checks.missing`) and is listed under NOT CHECKED, so a clean report can
never come from a check that did not run.
"""

from __future__ import annotations

import importlib
import os
import time
import traceback
from dataclasses import dataclass, field, replace

import json
import pickle
import sys

from .. import cache, profile, world as world_mod
from ..finding import BLOCKER, WARNING, Report, fail
from ..spec import Spec

# Bumped whenever a check is added or changed. 7 = the Rust crate's revision; 8 adds belt/fork tension (python port); 9 adds
# wheel running clearance, wheel exposure, targets, fused/key/tape/press-fit evidence, stall-current battery peak.
CHECKS_REVISION = 68  # 68: a robot's own Python runs in a child process, a reference counts when its files are there, reasons are sentences and sources addresses, dates or files, `mass_g` needs a material or a source, a wheel is a wheel whatever its kind, uncatalogued bought parts carry only the thread that is modelled; 67: the upside-down, blade-wobble and floor-reach rules look at everything that spins, a weapon without a speed of its own does not borrow the other one's, two weapon parts on one rotor are spun up once, a weapon ESC must hold the steady current; 66: brownout goes by the lowest supply the maker of the receiver gives, a wire to a drive ESC carries its motors only, a plug sold on its pack has the maker's rating; 65: walls and inside corners of `fused_with` parts are judged on the whole print, joint.head_ground looks at the head and not the tip, the load on weapon shafts, bearings and uprights grows with the weapon's hit, supports are found round the shaft (a bearing's bore had hidden them), motor face screws are measured in real tapped holes, mesh corners no longer crowd the points of what is seen from outside; 64: what is seen of electronics from outside is measured on evenly spread points, not on mesh corners; declared linkages are turned together, stored pictures are compared with the parts of today, part colours with the photo; 63: tip speed, energy, balance, battery gap and floor margin are those of everything that spins, two weapons keep the stronger one's numbers, spin-up uses the weapon's own ESC, gyro lift uses half the track, servos count as loads and need a supply, motors on one ESC channel add up at the pack's voltage, Malenki Nano is 1.8 A a channel, one runtime model, thin walls that lean, sealed voids in machined parts, a floor set above the wheels, spinners on a moving arm; 62: the volume baseline moves only with a pass and is kept per folder, a stale wiring or teardown baseline runs the real group, a robustness sweep that finished nothing is no pass; 61: declared masses must fit the model, waivers cite the robot's own reference and never cover measured strength, allow_overlap is a fit (2 mm, no wall through a wall), a copy needs source and photos, ratings above the catalogue need a datasheet, misspelt words and joints without range are errors, only a run of every design group can pass; 60: a front part is also judged as one piece with what it is fused to, and what hangs on it does not support it; 59: a thin sticker is a warning, clear parts a photo hardly shows (`see_through`) stay out of the outline; 58: a low front part is judged by its bending stress however thick it is, on the piece that carries the load and with its hollows, a printed nose shown in a photo (`printed_front`) is a warning; 57: craft group, spinner-in-motion checks (spin_dyn), ground.pitch_rest, integrity.nonempty, exposed motors only on copies of proven robots, a printed thread needs its pilot; 56: the main bodies of two builds are compared by exact volume, voxel cells of the template-copy check no longer merge; 54: a blade or fork is known by its shape and place (a thin low front lip), not by its name, for the side-hit bending check; 53: teardown and overlap checks work on solids cut down to the neighbourhood (same results, faster), a flanged F683 is not read as a 683; 52: sheet bent at r >= 10 t is rolled (short ends, holes in the arc), a catalogue switch with a lever travel counts as a slide switch; 51: a slide switch flat in a side wall may throw sideways, thread engagement is counted from the sunk head; 50: a joint angle per photo (`pose`), teardown moves with several legs (`path`), `not_robot` polygons may surround the robot; 49: `not_robot` polygons name other objects in a photo; a countersunk head is seated by its cone, unknown drive currents are reported and not judged; 48: corner sections look triangles up by cell (same results, faster); a declared motor shaft is measured inside the motor only (a thicker prop thread outside the bell); 47: weapons on bearings round a shaft that stands still (tapped ends, bearings in the rotor, spacer tubes), the main body of a photo build is compared on a grid fine enough for sheet; 46: the photo camera search aligns cropped outlines and ends with a polish at full width, the ungeared rest of a limited group sweeps only its range, ring, shell and eggbeater weapons get every spinner check, MR63 may be 2.0 or 2.5 mm wide, a blade fixed to a split motor's bell runs on that motor; 45: a gear pair is turned only through its joints' travel, a photo build may carry its own weapon facts; 44: tool_access honours `access_before`, the pack limit is where the 5 V regulator gives out (2.75 V per cell, 3.3 on 1S) and HV packs start at their own voltage, a robot that rests pitched on its front is judged in that pose, parts that swing past each other are no joint for sharp corners, a blade on its motor's bell is a warning for archetype.disc_supported on a sourced copy; 43: a sourced reference copy may lean its weapon axis up to 20 deg (warning); 42: a photo of another build is scored on that build (`build` in REFERENCE.json), a modelled or surface nut is probed as such, a wire's first run at its motor's own phase port may pass that motor's bell; 41: a limited hinge (swinging arm) is a moving chassis for the plates, motors and spinners mounted on it, and its floor clearance follows its joint range; 40: declared gear pairs (`gears`) are turned together at their ratio instead of colliding in the sweeps; 39: bolt_pullout samples the thread, not the pilot hole; a rotor on its motor bell is a warning on a sourced copy; weapon width covers the whole rotor; an undeclared joint sweeps a full turn past wires; 38: likeness fits a pinhole camera to each photo (photocam) and needs IoU 0.87 (0.80 with flat cameras); 37: a split outrunner bell uses the motor tap limit, a stub axle bolted to the weapon counts as a support; 36: distance, inside and ray queries through robot.meshq (libigl), a point exactly on a surface is never inside (was random); sharp_corner reads one bend at a time and skips closed rings; 35: wire.spans_rotation accepts a hinge with a declared limited range when slack_mm covers the arc; 34: combat and coverage groups registered again and spinner.reach blocks again (lost in robot PRs on 2026-11-19), solids measured correctly under manifold3d 4; 33: any limited revolute joint (hinged forks, flaps) sweeps only its declared range in wire.rotor_clearance, and rotor_groups' 5-tuple callers fixed (wire_review/electrical/realworld crashed); 32 merges dev's rev 22 (hinged weapons judged by declared joint range, servo/gearmotor actuator, no printed-tooth rule in arm_sweep) into the blitz line; 31 completes the seam-aware cut_breakout: the ring points the mating half does not carry as
# material may fall into material one of its declared cuts removed (a split-plane shaft bore opening into the tyre
# slot or the motor pocket was misread as a breakout); declared voids now carry the ring too, real free-edge breakouts
# still fail
# 30 made cut_breakout seam-aware (a bore tangent to a clamshell split plane is judged against one half alone and read
# as a breakout; the ring at r + lim is checked against mating structural solids, so a hole the mating half carries
# across the seam passes while a real edge breakout still fails); 29 refines intent first_contact to sub-step bisection (surface sampling could miss the last sub-millimetre and report the next 0.05 grid step); 26 adds rf (receiver/antenna placement, G6), traction (COM over the drive contact patch, G9) and builder (design vs the builder machine/shelf/tools/budget, E3); 25 merges batch B (engagement G3, tool_access G4, wire_care G5) and batch C (rest F3, clearance G8, service F6); 24 adds requirements; 23 adds thermal and impact; 21 adds waiver_audit, geom, dfm; 20 adds robust; 19 adds visual and wire.render_wires; 18 adds integrity; 17 merges fix-T; 15 adds param and sharp_corner; 14 adds the design-review groups; 13 adds intent; 12 adds threat; 10 adds internal; 11 adds bom and connection.cover_fasteners


# Every group, its kind (design | parity) and tier (inner | full | nightly) live in registry.py; GROUPS is the old
# (module, deep_only) view of it, in run order (same order as the Rust crate, plus `tension` before `assembly`).
from . import registry  # noqa: E402
from .registry import DESIGN, PARITY, TIERS  # noqa: E402,F401
from .sidework import SIDE, SideWork  # noqa: E402

GROUPS = [(g.name, g.deep_only) for g in registry.REGISTRY]

# `--only claims` is a pseudo-group: it evaluates spec claims and pulls in the groups that measure their metrics.
CLAIMS_GROUP = "claims"
# metric (exact name or "prefix.") -> group that measures it
CLAIM_METRIC_GROUPS = {"mass_": "mass", "part_mass_g.": "mass", "footprint_mm": "legal", "ground_z": "ground",
                       "com_": "mass", "cog_height_mm": "dynamics", "tip_angle_": "dynamics", "driven_weight_share": "dynamics",
                       "arch_": "architecture", "combat.": "combat", "archetype.": "archetype", "coverage.": "coverage"}


def claim_groups(spec) -> list:
    """Groups that must run so every claim's metric is measured."""
    out = []
    for c in spec.claims:
        for k, g in CLAIM_METRIC_GROUPS.items():
            if (c.metric == k or c.metric.startswith(k)) and g not in out:
                out.append(g)
    return out


def effective_only(spec, only):
    """`only` with the claim-metric groups added when the `claims` pseudo-group is requested."""
    if not only or CLAIMS_GROUP not in only:
        return only
    return list(only) + [g for g in claim_groups(spec) if g not in only]

MODULE = {"param": "param_lint", "geom": "geom_sanity"}  # group name -> module file when they differ


@dataclass
class Options:
    step_mm: float = 0.4  # grid step for sampled measures
    deep: bool = True  # run the slow sweeps (joint ranges, wiring routes, disassembly)
    strict_catalog: bool = False  # estimated catalog masses count as unverified in the pass/fail decision
    fast: bool = False  # coarse tessellation and grids (quick iteration); verdicts near limits may move
    only: list | None = None  # run only these groups (debugging); wins over `tier`
    skip_groups: list | None = None  # groups to leave out of the run, whoever asked for them
    tier: str | None = None  # inner | full | nightly (registry.py); None = every group, as before tiers existed
    parity: str = "both"  # "both" | "no" (skip parity groups) | "only" (run just the parity groups)
    combined: bool = False  # the old gate: parity blockers flip `ok` too


@dataclass
class Ctx:
    r: world_mod.Resolved
    world: world_mod.World
    opts: Options
    metrics: dict = field(default_factory=dict)
    routes: list = field(default_factory=list)
    captive: dict = field(default_factory=dict)  # part id -> blocking part ids (from interference)
    assembly: list = field(default_factory=list)
    not_checked: list = field(default_factory=list)


def tag(found, name):
    """Stamp the findings of registry group `name` with their kind (design | parity); returns them."""
    for f in found:
        f.kind = registry.kind_of(name, f.id)
    return found


def group_stats(rep, owned, sel=None):
    """Fill rep.groups (kind, tier, time, how it ran, counts) from [(group, how, findings)], and rep.not_run."""
    for name, how, found in owned:
        g = registry.INFO.get(name)
        t = rep.timings_s.get(f"proxy.{name}" if how == "proxy" else name)
        rep.groups[name] = {"kind": g.kind if g else DESIGN, "tier": g.tier if g else None, "time_s": t, "how": how,
                            "blockers": sum(1 for f in found if not f.passed and f.severity == BLOCKER),
                            "warnings": sum(1 for f in found if not f.passed and f.severity == WARNING),
                            "passed": sum(1 for f in found if f.passed)}
    full = {n for n, g in registry.INFO.items() if g.kind == DESIGN and g.tier != registry.NIGHTLY}
    rep.unjudged = sorted(full - {name for name, how, _ in owned if how != "proxy"})
    if sel is not None:
        rep.not_run = [x for x in sel.not_run if x["group"] not in rep.groups]


STALE = "stale"


def _proxy(ctx, name, rep, sel):
    """Inner tier: judge slow group `name` with its robot.proxy stand-in. None when it cannot run (no baseline), STALE when
    the last full run no longer describes this design."""
    from .. import proxy

    pg = registry.INFO[name].proxy
    base = proxy.load_baseline(ctx.r.spec.name, base_dir=ctx.r.spec.base_dir) if pg in ("assembly", "wiring") else {}
    if pg in ("assembly", "wiring") and not base.get("routes" if pg == "wiring" else "assembly"):
        if pg == "wiring" and not ctx.r.spec.wires:
            rep.timings_s[f"proxy.{pg}"] = 0.0
            return []  # nothing to route: the full group would judge nothing either
        sel.not_run.append({"group": name, "kind": DESIGN, "tier": registry.INFO[name].tier,
                            "reason": "its proxy replays the last full run and there is none yet: run --tier full once"})
        return None
    found, t = proxy.run(ctx, [pg], None, base)
    rep.timings_s.update(t)
    if base and any(not f.passed and f.severity == BLOCKER for f in found):
        return STALE  # the design moved away from the last full run, which says nothing about whether it works: judge it in full
    return found


def verify(spec: Spec, opts: Options | None = None) -> Report:
    opts = opts or Options()
    r = world_mod.resolve(spec, fast=opts.fast)
    return verify_resolved(r, opts)


def verify_resolved(r, opts: Options) -> Report:
    from . import validity

    rep = Report(name=r.spec.name, profile=r.profile.name)
    findings = []
    from .. import progress as _pg
    _pg.reset()
    t0 = time.time()
    valid = validity.run(r, findings)
    rep.timings_s["validity"] = round(time.time() - t0, 3)
    ctx = None
    base_key = _base_key(r, opts) if cache.enabled() else None
    sel = registry.select(opts.tier, opts.parity, effective_only(r.spec, opts.only), opts.deep, getattr(opts, "skip_groups", None))
    rep.tier, rep.gate = (None if opts.only else opts.tier), ("combined" if opts.combined else "design")
    owned = []  # (group, how it ran, its findings) for the per-group table
    # a group listed in GROUPS but not registered (a build without it) still runs fail-closed, as it always did
    unregistered = {n for n, _ in GROUPS if n not in registry.INFO and (not opts.only or n in opts.only)}
    if sel.filtered and not opts.only:  # a tier is an `only` list: claims and disasm already know how to read one
        opts = replace(opts, only=list(sel.run))
    if valid:
        ctx = Ctx(r, world_mod.World.start(r), opts)
        side = SideWork(r, opts, [n for n in SIDE if n in sel.run and n not in sel.proxies and not _cached(n, r, opts, base_key)])
        for name, _deep_only in GROUPS:
            stale = False
            if name in sel.proxies:
                t0 = time.time()
                try:
                    found = _proxy(ctx, name, rep, sel)
                except Exception as e:  # noqa: BLE001 - fail closed, as a full group does
                    found = [fail("checks.crashed", "checks", BLOCKER, "A check crashed",
                                  f"the fast proxy of `{name}` raised {type(e).__name__}: {e}. Its verdicts are unknown.")]
                    rep.timings_s[f"proxy.{name}"] = round(time.time() - t0, 3)
                stale = found is STALE
                if found is not None and not stale:
                    findings.extend(tag(found, name))
                    owned.append((name, "proxy", found))
                    ctx.not_checked.append(f"`{name}`: judged by its fast proxy only (inner tier); a pass is a strong hint, "
                                           f"not a verdict. Run --tier full for the real group")
                    _progress(name, t0, "proxy", findings)
                if not stale:
                    continue
            if not stale and name not in sel.run and name not in unregistered:
                continue
            t0 = time.time()
            try:
                mod = importlib.import_module(f".{MODULE.get(name, name)}", __name__)
            except ModuleNotFoundError:
                findings.append(fail("checks.missing", "checks", WARNING, "Check group not available",
                                     f"The `{name}` checks are not in this build; nothing in that group was judged."))
                ctx.not_checked.append(f"Check group `{name}` is not available in this build")
                continue
            gkey = _group_key(name, r, opts, base_key)
            hit = cache.get("group", gkey) if gkey else None
            if hit is not None and not cache.is_missing(hit):
                found, delta = hit
                findings.extend(tag(found, name))
                owned.append((name, "cached", found))
                for k, v in delta.items():
                    setattr(ctx, k, v)
                rep.timings_s[name] = round(time.time() - t0, 3)
                _progress(name, t0, "cached", findings)
                continue
            before = _snapshot(ctx) if gkey else None
            try:
                found = side.run(name, mod, ctx)
                findings.extend(tag(found, name))
                owned.append((name, "ran", found))
                if gkey:
                    after = _snapshot(ctx)
                    delta = {k: getattr(ctx, k) for k, v in after.items() if before.get(k) != v}
                    bad = [k for k in delta if isinstance(after[k], tuple)]
                    if bad:
                        print(f"  [not cached] {name}: writes unpicklable {', '.join(bad)}", flush=True)
                    else:
                        cache.put("group", gkey, (found, delta))
            except Exception as e:  # noqa: BLE001 - fail closed, never crash the report
                findings.append(fail("checks.crashed", "checks", BLOCKER, "A check crashed",
                                     f"`{name}` raised {type(e).__name__}: {e}. Its verdicts are unknown.")
                                .fix(f"This machine lacks the Python package `{e.name}`; the design is not at fault. Run `robot doctor`."
                                     if isinstance(e, ModuleNotFoundError) else
                                     "Report this; the spec may hold geometry the check cannot handle."))
                ctx.not_checked.append(f"Check group `{name}` crashed: {type(e).__name__}")
                tag(findings[-1:], name)  # a crashed parity group is a parity blocker, a crashed design group a design one
                owned.append((name, "crashed", findings[-1:]))
                if os.environ.get("ROBOT_DEBUG"):
                    traceback.print_exc()
            rep.timings_s[name] = side.took.get(name, round(time.time() - t0, 3))
            _progress(name, t0, "ran", findings)
        side.close()
        findings.extend(validity.claims(ctx))
        rep.routes = ctx.routes
        rep.assembly = ctx.assembly
        rep.mass = getattr(ctx, "mass_lines", [])
    rep.findings = findings
    exceptions = apply_exceptions(r.spec, findings)
    rep.metrics = ctx.metrics if ctx else {}
    rep.checks_revision = CHECKS_REVISION
    rep.not_checked = not_checked(r, opts) + (ctx.not_checked if ctx else ["Every geometric check: the spec is not valid"])
    rep.bench_checklist = []
    group_stats(rep, owned, sel if sel.filtered else None)
    if r.profile.name not in profile.COMPETITION:
        rep.unjudged.append(f"every limit of the competition (profile `{r.profile.name}` is easier)")
    if sel.filtered and rep.not_run and not (opts.tier is None and opts.parity == "both"):
        rep.not_checked.append(f"NOT RUN in this tier: {len(rep.not_run)} check groups (listed under `not_run`): "
                               + ", ".join(x["group"] for x in rep.not_run))
    rep.finish()
    from .. import autohelp  # measured context, mass budget, jiggle proposal: always, so nobody forgets a tool
    autohelp.enrich(rep, ctx, r)
    if ctx is not None and (rep.routes or rep.assembly) and not r.fast and cache.enabled():
        _store_baseline(r.spec, rep)
    rep.summary.update(exceptions)
    return rep


def apply_exceptions(spec, findings) -> dict:
    """Waivers and reference-copy rules, applied to the findings in place; returns what the summary says about them."""
    from . import copymode, waiver

    out = {}
    waivers = waiver.apply(spec, findings)
    if waivers:
        out["waivers"] = waivers
    relaxed = copymode.apply(spec, findings)
    if relaxed:
        out["copy_mode"] = {"copy_of": copymode.declared(spec), "relaxed": relaxed}
    return out


def _store_baseline(spec, rep):
    """Keep this run's routes / teardown order, if their groups had no blocker, where the inner tier's proxies find them (robot.proxy.baseline_path)."""
    from dataclasses import asdict

    from .. import proxy

    try:
        p = proxy.baseline_path(spec.name, spec.base_dir)
        old = json.loads(p.read_text()) if p.is_file() else {}
        clean = lambda g: not rep.groups.get(g, {}).get("blockers")
        new = {"routes": ([asdict(x) for x in rep.routes] if clean("wiring") else None) or old.get("routes") or [],
               "assembly": ([asdict(x) for x in rep.assembly] if clean("assembly") else None) or old.get("assembly") or []}
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(new))
    except Exception:  # noqa: BLE001 - a convenience for later inner runs, never a reason to fail this one
        pass


_SKIP = ("r", "world", "opts", "_hub_kin")  # _hub_kin: lazy kinematics cache, rebuilt on demand


def _snapshot(ctx) -> dict:
    """Pickled bytes of every context field a group may write (None when a field cannot be pickled)."""
    out = {}
    for k, v in vars(ctx).items():
        if k in _SKIP:
            continue
        try:
            out[k] = pickle.dumps(v, protocol=pickle.HIGHEST_PROTOCOL)
        except Exception:  # noqa: BLE001 - tracked by identity; a group that replaces it is not cached
            out[k] = ("unpicklable", id(v))
    return out


def _base_key(r, opts) -> str:
    """Everything every group can read: all sources, the spec, every part's geometry key, options."""
    o = dict(vars(opts))  # includes `only`: a group's verdicts depend on which groups ran before it
    return cache.h(cache.code_hash(), json.dumps(r.spec.raw, sort_keys=True, default=str), cache.referenced_hash(r.spec.raw, r.spec.base_dir),
                   [p.geom.key for p in r.parts], r.load_errors, json.dumps(o, sort_keys=True, default=str), r.fast)


def _cached(name, r, opts, base_key) -> bool:
    key = _group_key(name, r, opts, base_key)
    return bool(key) and not cache.is_missing(cache.get("group", key))


def _group_key(name, r, opts, base_key):
    """Key of a group's cached verdict: `base_key` plus what this group alone reads outside the spec."""
    return cache.h("group", name, base_key, group_reads(name, r)) if base_key else None


def group_reads(name, r) -> str:
    """Hash of the files (and the date) group `name` reads beside the spec and the code; for most, whether the robot has the reference it names."""
    if name == "wire_review":
        from .wire_review import render_dirs
        rr = []
        for d in render_dirs(r.spec):
            fs = sorted(x for x in d.rglob("*") if x.is_file())
            rr.append((d.name, [(x.relative_to(d).as_posix(), cache.source_hash(x)) for x in fs]))
        return cache.h("renders", rr)
    if name == "likeness":  # also reads the folder: reference/ photos, REFERENCE.json, sibling robots' specs
        from . import likeness
        return likeness.folder_key(r.spec)
    if name == "photopose":  # reads <robot>/pose/*.json
        from . import photopose
        return photopose.folder_key(r.spec)
    if name == "architecture":  # looks for the photos that `reference_copy.printed_front` names
        from .copymode import printed_front
        return cache.h([printed_front(r.spec, p.id) for p in r.spec.parts])
    if name == "waiver_audit":  # an expiry date passes without any file changing
        import datetime
        return datetime.date.today().isoformat()
    from .contain import PROVEN_KEYS, documented  # waivers and copies count only with their files and photos in the folder
    from .waiver import reference_on_file

    return str([reference_on_file(r.spec), *(documented(r.spec, (r.spec.raw or {}).get(k)) for k in PROVEN_KEYS)])


def _progress(name, t0, how, findings=()):
    from .. import progress
    nb = sum(1 for f in findings if not f.passed and str(f.severity).lower() == "blocker")
    progress.log(f"check {name} {how} in {time.time() - t0:.1f}s; blockers so far {nb}")
    progress.blockers(name, findings)
    if os.environ.get("ROBOT_TIMING") or os.environ.get("ROBOT_PROGRESS") == "1":
        print(f"  [{how}] {name} {time.time() - t0:.2f}s", file=sys.stdout, flush=True)


def not_checked(r, opts) -> list:
    v = [
        "Strength: arm, fork and shell bending under impact (no stress or stiffness model; load path is not traced)",
        "Battery access and field service: swap time, number of fasteners to reach the battery or change a wheel",
        "Wire tether in assembly order: soldered wires between parts are not part of the disassembly sweep",
        "Heat-set insert iron clearance and soldering-iron access",
        "Gyro, spin-up time and ESC current limits of the weapon",
        "Thermal limits and glue or tape strength (declared only)",
    ]
    if not opts.deep:
        v.append("Wire routing, wire mass and the assembly/disassembly sweep (fast mode skipped them)")
    if r.spec.is_spinner:
        v.append("Spinner balance and vibration at speed (mass centre of the weapon is not compared with its axis)")
    return v
