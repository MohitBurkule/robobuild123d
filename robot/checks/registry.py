"""The one registry of check groups: run order, what each group judges (`kind`) and what it costs (`tier`).

kind   "design"  valid for any robot: is this a legal, working, manufacturable design. Needs no reference.
       "parity"  compares with the ORIGINAL designer's data (reference CAD meshes, SolidWorks dumps, photos, the
                 reference parts index). A newly generated robot has none of it, so parity never decides `ok` unless
                 the caller asks for the old combined gate (`Options.combined`, `robot verify --combined`).
tier   "inner"   cheap: the whole tier is the edit loop (target well under 60 s on Revron).
       "full"    every design group at full fidelity (the merge gate).
       "nightly" sweeps and parity: robust (perturbation sweep) and every reference comparison.
       A tier runs its own groups and those of the cheaper tiers.
proxy  name of the fast stand-in in robot/proxy that the inner tier runs in place of a slower group.
ref_s  seconds the group took on robots/revron/spec.json in the last logged full run (progress/verify.log, one
       process per group, cold group cache); `robust` is from the CI summary. A guide for tiering, not a promise.

A few design groups also emit findings that compare with the reference (the BOM group's `reference.bom`, the motor
envelope vs the STEP): PARITY_IDS moves those single findings to the parity section.
"""

from __future__ import annotations

from dataclasses import dataclass

DESIGN, PARITY = "design", "parity"
INNER, FULL, NIGHTLY = "inner", "full", "nightly"
KINDS = (DESIGN, PARITY)
TIERS = (INNER, FULL, NIGHTLY)


@dataclass(frozen=True)
class Group:
    name: str
    kind: str
    tier: str
    ref_s: float | None = None  # logged seconds on Revron
    deep_only: bool = False  # skipped by --quick (Options.deep = False)
    proxy: str | None = None  # robot.proxy group the inner tier runs instead
    note: str = ""


def _g(name, kind, tier, ref_s=None, **kw):
    return Group(name, kind, tier, ref_s, **kw)


