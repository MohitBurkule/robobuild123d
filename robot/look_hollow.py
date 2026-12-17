"""`robot hollow SPEC [--part chassis] [--wall 2] [--dry]`: turn a solid printed block into a shell (outside unchanged).

WHY: kit drafts and photo-matched chassis are built as solid prisms with pockets cut for the parts, so a 100 x 80 x 30
mm tub weighs 150-200 g on its own (`mass.over`, "fills 74% of its box <- solid block?"). Hollowing by hand meant
re-deriving every pocket wall.

How: the part's shape tree is stripped of its cuts down to its core solids (the prisms / boxes the cuts were taken
from). Each core (box, cylinder, prism) is shrunk by `--wall` on every face, analytically (shapely buffer of the\nprism outline). The cavity is the union
of those offsets MINUS a keep box around every other part, fastener and insert that reaches into this part (its world
box grown by `--wall`), so every pocket, bore and screw boss keeps a `--wall` thick wall and only material that holds
nothing is removed. The outside skin stays `--wall` thick, so the silhouette and `likeness` do not change.

    part = part  subtract  (union(offset(core_i, -wall)) subtract keep_boxes)

The cavity is closed (an FDM print with an internal void, like a part printed with walls and no infill). Refuses when
no core offsets cleanly or the result is not one solid. Only unrotated top-level parts are supported (all generated
chassis and wheels are). Prints the part's mass before and after; re-run `robot verify` (fit, retention and strength judge the
thinner walls).
"""

from __future__ import annotations

import json
from pathlib import Path


def cores(s):
    """Core solids of a shape tree: subtract -> its base, union -> every item, place -> placed cores."""
    t = s.get("type")
    if t == "subtract":
        return cores(s["base"])
    if t == "union":
        return [c for i in s.get("items") or [] for c in cores(i)]
    if t == "place":
        return [{"type": "place", "shape": c, "at": s.get("at") or [0, 0, 0], "rot": s.get("rot") or [0, 0, 0]}
                for c in cores(s["shape"])]
    return [s]


def inset(c, wall):
    """Shape JSON of core `c` shrunk by `wall` on every face, built analytically (OCC's offset crashes on some prisms),
    or None when the core is too thin or of a type this cannot shrink."""
    t = c.get("type")
    if t == "place":
        i = inset(c["shape"], wall)
        return None if i is None else {**c, "shape": i}
    if t == "box":
        sz = [float(v) - 2 * wall for v in c["size"]]
        return {"type": "box", "size": sz} if min(sz) > wall else None
    if t == "cylinder":
        r, h = float(c["radius"]) - wall, float(c["height"]) - 2 * wall
        return {"type": "cylinder", "radius": r, "height": h} if min(r, h) > wall else None
    if t in ("prism", "spline_prism"):
        from shapely.geometry import Polygon
        h = float(c["height"]) - 2 * wall
        g = Polygon(c["points"]).buffer(-wall, join_style=2, mitre_limit=3.0)
        if h <= wall or g.is_empty or g.geom_type != "Polygon" or g.area < 4 * wall * wall:
            return None
        pts = [[round(x, 3), round(y, 3)] for x, y in list(g.exterior.coords)[:-1]]
        return {"type": "prism", "points": pts, "height": h}
    return None


OUTSIDE_KINDS = {"armor", "wedge", "weapon", "fork", "skirt", "wedgelet"}


def _moving(raw, pid):
    """True when the part or one of its parents has a joint."""
    by = {q["id"]: q for q in raw["parts"]}
    seen = set()
    while pid in by and pid not in seen:
        seen.add(pid)
        if by[pid].get("joint"):
            return True
        pid = by[pid].get("parent")
    return False


def _keep(blo, bhi, wall):
    """Keep shape round a neighbour's world box: a cylinder when two sides are equal (wheels, motors, bores), else the
    box, both grown by `wall`."""
    sz = [float(bhi[i]) - float(blo[i]) for i in range(3)]
    at = [(float(bhi[i]) + float(blo[i])) / 2 for i in range(3)]
    for ax in range(3):
        a, b = [sz[i] for i in range(3) if i != ax]
        if abs(a - b) < 0.05 * max(a, b) and max(a, b) > 4 * wall:
            rot = [[0, 90, 0], [90, 0, 0], [0, 0, 0]][ax]
            return {"type": "place", "shape": {"type": "cylinder", "radius": max(a, b) / 2 + wall,
                                               "height": sz[ax] + 2 * wall}, "at": at, "rot": rot}
    return {"type": "place", "shape": {"type": "box", "size": [v + 2 * wall for v in sz]}, "at": at, "rot": [0, 0, 0]}


