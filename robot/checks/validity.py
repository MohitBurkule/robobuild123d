"""Model validity: ids, references, shapes, units; and claims against measurements."""

from __future__ import annotations

import difflib
import functools
import re
from pathlib import Path

from .. import catalog, shapes
from ..finding import BLOCKER, WARNING, fail, ok
from ..spec import JOINT_KINDS, LOCOMOTION, ROBOT_TYPES, finite, schema_keys
from ..world import parse_color

G = "validity"


def _prisms(s):
    if isinstance(s, dict):
        if s.get("type") in ("prism",) and isinstance(s.get("points"), list):
            yield s["points"]
        for v in s.values():
            yield from _prisms(v)
    elif isinstance(s, list):
        for v in s:
            yield from _prisms(v)


def run(r, out) -> bool:
    good = True
    sp = r.spec
    if not sp.parts:
        out.append(fail("validity.no_parts", G, BLOCKER, "No parts", "The spec has no parts.").fix("Add parts with a `shape` or a `catalog` id."))
        return False
    if len(sp.parts) > 300:
        out.append(fail("validity.too_many_parts", G, BLOCKER, "Too many parts", f"{len(sp.parts)} parts; the limit is 300."))
        return False
    for pid, e in r.load_errors:
        good = False
        out.append(fail("validity.load", G, BLOCKER, "Part could not be loaded", e).on(pid)
                   .fix("Use a valid catalog id (see `robot catalog`) or give a valid `shape` / `model`."))
    seen = set()
    for p in sp.parts:
        if not p.id or p.id in seen:
            good = False
            out.append(fail("validity.part_id", G, BLOCKER, "Part id missing or duplicated", f"id `{p.id}`").on(p.id)
                       .fix("Give every part a unique non-empty id."))
        seen.add(p.id)
        if p.material and catalog.density(p.material) is None:
            out.append(fail("validity.material", G, WARNING, "Unknown material", f"`{p.material}` has no density; mass cannot be computed.")
                       .on(p.id).fix("Use one of: " + ", ".join(catalog.MATERIAL_LIST) + "."))
        if p.color and parse_color(p.color) is None:
            out.append(fail("validity.color", G, WARNING, "Invalid colour", f"`{p.color}` is not `#rrggbb`.").on(p.id))
        if not (finite(p.at) and finite(p.rot)) or len(p.at) != 3 or len(p.rot) != 3:
            good = False
            out.append(fail("validity.pose", G, BLOCKER, "Non-finite pose", f"`{p.id}`: `at` and `rot` must be 3 finite numbers each (now {p.at!r} and {p.rot!r}).").on(p.id))
        if p.catalog and (p.shape is not None or p.model):
            out.append(fail("validity.catalog_shape", G, WARNING, "Catalog part with its own shape",
                            "The catalog shape is used; the given `shape`/`model` is ignored.").on(p.id)
                       .fix("Remove `shape`, or drop `catalog` for a custom part."))
        for ref in (p.parent, p.fused_with, p.cover):
            if ref and sp.part(ref) is None:
                good = False
                out.append(fail("validity.ref", G, BLOCKER, "Reference to a missing part", f"`{p.id}` refers to `{ref}`").on(p.id))
        for pts in _prisms(p.shape):
            if shapes.self_intersecting(pts):
                out.append(fail("validity.self_intersecting", G, WARNING, "Prism outline crosses itself",
                                f"`{p.id}` has a prism outline whose edges cross; it was repaired by even-odd fill, which may not be what you meant.")
                           .on(p.id).fix("List the outline points in order around the edge without crossings."))
                break
    for f in sp.fasteners:
        if catalog.parse_designation(f.designation) is None:
            good = False
            out.append(fail("validity.fastener", G, BLOCKER, "Bad fastener designation", f"`{f.designation}` on `{f.id}`; use e.g. `M2x16`.")
                       .fix("Use the form M<d>x<length>."))
        try:
            d = sum(float(v) ** 2 for v in f.dir) ** 0.5
        except (TypeError, ValueError):
            d = 0
        if not (d > 1e-6 and d == d):
            good = False
            out.append(fail("validity.fastener_dir", G, BLOCKER, "Fastener has no direction", f"`{f.id}` has a zero `dir`."))
        for pid in list(f.through) + ([f.threads_into] if f.threads_into else []):
            if sp.part(pid) is None:
                good = False
                out.append(fail("validity.ref", G, BLOCKER, "Reference to a missing part", f"fastener `{f.id}` refers to `{pid}`"))
    _keys(sp, out)
    good = _vocabulary(sp, out) and _joints(sp, out) and good
    _copies(sp, out)
    _ratings(r, out)
    if good:
        out.append(ok("validity.ok", G, "Spec is well formed", f"{len(sp.parts)} parts, {len(sp.fasteners)} fasteners, {len(sp.wires)} wires."))
    for rp in r.parts:
        if rp.part.kind in ("motor", "battery", "esc", "receiver", "servo", "weapon_motor") and rp.cat is None and not rp.part.catalog:
            out.append(fail("validity.no_catalog", G, WARNING, "Electronic part without a catalog entry",
                            f"`{rp.part.id}` has custom dimensions; its mass and ratings are unverified.").on(rp.part.id)
                       .fix("Use a catalog id so dimensions and ratings are locked to the real part."))
    return good


