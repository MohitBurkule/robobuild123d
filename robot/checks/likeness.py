"""Copy-of-a-real-robot gate (`likeness.*`): a spec that sits next to reference photos must LOOK like them and must not
be a stock template or another robot's spec with a new name.

Active when the spec's folder has `reference/` photos or a `REFERENCE.json` (photo-read facts written by whoever
collected the photos, NOT by the builder). All findings are blockers:

- likeness.template_copy   made-part voxel IoU >= 0.80 with a bundled template (robot/templates), or >= 0.80 shape
                           fingerprint overlap with a sibling robots/<other>/spec.json.
- likeness.no_reference    no `reference` entry with a photo from reference/ and a mask.
- likeness.mask_source     the mask is not the photo's own silhouette (`robot mask` of that photo, IoU < 0.85), so it
                           was drawn to fit the model.
- likeness.silhouette      IoU of the model's silhouette with the photo mask, from the best pinhole camera (`photocam`:
                           azimuth, elevation, roll and distance are searched), is below SIL_MIN, or not better than the
                           stock template's through the same search. Never mirrored (a photo is not a mirror image).
                           With REFERENCE.json `view` {photo: top|front|rear|left|right|front_left_iso|front_right_iso|
                           rear_left_iso|rear_right_iso|bottom} only cameras within 15 deg of that sector (+ optional
                           `elevation` {photo: deg}, +-15 deg); else any front or side camera (rear only with `rear_ok`
                           [photos]).
- likeness.view            a declared view whose camera matches clearly worse (VIEW_MARGIN) than a camera in another
                           sector: the model faces the wrong way (built backwards / mirrored) or the view is wrong.
- likeness.build           a photo that REFERENCE.json `build` {photo: {spec, why}} assigns to another build of this robot
                           (`photobuild`) names a spec that is missing, gives no reason or is not the same robot; or no
                           photo is left that shows this spec.
- likeness.pose            REFERENCE.json `pose` {photo: {part: angle}} turns a joint the spec does not have, or past its min..max.
- likeness.type            spec robot_type / wheel count differ from REFERENCE.json.
- REFERENCE.json may also carry `photos` [usable photo file names; each needs an entry] and `mask_thr` {photo: thr}
  (the collector's `robot mask --thr` where the default picks up the floor) and `crop` {photo: [x0,y0,x1,y1] 0..1} and `mask_mode` {photo: "textured"|"cut"}
  (keep one robot when the photo shows two).
- likeness.see_through     REFERENCE.json `see_through` {photo: [part ids]} leaves clear parts (PC, PETG) out of the outline;
                          the whole model must still match within CLEAR_LOSS of the pass mark
- likeness.not_robot       REFERENCE.json `not_robot` {photo: [{what, poly: [[x, y], ...] 0..1}]} names other objects in
                           the photo (mask mode "cut": their pixels are background). Blocks when an entry does not say
                           what it is, or when over DRAWN_MAX of the outline follows a polygon where the photo shows no
                           edge: the polygon then cuts through the robot.
- likeness.part_colour (warning) a part has another colour than the photo shows where it is (`photocolour`).
- likeness.weapon          REFERENCE.json `weapon` {kind, axis, position, width_frac, teeth}: weapon part missing, wrong
                           kind, wrong axis, wrong place, wrong width (+-25 %), wrong tooth count.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from ..finding import BLOCKER, WARNING, fail, ok
from . import photobuild, photocam, photocolour

G = "likeness"
COPY_IOU = 0.80
CLEAR = {"pc", "polycarbonate", "petg"}  # materials sold as clear sheet or filament
METAL = ("steel", "alu", "titan", "ti", "hardox", "brass", "tungsten")
CLEAR_LOSS = 0.10  # with its clear parts drawn the model may match at most this much worse than SIL_MIN
# Pass mark for the fitted camera, set by scoring 21 robots against each other's photos (187 wrong pairs, 2026-12-23):
# 0.87 lets 21 % of wrong robots through; 0.80 with the old flat cameras let 25 % (0.80 here would let 70 %).
SIL_MIN = 0.87
SIL_STRONG = 0.90  # no stock template gets this close to a photo of another robot (best 0.892)
VIEW_MARGIN = 0.06
SIL_MARGIN = 0.0  # at least as close to the photo as the closest stock template (copies are caught by template_copy)
MASK_MIN = 0.85
DRAWN_MAX = 0.05  # polygons round the real neighbours of robot IO give 0.02, ones laid across the robot 0.10 to 0.15
VOX = 2.0
IMG = (".png", ".jpg", ".jpeg", ".webp")
TEMPLATES = Path(__file__).resolve().parents[1] / "templates"


def _base(spec):
    return Path(getattr(spec, "base_dir", ".") or ".")


def active(spec) -> bool:
    b = _base(spec)
    return (b / "REFERENCE.json").exists() or any(p.suffix.lower() in IMG for p in (b / "reference").glob("*"))


def folder_key(spec) -> str:
    """Hash of what this group reads outside the spec: the folder's photos + REFERENCE.json and sibling specs."""
    import hashlib
    h = hashlib.sha256()
    b = _base(spec)
    files = [b / "REFERENCE.json", *sorted((b / "reference").glob("*"))]
    if photobuild.builds(_refjson(spec)):  # photos of other builds: their specs and model code count too
        files += [*sorted(b.glob("*.json")), *sorted(b.rglob("*.py"))]
    if b.parent.name == "robots":
        files += [p for p in sorted(b.parent.glob("*/spec.json")) if p.parent.resolve() != b.resolve()]
    for p in files:
        if p.is_file():
            h.update(str(p.name).encode())
            h.update(p.read_bytes())
    return h.hexdigest()