# Run order matters (later groups read metrics / routes / captive maps of earlier ones); same order as the Rust crate.
REGISTRY = [
    _g("integrity", DESIGN, INNER, 3.2, note="one closed solid, no volume collapse (first and cheap)"),
    _g("wiring", DESIGN, FULL, 8.4, deep_only=True, proxy="wiring", note="voxel router, A* per wire"),
    _g("mass", DESIGN, INNER, 0.0),
    _g("interference", DESIGN, FULL, 149.9, proxy="interference", note="inscribed depth, joint sweeps"),
    _g("connections", DESIGN, INNER, 8.6),
    _g("internal", DESIGN, FULL, 17.0),
    _g("ground", DESIGN, FULL, 42.9),
    _g("legal", DESIGN, INNER, 0.7),
    _g("fasteners", DESIGN, INNER, 7.6),
    _g("power", DESIGN, INNER, 0.1),
    _g("mfg", DESIGN, FULL, 153.1),
    _g("spinner", DESIGN, FULL, 19.8),
    _g("kinematics", DESIGN, FULL, 179.0),
    _g("tension", DESIGN, INNER, 0.0),
    _g("gears", DESIGN, INNER, 0.0, note="gear.*, link.*: declared gear pairs and linkages turned together (robot/checks/gears.py, linkages.py)"),
    _g("targets", DESIGN, INNER, 0.2, note="the spec's own declared target dimensions"),
    _g("craft", DESIGN, INNER, 1.0, note="designer red flags: stray parts, bricks, box corners, tiny weapon, slabs"),
    _g("wobble", DESIGN, FULL, 45.0, note="MuJoCo weapon imbalance + mount flex + hit, real-mesh swept clearance"),
    _g("fight", DESIGN, INNER, 0.1, note="fight-sim readiness: spec `sim` block, weld break forces (robot/fight)"),
    _g("shape", DESIGN, INNER, 6.5),
    _g("dynamics", DESIGN, INNER, 0.0),
    _g("strength", DESIGN, INNER, 2.6),
    _g("printability", DESIGN, INNER, 6.0),
    _g("process", DESIGN, INNER, 0.8),
    _g("reference", PARITY, NIGHTLY, 0.2, note="silhouette vs reference photos"),
    _g("archetype", DESIGN, FULL, 14.9),
    _g("architecture", DESIGN, FULL, 100.0),
    _g("electrical", DESIGN, INNER, 1.1),
    _g("combat", DESIGN, INNER, 2.6),
    _g("physics", DESIGN, INNER, 0.0, note="closed-form weapon/drive/power physics (robot/checks/physics), UNTESTED"),
    _g("thermal", DESIGN, INNER, 0.0, note="thermal.*: pack sag / brownout at peak current (robot/checks/thermal)"),
    _g("impact", DESIGN, INNER, 0.0, note="impact.*: gyro wheel-lift, hop, spin-out yaw from the weapon metrics"),
    _g("rest", DESIGN, INNER, 0.0, note="rest.*: dead-pose weapon sweep vs the floor (robot/checks/rest)"),
    _g("clearance", DESIGN, INNER, 0.0, note="clearance.*: ground clearance at rest with tyre squash and wedge deflection"),
    _g("service", DESIGN, INNER, 0.0, note="service.*: straight-line extraction of battery / weapon / wheels between fights"),
    _g("assembly", DESIGN, FULL, 145.3, deep_only=True, proxy="assembly", note="greedy take-apart search"),
    _g("joints", DESIGN, FULL, 44.9),
    _g("material", DESIGN, FULL, 5.7),
    _g("plausibility", DESIGN, INNER, 0.0),
    _g("reference_ratios", PARITY, NIGHTLY, 0.0, note="proportions measured on reference photos"),
    _g("reference_cad", PARITY, NIGHTLY, 892.8, proxy="reference_cad", note="per-part diff vs reference meshes"),
    _g("intent", DESIGN, FULL, 1092.0, note="functional design-intent probes"),
    _g("cots", DESIGN, INNER, 0.0),
    _g("fit", DESIGN, INNER, 1.7),
    _g("contain", DESIGN, FULL, 23.7),
    _g("disasm", DESIGN, FULL, 11.2),
    _g("coverage", DESIGN, FULL, 5.0),
    _g("bom", DESIGN, INNER, 0.9, note="lock part, O-ring stock, wire cut, switch; its reference.* findings are parity"),
    _g("support", DESIGN, FULL, 5.0),  # gravity in all 6 orientations (robot/checks/support.py)
    _g("threat", DESIGN, FULL, 311.1),  # combat failure modes CF-* (robot/checks/threat)
    _g("fastener_seat", DESIGN, FULL, 51.8),  # head/thread vs hole geometry (robot/cad/seat.py)
    # design-review gates (CAD review of Revron 2.0): one module each
    _g("ref_map", PARITY, NIGHTLY, 0.3, note="reference.unmapped_part vs the reference parts index"),
    _g("cots_fidelity", DESIGN, FULL, 14.6, note="vs catalog feature tables; cots.motor_volume (vs STEP) is parity"),
    _g("wire_review", DESIGN, INNER, 0.5),  # wire.rotating_clearance, wire.render_present
    _g("fastener_record", DESIGN, INNER, 0.0),  # fastener.hole_record
    _g("likeness", DESIGN, INNER, 0.0, note="(inactive on Revron; ~8 s per edit, ~80 s first run) copy of a real robot: not a template, looks like its photos (robot/checks/likeness.py)"),
    _g("photopose", DESIGN, INNER, 0.0, note="warnings: CAD vs reference photo camera/depth fit (robot/checks/photopose.py)"),
    _g("drive_recess", DESIGN, INNER, 0.4),  # fastener.drive_recess
    _g("belt_wrap", DESIGN, INNER, 0.3),  # cots.belt_wrap
    _g("print_orient", DESIGN, FULL, 4.7),  # print.orientation_declared
    _g("retention", DESIGN, INNER, 0.0),  # retention.axial (robot/checks/retention.py)
    _g("sharp_corner", DESIGN, FULL, 59.5, note="reads the reference only to excuse corners it also has"),
    _g("visual", PARITY, NIGHTLY, 934.0, note="silhouette / depth / fillet vs the reference mesh"),
    _g("practice", DESIGN, FULL, 614.8, note="best-CAD-practice gates with NO reference"),
    _g("sldprt_dump", PARITY, NIGHTLY, 14.9, note="dump.* vs the SolidWorks part dumps"),
    _g("asm_dump", PARITY, NIGHTLY, 0.9, note="asm.* vs the SolidWorks assembly dump"),
    _g("param", DESIGN, FULL, 9.0, note="raw-literal lint; param.budget (vs dump dimension count) is parity"),
    # automated-development gates (UNTESTED at registration: ref_s not measured yet). All need no reference.
    _g("waiver_audit", DESIGN, INNER, note="waiver.*: every opt-out has a reason and an expiry, none blanket, budget"),
    _g("geom", DESIGN, INNER, note="geom.*: tiny edges, sliver faces, near-miss steps / holes, off-axis faces"),
    _g("dfm", DESIGN, INNER, note="dfm.*: per-process manufacturability not covered by printability / process"),
    _g("realworld", DESIGN, INNER, note="real-build/fight gaps: wire.outside, slip, gauge, strain relief, connector, screw lock, LiPo gaps, heat, RF, LED"),
    _g("harness", DESIGN, FULL, None, deep_only=True, note="robot/wiring: planned harness (opt-in: spec harness.enabled)"),
    _g("requirements", DESIGN, INNER, 0.0, note="requirements.*: the spec's declared requirements vs measured metrics"),
    _g("engagement", DESIGN, INNER, 0.0, note="engagement.*: screw length vs the clamped stack, engagement % of d (G3)"),
    _g("tool_access", DESIGN, INNER, 0.0, note="tool_access.*: driver path for undeclared-tool screws, wrench clearance at nuts (G4)"),
    _g("wire_care", DESIGN, INNER, 0.0, note="wire_care.*: wire chafe at hole edges, via bend radius, connector strain relief (G5)"),
    _g("rf", DESIGN, INNER, 0.0, note="rf.*: receiver away from motor/ESC noise, antenna exit path (G6)"),
    _g("traction", DESIGN, INNER, 0.0, note="traction.*: COM over the drive contact patch, push balance (G9)"),
    _g("builder", DESIGN, INNER, 0.0, note="builder.*: design vs the builder's printer bed, shelf materials, tools, budget, skill (E3)"),
    _g("robust", DESIGN, NIGHTLY, 900.0, deep_only=True, note="one-at-a-time param / variant / COTS-swap sweep"),
]

