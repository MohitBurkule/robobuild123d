"""`robot fleet`: full verify of many robots, for CI. `plan` picks the builds a change touches, `run` verifies one share
of them, `report` joins the shares, compares them with the committed `robots/STATUS.json` and writes the status table.

A build is one `robots/<name>/spec*.json`, or a template. A blocker the status file does not know fails the report: a pull request
cannot turn a robot red unnoticed, and a robot that was red before does not stop work on something else."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATUS = "robots/STATUS.json"
SHARE = 8            # builds per machine a plan aims at
MAX_SHARDS = 12
TIMEOUT_S = 1800     # one build
SHARED = ("robot/", "src/")                                     # code every robot is verified with
NOT_SHARED = ("robot/tests/", "robot/docs/", "robot/evals/", "robot/fight/", "robot/fleet.py", "robot/llm_pack.py")
NOT_MODEL = (".md", ".html", ".stl", ".step")                    # files of a robot folder that no check reads
NOT_MODEL_DIRS = ("renders", "stl", "step", "tests", "docs", "parts_compare")


def builds(root=ROOT) -> list:
    """Every robot, and the templates people start from (Revron's is `robots/revron` itself)."""
    root = Path(root)
    starts = [p for p in root.glob("robot/templates/*.json") if not p.stem.startswith("revron")]
    return sorted(str(p.relative_to(root)) for p in [*root.glob("robots/*/spec*.json"), *starts])


def touched(files, all_builds) -> list:
    """The builds whose verdict the changed `files` can move."""
    robots = set()
    for f in files:
        if f.startswith(SHARED) and not f.startswith(NOT_SHARED) and not f.endswith(".md"):
            return list(all_builds)
        part = Path(f).parts
        if len(part) > 2 and part[0] == "robots" and part[2] not in NOT_MODEL_DIRS and not f.endswith(NOT_MODEL) and f != STATUS:
            robots.add(part[1])
    return [b for b in all_builds if Path(b).parts[1] in robots]


def shards(n_builds) -> int:
    return min(MAX_SHARDS, -(-n_builds // SHARE))


def verify(spec, root=ROOT, timeout=TIMEOUT_S) -> dict:
    """{"build", "blockers": {id: count}, "examples": {id: message}, ...} of a full verify in its own process."""
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "report.json"
        env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(root), str(Path(root) / "src")]), "ROBOT_AUTOHELP": "0"}
        try:
            r = subprocess.run([sys.executable, "-m", "robot", "verify", spec, "--json", str(out)], cwd=root, env=env,
                               capture_output=True, text=True, timeout=timeout)
            tail = (r.stderr or r.stdout)[-400:]
        except subprocess.TimeoutExpired:
            tail = f"no verdict after {timeout} s"
        row = {"build": spec, "seconds": round(time.time() - t0)}
        if not out.exists():
            return {**row, "blockers": {"fleet.no_verdict": 1}, "examples": {"fleet.no_verdict": tail}}
        rep = json.loads(out.read_text())
    count, example = {}, {}
    for f in rep["findings"]:
        if not f["pass"] and f["severity"] == "blocker" and f.get("kind") != "parity":
            count[f["id"]] = count.get(f["id"], 0) + 1
            example.setdefault(f["id"], f["message"][:300])
    if rep.get("ok") is None:   # a full verify that left groups out is no verdict either
        count["fleet.partial"], example["fleet.partial"] = 1, ", ".join(rep.get("unjudged") or [])[:300]
    return {**row, "blockers": count, "examples": example, "mass_g": rep["metrics"].get("mass_total_g"), "revision": rep.get("checks_revision")}


def load_status(path) -> dict:
    """{build: {blocker id: count}} of the committed status file; empty without one."""
    p = Path(path)
    return {r["build"]: r["blockers"] for r in json.loads(p.read_text())["builds"]} if p.exists() else {}


def worse(rows, known) -> list:
    """[(build, id, count, known count)]: blockers beyond what the status file already lists."""
    return [(r["build"], i, n, known.get(r["build"], {}).get(i, 0)) for r in rows for i, n in sorted(r["blockers"].items())
            if n > known.get(r["build"], {}).get(i, 0)]