def _made(world, r):
    out = []
    for b in world.bodies:
        if b.part_idx is None or b.fastener or b.is_wire:
            continue
        rp = r.parts[b.part_idx]
        if rp.cat is None:
            out.append(b)
    return out


VOX_GRID = 2  # raise when _vox numbers its cells differently, then rebuild the shipped template data


def _vox(bodies, pitch=VOX):
    """Cells of one grid shared by everything in the world whose centre lies in a body."""
    pts = []
    for b in bodies:
        lo, hi = b.aabb
        g = [np.arange(int(np.floor(lo[i] / pitch)), int(np.ceil(hi[i] / pitch))) for i in range(3)]
        cells = np.stack(np.meshgrid(*g, indexing="ij"), -1).reshape(-1, 3)
        if len(cells):
            pts.append(cells[b.inside((cells + 0.5) * pitch)])
    if not pts:
        return set()
    return set(map(tuple, np.concatenate(pts)))


def _jac(a, b):
    u = len(a | b)
    return len(a & b) / u if u else 0.0


def _fp(raw):
    """Rounded (1 mm) canonical JSON of every made part's shape + pose: survives renames and id changes."""
    out = set()
    for p in raw.get("parts") or []:
        if p.get("catalog"):
            continue
        s = json.dumps({"shape": p.get("shape"), "at": p.get("at"), "rot": p.get("rot")}, sort_keys=True,
                       default=lambda o: round(o) if isinstance(o, float) else str(o))
        s = json.loads(s, parse_float=lambda x: round(float(x)))
        out.add(json.dumps(s, sort_keys=True))
    return out


def _source_of(ctx, template):
    """Is the judged spec the repository's own robot that this template was made from (robots/<template>/spec.json)?"""
    own = Path(__file__).resolve().parents[2] / "robots" / template
    base = _base(ctx.r.spec)
    return base is not None and own.is_dir() and Path(base).resolve() == own


def copies(ctx, tws=None):
    r, w = ctx.r, ctx.world
    out = []
    mine = _vox(_made(w, r))
    for name, (tv, _) in template_data().items():
        if _source_of(ctx, name):
            continue  # the template was made from this very robot
        j = _jac(mine, tv)
        if j >= COPY_IOU:
            out.append(fail("likeness.template_copy", G, BLOCKER, "Robot is a stock template",
                            f"Made parts overlap template `{name}` at voxel IoU {j:.2f} (limit {COPY_IOU:.2f}): this is the "
                            "template, not the robot in the photos.")
                       .fix("Rebuild the chassis, weapon and armour to the photo proportions (`robot mask` + "
                            "`likeness.silhouette` show where it differs)."))
    base = _base(r.spec)
    me = _fp(r.spec.raw or {})
    robots = base.parent
    if me and robots.name == "robots":
        for sib in sorted(robots.glob("*/spec.json")):
            if sib.parent.resolve() == base.resolve():
                continue
            try:
                other = _fp(json.loads(sib.read_text()))
            except Exception:  # noqa: BLE001
                continue
            j = _jac(me, other)
            if j >= COPY_IOU:
                out.append(fail("likeness.template_copy", G, BLOCKER, "Robot copies another robot",
                                f"{j:.0%} of the made-part shapes equal `{sib.parent.name}`'s spec (limit {COPY_IOU:.0%}).")
                           .fix("Each robot must be modelled from its own photos."))
    return out


