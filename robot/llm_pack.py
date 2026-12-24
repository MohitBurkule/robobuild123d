"""Generated LLM pack (B7): SKILL.md plus worked examples for an LLM agent.

Everything is generated from the live sources (GUIDE.md, the check registry, the
explain table, the templates, the rules profiles, llm_report), so the pack cannot
drift from the verifier: `robot llm-pack <dir>` writes it, and
robot/tests/test_llm_pack.py regenerates it and compares with the checked-in
`llm/` copy - if you change the verifier, regenerate the pack in the same commit.
"""

from __future__ import annotations

import json
from pathlib import Path

PACK_DIR_DEFAULT = "llm"
CHECKED_IN = Path(__file__).parent.parent / PACK_DIR_DEFAULT


def _guide_sections() -> list[str]:
    g = (Path(__file__).parent / "GUIDE.md").read_text().splitlines()
    return [ln[3:].strip() for ln in g if ln.startswith("## ")]


def _groups_md() -> str:
    from .checks import registry
    rows = []
    for g in registry.REGISTRY:
        if g.kind != registry.DESIGN:
            continue
        note = f" - {g.note}" if g.note else ""
        rows.append(f"| `{g.name}` | {g.tier} |{note}")
    return "\n".join(rows)


def _explain_lines() -> str:
    from .checks import explain
    return "\n".join(f"- `{k}` {v}" for k, v in explain.EXPLAIN.items())


def _profiles_md() -> str:
    from . import profile as prof
    return "\n".join(f"- `{n}` - {prof.description(n)}" for n in prof.available())


def _templates() -> list[str]:
    return sorted(p.stem for p in (Path(__file__).parent / "templates").glob("*.json"))


def _example_spec() -> str:
    t = (Path(__file__).parent / "templates" / "wedge_2wd.json").read_text()
    return json.dumps(json.loads(t), indent=2, sort_keys=False) + "\n"


def _example_compact() -> str:
    from . import llm_report
    from .finding import BLOCKER, WARNING, Report, fail
    over = fail("mass.over", "mass", BLOCKER, "Over the mass limit", "152.4 g is over the 150 g limit.")
    clash = fail("interference.overlap", "interference", BLOCKER, "Parts overlap", "`battery` overlaps `chassis` by 0.60 mm.")
    long = fail("fastener.too_long", "fasteners", WARNING, "Screw too long", "`lid_1` (M2x8) bottoms out in a 6 mm boss.")
    rep = Report(name="example", profile="aws2025", findings=[
        over.expect("<= 150 g", "152.4 g").fix("Cut grams from the wedge or the chassis shell."),
        clash.on("battery", "chassis").expect("no overlap", "0.60 mm").fix("Move `battery` up 0.7 mm or deepen its pocket."),
        long.on("lid_1").fix("Use M2x6.")])
    rep.metrics = {"mass_total_g": 152.4, "mass_lo_g": 150.1, "mass_hi_g": 154.9, "mass_limit_g": 150}
    rep.finish()
    d = rep.to_dict()
    return json.dumps(llm_report.compact({**d, "ok": False, "tier": "full", "not_run": [], "not_checked": []}), indent=2) + "\n"


def _example_patch() -> str:
    from .design_io import patch
    design = {"name": "wedge", "rules": "aws2025", "weapon": {"type": "wedge"}, "body": {"zt": 8.0}, "drive": {"motor": "n20"}}
    p = [{"op": "set", "path": "drive.motor", "value": "n10"},
         {"op": "nudge", "path": "body.zt", "delta": 2.0},
         {"op": "unset", "path": "rules"}]
    out, errors = patch.apply(design, p)
    doc = {"design_before": design, "patch": p, "design_after": out, "errors": errors}
    return json.dumps(doc, indent=2) + "\n"


