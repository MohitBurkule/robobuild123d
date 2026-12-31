"""Making the parts: wall thickness for the process and material, and the printer bed (port of mfg.rs)."""

from __future__ import annotations

import numpy as np

from .. import catalog, meshq
from ..finding import BLOCKER, WARNING, fail, ok
from ..spec import ELECTRONIC
from . import one_print
from .waiver import reasoned

G = "mfg"
MAX_SAMPLES = 150_000  # a fin of 4 x 4 mm on a 140 mm tub still gets dozens of rays
WALL_COS = 0.94       # exit face within 20 degrees of facing the ray: two faces of one wall, tapered or a knife edge
EDGE_COS = 0.82       # 20 to 35 degrees: a sharp edge, which prints rounded; steeper is an ordinary corner
CLUSTER_MM2 = 2.0     # thin area that is a wall and not a grid sliver
PATCH_R, PATCH_MM2 = 4.0, 5.0  # a blocker needs this much area under 70 % in one place (within PATCH_R mm); a smaller spot prints as
SPREAD = 8 / 8000              # a pinhole or one line: a warning. This share of the part's surface, spread out, blocks too


def min_wall_for(prof, process, mat_id) -> float:
    mat = catalog.material(mat_id)
    printed = catalog.part_is_printed(process, mat_id)
    if process == "resin":
        pm = prof.min_wall_resin_mm
    elif mat is not None and mat.cls == "elastomer":
        pm = prof.min_wall_tpu_mm
    elif printed:
        pm = prof.min_wall_fdm_mm
    else:
        pm = 0.0
    return max(pm, mat.min_wall_mm if mat else 0.0)


def wall_samples(body, min_wall):
    from .. import cache

    return cache.memo("part_check", ("wall", cache.source_hash(__file__), cache.body_sig(body), float(min_wall)),
                      lambda: _wall_samples(body, min_wall))


