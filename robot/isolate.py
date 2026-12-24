"""Runs a robot's own Python (model files, params modules) in a child process.

A spec may name Python files, and whoever wrote the robot wrote them. In the process that judges the robot they could replace
any check. Here they run in a child, with a cache folder of its own, and the judge gets back a B-rep file or numbers and
nothing that is executed when read. The judge measures and tessellates the solid itself.

This keeps the verdict out of reach of a model's code by accident or by monkeypatching. It is no sandbox: the child has the
user's rights on the disk, so a robot folder from a stranger is still a program from a stranger.

    solid = isolate.solid(path, params)                              # build(**params) of a model file
    values = isolate.numbers({"P": "params.py"}, ["P.X + 2"])        # expressions over params modules
"""

from __future__ import annotations

import atexit
import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ENV = "ROBOT_BUILDER"        # set in the child: its own nested models are built in place
TIMEOUT_S = float(os.environ.get("ROBOT_BUILD_TIMEOUT") or 600)
KEPT_FROM_CHILD = ("ROBOT_SHARED_CACHE",)      # a cache other processes trust

_lock = threading.RLock()
_child = None


class ChildError(RuntimeError):
    """The robot's code failed, or took its process down."""


def wanted() -> bool:
    """False in the child itself, and under an in-process `Design`: that is a sweep which already runs the robot's settings here."""
    if os.environ.get(ENV):
        return False
    from . import design

    return design.current() is None


def _env() -> dict:
    env = {k: v for k, v in os.environ.items() if k not in KEPT_FROM_CHILD}
    cache = Path(env.get("ROBOT_CACHE") or Path.home() / ".cache" / "robot") / "builder"
    env.update({ENV: "1", "ROBOT_CACHE": str(cache), "ROBOT_JOBS": "1", "PYTHONPATH": os.pathsep.join(p or os.getcwd() for p in sys.path)})
    env.pop("PYTEST_CURRENT_TEST", None)       # changes with every test
    return env


class _Child:
    """One builder process, kept between calls (it holds the CAD kernel)."""

    def __init__(self, env):
        self.owner, self.env, self.cwd = os.getpid(), env, os.getcwd()
        self.proc = subprocess.Popen([sys.executable, "-m", "robot.isolate"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env, text=True)

    def fits(self, env) -> bool:
        return self.owner == os.getpid() and self.proc.poll() is None and self.env == env and self.cwd == os.getcwd()

    def ask(self, job):
        late = threading.Event()

        def stop():
            late.set()
            self.proc.kill()

        timer = threading.Timer(TIMEOUT_S, stop)
        timer.start()
        try:
            self.proc.stdin.write(json.dumps(job) + "\n")
            self.proc.stdin.flush()
            line = self.proc.stdout.readline()
        except OSError:
            line = ""
        finally:
            timer.cancel()
        if not line:
            self.close()        # reaped here, so that the next call does not take a dying process for a live one
            raise ChildError(f"no answer after {TIMEOUT_S:.0f} s" if late.is_set() else "the model's process ended without an answer")
        return json.loads(line)

    def close(self):
        if self.owner == os.getpid() and self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait()


def _ask(job):
    global _child
    with _lock:
        env = _env()
        if _child is None or not _child.fits(env):
            close()
            _child = _Child(env)
        got = _child.ask(job)
    if not isinstance(got, dict) or "value" not in got:
        raise ChildError(str(got.get("error") if isinstance(got, dict) else got))
    return got["value"]


@atexit.register
def close():
    """End this process's builder; the next call starts a fresh one."""
    global _child
    if _child is not None:
        _child.close()
    _child = None


def solid(path, params=None):
    """The solid `build(**params)` of the model file returns, read back from a B-rep file without the mesh stored in it."""
    import build123d as b
    from OCP.BinTools import BinTools
    from OCP.BRepTools import BRepTools
    from OCP.TopoDS import TopoDS_Shape

    shape = TopoDS_Shape()
    with tempfile.TemporaryDirectory(prefix="robot_model_") as tmp:
        out = Path(tmp) / "part.bin"
        _ask({"do": "solid", "file": str(path), "params": params or {}, "out": str(out)})
        if not out.is_file():
            raise ChildError("the model gave no solid")
        BinTools.Read_s(shape, str(out))
    if shape.IsNull():
        raise ChildError("the model gave no solid")
    BRepTools.Clean_s(shape)
    return b.Compound.cast(shape)


def numbers(files, exprs) -> list:
    """Values of expressions over the params modules `files` ({alias: path}). Raises ChildError naming the one that fails."""
    exprs = list(exprs)
    got = _ask({"do": "numbers", "files": {k: str(v) for k, v in files.items()}, "exprs": exprs})
    return [float(v) for v in got]


def rig_mates(src, module, attr) -> list:
    """[(parent, child)] of the assembly rig `module:attr` under the folder `src`."""
    return [(str(a), str(c)) for a, c in _ask({"do": "rig", "src": str(src), "module": module, "attr": attr})]


# ------------------------------------------------------------------------------------------------ in the child
def _do_solid(job):
    from OCP.BinTools import BinTools

    from . import shapes

    # Binary: the text format rounds the numbers, which made a valid thin tub invalid.
    BinTools.Write_s(shapes.run_model(Path(job["file"]), job["params"]).wrapped, job["out"])
    return True


def _do_numbers(job):
    import math

    from . import params_override

    ns = {"math": math, **{alias: params_override.load_file(f) for alias, f in job["files"].items()}}
    out = []
    for text in job["exprs"]:
        try:
            out.append(float(eval(text, {"__builtins__": {}}, ns)))  # noqa: S307  the robot's own expression, in the robot's own process
        except Exception as e:  # noqa: BLE001
            raise ValueError(f"cannot evaluate `{text}`: {e}") from e
    return out


def _do_rig(job):
    import importlib

    if job["src"] not in sys.path:
        sys.path.insert(0, job["src"])
    rig = getattr(importlib.import_module(job["module"]), job["attr"])
    rig = rig() if callable(rig) else rig
    return [(m[0], m[2]) for m in getattr(rig, "_mates", [])]


_DO = {"solid": _do_solid, "numbers": _do_numbers, "rig": _do_rig}


def main():
    from .procs import end_with

    end_with(os.getppid())
    answers = os.fdopen(os.dup(1), "w")        # what a model prints goes to stderr, not between the answers
    os.dup2(2, 1)
    for line in sys.stdin:
        job = json.loads(line)
        try:
            answer = {"value": _DO[job["do"]](job)}
        except Exception as e:  # noqa: BLE001 - a broken model is a finding of the judge
            answer = {"error": f"{type(e).__name__}: {e}"}
        answers.write(json.dumps(answer) + "\n")
        answers.flush()


if __name__ == "__main__":
    main()
