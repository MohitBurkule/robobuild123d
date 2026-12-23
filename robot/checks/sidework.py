"""Slow check groups on spare cores.

The groups in SIDE read only the resolved robot and its bodies, never another group's results, so a full run judges them
in their own processes while the main process works through the rest. Findings, metrics and not-checked notes are the
ones an in-process run gives, merged in the usual group order. Whatever goes wrong here (a worker that dies, a robot
that does not pickle) sends the group back to the main process.

`--jobs 1` or ROBOT_SIDE=0 keeps everything in one process.
"""

from __future__ import annotations

import os
import time

SIDE = ("practice", "likeness", "sharp_corner", "support")  # longest first
MERGED = ("metrics", "not_checked")  # the only context fields these groups write
TIMEOUT_S = 1800


def _worker(r, opts, name):
    from .. import world as world_mod
    from . import Ctx, MODULE
    import importlib

    world_mod.JOBS = 1
    t0 = time.time()
    ctx = Ctx(r, world_mod.World.start(r), opts)
    found = importlib.import_module(f"robot.checks.{MODULE.get(name, name)}").run(ctx)
    extra = [k for k in ("routes", "captive", "assembly") if getattr(ctx, k)]
    if extra:
        raise RuntimeError(f"`{name}` writes {extra}: it is not a side group")
    return found, {k: getattr(ctx, k) for k in MERGED}, time.time() - t0


def _in_process_state() -> bool:
    """Settings that live only in this process (a parameter sweep, an active Design): a worker would not see them."""
    from .. import params_override
    from ..design import current

    return bool(params_override.key()) or current() is not None


class SideWork:
    """`start` the given groups, then `run` each in its turn: {group: seconds} of the finished ones is in `took`."""

    def __init__(self, r, opts, names):
        from .. import world as world_mod

        self.jobs, self.took, self.pool = {}, {}, None
        cores = min(world_mod.JOBS or 1, os.cpu_count() or 1)
        names = [n for n in SIDE if n in names]
        if len(names) < 2 or cores < 2 or r.fast or os.environ.get("ROBOT_SIDE") == "0" or _in_process_state():
            return
        import multiprocessing as mp
        from concurrent.futures import ProcessPoolExecutor

        # spawn, not fork: this process holds OCP / BLAS threads
        self.pool = ProcessPoolExecutor(min(cores - 1, len(names)), mp_context=mp.get_context("spawn"))
        try:
            self.jobs = {n: self.pool.submit(_worker, r, opts, n) for n in names}
        except Exception as e:  # noqa: BLE001 - every group still runs in this process
            print(f"  [side] not started ({type(e).__name__}: {e})", flush=True)

    def run(self, name, mod, ctx):
        """The findings of group `name`, from its worker when it has one, else from this process."""
        job = self.jobs.pop(name, None)
        if job is None:
            return mod.run(ctx)
        try:
            found, wrote, took = job.result(timeout=TIMEOUT_S)
        except Exception as e:  # noqa: BLE001 - the check itself decides, here
            print(f"  [side] {name}: {type(e).__name__}: {e}; running it here", flush=True)
            return mod.run(ctx)
        ctx.metrics.update(wrote["metrics"])
        ctx.not_checked.extend(wrote["not_checked"])
        self.took[name] = round(took, 3)
        return found

    def close(self):
        if self.pool is not None:
            self.pool.shutdown(wait=False, cancel_futures=True)