# what people write -> what the field is called
WRONG_NAMES = {"rotation": "rot", "position": "at", "pos": "at", "mass": "mass_g", "mass_grams": "mass_g", "weight_g": "mass_g", "type": "kind",
               "colour": "color", "min_deg": "min", "max_deg": "max"}
PROSE = re.compile(r"^_|(^|_)(notes?|reason|why|source|comment|todo)$")       # words for people, read by no check


@functools.lru_cache(1)
def _read_words() -> frozenset:
    """Every word the robot code quotes or takes as a keyword: a spec key that is not among them is read by nothing."""
    words = set()
    for f in (Path(__file__).parents[1]).rglob("*.py"):
        if "tests" not in f.parts:
            text = f.read_text(errors="ignore")
            words.update(re.findall(r"""["']([A-Za-z_]\w*)["']""", text))
            words.update(re.findall(r"\b([a-z_]\w*)=", text))
    return frozenset(words)


def _keys(sp, out):
    """A misspelt key is data nobody reads: a blocker when it is close to a real field, a warning otherwise."""
    fields, words = schema_keys(), _read_words()

    def look(d, section, where, on=()):
        if not isinstance(d, dict):
            return
        known = fields[section]
        for k in d:
            if k in known or not isinstance(k, str):
                continue
            prose = bool(PROSE.search(k))
            named = WRONG_NAMES.get(k) if WRONG_NAMES.get(k) in known else None
            if k in words and named is None:
                continue
            near = [named] if named else difflib.get_close_matches(k, known, n=1, cutoff=0.9 if prose else 0.75)
            if prose and not near:
                continue
            f = fail("validity.unknown_key", G, BLOCKER if near else WARNING, "Key that nothing reads",
                     f"`{k}` in {where} is not a field, so it does nothing" + (f"; did you mean `{near[0]}`?" if near else "."))
            out.append(f.on(*on).fix(f"Rename `{k}` to `{near[0]}`." if near else f"Remove `{k}`, or call it `{k}_note` if it is for people."))

    raw = sp.raw if isinstance(sp.raw, dict) else {}
    look(raw, "spec", "the spec")
    look(raw.get("electronics"), "electronics", "`electronics`")
    for section, one in (("parts", "part"), ("fasteners", "fastener"), ("wires", "wire"), ("connections", "connection"),
                         ("allow_overlap", "allow_overlap"), ("claims", "claim")):
        for d in raw.get(section) or []:
            if not isinstance(d, dict):
                continue
            name = d.get("id") or f"{d.get('a')} / {d.get('b')}"
            look(d, section, f"{one} `{name}`", [d["id"]] if d.get("id") else [])
            if section == "parts":
                for sub in ("joint", "weapon", "belt", "tensioner"):
                    look(d.get(sub), sub, f"`{sub}` of `{name}`", [d["id"]] if d.get("id") else [])


def _vocabulary(sp, out) -> bool:
    """A word the checks do not know switches rules off without a trace, so it is an error."""
    good = True
    for key, value, known in (("robot_type", sp.robot_type, ROBOT_TYPES), ("locomotion", str(sp.locomotion).lower(), LOCOMOTION)):
        if value not in known:
            good = False
            near = difflib.get_close_matches(str(value), known, n=1, cutoff=0.4)
            out.append(fail(f"validity.{key}", G, BLOCKER, f"Unknown {key}", f"`{key}` is `{value}`" + (f"; did you mean `{near[0]}`?" if near else "."))
                       .fix(f"Use one of: {', '.join(sorted(known))}."))
    return good


MIN_TRAVEL = {"revolute": 1.0, "prismatic": 0.2}   # deg, mm: less is no travel but a joint kept out of the sweeps


def _ratings(r, out):
    """`ratings` are numbers, and one that says the same as a catalogue value under another key is judged like that value."""
    from .electrical import max_cells

    for rp in r.parts:
        got = rp.part._extra.get("ratings")
        if got is None:
            continue
        src, props = rp.part._extra.get("ratings_source"), rp.cat.props if rp.cat is not None else {}
        bad = []
        if not isinstance(got, dict):
            bad.append(f"`ratings` is {got!r}, not an object")
            got = {}
        bad += [f"`ratings.{k}` is {v!r}, not a positive number" for k, v in got.items()
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not finite([v]) or v < 0]
        page = bool(re.match(r"https?://[\w-]+(\.[\w-]+)+/?", str(src or "")))
        if src and not page:
            bad.append(f"`ratings_source` is {src!r}, not the address of a datasheet")
        if not bad and not page and got.get("max_cells") is not None and props.get("max_cells") is None:
            most = max_cells(props)
            if most is not None and got["max_cells"] > most:
                bad.append(f"`ratings.max_cells` {got['max_cells']:g} is above the maker's `{props['cells']}` and there is no `ratings_source`")
        for why in bad:
            out.append(fail("validity.ratings", G, BLOCKER, "Rating that proves nothing", f"`{rp.part.id}`: {why}.").on(rp.part.id)
                       .fix("Remove it, or write the number from the datasheet and its address in `ratings_source`."))


