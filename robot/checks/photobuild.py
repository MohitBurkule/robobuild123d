"""Photos of another build of the same robot.

A robot is photographed over years: another nose or weapon bolted on, a weapon arm swung, a wheel guard torn off. One
model cannot match every photo, and leaving a photo out hides a mismatch. REFERENCE.json therefore names the build:

    "build": {"aws74.webp": {"spec": "spec_wedges.json", "why": "wedge nose on the same two M3 screws"}}

A build that carries another weapon says so with its own `"weapon": {kind, axis, ...}` in the entry.

Photos without an entry show `spec.json`. A photo is scored, at the same pass mark, against the build it names, and that
build must be the same robot: SHARED_MIN of the parts of both specs are identical and in the same place, and the main
printed body keeps BODY_MIN of its volume. Every spec needs at least one photo of its own.

A photo that shows the same build with a joint moved (a flipper up) needs no second spec: `"pose": {photo: {part: angle}}`
turns joints the spec declares, inside their own min..max, for that photo only.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import numpy as np

MAIN = "spec.json"
VARIANT = ".variant"      # spec.variant.json is spec.json with other masters (robot/cad/chassis/variant.py): the same photos
SHARED_MIN = 0.6
BODY_MIN = 0.7
SAME_MM = 0.1
MIN_VOX = 0.4


def declared(rj, name) -> tuple[str, str]:
    """(spec file, reason) of the build a photo shows."""
    e = (rj.get("build") or {}).get(name)
    if isinstance(e, dict):
        return str(e.get("spec") or MAIN), str(e.get("why") or "").strip()
    return (str(e), "") if e else (MAIN, "")


def builds(rj) -> bool:
    """REFERENCE.json assigns some photo to a build."""
    return bool(rj.get("build"))


def weapon(spec, rj):
    """The weapon facts for this spec: those of the `build` entry that names it, else the robot's own `weapon`."""
    path = getattr(spec, "path", None)
    for name, e in (rj.get("build") or {}).items():
        if isinstance(e, dict) and isinstance(e.get("weapon"), dict) and path is not None \
                and declared(rj, name)[0] == Path(path).name != MAIN:
            return e["weapon"]
    return rj.get("weapon")


def is_own(spec, rj, name) -> bool:
    """The photo shows this very spec. Without any `build` entry every photo does."""
    path = getattr(spec, "path", None)
    return not rj.get("build") or path is None or Path(path).name.replace(VARIANT, "") == declared(rj, name)[0]


def is_variant(spec) -> bool:
    """A trial of the robot with other masters: its sibling builds keep theirs, so the two are not held against each other."""
    path = getattr(spec, "path", None)
    return path is not None and VARIANT in Path(path).name


def _load(spec, file):
    from .. import spec as spec_mod, world as world_mod
    base = Path(spec.base_dir)
    path = base / file
    if path.resolve().parent != base.resolve() or not path.is_file():
        raise ValueError(f"`{file}` is not a spec next to this one")
    r = world_mod.resolve(spec_mod.load(path), fast=True)
    return r, world_mod.World.build(r)


def world_of(spec, world, rj, name):
    """The world the photo shows: its build (this one when it is the photo's own), its joints posed."""
    return shown(spec, world, rj, name)[0]


def shown(spec, world, rj, name):
    """(world, spec file or None for this one, problem or None) of what the photo shows; with a problem the joints are unposed."""
    from .. import world as world_mod
    own, turned = is_own(spec, rj, name), bool((rj.get("pose") or {}).get(name))
    if own and not turned:
        return world, None, None
    file = None if own else declared(rj, name)[0]
    r, w = (world_mod.resolve(spec, fast=True), world) if own else _load(spec, file)
    w, _, problem = posed(r, w, rj, name)
    return w, file, problem


def posed(r, world, rj, name):
    """(world, note, problem) with the joints turned as REFERENCE.json `pose` says for this photo."""
    want = (rj.get("pose") or {}).get(name)
    if not want:
        return world, "", None
    if not isinstance(want, dict):
        return world, "", "`pose` must be {part: angle}"
    for pid, v in want.items():
        j = getattr(r.spec.part(pid), "joint", None)
        if j is None:
            return world, "", f"`{pid}` has no joint in this spec"
        if not isinstance(v, (int, float)) or (j.min is not None and v < j.min) or (j.max is not None and v > j.max):
            return world, "", f"`{pid}` at {v} is outside its joint's {j.min:g}..{j.max:g}"
    from .. import world as world_mod
    note = " Posed for this photo: " + ", ".join(f"`{p}` at {v:g}" for p, v in sorted(want.items())) + "."
    turned = world_mod.World.build(r, {**world.joints, **want})
    _carry_screws(r.spec, world, turned)
    return turned, note, None


