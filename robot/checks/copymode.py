"""Reference-copy mode: `"reference_copy": {"robot": "<name>", "source": "<where the real robot is documented>"}` in a spec.

A copy of a real robot has to look and work like the original, so combat-effectiveness rules that only encode OUR design
preferences (a vertical spinner's rim must reach the floor, the weapon must lead the chassis, the rotor mass share) must
not force the copy to deviate. In copy mode those findings drop from BLOCKER to WARNING ("not enforced on a reference
copy") and are listed under `copy_mode` in the report summary. Physical validity (interference, assembly, mass, fit,
fasteners, wiring) is never relaxed: a copy still has to be buildable. Our own robots (no `reference_copy`) keep every rule.

Weapon carried by its motor (BELL_IDS): many real antweights screw the rotor straight to an outrunner's bell and run on the
motor's own two bearings, with no second support. We do not design that (a side hit bends the motor shaft), but a copy of a
robot that has it may keep it, as a warning, when `reference_copy.source` says where it is documented and the rotor really is
joined to the bell of a catalogue weapon motor.

Tilted weapon (TILT_MAX_DEG): some real robots lean their rotor (RBMK's bars, 14 deg). A sourced copy may lean it that far
from the axis its type implies, as a warning; every clearance and load check already uses the real axis.

Printed nose (`printed_front`): some real robots run a printed nose that yields under our tip load. A sourced copy may keep one,
as a warning with the stress in it, for each part it names with the photo that shows it: `"printed_front": {"nose":
{"photo": "ref.png", "shows": "<what in the photo tells that this part is printed, in this shape>"}}` in `reference_copy`.
"""

from __future__ import annotations

from pathlib import Path

from ..finding import BLOCKER, WARNING

# Our own combat-effectiveness taste. Anything not listed here, or in COMBAT_GROUPS, stays enforced.
COMBAT_IDS = ("spinner.reach", "spinner.mass_share", "shape.weapon_leads", "archetype.blade_lead",
              "archetype.wedgelets_flank")
COMBAT_GROUPS = ("combat", "coverage")
BELL_IDS = ("spinner.bearing", "kin.bearing_count", "arch.weapon_supports",
            "archetype.disc_supported")
TILT_MAX_DEG = 20.0
SHOWS_MIN = 30  # characters: a sentence on what the photo shows, not a tick
PHOTO_EXT = (".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif")
NEVER = {"assembly", "interference", "reference_cad"}


def declared(spec) -> dict | None:
    d = (getattr(spec, "raw", None) or {}).get("reference_copy")
    if not d:
        return None
    return d if isinstance(d, dict) else {"robot": str(d)}


def sourced(spec) -> bool:
    return bool(str((declared(spec) or {}).get("source") or "").strip())


def printed_front(spec, pid) -> str | None:
    """The photo that shows part `pid` as a printed nose on the real robot, or None when that is not documented."""
    d = (declared(spec) or {}).get("printed_front")
    e = d.get(pid) if isinstance(d, dict) else None
    if not sourced(spec) or not isinstance(e, dict) or len(str(e.get("shows") or "").strip()) < SHOWS_MIN:
        return None
    name = str(e.get("photo") or "")
    base = Path(getattr(spec, "base_dir", None) or ".")
    if Path(name).name != name or Path(name).suffix.lower() not in PHOTO_EXT:
        return None
    return name if any((d_ / name).is_file() for d_ in (base / "reference", base)) else None


def tilt_severity(spec, tilt_deg):
    """Severity of a weapon axis `tilt_deg` away from the one its robot type implies."""
    return WARNING if sourced(spec) and tilt_deg <= TILT_MAX_DEG else BLOCKER


def _combat(fd) -> bool:
    return (fd.id in COMBAT_IDS or any(fd.id.startswith(i + ".") for i in COMBAT_IDS)
            or fd.group in COMBAT_GROUPS) and fd.group not in NEVER


def _runs_on_motor(spec) -> bool:
    """Every spinning weapon is bolted, pinned or pressed to the bell of its own catalogue motor."""
    from .archetype import _bell_carries, rotor_set

    seen = False
    for p in getattr(spec, "parts", None) or []:
        if p.kind != "weapon" or p.weapon is None:
            continue
        mid = p.weapon.motor
        m = spec.part(mid) if mid else None
        if m is None or not m.catalog or m.kind not in ("weapon_motor", "weapon_motor_stator", "motor"):
            return False
        if not _bell_carries(spec, mid, rotor_set(spec, p.id)):
            return False
        seen = True
    return seen


def apply(spec, findings) -> list:
    """Downgrade combat-taste BLOCKERs to WARNING on a reference copy, in place; return what was relaxed."""
    from .contain import documented

    d = declared(spec)
    if d is None or not documented(spec, d):
        return []   # validity.copy_unsourced blocks it
    used = []
    on_motor = sourced(spec) and _runs_on_motor(spec)
    for fd in findings:
        if fd.passed or fd.severity != BLOCKER or not (_combat(fd) or (on_motor and fd.id in BELL_IDS)):
            continue
        fd.severity = WARNING
        fd.message = f"{fd.message} (not enforced: reference copy of {d.get('robot', 'a real robot')})"
        used.append({"check": fd.id, "parts": list(fd.parts or [])})
    return used
