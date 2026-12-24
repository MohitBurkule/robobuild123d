"""Try a change on a robot without editing it: other sizes, another motor or battery, then the verifier.

    python -m robot.cad.chassis.variant robots/immovable_object BODY_Y0=-42 MOTOR=pololu_hpcb6v_50to1 BATTERY=lipo_2s_350
    ... --tier full --json out.json     which checks run, and where the report goes
    ... --keep                          leave robots/<robot>/spec.variant.json behind

The names are the robot's own masters, at the top of its params.py; everything derived from them follows
(robot/params_override.py). Exits with the verifier's code: 0 when nothing blocks.
"""

from __future__ import annotations

import argparse
import ast
import subprocess
import sys
from pathlib import Path

from robot import params_override
from robot.specgen import write_spec

GENERATORS = ("make_spec.py", "src/build_*.py")
SPEC_CALLS = ("spec", "make_spec")
VARIANT = "spec.variant.json"            # the photo checks take it for spec.json (robot/checks/photobuild.py)


def _value(text: str):
    try:
        return ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return text                         # a catalogue id


def params_file(robot: Path) -> Path:
    found = sorted(robot.glob("src/*/params.py"))
    if len(found) != 1:
        raise SystemExit(f"{robot}: expected one src/*/params.py, found {len(found)}")
    return found[0]


def variant_spec(robot: Path) -> dict:
    """The robot's spec, generated anew. Call within `params_override.active`."""
    return generated(robot)[0]


def generated(robot: Path) -> tuple[dict, dict]:
    """(spec, hole fixes): a generator whose screw holes are measured on the parts may give the fixes of `write_spec` as well."""
    params_override.purge(robot)
    for pattern in GENERATORS:
        for path in sorted(robot.glob(pattern)):
            module = params_override.load_file(path)
            for call in SPEC_CALLS:
                if hasattr(module, call):
                    made = getattr(module, call)
                    made = made() if callable(made) else made
                    return made if isinstance(made, tuple) else (made, {})
    raise SystemExit(f"{robot}: no generator with one of {SPEC_CALLS}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("robot", type=Path)
    ap.add_argument("change", nargs="+", metavar="NAME=VALUE")
    ap.add_argument("--tier", default="inner")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args(argv)
    robot, out = a.robot.resolve(), a.robot.resolve() / VARIANT
    values = {name: _value(text) for name, _, text in (c.partition("=") for c in a.change)}
    with params_override.active({str(params_file(robot)): values}, purge_root=robot):
        try:
            spec, fixes = generated(robot)
            spec["name"] += " variant"          # the verifier keeps its baselines by name
            write_spec(robot, spec, VARIANT, end="\n", holes=any("hole" not in f for f in spec["fasteners"]), hole_fixes=fixes)
            cmd = [sys.executable, "-m", "robot", "verify", str(out), "--tier", a.tier, *(["--json", str(a.json)] if a.json else [])]
            return subprocess.run(cmd, check=False).returncode
        finally:
            if not a.keep:
                out.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