def photo_view(rj, entry):
    """(view, elevation, rear_ok) for a reference entry from REFERENCE.json (`view`, `elevation`, `rear_ok`), falling
    back to the entry's own `view` when it is one of photocam.VIEWS."""
    n = Path(entry["image"]).name
    v = (rj.get("view") or {}).get(n) or (entry.get("view") if entry.get("view") in photocam.VIEWS else None)
    if v and v not in photocam.VIEWS:
        v = None
    return v, (rj.get("elevation") or {}).get(n), n in (rj.get("rear_ok") or []) or v in ("rear", "rear_left_iso",
                                                                                           "rear_right_iso")


def _jaxis(j):
    """Joint axis whether the joint is a spec Obj (attribute) or a raw dict."""
    return j.get("axis") if isinstance(j, dict) else getattr(j, "axis", None)


def see_through(rj, r, name):
    """(ids of the clear parts photo `name` hardly shows, problem or None): REFERENCE.json `see_through` {photo: [ids]}."""
    ids = (rj.get("see_through") or {}).get(name) or []
    if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
        return (), "`see_through` must list part ids"
    for i in ids:
        p = r.spec.part(i)
        if p is None:
            return (), f"`see_through` names `{i}`, which is no part of this build"
        if str(p.material or "").lower() not in CLEAR:
            return (), f"`{i}` is {p.material or 'of no declared material'}; only {', '.join(sorted(CLEAR))} can be clear"
    return tuple(ids), None


def _others(rj, path, crop, mode):
    """(polygons, problem or None) of the other objects REFERENCE.json `not_robot` names in a photo."""
    from ..mask import load, photo_mask
    from ..maskcut import drawn_edge

    named = (rj.get("not_robot") or {}).get(path.name) or []
    if not named:
        return [], None
    if any(len(str(o.get("what") or "").strip()) < 3 or len(o.get("poly") or []) < 3 for o in named):
        return [], "every entry needs `what` (the object) and `poly` (3 or more [x, y] fractions of the photo)"
    if mode != "cut":
        return [], 'polygons only count with `mask_mode` "cut"'
    polys = [o["poly"] for o in named]
    a, other = load(path, crop=crop, others=polys)
    share = drawn_edge(a, photo_mask(path, crop=crop, mode=mode, others=polys), other)
    if share > DRAWN_MAX:
        return polys, (f"{share:.0%} of the robot's outline runs along a polygon where the photo shows no edge (limit "
                       f"{DRAWN_MAX:.0%}): a polygon cuts through the robot")
    return polys, None