def _wall_samples(body, min_wall):
    """Local wall thickness at sampled surface points: inward ray from each point to where it leaves the solid.

    Returns (thickness, points, cos of the exit angle, mm2 per sample) for samples whose ray left the solid within the
    search depth."""
    pts, nrm = body.surface(max(min_wall / 3.0, 0.25))
    stride = max(len(pts) // MAX_SAMPLES, 1)
    pts, nrm = pts[::stride], nrm[::stride]
    mm2 = float(body.mesh.area) / max(len(pts), 1)
    ln = np.linalg.norm(nrm, axis=1)
    keep = ln > 0.5
    pts, nrm = pts[keep], nrm[keep] / ln[keep, None]
    eps = 1e-3
    o, dirs = pts - nrm * eps, -nrm
    d = np.full(len(o), np.inf)
    cos = np.zeros(len(o))
    if len(o):
        d, ti = meshq.first_hit(body.mesh, o, dirs)
        k = ti >= 0
        cos[k] = np.abs(np.einsum("ij,ij->i", body.mesh.face_normals[ti[k]], dirs[k]))
    d[d > min_wall * 2.5 + 0.2] = np.inf
    # A wall is measured between two faces that face each other. When the ray leaves through a face it runs nearly
    # parallel to (grazing), the distance is not a wall thickness: that is how the rim of a curved (spline / polygon)
    # extrusion end reads, because the tessellated cap and side strips do not share vertices and their chords cross by
    # tens of microns. Real thin walls, including tapered ones and knife edges, exit through a facing surface.
    d[cos < EDGE_COS] = np.inf
    t = d + eps
    m = np.isfinite(d)
    return t[m], pts[m], cos[m], mm2


def _cluster(hits, mm2) -> bool:
    """Enough samples to be a feature: 8 on a small part, else about CLUSTER_MM2 of surface."""
    n = int(hits.sum())
    return n >= 3 and n * mm2 >= CLUSTER_MM2 or n >= 8 and mm2 <= 0.2


def _patch_mm2(P, mm2) -> float:
    """Largest thin area (mm2) within PATCH_R of one thin sample."""
    if not len(P):
        return 0.0
    from scipy.spatial import cKDTree

    tree = cKDTree(P)
    return float(tree.query_ball_point(P, PATCH_R, return_length=True).max()) * mm2


def run(ctx):
    r, w = ctx.r, ctx.world
    prof = r.profile
    out = []
    checked = 0
    overall = np.inf
    for rp in r.parts:
        p = rp.part
        if p.catalog is not None or p.kind in ELECTRONIC:
            continue
        i = w.index(p.id)
        if i is None:
            ctx.not_checked.append(f"Wall thickness and bed size of `{p.id}`: no geometry")
            continue
        body = w.bodies[i]
        printed = catalog.part_is_printed(p.process, p.material)
        min_wall = min_wall_for(prof, p.process, p.material)
        if printed:
            s = sorted((float(v) for v in body.aabb[1] - body.aabb[0]), reverse=True)
            bed = sorted(prof.bed_mm, reverse=True)
            if any(a > b for a, b in zip(s, bed)):
                out.append(fail("mfg.bed", G, BLOCKER, "Part is bigger than the print bed",
                                f"`{p.id}` is {s[0]:.0f} x {s[1]:.0f} x {s[2]:.0f} mm.").on(p.id)
                           .fix("Split it into two parts joined with screws."))
        if (p.process or "") == "cots" or p.kind == "belt":   # bought parts have no made walls (VERIFIER_ISSUES #5)
            continue
        if min_wall <= 0.0:
            if catalog.material(p.material) is None:
                ctx.not_checked.append(f"Minimum wall of `{p.id}`: material `{p.material}` unknown")
            continue
        checked += 1
        t, P, cos, mm2 = wall_samples(body, min_wall)
        thin = (t < min_wall - 0.05) & (cos >= WALL_COS)
        edge = (t < 0.5 * min_wall) & (cos < WALL_COS)
        if printed and _cluster(edge, mm2) and not _cluster(thin, mm2):
            at = P[int(np.argmin(np.where(edge, t, np.inf)))]
            out.append(fail("mfg.sharp_edge", G, WARNING, "Edge too sharp to print",
                            f"`{p.id}` ends in an edge of 20 to 35 degrees near ({at[0]:.1f}, {at[1]:.1f}, {at[2]:.1f}); it prints blunt and shorter than drawn.")
                       .on(p.id).here(at).fix(f"End it in a flat nose of {min_wall:.1f} mm, or accept the rounding."))
        one = one_print.whole(ctx, body) if thin.any() else None
        if one is not None:                                # a colour area of a bigger print: the wall is the whole print's
            t, P, cos, mm2 = _wall_samples(one, min_wall)   # not cached: the key knows only the part itself
            here = one_print.on(body, P)
            t, P, cos = t[here], P[here], cos[here]
            thin = (t < min_wall - 0.05) & (cos >= WALL_COS)
        if not thin.any():
            continue
        k = int(np.argmin(np.where(thin, t, np.inf)))
        tw, at = float(t[k]), P[k]
        overall = min(overall, tw)
        if _cluster(thin, mm2):
            weak = thin & (t < min_wall * 0.7)
            patch = _patch_mm2(P[weak], mm2)
            big = patch >= PATCH_MM2 or int(weak.sum()) >= 8 and float(weak.sum()) * mm2 >= SPREAD * float(body.mesh.area)
            sev = BLOCKER if weak.any() and big else WARNING
            why = str(p._extra.get("thin_wall_deviation") or "").strip()   # reasoned: the reference part is this thin too
            if reasoned(why):
                sev = WARNING
            out.append(fail("mfg.thin_wall", G, sev, "Wall too thin to make",
                            f"`{p.id}` has walls down to {tw:.2f} mm near ({at[0]:.1f}, {at[1]:.1f}, {at[2]:.1f}); "
                            f"{p.process or 'this process'} {p.material or ''} needs at least {min_wall:.1f} mm"
                            + (f" ({patch:.0f} mm² in one place)." if patch >= 1 else ".")
                            + (f" Deviation: {why}" if why else ""))
                       .on(p.id).here(at).expect(f">= {min_wall:.1f} mm", f"{tw:.2f} mm")
                       .fix("Thicken that wall to a multiple of the nozzle width (0.8, 1.2, 1.6 mm) or merge it into a thicker feature."))
    if np.isfinite(overall):
        ctx.metrics["min_wall_mm"] = float(overall)
    if checked > 0 and all(f.passed for f in out):
        out.append(ok("mfg.walls", G, "Walls are thick enough to make",
                      f"{checked} made parts checked for minimum wall and bed size."))
    return out