INFO = {g.name: g for g in REGISTRY}
# Findings of design groups that compare with the reference: id (exact) or "prefix." -> parity.
PARITY_IDS = ("reference.", "bom.added_parts", "cots.motor_volume", "param.budget")


def kind_of(group: str, finding_id: str = "") -> str:
    """Kind of one finding produced by registry group `group` (pseudo-groups such as validity / claims are design)."""
    g = INFO.get(group)
    if g is not None and g.kind == PARITY:
        return PARITY
    if any(finding_id == k or (k.endswith(".") and finding_id.startswith(k)) for k in PARITY_IDS):
        return PARITY
    return DESIGN


def in_tier(group: Group, tier: str) -> bool:
    return TIERS.index(group.tier) <= TIERS.index(tier)


@dataclass
class Selection:
    run: list  # full groups to run, in registry order
    proxies: list  # groups judged by their robot.proxy stand-in instead (inner tier)
    not_run: list  # [{group, kind, tier, reason}] of everything else
    filtered: bool  # False: nothing was asked for, every group runs exactly as before


def select(tier=None, parity="both", only=None, deep=True, skip_groups=None) -> Selection:
    """Which groups a run executes. `only` (explicit names) wins over `tier`; `parity` is "both" | "no" | "only"
    ("only" runs the parity groups whatever their tier)."""
    if parity not in ("both", "no", "only"):
        raise ValueError(f"parity must be both|no|only, not {parity!r}")
    if tier is not None and tier not in TIERS:
        raise ValueError(f"unknown tier {tier!r}; tiers: {', '.join(TIERS)}")
    run, proxies, not_run = [], [], []

    def skip(g, why):
        not_run.append({"group": g.name, "kind": g.kind, "tier": g.tier, "reason": why})

    for g in REGISTRY:
        if skip_groups and g.name in skip_groups:
            skip(g, "skipped by --skip")
        elif g.deep_only and not deep and not (tier == INNER and g.proxy and not only):
            skip(g, "slow sweep skipped by --quick")
        elif only:
            (run.append(g.name) if g.name in only else skip(g, "not named by --only"))
        elif parity == "only":
            (run.append(g.name) if g.kind == PARITY else skip(g, "design group (--parity-only)"))
        elif g.kind == PARITY and parity == "no":
            skip(g, "parity group (--no-parity)")
        elif tier is None or in_tier(g, tier):
            run.append(g.name)
        elif tier == INNER and g.proxy and g.kind == DESIGN:
            proxies.append(g.name)
        else:
            skip(g, f"{g.tier}-tier group, run with --tier {g.tier}")
    return Selection(run, proxies, not_run, bool(only) or tier is not None or parity != "both")