def generate() -> dict[str, str]:
    """The whole pack as {relative path: text content}. Deterministic: same verifier, same pack."""
    skill = f"""# Robobuild123d: design an antweight combat robot (SKILL)

You iterate on a JSON design file until the verifier passes it. `robot` below means `python3 -m robot`.
Units are mm and degrees; X lateral (left +x), Y forward, Z up; wheel centres at z = 0.

## Workflow (the whole skill is this loop)

0. `robot doctor` - a missing Python package makes checks crash; that is the machine's fault, not the design's.
1. Start from a template, never a blank file: `robot template wedge_2wd > spec.json` (templates: {", ".join(_templates())}).
2. While editing: `robot verify spec.json --tier inner --llm` (seconds). It prints the root causes with the measured numbers and the edit.
3. Fix the ROOT CAUSE the finding names (wrong part, wrong size, wrong place) - do not nudge numbers until a check goes quiet.
4. Repeat 2 and 3 until it says 0 blockers. It then says PARTIAL (exit 3): the slow groups have not been judged.
5. `robot verify spec.json --llm` (the full tier, minutes). Exit 0 is the only pass; 2 means blockers, back to 3. Warnings are acceptable, blockers
   never are. After fixing, `robot verify spec.json --failing --llm` runs only what failed, and the full tier once nothing does.
6. `robot render spec.json iso out.png` to look at it, `robot export spec.json <slug> <dir>` when done.

## Two files, do not mix them

- `spec.json` is the robot itself: every part, screw and wire. `robot verify`, `render` and `export` read it. Edit it directly.
- `design.json` is a short order for the generator (motor, body size, front). `robot build design.json` turns it into a spec.json. The patch language and
  the MCP tools `validate` and `build` take this one. `robot build --schema` lists its keys.

## Rules profiles (E4)

The `profile` key of the spec selects a rules profile (`robot profiles` lists them):
{_profiles_md()}

## Machine interfaces

- `robot explain <finding-id>` - what one finding id means and how to act on it.
- `robot mcp` - stdio JSON-RPC server exposing the same thing as tools: schema, catalog, validate, build, verify, explain, diff, guide.
- `robot verify spec.json --json report.json`, then `robot llm-report report.json [--prev old.json]`: as JSON, with what your edit fixed or broke.
- Design patch language (iterate without resending the file): ops `set` / `nudge` / `unset` on dotted paths;
  in Python, `robot.design_io.patch.apply(design, patch)` returns the new design plus errors with the allowed sibling paths.
- Errors in a design.json: `{{"code", "field", "message", "allowed", "suggestion", "hint"}}`.

## Finding-id discipline

Findings are stable machine ids (`group.something`), never prose. Fix by id, verify by id - the delta section is keyed on ids.
What each id prefix means (from `robot explain`):
{_explain_lines()}

## Check groups (design gate)

Later groups read the metrics of earlier ones; run order is fixed. `--tier inner` is the cheap edit loop, `full` is the merge gate.
| group | tier |
|---|---|
{_groups_md()}

## Guide sections

The full guide is `robot guide` (or `robot guide "<section>"` for one). Sections:
{", ".join(f"`{s}`" for s in _guide_sections())}

## Examples (in this pack, `examples/`)

- `examples/wedge_2wd.spec.json` - a working starter design (the template itself).
- `examples/compact_report.json` - what `robot llm-report` gives you for a failing design: blockers with fixes first.
- `examples/patch_roundtrip.json` - a design, a patch, and the result of applying it.

## Regenerate this pack

`robot llm-pack <dir>` writes this pack from the live verifier sources; the drift test
(robot/tests/test_llm_pack.py) fails if the checked-in copy is stale.
"""
    return {
        "SKILL.md": skill,
        "examples/wedge_2wd.spec.json": _example_spec(),
        "examples/compact_report.json": _example_compact(),
        "examples/patch_roundtrip.json": _example_patch(),
    }


def write(out_dir: str | Path = PACK_DIR_DEFAULT) -> list[str]:
    """Write the pack into out_dir; returns the file list (relative paths)."""
    out = Path(out_dir)
    files = []
    for rel, text in generate().items():
        f = out / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)
        files.append(rel)
    return sorted(files)


def add_cli(sub):
    p = sub.add_parser("llm-pack", help="generate the LLM pack (SKILL.md + examples) into a directory")
    p.add_argument("dir", nargs="?", default=PACK_DIR_DEFAULT, help=f"output directory (default: ./{PACK_DIR_DEFAULT})")
    p.set_defaults(func=_run)


def _run(a):
    files = write(a.dir)
    for f in files:
        print(f"{a.dir}/{f}")