def photos(ctx):
    from . import reference as ref
    from ..mask import photo_mask
    r, w = ctx.r, ctx.world
    base = _base(r.spec)
    from ..mask import THR
    rj = _refjson(r.spec)
    thr = rj.get("mask_thr") or {}  # photo collector's per-photo `robot mask --thr`, for floors the default picks up
    use = set(rj.get("photos") or [])  # photos the collector marked usable (clean background, whole robot)
    ents = [e for e in ref.entries(r.spec) if e.get("mask") and e.get("image")
            and (base / e["image"]).exists() and "reference" in Path(e["image"]).parts]
    missing = sorted(use - {Path(e["image"]).name for e in ents})
    if ents and missing:
        out0 = [fail("likeness.no_reference", G, BLOCKER, "Usable photo not compared",
                     f"REFERENCE.json marks {', '.join(missing)} usable but the spec has no `reference` entry for it.")]
    else:
        out0 = []
    if not ents:
        return [fail("likeness.no_reference", G, BLOCKER, "No photo comparison",
                     "This robot has reference photos but the spec has no `reference` entry with an `image` from "
                     "reference/ and a `mask`.")
                .fix('Run `robot mask reference/<photo> reference/<photo>_mask.png`, then add "reference": [{"image": '
                     '"reference/<photo>", "mask": "reference/<photo>_mask.png", "view": "iso", "approximate": true}].')]
    out = out0
    T_own = photocam.triangles(w)
    own = [e for e in ents if photobuild.is_own(r.spec, rj, Path(e["image"]).name)]
    if not own:
        out.append(fail("likeness.build", G, BLOCKER, "No photo shows this build",
                        "REFERENCE.json `build` assigns every compared photo to another spec.")
                   .fix("Compare at least one photo that shows this spec."))
    for e in ents:
        shown, build = (r, w), ""
        if e not in own:
            alt = photobuild.other(ctx, rj, Path(e["image"]).name)
            if alt.problems:
                out.append(fail("likeness.build", G, BLOCKER, "Photo assigned to a build that does not count",
                                f"`{e['image']}` is declared as build `{alt.file}`, but {'; '.join(alt.problems)}.")
                           .fix("Model the build the photo shows as a sibling spec that shares the robot's parts, and say "
                                "in `why` what differs."))
                continue
            shown = (alt.r, alt.world)
            build = f" Scored on build `{alt.file}` ({alt.why or 'main build'}); parts that differ: {', '.join(alt.diff) or 'none'}."
        pw, note, wrong = photobuild.posed(*shown, rj, Path(e["image"]).name)
        if wrong:
            out.append(fail("likeness.pose", G, BLOCKER, "Joint pose of a photo does not count", f"`{e['image']}`: {wrong}.")
                       .fix("Use a joint of the spec and an angle inside its min..max."))
            continue
        clear, wrong = see_through(rj, shown[0], Path(e["image"]).name)
        if wrong:
            out.append(fail("likeness.see_through", G, BLOCKER, "See-through part of a photo does not count",
                            f"`{e['image']}`: {wrong}."))
            continue
        T = photocam.triangles(pw, clear) if clear else T_own if pw is w else photocam.triangles(pw)
        build += note
        mask = ref.load_mask(base / e["mask"])
        crop = (rj.get("crop") or {}).get(Path(e["image"]).name)
        mode = (rj.get("mask_mode") or {}).get(Path(e["image"]).name, "plain")
        others, wrong = _others(rj, base / e["image"], crop, mode)
        if wrong:
            out.append(fail("likeness.not_robot", G, BLOCKER, "Object polygon in a photo does not count",
                            f"`{e['image']}`: {wrong}.")
                       .fix("Draw each polygon round the other object only, up to where the photo shows the robot begin."))
            continue
        auto = photo_mask(base / e["image"], float(thr.get(Path(e["image"]).name, THR)), crop=crop, mode=mode, others=others)
        mj = ref.compare(auto, mask)[0]["iou"]
        if mj < MASK_MIN:
            t = thr.get(Path(e["image"]).name, THR)
            cs = (f" --crop {','.join(f'{v:g}' for v in crop)}" if crop else "") + (f" --{mode}" if mode in ("textured", "cut") else "")
            out.append(fail("likeness.mask_source", G, BLOCKER, "Mask is not the photo's outline",
                            f"`{e['mask']}` matches `robot mask {e['image']} --thr {t:g}{cs}` at IoU {mj:.2f} (need {MASK_MIN}): "
                            "it was not taken from the photo.").fix(f"Regenerate it: `robot mask {e['image']} {e['mask']} --thr {t:g}{cs}`."))
            continue
        view, elev, rear_ok = photo_view(rj, e)
        S = photocam.Search(T, mask)
        fit = photocam.best(S, photocam.windows(view, elev, rear_ok))
        st = S.compare(fit.cam)[0] if fit.cam else None
        iou = st["iou"] if st else 0.0
        if clear:
            whole = photocam.best(photocam.Search(photocam.triangles(pw), mask), photocam.windows(view, elev, rear_ok)).iou
            build += f" Clear parts left out of the outline: {', '.join(clear)} (IoU {whole:.2f} with them)."
            if whole < SIL_MIN - CLEAR_LOSS:
                out.append(fail("likeness.see_through", G, BLOCKER, "Clear parts hide too much of the outline",
                                f"`{e['image']}`: with its clear parts the model matches at IoU {whole:.2f} (need "
                                f"{SIL_MIN - CLEAR_LOSS:.2f}); the photo does not show parts of that size there.")
                           .fix("Size the clear parts to the edges the photo does show."))
                continue
        if view:
            # only a camera in ANOTHER view sector means the model faces the wrong way; the same sector at another
            # elevation only says the declared elevation is off (the silhouette check below still judges the match)
            free = photocam.best(S, photocam.other_views(view))
            if free.iou > iou + VIEW_MARGIN:
                out.append(fail("likeness.view", G, BLOCKER, "Model faces the wrong way",
                                f"`{e['image']}` is declared `{view}` (IoU {iou:.2f} there) but the model matches it "
                                f"better from {photocam.cam_name(free.cam)} (IoU {free.iou:.2f}).")
                           .fix("Turn the model so its front is +y and its right is +x (weapon / wedge at the front), or "
                                "correct the photo's `view` in REFERENCE.json if the declared view is wrong."))
        tiou, tname = _template_iou(base / e["mask"], mask, (view, elev, rear_ok))
        # beat the closest template only while the match is mediocre; a strong match (>= SIL_STRONG) stands on its own
        # (literal copies are already caught by template_copy)
        need = SIL_MIN if iou >= SIL_STRONG else max(SIL_MIN, tiou + SIL_MARGIN)
        msg = (f"`{e['image']}`: silhouette IoU {iou:.2f} from the best camera, {photocam.cam_name(fit.cam)} (need {need:.2f}: >= {SIL_MIN} "
               f"and no worse than the closest stock template `{tname}` at {tiou:.2f}).")
        if st:
            reg = st["regions"]
            worst = min(reg, key=reg.get)
            msg += (f" Regions (photo frame, left third first) {reg['front']:.2f} / {reg['middle']:.2f} / {reg['rear']:.2f}:"
                    f" worst = {worst} third. Height/length {st['aspect_model']:.2f} model vs {st['aspect_ref']:.2f} photo"
                    f" ({'too tall: lower it or lengthen it' if st['aspect_model'] > st['aspect_ref'] + 0.05 else 'too flat: raise it or shorten it' if st['aspect_model'] < st['aspect_ref'] - 0.05 else 'proportions ok'}).")
        msg += build
        if view and elev:
            other = photocam.best(S, photocam.windows(view, None, rear_ok))
            if other.iou > iou + 0.04:
                msg += (f" The same view at another elevation scores {other.iou:.2f} ({photocam.cam_name(other.cam)}): the "
                        f"declared elevation {elev} (REFERENCE.json, photo collector) may be off; reshape for the declared "
                        "camera.")
        if iou < need:
            out.append(fail("likeness.silhouette", G, BLOCKER, "Does not look like the photo", msg)
                       .fix("Reshape the outline (chassis plan, wedge/fork length, weapon size and height) toward the photo; "
                            "`robot render spec.json iso out.png` and compare side by side."))
        else:
            out.append(ok("likeness.silhouette", G, "Looks like the photo", msg))
            out += _colours(shown[0].spec, pw, fit.cam, e, mask, crop, clear)
    return out


