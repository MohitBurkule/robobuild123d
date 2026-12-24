#!/usr/bin/env python3
"""Prove that a refactor left every robot unchanged, without a full verify.

    python3 tools/robot_regress.py record                    # before the refactor (all robots)
    python3 tools/robot_regress.py compare                   # after it: exit 1 and a list of what moved
    python3 tools/robot_regress.py compare sawcon divebomb   # only these

For each folder with a spec.json under robots/ the fingerprint holds:
  * committed: hash of every spec*.json (canonical JSON, so formatting does not count)
  * generated: the same hashes after running the robot's generator (its files are restored afterwards), so a generator
    that already drifted from its committed spec is still compared with itself. When it cannot run, the error is the
    fingerprint: a refactor must not break or silently fix it
  * parts: volume, area, bounding box and face / edge counts of every distinct own shape in those specs (catalog parts
    are not the robot's code). B-rep only: no mesh, no checks, no cache, so a stale solid can not hide a change

Baselines are per machine (the kernel version matters) and go to --store, by default outside the repository.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROBOTS = ROOT / "robots"
DEFAULT_STORE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "robot" / "regress"
DEFAULT_TIMEOUT_S = 1800
DEFAULT_REL_TOL = 1e-9      # relative, for volume and area
DEFAULT_ABS_TOL = 1e-6      # mm, for the bounding box
ERROR_CHARS = 300
GENERATOR_NAMES = ("make_spec.py", "src/build_*.py", "src/*/make_spec.py", "src/*/spec.py")      # tried in this order
GENERATED_SUFFIXES = {".json", ".md", ".txt"}      # what a generator may rewrite besides spec.json


def robot_homes(names=()) -> dict[str, Path]:
    """{robot id: folder with a spec.json}; a robot below another one is `robot/part`. A name selects those too."""
    found = {p.parent.relative_to(ROBOTS).as_posix(): p.parent for p in sorted(ROBOTS.rglob("spec.json"))}
    if not names:
        return found
    out = {k: p for k, p in found.items() if any(k == n or k.startswith(n + "/") for n in names)}
    missing = [n for n in names if not any(k == n or k.startswith(n + "/") for k in out)]
    if missing:
        raise SystemExit(f"no spec.json for: {', '.join(missing)}")
    return out


def spec_files(home: Path) -> list[Path]:
    return sorted(home.glob("spec*.json"))


def canonical_hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def generator(home: Path) -> Path | None:
    """The script that writes this robot's spec.json (first of GENERATOR_NAMES that is runnable)."""
    for pattern in GENERATOR_NAMES:
        for path in sorted(home.glob(pattern)):
            if path.parent == home or "__main__" in path.read_text():      # a top-level make_spec.py is always a script
                return path
    return None


def _sibling_specs(home: Path) -> list[Path]:
    """Specs of the other robots: a generator may write those too (a variant kept in a folder of its own)."""
    return [p for p in home.parent.glob("*/spec*.json") if p.parent != home]


def _snapshot(home: Path) -> dict[Path, bytes]:
    """The robot's own generated files; a variant with its own spec.json below it is another job's business."""
    variants = [p.parent for p in home.rglob("spec.json") if p.parent != home]
    return {p: p.read_bytes() for p in home.rglob("*") if p.is_file() and p.suffix in GENERATED_SUFFIXES
            and not any(v in p.parents for v in variants)}


def _restore(home: Path, before: dict[Path, bytes]) -> None:
    for p in _snapshot(home).keys() - before.keys():
        p.unlink()
    for p, data in before.items():
        if not p.is_file() or p.read_bytes() != data:
            p.write_bytes(data)


def spec_hashes(home: Path) -> dict[str, str]:
    return {p.name: canonical_hash(json.loads(p.read_text())) for p in spec_files(home)}


