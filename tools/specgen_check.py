"""Check that robots' spec generators still regenerate the committed spec.json byte for byte.

    python tools/specgen_check.py [ROBOT ...] [--ref HEAD] [--jobs 4]

A robot is a folder below robots/ (`bolt`, `smashie_tip/tip`); its generator is make_spec.py or, when that sits in src/PACKAGE/, the
src/build*.py that calls it. Each generator runs from the repo root and every tracked JSON file it owns is compared with the copy in git `--ref`.
The working tree is put back afterwards. Exit code 1 when any robot differs or fails. No verify, no CAD checks.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from robot_regress import generator, robot_homes

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT_S = 900


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def check(robot: str, ref: str) -> tuple[str, str]:
    """(robot, "same" | "differs: files" | "failed: last error line")."""
    folder = f"robots/{robot}"
    script = generator(ROOT / folder)
    if script is None:
        return robot, "failed: no generator"
    names = [n for n in git("ls-tree", "-r", "--name-only", ref, folder).decode().splitlines() if n.endswith(".json")]
    before = {n: (ROOT / n).read_bytes() for n in [*names, f"robot/templates/{robot}.json"] if (ROOT / n).exists()}
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        run = subprocess.run([sys.executable, str(script)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=TIMEOUT_S,
                             check=False)
        if run.returncode:
            return robot, "failed: " + (run.stderr.strip().splitlines() or ["no output"])[-1]
        changed = [n for n in names if not (ROOT / n).exists() or (ROOT / n).read_bytes() != git("show", f"{ref}:{n}")]
        return robot, "differs: " + ", ".join(changed) if changed else "same"
    except subprocess.TimeoutExpired:
        return robot, f"failed: over {TIMEOUT_S} s"
    finally:
        for name, data in before.items():
            path = ROOT / name
            if not path.exists() or path.read_bytes() != data:
                path.write_bytes(data)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("robots", nargs="*", help="robot folders (default: every one with a generator)")
    ap.add_argument("--ref", default="HEAD", help="git revision holding the expected spec.json")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    args = ap.parse_args()
    robots = args.robots or [name for name, home in robot_homes().items() if generator(home)]
    bad = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        for robot, state in pool.map(lambda r: check(r, args.ref), robots):
            bad += state != "same"
            print(f"{robot}: {state}", flush=True)
    print(f"{len(robots) - bad} of {len(robots)} byte-identical to {args.ref}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
