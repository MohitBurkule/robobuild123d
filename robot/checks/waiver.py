"""Per-fastener waivers: `"waive": {"<check id or prefix>": "<reason>"}` on a fastener entry.

A failing BLOCKER whose id matches a waive key and whose parts list that fastener drops to WARNING with
"waived: <reason>". The reason must be at least MIN_REASON characters and cite the reference (CITE: "RVRN", an
RVnn or FSn part id); otherwise the finding stays a BLOCKER with INVALID appended. Never applies to FORBIDDEN groups.
Every waiver used is listed in the report summary under "waivers".
"""

from __future__ import annotations

import json
import re

from ..finding import BLOCKER, WARNING

MIN_REASON = 20
CITE = re.compile(r"RVRN|\bRV\d{2}\b|\bFS\d+\b")
FORBIDDEN = {"assembly", "interference", "reference_cad", "support", "connection", "connections"}
MEASURED = ("fastener.engagement", "fastener_seat.thread_bite", "fastener_seat.pilot_open", "strength.bolt_pullout")  # physics, not taste
REFERENCE_KEYS = ("reference_cad", "reference_bom", "reference_doc")
INVALID = "invalid waiver: needs the exact check id, a reason and a part id of this robot's own reference (reference_cad / reference_bom)"


def cited(spec, reason) -> bool:
    """The reason names a part of the reference this very robot is compared with; "RVRN" on any other robot proves nothing."""
    raw = getattr(spec, "raw", None) or {}
    text = json.dumps([raw.get(k) for k in REFERENCE_KEYS if raw.get(k)], default=str)
    if len(text) <= 2:
        return False
    hits = CITE.findall(str(reason or ""))
    known = set(CITE.findall(text))
    return any(h in known or h == "RVRN" for h in hits)


def valid(reason, spec) -> bool:
    return len(str(reason or "").strip()) >= MIN_REASON and cited(spec, reason)


def _matches(fid, key) -> bool:
    """A key names one check (or its sub-checks, `fastener.hole_record.length`), never a whole group."""
    key = key.rstrip(".")
    return fid == key or ("." in key and fid.startswith(key + "."))


def apply(spec, findings) -> list:
    """Downgrade waived findings in place; return the waivers used as dicts."""
    used = []
    waives = {f.id: (getattr(f, "waive", None) or {}) for f in spec.fasteners}
    for fd in findings:
        if fd.passed or fd.severity != BLOCKER or fd.group in FORBIDDEN or fd.id in MEASURED:
            continue
        for fid, w in waives.items():
            hit = next((k for k in w if fid in fd.parts and _matches(fd.id, k)), None)
            if hit is None:
                continue
            ok = valid(w[hit], spec)
            if ok:
                fd.severity = WARNING
                fd.message = f"{fd.message} waived: {w[hit]}"
            else:
                fd.message = f"{fd.message} {INVALID}"
            used.append({"fastener": fid, "check": fd.id, "reason": w[hit], "valid": ok})
            break
    return used
