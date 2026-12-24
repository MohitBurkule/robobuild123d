"""Fastener seats (`fastener_seat.*`): the head and thread of every screw match the hole cut for it.

Uses robot.cad.seat probes. A fastener carrying a `hole` record (written by robot.cad.holes.FastenerRecord.to_spec)
is held to that record (BLOCKER on mismatch); others get the defaults of their head type (WARNING): a countersunk
head must be flush, no head may sit inside material, every head must bear on something.
"""

from __future__ import annotations

import numpy as np

from ..cad import seat
from ..finding import BLOCKER, WARNING, fail, ok

G = "fastener_seat"
LOOSE_INTO = ("through", "self_tap", "thread_forming")  # records that name no tapped hole, yet the screw threads in
LOOSE_BITE = 0.2  # share of the engagement where the thread meets material; below it the screw holds nothing
COTS_THREAD_KINDS = ("insert", "nut", "pin", "standoff", "motor", "weapon_motor", "servo", "bearing")


def _inside_any(bodies):
    def f(P):
        P = np.atleast_2d(P)
        out = np.zeros(len(P), bool)
        for b in bodies:
            out |= b.inside(P)
        return out
    return f


def run(ctx):
    r, w = ctx.r, ctx.world
    parts = [b for b in w.bodies if not b.fastener and not b.is_wire]
    out, n = [], 0
    for f in r.spec.fasteners:
        try:
            hb = [w.body(x) for x in (f.through or []) if w.body(x) is not None]
            tb = w.body(f.threads_into) if f.threads_into else None
            host = _inside_any(hb or [b for b in parts if b is not tb] or parts)
            th = tb.inside if tb is not None else None
            if tb is not None and tb.kind == "insert":
                # a modelled heat-set insert: the bore and its wall are in the part that holds the insert, not in the
                # brass itself (which fills the bore)
                th = _inside_any([b for b in parts if b is not tb and b.kind != "insert"])
            hole = getattr(f, "hole", None) or (getattr(f, "_extra", None) or {}).get("hole") or {}
            if tb is not None and tb.kind == "nut" and hole.get("into") == "nut":
                # a modelled nut fills its own pocket: probe the parts around it
                th = _inside_any([b for b in parts if b.kind != "nut"])
            elif tb is not None and hole.get("into") in LOOSE_INTO and (
                    tb.kind in COTS_THREAD_KINDS or getattr(r.parts[tb.part_idx].part, "process", None) == "cots"):
                th = None  # a nut, insert, standoff or motor carries its own thread (not modelled): no pilot to probe
            m = seat.probe(f, host, th)
        except ValueError as e:
            ctx.not_checked.append(f"Fastener `{f.id}` seat: {e}")
            continue
        n += 1
        for cid, good, rec, msg in seat.judge(f, m):
            if good:
                continue
            sev = BLOCKER if rec else WARNING
            if cid in ("pilot_open", "thread_bite") and hole.get("into") in LOOSE_INTO:
                sev = WARNING  # the record names no tapped hole, so the pilot and thread depth are our guess
                if cid == "thread_bite" and m["thread_bite"] < LOOSE_BITE:
                    sev = BLOCKER  # whatever the pilot was meant to be: this screw turns in air
            out.append(fail(f"fastener_seat.{cid}", G, sev, "Screw does not fit its hole", msg)
                       .on(f.id, *[x for x in [*(f.through or []), f.threads_into] if x]).here(f.at)
                       .fix("Cut the hole with robot.cad.holes.hole(...) and use its FastenerRecord for this fastener."))
    if n and not out:
        out.append(ok("fastener_seat.ok", G, "Screw heads and threads fit their holes", f"{n} fasteners probed."))
    return out