def _colours(spec, world, cam, entry, mask, crop, without):
    """likeness.part_colour of one photo, seen through the camera that fits its outline."""
    from ..mask import load

    photo = load(_base(spec) / entry["image"], crop=crop)[0]
    if photo.shape[:2] != mask.shape:
        return []
    mat = {p.id: str(p.material or "").lower() for p in spec.parts}
    bad = photocolour.faults(world, cam, photo, mask, without or (), {i for i, m in mat.items() if m in CLEAR},
                             {i for i, m in mat.items() if m.startswith(METAL)})
    if not bad:
        return [ok("likeness.part_colour", G, "Colours match the photo", f"`{entry['image']}`: no large part differs in colour.")]
    hexed = ["#" + "".join(f"{v:02x}" for v in c) for f in bad for c in f[2:4]]
    text = "; ".join(f"`{f[0]}` {f[4]} (photo {hexed[2 * k]}, model {hexed[2 * k + 1]})" for k, f in enumerate(bad[:6]))
    return [fail("likeness.part_colour", G, WARNING, "Part has another colour than in the photo", f"`{entry['image']}`: {text}.")
            .on(*[f[0] for f in bad[:6]])
            .fix("Look at the photo there: wrong `color`, a part that is missing, or a neighbour in its place. Do not copy a green "
                 "or yellow cast into the colour.")]