def _carry_screws(spec, before, after):
    """A screw goes with the part under its head: `fasteners` are placed for the spec's own pose, only parts follow joints."""
    for f in spec.fasteners:
        host = next((p for p in [*(f.through or []), f.threads_into] if p and before.body(p) is not None), None)
        i = after.index(f.id)
        if host is not None and i is not None and not np.allclose(before.body(host).M, after.body(host).M):
            b = after.bodies[i]
            after.bodies[i] = b.placed(after.body(host).M @ np.linalg.inv(before.body(host).M) @ b.M)


def _parts(world):
    return {b.id: b for b in world.bodies if b.part_idx is not None and not b.fastener and not b.is_wire}


def _same(a, b) -> bool:
    if a.kind != b.kind or not np.allclose(a.aabb, b.aabb, atol=SAME_MM):
        return False
    va, vb = abs(a.mesh.volume), abs(b.mesh.volume)
    return abs(va - vb) <= 0.01 * max(va, vb, 1e-9)


def _body_overlap(r, w, r2, w2) -> float:
    """Shared volume over joint volume of the biggest made part of `w` with its namesake in `w2` (0 when that part is missing)."""
    from .likeness import VOX, _jac, _made, _vox
    made = [b for b in _made(w, r) if b.kind == "structure"] or _made(w, r)
    if not made:
        return 1.0
    big = max(made, key=lambda b: abs(b.mesh.volume))
    twin = next((b for b in _made(w2, r2) if b.id == big.id), None)
    if twin is None:
        return 0.0
    if _same(big, twin):
        return 1.0
    shared, va, vb = (float(m.volume()) for m in (big.manifold ^ twin.manifold, big.manifold, twin.manifold))
    if min(va, vb) > 1e-6:   # exact, so a tub with 1.2 mm walls does not depend on where a grid falls
        return shared / (va + vb - shared)
    # a mesh that is no closed solid is compared on a grid; a carbon plate is thinner than the usual grid: two cells through the thinner side, but no finer than MIN_VOX
    pitch = float(np.clip(min(np.ptp(b.aabb, axis=0).min() for b in (big, twin)) / 2, MIN_VOX, VOX))
    return _jac(_vox([big], pitch), _vox([twin], pitch))


def compare(r, w, r2, w2) -> tuple[list, list]:
    """(problems, ids that differ) between two builds that claim to be one robot."""
    # both sides tessellated alike, so an unchanged curved part has the same volume in both
    from .. import world as world_mod
    if not r.fast:
        r = world_mod.resolve(r.spec, fast=True)
        w = world_mod.World.build(r)
    a, b = _parts(w), _parts(w2)
    same = {i for i in a.keys() & b.keys() if _same(a[i], b[i])}
    diff = sorted((a.keys() | b.keys()) - same)
    frac = len(same) / max(len(a), len(b), 1)
    bad = []
    if frac < SHARED_MIN:
        bad.append(f"only {frac * 100:.0f}% of the parts are the same (need {SHARED_MIN * 100:.0f}%)")
    body = _body_overlap(r, w, r2, w2)
    if body < BODY_MIN:
        bad.append(f"the main body overlaps only {body:.2f} (need {BODY_MIN})")
    return bad, diff


def other(ctx, rj, name) -> SimpleNamespace:
    """The other build a photo shows: file, why, r, world, diff (part ids), problems (reasons it does not count)."""
    file, why = declared(rj, name)
    memo = ctx.__dict__.setdefault("_photo_builds", {})
    if file not in memo:
        try:
            r2, w2 = _load(ctx.r.spec, file)
            bad, diff = compare(ctx.r, ctx.world, r2, w2)
            memo[file] = (r2, w2, [] if is_variant(ctx.r.spec) else bad, diff)
        except Exception as e:  # noqa: BLE001 - an unbuildable sibling is a finding, not a crash
            memo[file] = (None, None, [f"it does not build: {e}"], [])
    r2, w2, bad, diff = memo[file]
    if not why and file != MAIN:
        bad = [*bad, "REFERENCE.json gives no `why` for it"]
    return SimpleNamespace(file=file, why=why, r=r2, world=w2, diff=diff, problems=bad)