def _joints(sp, out) -> bool:
    """Every fault here blocks. Only one that would crash the other checks (a word or value they cannot read) ends the run;
    a joint without an axis, pivot or range is still judged by every group."""
    good = True

    def bad(p, title, msg, fix, stop=False):
        nonlocal good
        good = good and not stop
        out.append(fail("validity.joint", G, BLOCKER, title, f"`{p.id}`: {msg}").on(p.id).fix(fix))

    for p in sp.parts:
        j = p.joint
        if j is None:
            continue
        if not hasattr(j, "kind") or j.kind not in JOINT_KINDS:
            bad(p, "Unknown joint kind", f"`joint.kind` is `{getattr(j, 'kind', j)}`.", f"Use one of: {', '.join(sorted(JOINT_KINDS))}.", stop=True)
        elif not (isinstance(j.axis, (list, tuple)) and len(j.axis) == 3 and finite(j.axis)):
            bad(p, "Joint has no axis", f"`joint.axis` is {j.axis!r}.", "Give the axis as three numbers, e.g. [1, 0, 0] for x.", stop=True)
        elif not any(float(x) for x in j.axis):
            bad(p, "Joint has no axis", f"`joint.axis` is {j.axis!r}.", "Give the axis as three numbers, e.g. [1, 0, 0] for x.")
        elif not (isinstance(j.pivot, (list, tuple)) and len(j.pivot) == 3 and finite(j.pivot)):
            bad(p, "Joint has no pivot", f"`joint.pivot` is {j.pivot!r}.", "Give the pivot as three numbers in the parent's frame.", stop=True)
        elif not finite([j.min, j.max, j.default]):
            bad(p, "Joint range is not a number", f"min {j.min!r}, max {j.max!r}, default {j.default!r}.", "Give `min`, `max` and `default` as numbers.", stop=True)
        elif j.kind != "fixed" and abs(float(j.max) - float(j.min)) < MIN_TRAVEL[j.kind]:
            bad(p, "Joint has no range", "`joint.min` and `joint.max` are missing or (nearly) equal, so no check would move it.",
                "Give the real travel in degrees (mm for `prismatic`); a wheel or spinner is 0 to 360.")
    return good


def _copies(sp, out):
    from .contain import documented

    for key in ("reference_copy", "proven_design"):
        claim = (sp.raw or {}).get(key)
        if claim and not documented(sp, claim):
            out.append(fail("validity.copy_unsourced", G, BLOCKER, "Copy of a real robot without evidence",
                            f"`{key}` relaxes checks for a robot that really fought, but it names no `source`, or the robot's folder has no photo in reference/ to compare with.")
                       .fix("Add the photos and the source, or remove the key: a new design has to pass every check."))


def _excluded(metric, only) -> bool:
    """True when --only skipped the group that measures `metric` (so its absence is not a spec error)."""
    from . import CLAIM_METRIC_GROUPS, CLAIMS_GROUP
    if not only or CLAIMS_GROUP in only:
        return False
    gs = [g for k, g in CLAIM_METRIC_GROUPS.items() if metric == k or metric.startswith(k)]
    return bool(gs) and not any(g in only for g in gs)


def claims(ctx):
    out = []
    for c in ctx.r.spec.claims:
        actual = ctx.metrics.get(c.metric)
        if actual is None and _excluded(c.metric, ctx.opts.only):
            out.append(ok("claim.not_evaluated", "claims", "Claim not evaluated in this partial run",
                          f"claim `{c.id}`: `{c.metric}` is measured by a group excluded by --only; run with --only claims."))
            continue
        if actual is None:
            out.append(fail("claim.unknown_metric", "claims", BLOCKER, "Claim cannot be checked", f"claim `{c.id}`: no measured metric `{c.metric}`"))
            continue
        v = float(c.value)
        holds = {"<=": actual <= v + 1e-9, ">=": actual >= v - 1e-9, "==": abs(actual - v) <= 0.05 * max(abs(v), 1e-9)}.get(c.op, False)
        msg = f'"{c.text}" ({c.metric} {c.op} {v:g})'
        if holds:
            out.append(ok("claim.holds", "claims", "Claim matches the model", msg).expect(f"{c.metric} {c.op} {v:g}", f"{actual:.2f}"))
        else:
            out.append(fail("claim.false", "claims", WARNING, "Claim contradicted by the model", msg).expect(f"{c.metric} {c.op} {v:g}", f"{actual:.2f}")
                       .fix("Fix the model or correct the claim; the measured value is the truth."))
    return out