_TW = None


DATA = TEMPLATES / "likeness_data.npz"  # shipped: per template voxels + triangles (rebuild: python -m robot.checks.likeness)
_TD = None


def _thash(p):
    import hashlib
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def _compute_template(name):
    from .. import spec as spec_mod, world as world_mod
    s = spec_mod.load(TEMPLATES / f"{name}.json")
    r = world_mod.resolve(s, fast=True)
    w = world_mod.World.build(r)
    v = np.array(sorted(_vox(_made(w, r))), int).reshape(-1, 3)
    return v, photocam.coarse(photocam.triangles(w))


def _read_data():
    """The shipped file as {name: {hash, vox, tri}}: plain arrays only, a pickle in it is refused (it would run code)."""
    have = {}
    with np.load(DATA, allow_pickle=False) as z:
        for key in z.files:
            name, k = key.rsplit(".", 1)
            have.setdefault(name, {})[k] = z[key]
    return {n: {**d, "hash": str(d["hash"])} for n, d in have.items()}


def template_data(rebuild=False):
    """{name: (voxel set, triangles)} for every bundled template, from the shipped npz when its hash matches."""
    global _TD
    if _TD is not None and not rebuild:
        return _TD
    have = {}
    if DATA.exists() and not rebuild:
        have = _read_data()
    out, changed = {}, False
    for p in sorted(TEMPLATES.glob("*.json")):
        h = f"{_thash(p)}-t{photocam.COARSE_MM:g}-v{VOX_GRID}"  # both grids are part of the data
        if p.stem in have and have[p.stem]["hash"] == h:
            d = have[p.stem]
        else:
            try:
                v, tri = _compute_template(p.stem)
            except Exception:  # noqa: BLE001 - a template that does not build cannot be copied either
                continue
            d = {"hash": h, "vox": v, "tri": np.round(tri / photocam.COARSE_MM).astype(np.int16)}
            have[p.stem], changed = d, True
        out[p.stem] = (set(map(tuple, d["vox"])), d["tri"] * photocam.COARSE_MM)
    if changed and rebuild:
        try:
            np.savez_compressed(DATA, **{f"{n}.{k}": np.asarray(a) for n, d in have.items() for k, a in d.items()})
        except OSError:
            pass
    _TD = out
    return out


TEMPLATES_REFINED = 2  # the closest stock templates on the start cameras get the full camera search


def _template_iou(path, mask, seen):
    """(best IoU, template name) over the stock templates, through the same cameras as the model; seen = (view,
    elevation, rear_ok). Cached per mask + view + template set."""
    from .. import cache
    key = ("likeness_tpl6", Path(path).read_bytes(), tuple(map(str, seen)), photocam.key(),
           *[_thash(p) for p in sorted(TEMPLATES.glob("*.json"))])
    return tuple(cache.memo("likeness", key, lambda: _template_iou_raw(mask, seen)))


def _template_iou_raw(mask, seen):
    wins = photocam.windows(*seen)
    S = {n: photocam.Search(tri, mask) for n, (_, tri) in template_data().items()}
    first = {n: max(s.score((*c, 0.0, 0.0)) for w in wins for c in w[0]) for n, s in S.items()}
    top = sorted(first, key=first.get, reverse=True)[:TEMPLATES_REFINED]
    return max(((photocam.best(S[n], wins).iou, n) for n in top), default=(0.0, None))


def _refjson(spec) -> dict:
    p = _base(spec) / "REFERENCE.json"
    try:
        return json.loads(p.read_text()) if p.exists() else {}
    except Exception:  # noqa: BLE001 - facts() reports the parse error
        return {}


def facts(ctx):
    spec = ctx.r.spec
    p = _base(spec) / "REFERENCE.json"
    if not p.exists():
        return []
    try:
        ref = json.loads(p.read_text())
    except Exception as ex:  # noqa: BLE001
        return [fail("likeness.type", G, BLOCKER, "REFERENCE.json unreadable", str(ex))]
    raw = spec.raw or {}
    out = []
    want = ref.get("robot_type")
    if want and str(raw.get("robot_type")) != str(want):
        out.append(fail("likeness.type", G, BLOCKER, "Wrong robot type",
                        f"Photos show a `{want}`; the spec says `{raw.get('robot_type')}`.")
                   .fix(f"Start from a matching template (`robot templates`) or `robot gen build --hypothesis ...`."))
    wheels = ref.get("wheels")
    if wheels:
        n = sum(1 for q in raw.get("parts") or [] if q.get("kind") == "wheel")
        if n != int(wheels):
            out.append(fail("likeness.type", G, BLOCKER, "Wrong wheel count", f"Photos show {wheels} wheels; spec has {n}."))
    w = photobuild.weapon(spec, ref)
    if isinstance(w, dict):
        out += weapon_facts(ctx, w)
    return out


