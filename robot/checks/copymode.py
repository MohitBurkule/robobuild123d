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
"""

from __future__ import annotations

from ..finding import BLOCKER, WARNING

# Our own combat-effectiveness taste. Anything not listed here, or in COMBAT_GROUPS, stays enforced.
COMBAT_IDS = ("spinner.reach", "spinner.mass_share", "shape.weapon_leads", "archetype.blade_lead",
              "archetype.wedgelets_flank")
COMBAT_GROUPS = ("combat", "coverage")
BELL_IDS = ("spinner.bearing", "kin.bearing_count", "arch.weapon_supports",
            "archetype.disc_supported")
TILT_MAX_DEG = 20.0
NEVER = {"assembly", "interference", "reference_cad"}


def declared(spec) -> dict | None:
    d = (getattr(spec, "raw", None) or {}).get("reference_copy")
    if not d:
        return None
    return d if isinstance(d, dict) else {"robot": str(d)}


def sourced(spec) -> bool:
    return bool(str((declared(spec) or {}).get("source") or "").strip())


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
    d = declared(spec)
    if d is None:
        return []
    used = []
    on_motor = sourced(spec) and _runs_on_motor(spec)
    for fd in findings:
        if fd.passed or fd.severity != BLOCKER or not (_combat(fd) or (on_motor and fd.id in BELL_IDS)):
            continue
        fd.severity = WARNING
        fd.message = f"{fd.message} (not enforced: reference copy of {d.get('robot', 'a real robot')})"
        used.append({"check": fd.id, "parts": list(fd.parts or [])})
    return used
