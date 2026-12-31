"""Per-fastener waivers: `"waive": {"<check id or prefix>": "<reason>"}` on a fastener entry.

A failing BLOCKER whose id matches a waive key and whose parts list that fastener drops to WARNING with
"waived: <reason>". The reason must be at least MIN_REASON characters and cite the reference (CITE: "RVRN", an
RVnn or FSn part id); otherwise the finding stays a BLOCKER with INVALID appended. Never applies to FORBIDDEN groups.
Every waiver used is listed in the report summary under "waivers".
"""

from __future__ import annotations

import json
import re

from pathlib import Path

from ..finding import BLOCKER, WARNING

MIN_REASON = 20
MIN_WORDS = 4
SOURCE = re.compile(r"https?://[\w-]+(\.[\w-]+)+|\b20\d\d-[01]\d-[0-3]\d\b")  # a page, or the day of a measurement
CITE = re.compile(r"RVRN|\bRV\d{2}\b|\bFS\d+\b")
FORBIDDEN = {"assembly", "interference", "reference_cad", "support", "connection", "connections"}
MEASURED = ("fastener.engagement", "fastener_seat.thread_bite", "fastener_seat.pilot_open", "strength.bolt_pullout")  # physics, not taste
REFERENCE_KEYS = ("reference_cad", "reference_bom", "reference_doc")
INVALID = "invalid waiver: needs the exact check id, a reason and a part id of this robot's own reference (reference_cad / reference_bom, with its files and photos in the robot's folder)"


def reasoned(text) -> bool:
    """A sentence that says why, not a tick: MIN_REASON characters in at least MIN_WORDS different words."""
    text = str(text or "").strip()
    return len(text) >= MIN_REASON and len(set(text.lower().split())) >= MIN_WORDS


def sourced(spec, text) -> bool:
    """The text says where a number comes from: a web address, the date it was measured, or a file in the robot's folder."""
    text = str(text or "").strip()
    return bool(SOURCE.search(text)) or _is_file(spec, text)


def _is_file(spec, name) -> bool:
    try:
        return bool(name) and isinstance(name, str) and (Path(getattr(spec, "base_dir", None) or ".") / name).is_file()
    except (OSError, ValueError):
        return False


def reference_on_file(spec) -> bool:
    """The robot has the reference it names: a document or corner list in its folder, and photos to be compared with. The
    keys alone are only words in the spec."""
    from .likeness import active

    raw = getattr(spec, "raw", None) or {}
    cad, doc = raw.get("reference_cad"), raw.get("reference_doc")
    files = [cad.get("corners") if isinstance(cad, dict) else None, doc.get("path") if isinstance(doc, dict) else None]
    return any(_is_file(spec, f) for f in files) and active(spec)


def cited(spec, reason) -> bool:
    """The reason names a part of the reference this very robot is compared with; "RVRN" on any other robot proves nothing."""
    raw = getattr(spec, "raw", None) or {}
    if not reference_on_file(spec):
        return False
    text = json.dumps([raw.get(k) for k in REFERENCE_KEYS if raw.get(k)], default=str)
    if len(text) <= 2:
        return False
    hits = CITE.findall(str(reason or ""))
    known = set(CITE.findall(text))
    return any(h in known or h == "RVRN" for h in hits)


def valid(reason, spec) -> bool:
    return reasoned(reason) and cited(spec, reason)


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