AXES = "xyz"


def weapon_facts(ctx, want):
    """REFERENCE.json `weapon`: {kind: drum|disc|bar|eggbeater|lifter|flipper|wedge|none, axis: x|y|z (spin / hinge axis),
    position: front|middle|rear, width_frac: weapon width / robot width, teeth: N}."""
    from .power import spin_axis
    r, w = ctx.r, ctx.world
    kind = str(want.get("kind") or "").lower()
    if kind in ("", "none", "wedge"):
        return []
    idx = [i for i, b in enumerate(w.bodies) if b.part_idx is not None and r.parts[b.part_idx].part.kind == "weapon"]
    if not idx:
        return [fail("likeness.weapon", G, BLOCKER, "Weapon missing",
                     f"Photos show a {kind} weapon; the spec has no part of kind `weapon`.")
                .fix(f"Add the {kind} as a `weapon` part (see `robot templates`: vspin_drisk = disc, hspin_bar = bar).")]
    out = []
    i = max(idx, key=lambda j: float(np.prod(w.bodies[j].aabb[1] - w.bodies[j].aabb[0])))
    b = w.bodies[i]
    p = r.parts[b.part_idx].part
    wd = p.weapon
    got_kind = str(getattr(wd, "kind", None) or "").lower()
    spinner = kind in ("drum", "disc", "bar", "eggbeater", "shell", "ring")
    if spinner and got_kind != kind:
        out.append(fail("likeness.weapon", G, BLOCKER, "Wrong weapon type",
                        f"Photos show a {kind}; `{p.id}` is a `{got_kind or 'non-spinning part'}` (`weapon.kind`).")
                   .on(p.id).fix(f"Model a {kind} and set weapon.kind = \"{kind}\"."))
    ax = want.get("axis")
    if ax:
        a = None
        if spinner:
            sa = spin_axis(w, r, i)
            a = None if sa is None else sa[1]
        elif p.joint is not None and _jaxis(p.joint) is not None:
            a = np.asarray(_jaxis(p.joint), float)
        if a is None:
            out.append(fail("likeness.weapon", G, BLOCKER, "Weapon axis unknown",
                            f"`{p.id}` has no spin axis / joint axis; photos show a {kind} turning about {ax}.").on(p.id))
        else:
            g = AXES[int(np.argmax(np.abs(a)))]
            if g != ax:
                out.append(fail("likeness.weapon", G, BLOCKER, "Weapon turns the wrong way",
                                f"Photos: {kind} turns about {ax}; `{p.id}` turns about {g} (axis {np.round(a, 2).tolist()}). "
                                "x = across the robot (horizontal drum/vertical disc), z = up (horizontal spinner).").on(p.id))
    solid = [o for o in w.bodies if not o.is_wire and not o.fastener]
    lo = np.min([o.aabb[0] for o in solid], axis=0)
    hi = np.max([o.aabb[1] for o in solid], axis=0)
    pos = want.get("position")
    if pos:
        f = (b.center[1] - lo[1]) / max(hi[1] - lo[1], 1e-6)
        got = "front" if f > 2 / 3 else "rear" if f < 1 / 3 else "middle"
        if got != pos:
            out.append(fail("likeness.weapon", G, BLOCKER, "Weapon in the wrong place",
                            f"Photos: weapon at the {pos}; `{p.id}` centre is {f:.0%} of the length from the back ({got}).")
                       .on(p.id).here(b.center))
    wf = want.get("width_frac")
    if wf:
        from .archetype import rotor_set
        rotor = rotor_set(r.spec, p.id)   # a rotor built from several parts is as wide as all of them, its axle aside
        seen = [q for q in w.bodies if q.part_idx is not None and r.parts[q.part_idx].part.id in rotor
                and r.parts[q.part_idx].part.kind in ("weapon", "hub")] or [b]
        got = (max(q.aabb[1][0] for q in seen) - min(q.aabb[0][0] for q in seen)) / max(hi[0] - lo[0], 1e-6)
        if abs(got - float(wf)) > 0.25 * float(wf):
            out.append(fail("likeness.weapon", G, BLOCKER, "Weapon the wrong size",
                            f"Photos: weapon spans {float(wf):.0%} of the robot width; `{p.id}` with the hubs and weapon parts turning with it spans {got:.0%} (tolerance 25 %).")
                       .on(p.id))
    nt = want.get("teeth")
    if nt and spinner:
        rawp = next((q for q in (r.spec.raw or {}).get("parts") or [] if q.get("id") == p.id), {})
        gt = (rawp.get("weapon") or {}).get("teeth", getattr(wd, "teeth", None))
        if gt is None or int(gt) != int(nt):
            out.append(fail("likeness.weapon", G, BLOCKER, "Wrong tooth count",
                            f"Photos show {nt} teeth; `{p.id}` declares {gt} (`weapon.teeth`; shape.weapon_profile measures it).")
                       .on(p.id))
    return out