def table(rows, known=None) -> str:
    red = [r for r in rows if r["blockers"]]
    out = [f"{len(rows) - len(red)} of {len(rows)} builds pass the full verify, {len(red)} have blockers.", ""]
    if red:
        out += ["| Build | Blockers | Which |", "|---|---|---|"]
        for r in sorted(red, key=lambda r: (-sum(r["blockers"].values()), r["build"])):
            new = {i for b, i, _, _ in worse([r], known)} if known is not None else set()
            which = ", ".join(f"{'**new** ' if i in new else ''}`{i}` {n}" for i, n in sorted(r["blockers"].items()))
            out.append(f"| {r['build'].removeprefix('robots/')} | {sum(r['blockers'].values())} | {which} |")
    return "\n".join(out) + "\n"


def save_status(rows, path):
    """Merge `rows` into the status file (builds that are gone drop out) and write the readable table beside it."""
    p = Path(path)
    old = {r["build"]: r for r in json.loads(p.read_text())["builds"]} if p.exists() else {}
    keep = ("build", "blockers", "examples", "revision")   # no times or masses: the file changes only when a verdict does
    old.update({r["build"]: {k: r.get(k) for k in keep} for r in rows})
    here = set(builds(p.resolve().parents[1]))
    now = [old[b] for b in sorted(old) if b in here]
    p.write_text(json.dumps({"builds": now}, indent=1) + "\n")
    p.with_suffix(".md").write_text("# Robot status\n\nWritten by the nightly `robot fleet` job, do not edit.\n\n" + table(now))


def cli(a):
    if a.what == "plan":
        files = [x.strip() for x in sys.stdin if x.strip()]
        todo = builds() if a.all else touched(files, builds())
        n = shards(len(todo))
        print(json.dumps({"builds": todo, "shards": [f"{i}/{n}" for i in range(n)]}))
        return 0
    if a.what == "run":
        i, n = (int(x) for x in a.shard.split("/"))
        todo = json.loads(Path(a.plan).read_text())["builds"][i::n] if a.plan else a.files
        rows = []
        for spec in todo:
            rows.append(verify(spec, timeout=a.timeout))
            bad = rows[-1]["blockers"]
            print(f"{spec}: {sum(bad.values())} blockers in {rows[-1]['seconds']} s {bad or ''}", flush=True)
            Path(a.out).write_text(json.dumps(rows, indent=1))
        return 0
    rows = [r for f in a.files for r in json.loads(Path(f).read_text())]
    known = load_status(ROOT / STATUS)
    text = table(rows, known)
    planned = set(json.loads(Path(a.plan).read_text())["builds"]) if a.plan else set()
    missing = sorted(planned - {r["build"] for r in rows})
    if missing:
        text += f"\nNo result for {len(missing)} builds: {', '.join(missing)}\n"
    new = worse(rows, known)
    for b, i, n, old in new:
        row = next(r for r in rows if r["build"] == b)
        text += f"\n- {b}: `{i}` {n} (known {old}): {row['examples'].get(i, '')}"
    print(text)
    if a.write:
        save_status(rows, ROOT / STATUS)
        return 1 if missing else 0
    return 2 if new or missing else 0


def add_cli(sub):
    p = sub.add_parser("fleet", help="verify many robots (CI): plan, run, report")
    p.add_argument("what", choices=("plan", "run", "report"))
    p.add_argument("files", nargs="*", help="run: spec paths; report: result files of the shares. plan reads changed paths from stdin")
    p.add_argument("--all", action="store_true", help="plan: every build")
    p.add_argument("--plan", help="run, report: the file `plan` printed")
    p.add_argument("--shard", default="0/1", help="run: this machine's share, i/n")
    p.add_argument("--out", default="fleet.json", help="run: results")
    p.add_argument("--timeout", type=int, default=TIMEOUT_S, help="run: seconds per build")
    p.add_argument("--write", action="store_true", help="report: write robots/STATUS.json and STATUS.md instead of failing on new blockers")
    p.set_defaults(func=cli)