def hollow(spec_path, part_id=None, wall=2.0, dry=False, min_core_mm3=500.0):
    from . import shapes, spec as spec_mod, world as world_mod
    p = Path(spec_path)
    raw = json.loads(p.read_text())
    if not part_id:
        part_id = next((q["id"] for q in raw["parts"] if q.get("kind") == "structure"), "chassis")
    part = next((q for q in raw["parts"] if q["id"] == part_id), None)
    if part is None or not part.get("shape"):
        return None, f"no made part `{part_id}`"
    if part.get("process") not in ("fdm", "sla", "resin"):
        return None, f"`{part_id}` is not printed (process {part.get('process')}); only prints are hollowed"
    if any(abs(float(x)) > 1e-9 for x in part.get("rot") or [0, 0, 0]) or part.get("parent"):
        return None, f"`{part_id}` has a rotation or a parent; only unrotated top-level parts are supported"
    off = [float(v) for v in part.get("at") or [0, 0, 0]]  # world -> part frame is a pure translation
    base = p.parent
    cav = []
    for c in cores(part["shape"]):
        o = inset(c, float(wall))
        if o is None:
            continue
        try:
            sol = shapes.to_solid(o, base)
            if sol is not None and float(sol.volume) >= min_core_mm3:
                cav.append(o)
        except Exception:  # noqa: BLE001 - a thin core (a tab, a boss) has nothing to hollow
            continue
    if not cav:
        return None, f"no core of `{part_id}` is thick enough to hollow at a {wall:g} mm wall"
    s = spec_mod.load(spec_path)
    r = world_mod.resolve(s, fast=True)
    w = world_mod.World.start(r)
    body = next((b for b in w.bodies if b.id == part_id), None)
    if body is None:
        return None, f"`{part_id}` did not build"
    lo, hi = (list(map(float, v)) for v in body.aabb)
    keep = []
    for b in w.bodies:
        if b.id == part_id or getattr(b, "is_wire", False):
            continue
        rp = r.parts[b.part_idx] if getattr(b, "part_idx", None) is not None else None
        if rp is not None and (_moving(raw, rp.part.id) or rp.part.kind in OUTSIDE_KINDS):
            continue  # outside panels and moving parts sit on the skin, they need no pocket wall inside
        blo, bhi = b.aabb
        if any(bhi[i] < lo[i] or blo[i] > hi[i] for i in range(3)):
            continue
        keep.append(_keep([blo[i] - off[i] for i in range(3)], [bhi[i] - off[i] for i in range(3)], wall))
    cavity = {"type": "union", "items": cav} if len(cav) > 1 else cav[0]
    if keep:
        cavity = {"type": "subtract", "base": cavity, "cut": keep}
    new = {"type": "subtract", "base": part["shape"], "cut": [cavity]}
    try:
        old_sol, new_sol = shapes.to_solid(part["shape"], base), shapes.to_solid(new, base)
    except Exception as ex:  # noqa: BLE001
        return None, f"hollowed `{part_id}` did not build: {ex}"
    try:
        n = len(new_sol.solids())
    except Exception:  # noqa: BLE001
        n = 1
    if n != 1:
        return None, f"hollowed `{part_id}` is {n} solids (a keep box split it); try a thicker --wall"
    v0, v1 = float(old_sol.volume), float(new_sol.volume)
    msg = (f"{part_id}: {len(cav)} core(s) hollowed at {wall:g} mm, {len(keep)} keep box(es); volume {v0 / 1000:.1f} -> "
           f"{v1 / 1000:.1f} cm3 ({100 * (1 - v1 / v0):.0f}% removed)")
    if v1 > 0.98 * v0:
        return None, msg + ": nothing worth removing (the keep walls fill the cavity), spec not written"
    if dry:
        return None, msg + " (dry run, spec not written)"
    part["shape"] = new
    if "volume_mm3" in part:
        part["volume_mm3"] = round(v1, 1)
    p.write_text(json.dumps(raw, indent=1))
    return part_id, msg


def add_cli(sub):
    p = sub.add_parser("hollow", help="shell a solid printed part (cavity keeps a wall round every pocket; outside unchanged)")
    p.add_argument("spec")
    p.add_argument("--part", help="default: the first structure part (the chassis root)")
    p.add_argument("--wall", type=float, default=2.0, help="skin and pocket wall thickness, mm (default 2)")
    p.add_argument("--dry", action="store_true")
    p.set_defaults(func=_cli)


def _cli(a):
    pid, msg = hollow(a.spec, a.part, a.wall, a.dry)
    print(msg)
    return 0 if pid or a.dry else 1