def run(ctx):
    spec = ctx.r.spec
    if not active(spec):
        return []
    out = facts(ctx) + copies(ctx) + photos(ctx)
    if not any(not f.passed and f.severity == BLOCKER for f in out):
        out.append(ok("likeness.template_copy", G, "Own design", "Differs from every template and sibling robot."))
    return out


def cli_main(path, out_dir=None):
    """`robot likeness SPEC`: only this gate, in seconds; writes model-vs-photo overlays (red model, blue photo)."""
    import time
    from types import SimpleNamespace

    from .. import spec as spec_mod, world as world_mod
    from . import reference as ref
    t0 = time.time()
    s = spec_mod.load(path)
    if not active(s):
        print("likeness: inactive (no reference/ photos or REFERENCE.json next to the spec)")
        return 0
    r = world_mod.resolve(s, fast=True)
    w = world_mod.World.build(r)
    ctx = SimpleNamespace(r=r, world=w, metrics={}, not_checked=[])
    out = facts(ctx) + copies(ctx) + photos(ctx)
    od = Path(out_dir or (_base(s) / "renders"))
    od.mkdir(parents=True, exist_ok=True)
    T = photocam.triangles(w)
    rj = _refjson(s)
    for e in ref.entries(s):
        if not e.get("mask") or not e.get("image"):
            continue
        mask = ref.load_mask(_base(s) / e["mask"])
        shown = photobuild.world_of(s, w, rj, Path(e["image"]).name)
        clear = (rj.get("see_through") or {}).get(Path(e["image"]).name) or ()
        S = photocam.Search(T if shown is w and not clear else photocam.triangles(shown, clear), mask)
        cam = photocam.best(S, photocam.windows(*photo_view(rj, e))).cam
        if cam is not None:
            _, a, b = S.compare(cam)
            png = od / f"likeness_{Path(e['mask']).stem}.png"
            png.write_bytes(ref.overlay_png(a, b))
            print(f"overlay {png} camera {photocam.cam_name(cam)} (red = model only, blue = photo only, purple = both)")
    bad = [f for f in out if not f.passed]
    for f in out:
        print(f"[{'FAIL' if not f.passed else 'ok'}] {f.id}: {f.message}")
        if not f.passed and f.fix_hint:
            print(f"   fix: {f.fix_hint}")
    print(f"likeness: {'FAIL' if bad else 'PASS'} ({len(bad)} blockers) in {time.time() - t0:.1f}s")
    return 1 if bad else 0


def add_cli(sub):
    p = sub.add_parser("likeness", help="fast copy-of-real-robot gate: template copy, type, silhouette vs photos + overlays")
    p.add_argument("spec")
    p.add_argument("--out", help="overlay dir (default <spec dir>/renders)")
    p.set_defaults(func=lambda a: cli_main(a.spec, a.out))


if __name__ == "__main__":
    import sys
    if "--rebuild" not in sys.argv:
        print("maintainers only: `python -m robot.checks.likeness --rebuild` rewrites the shipped template data after a "
              "template change. Builders: use `robot likeness spec.json`.")
        sys.exit(2)
    template_data(rebuild=True)
    print(f"wrote {DATA}")