def generated_specs(home: Path, timeout: float) -> dict[str, str]:
    """Hashes of the regenerated specs, or why there are none."""
    script = generator(home)
    if script is None:
        return {"error": "no generator"}
    before = _snapshot(home)
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(ROOT), os.environ.get("PYTHONPATH", "")])}
    try:
        run = subprocess.run([sys.executable, str(script)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=timeout)
        if run.returncode:
            return {"error": (run.stderr.strip().splitlines() or ["?"])[-1][:ERROR_CHARS]}
        return spec_hashes(home)
    except subprocess.TimeoutExpired:
        return {"error": "timeout"}
    finally:
        _restore(home, before)


def measure(solid) -> dict:
    """What is cheap to read off a B-rep and changes when the shape does."""
    box = solid.bounding_box()
    return {"volume": solid.volume, "area": solid.area, "bbox": [*box.min, *box.max],
            "faces": len(solid.faces()), "edges": len(solid.edges())}


def part_shapes(specs: dict[str, dict]) -> dict[str, dict]:
    """{"spec file:part id": own shape} over a robot's specs, each distinct shape once."""
    out, seen = {}, set()
    for name, raw in specs.items():
        for part in raw.get("parts") or []:
            shape = part.get("shape") or ({"type": "model", "file": part["model"], "params": part.get("params") or {}} if part.get("model") else None)
            text = json.dumps(shape, sort_keys=True)
            if shape and not part.get("catalog") and text not in seen:
                seen.add(text)
                out[f"{name}:{part['id']}"] = shape
    return out


def _measure_robot(home: Path) -> dict:
    sys.path.insert(0, str(ROOT))
    from robot import shapes, spec as spec_mod

    out = {}
    for pid, shape in part_shapes({p.name: spec_mod.load(p).raw for p in spec_files(home)}).items():
        try:
            out[pid] = measure(shapes.to_solid(shape, home))
        except Exception as e:  # noqa: BLE001 - a part that does not build must keep not building the same way
            out[pid] = {"error": f"{type(e).__name__}: {e}"[:ERROR_CHARS]}
    return out


def measured_parts(home: Path, timeout: float) -> dict:
    """Every own shape of the robot, measured in a process of its own: the robots' packages reuse module names."""
    cmd = [sys.executable, __file__, "_measure", str(home)]
    try:
        run = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"*": {"error": "timeout"}}
    return json.loads(run.stdout.splitlines()[-1]) if run.returncode == 0 else {"*": {"error": run.stderr[-ERROR_CHARS:]}}


def fingerprints(homes: dict[str, Path], jobs: int, timeout: float, geometry: bool = True):
    """Yield (robot id, fingerprint). All generators run before any solid is built, because one may write another robot's
    spec: nothing may read a spec while they do."""
    committed = {name: spec_hashes(home) for name, home in homes.items()}
    siblings = {p: p.read_bytes() for home in homes.values() for p in _sibling_specs(home)}
    with ThreadPoolExecutor(jobs) as pool:
        try:
            generated = dict(zip(homes, pool.map(lambda h: generated_specs(h, timeout), homes.values())))
        finally:
            for p, data in siblings.items():
                if p.read_bytes() != data:
                    p.write_bytes(data)
        parts = pool.map(lambda h: measured_parts(h, timeout), homes.values()) if geometry else ({} for _ in homes)
        for name, solids in zip(homes, parts):
            out = {"committed": committed[name], "generated": generated[name]}
            yield name, {**out, "parts": solids} if geometry else out


def _close(key, a, b, rel: float, tol: float) -> bool:
    if key == "bbox":
        return all(abs(x - y) <= tol for x, y in zip(a, b))
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= rel * max(abs(a), abs(b))
    return a == b


def differences(old: dict, new: dict, rel: float = DEFAULT_REL_TOL, tol: float = DEFAULT_ABS_TOL) -> list[str]:
    """Readable list of everything that moved between two fingerprints."""
    out = []
    for kind in ("committed", "generated"):
        a, b = old[kind], new[kind]
        out += [f"{kind} {k}: {a.get(k)} -> {b.get(k)}" for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k)]
    if "parts" not in old or "parts" not in new:
        return out
    a, b = old["parts"], new["parts"]
    for pid in sorted(a.keys() | b.keys()):
        if pid not in a or pid not in b:
            out.append(f"{pid}: {'added' if pid not in a else 'gone'}")
            continue
        for k in sorted(a[pid].keys() | b[pid].keys()):
            x, y = a[pid].get(k), b[pid].get(k)
            if x is None or y is None or not _close(k, x, y, rel, tol):
                out.append(f"{pid}.{k}: {x} -> {y}")
    return out


def _store_path(store: Path, name: str) -> Path:
    return store / f"{name.replace('/', '__')}.json"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("record", "compare", "_measure"))
    ap.add_argument("robots", nargs="*", help="robot folders (default: all)")
    ap.add_argument("--store", type=Path, default=DEFAULT_STORE, help="baseline folder (default: %(default)s)")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S, help="seconds per robot and step")
    ap.add_argument("--rel-tol", type=float, default=DEFAULT_REL_TOL)
    ap.add_argument("--abs-tol", type=float, default=DEFAULT_ABS_TOL)
    ap.add_argument("--spec-only", action="store_true", help="skip the part solids")
    a = ap.parse_intermixed_args(argv)
    if a.command == "_measure":
        print(json.dumps(_measure_robot(Path(a.robots[0]))))
        return 0
    homes, bad = robot_homes(a.robots), 0
    a.store.mkdir(parents=True, exist_ok=True)

    for name, new in fingerprints(homes, a.jobs, a.timeout, not a.spec_only):
        f = _store_path(a.store, name)
        if a.command == "record":
            f.write_text(json.dumps(new, indent=1) + "\n")
            print(f"recorded {name}: {len(new.get('parts', {}))} shapes, generator: {new['generated'].get('error', 'ok')}", flush=True)
            continue
        diff = differences(json.loads(f.read_text()), new, a.rel_tol, a.abs_tol) if f.is_file() else ["no baseline recorded"]
        bad += bool(diff)
        print(f"{'DIFF' if diff else 'same'} {name}", *(f"  {d}" for d in diff), sep="\n", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
