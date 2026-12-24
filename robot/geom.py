"""Part geometry: build123d B-rep -> cached tessellation, mass properties, and mesh queries.

Every part solid is built once per distinct shape (cache key = hash of the shape JSON, model files and tessellation
settings) and stored under the cache directory as `<key>.brep` (exact B-rep for STEP export), `<key>.npz` (local-frame
triangle mesh) and `<key>.json` (volume, centroid, inertia from the B-rep). Bodies then only move meshes around.

Queries used by the checks:
  * exact booleans on meshes (manifold3d): overlap volume, penetration depth (largest ball inside the intersection),
  * point containment (trimesh ray parity), closest distance (trimesh), first ray hits,
  * voxel occupancy by column parity + Euclidean distance transform (for routing grids and depth).
"""

from __future__ import annotations

import json
import os
import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh
from scipy import ndimage

from . import cache, shapes, xform

CACHE_VERSION = "1"


def shared_cache_dir() -> Path | None:
    """A cache shared by every container (ROBOT_SHARED_CACHE): parts are written once, atomically, and read by anyone
    with the same key, so a part any container built survives restarts and is never rebuilt elsewhere."""
    v = os.environ.get("ROBOT_SHARED_CACHE")
    if not v:
        return None
    try:
        d = Path(v)
        d.mkdir(parents=True, exist_ok=True)
        return d
    except OSError:
        return None


COPY_LIMIT_S = 120.0  # a shared-cache copy slower than this is abandoned (the part is built locally instead)


def _copy_atomic(src: Path, dst: Path, limit_s: float = COPY_LIMIT_S) -> None:
    """Plain chunked copy with a time limit (no sendfile / copy_file_range: network mounts stall or refuse them)."""
    import time

    tmp = dst.with_name(f".{dst.name}.{os.getpid()}.tmp")
    end = time.monotonic() + limit_s
    try:
        with open(src, "rb") as fi, open(tmp, "wb") as fo:
            while True:
                b = fi.read(1 << 20)
                if not b:
                    break
                fo.write(b)
                if time.monotonic() > end:
                    raise OSError(f"copy {src.name} over {limit_s:.0f} s")
        os.replace(tmp, dst)
    finally:
        tmp.unlink(missing_ok=True)


def _fetch_shared(key: str, d: Path) -> bool:
    """Copy a part from the shared cache into the local one (json last: it marks the entry complete)."""
    s = shared_cache_dir()
    if s is None or not (s / f"{key}.json").exists() or not (s / f"{key}.npz").exists():
        return False
    try:
        for ext in ("npz", "brep", "json"):
            if (s / f"{key}.{ext}").exists():
                _copy_atomic(s / f"{key}.{ext}", d / f"{key}.{ext}")
        return True
    except OSError:
        return False


def _publish_shared(key: str, d: Path) -> None:
    s = shared_cache_dir()
    if s is None or (s / f"{key}.json").exists():
        return
    try:
        for ext in ("npz", "brep", "json"):  # write-once; the json lands last
            if (d / f"{key}.{ext}").exists():
                _copy_atomic(d / f"{key}.{ext}", s / f"{key}.{ext}")
    except OSError:
        pass


def cache_dir() -> Path:
    d = Path(os.environ.get("ROBOT_CACHE") or Path.home() / ".cache" / "robot")
    d.mkdir(parents=True, exist_ok=True)
    return d


@dataclass
class Tess:
    lin: float  # chord tolerance mm
    ang: float  # angular tolerance rad


FINE = Tess(0.01, 0.1)
FAST = Tess(0.05, 0.3)


class PartGeom:
    """One solid in its own (part) frame."""

    def __init__(self, key: str, vertices: np.ndarray, faces: np.ndarray, volume: float, centroid, inertia, brep_path: Path | None):
        self.key = key
        self.mesh = trimesh.Trimesh(vertices, faces, process=True)
        self.volume = float(volume)
        self.centroid = np.asarray(centroid, float)
        self.inertia = np.asarray(inertia, float)  # about centroid, unit density, mm^5
        self.brep_path = brep_path
        self._solid = None

    @property
    def solid(self):
        """The exact build123d solid (part frame), loaded on demand."""
        if self._solid is None and self.brep_path and self.brep_path.exists():
            import build123d as b

            self._solid = b.import_brep(str(self.brep_path))
        return self._solid

    @property
    def bounds(self) -> np.ndarray:
        return self.mesh.bounds


def mass_props(solid):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid.wrapped, g)
    c = g.CentreOfMass()
    m = g.MatrixOfInertia()
    I = [[m.Value(i, j) for j in (1, 2, 3)] for i in (1, 2, 3)]
    return g.Mass(), [c.X(), c.Y(), c.Z()], I


def tessellate(solid, tess: Tess):
    v, f = solid.tessellate(tess.lin, tess.ang)
    V = np.array([[p.X, p.Y, p.Z] for p in v], float).reshape(-1, 3)
    F = np.array(f, np.int64).reshape(-1, 3)
    return V, drop_collapsed(V, F)


def drop_collapsed(V, F, tol=1e-7):
    """Triangles without two corners on the same point. OCC closes a spherical fillet patch with one at the sphere's
    pole; it bounds nothing, but welded by position it reads as an open shell of its own."""
    if not len(F):
        return F
    P = V[F]
    side = np.linalg.norm(P - np.roll(P, 1, axis=1), axis=2)
    return F[side.min(axis=1) > tol]


_MEM: dict[str, PartGeom] = {}


def _b123d_version() -> str:
    try:
        import build123d as b

        return str(getattr(b, "__version__", "?"))
    except ImportError:
        return "none"


def key_for(shape: dict, base_dir: Path | None, tess: Tess = FINE, key_extra: str = "") -> str:
    """Cache key: shape JSON + model file sources + build123d version + tessellation settings."""
    src = cache.source_hash(Path(shapes.__file__), Path(__file__).with_name("isolate.py"), Path(__file__))  # the shape builder itself, by content
    # build settings read from the environment (ROBOT_CACHE_ENV="REVRON_SIZE_WIDTH,..."): a part built under another
    # setting is another part, even when no source file differs
    envs = sorted(n for n in os.environ.get("ROBOT_CACHE_ENV", "").split(",") if n)
    try:  # in-process sweeps: the active Design is a build input too (old key lacked it, e.g. REVRON_VARIANTS)
        from .design import current as _cur

        d = _cur()
        if d is not None and d.values:
            key_extra = f"{key_extra}|design:{d.schema.robot}:" + ",".join(f"{k}={v}" for k, v in sorted(d.values.items()))
    except ImportError:
        pass
    from . import params_override
    if params_override.key():  # model params overridden (jiggle / sweeps): another part
        key_extra = f"{key_extra}|params:{params_override.key()}"
    if envs:
        key_extra = f"{key_extra}|env:" + ",".join(f"{n}={os.environ.get(n, '')}" for n in envs)
    return shapes.shape_key(shape, base_dir, f"{CACHE_VERSION}|{cache.lib_versions()}|{src}|{tess.lin}|{tess.ang}|{key_extra}")


def cached(key: str) -> bool:
    d = cache_dir()
    return key in _MEM or ((d / f"{key}.npz").exists() and (d / f"{key}.json").exists())


def geom_for(shape: dict, base_dir: Path | None, tess: Tess = FINE, solid_factory=None, key_extra: str = "") -> PartGeom:
    """Build (or load from cache) the geometry of a shape tree."""
    from . import cache

    key = key_for(shape, base_dir, tess, key_extra)
    use = cache.enabled()
    if use and key in _MEM:
        cache.hits["part_geom"] += 1
        return _MEM[key]
    d = cache_dir()
    npz, js, brep = d / f"{key}.npz", d / f"{key}.json", d / f"{key}.brep"
    if use and not (npz.exists() and js.exists()):
        _fetch_shared(key, d)
    if use and npz.exists() and js.exists():
        try:
            z = np.load(npz)
            meta = json.loads(js.read_text())
            if not np.isfinite(z["v"]).all():  # a worker killed mid-build can persist NaN vertices; these segfault
                raise ValueError("corrupt cache entry: non-finite vertices")  # trimesh/rtree downstream
            g = PartGeom(key, z["v"], z["f"], meta["volume"], meta["centroid"], meta["inertia"], brep)
            _MEM[key] = g
            cache.hits["part_geom"] += 1
            return g
        except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile):  # cut off by a full disk or a killed copy
            for bad in (npz, js):
                bad.unlink(missing_ok=True)  # self-heal: rebuild instead of propagating the corruption
    cache.misses["part_geom"] += 1
    solid = solid_factory() if solid_factory else shapes.to_solid(shape, base_dir)
    vol, cen, I = mass_props(solid)
    V, F = tessellate(solid, tess)
    if not np.isfinite(V).all():
        raise ValueError(f"tessellation produced non-finite vertices for shape {shape.get('type', '?')}; "
                         "the build123d boolean/fillet probably collapsed - this must not reach trimesh (native segfault)")
    try:
        import build123d as b

        b.export_brep(solid, str(brep))
    except Exception:  # noqa: BLE001 - B-rep cache is optional
        brep = None
    tmp = d / f".{key}.{os.getpid()}.npz"
    np.savez_compressed(tmp, v=V, f=F)
    os.replace(tmp, npz)
    tj = d / f".{key}.{os.getpid()}.json.tmp"
    tj.write_text(json.dumps({"volume": vol, "centroid": cen, "inertia": I}))
    os.replace(tj, js)  # each finished part is a checkpoint: a killed build resumes from it
    if use:
        _publish_shared(key, d)
    g = PartGeom(key, V, F, vol, cen, I, brep)
    g._solid = solid
    _MEM[key] = g
    return g


# ---------------------------------------------------------------------------- mesh helpers


def _manifold_of(mm: mf.Mesh) -> mf.Manifold:
    """The solid of a mesh, EMPTY when the mesh is not a closed manifold. manifold3d < 4 reported that through
    `status()`, manifold3d >= 4 raises ManifoldError from the constructor; callers see one behaviour."""
    try:
        m = mf.Manifold(mm)
    except getattr(mf, "ManifoldError", ()):
        return mf.Manifold()
    return m


def manifold_ok(m: mf.Manifold) -> bool:
    """The kernel reports no error. Compare the enum, never its text ("NoError" became "No error" in manifold3d 4)."""
    return m.status() == mf.Error.NoError


def to_manifold(mesh: trimesh.Trimesh) -> mf.Manifold:
    """Exact-boolean solid of `mesh`; empty (or with an error status) when it cannot be closed."""
    mm = mf.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32))
    m = _manifold_of(mm)
    if not manifold_ok(m) or m.is_empty():
        # Merge near-duplicate vertices and retry; tessellations of compounds can leave seams.
        # manifold3d < 4 merges in place and returns a bool; >= 4 returns the merged copy.
        merged = mm.merge()
        m = _manifold_of(merged if isinstance(merged, mf.Mesh) else mm)
    return m


def from_manifold(m: mf.Manifold) -> trimesh.Trimesh:
    mm = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts), process=False)


def voxelize(mesh: trimesh.Trimesh, h: float, lo=None, hi=None, max_cells: int = 40_000_000):
    """Occupancy of `mesh` on a grid of cell size `h` (cell centres lo + (i + 0.5) h). Column ray parity, so it is exact
    for watertight meshes up to the grid resolution. Returns (occ[nx, ny, nz] bool, lo, h)."""
    lo = np.asarray(mesh.bounds[0] if lo is None else lo, float)
    hi = np.asarray(mesh.bounds[1] if hi is None else hi, float)
    n = np.maximum(np.ceil((hi - lo) / h).astype(int), 1)
    if int(np.prod(n)) > max_cells:
        h = h * (np.prod(n) / max_cells) ** (1 / 3) * 1.01
        n = np.maximum(np.ceil((hi - lo) / h).astype(int), 1)
    nx, ny, nz = (int(x) for x in n)
    # Tiny irrational offsets keep ray columns off mesh edges and vertices.
    xs = lo[0] + (np.arange(nx) + 0.5) * h + h * 1.37e-4
    ys = lo[1] + (np.arange(ny) + 0.5) * h + h * 2.71e-4
    zs = lo[2] + (np.arange(nz) + 0.5) * h
    T = mesh.triangles
    counts = np.zeros((nx * ny, nz + 1), np.int32)
    if len(T):
        _voxel_columns(T, xs, ys, zs, h, counts)
    occ = (np.cumsum(counts[:, :nz], axis=1) % 2 == 1).reshape(nx, ny, nz)
    return occ, lo, h


def _voxel_columns(T, xs, ys, zs, h, counts):
    """Add the column/z crossings of triangles T to `counts` (in place). Same arithmetic as one dense barycentric test
    per triangle, but run as numpy blocks over triangles grouped by cell-box size; counts are order-independent, so the
    occupancy is identical to the per-triangle loop."""
    from . import _batch

    nx, ny, nz = len(xs), len(ys), len(zs)
    A, B, C = T[:, 0], T[:, 1], T[:, 2]
    i0 = np.maximum(np.ceil((T[:, :, 0].min(1) - xs[0]) / h - 1e-9).astype(np.int64), 0)
    i1 = np.minimum(np.floor((T[:, :, 0].max(1) - xs[0]) / h + 1e-9).astype(np.int64), nx - 1)
    j0 = np.maximum(np.ceil((T[:, :, 1].min(1) - ys[0]) / h - 1e-9).astype(np.int64), 0)
    j1 = np.minimum(np.floor((T[:, :, 1].max(1) - ys[0]) / h + 1e-9).astype(np.int64), ny - 1)
    det = (B[:, 1] - C[:, 1]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 1] - C[:, 1])
    idx = np.nonzero((i1 >= i0) & (j1 >= j0) & (np.abs(det) >= 1e-14))[0]
    if not len(idx):
        return
    small, large = _batch.chunks(idx, (i1 - i0 + 1)[idx], (j1 - j0 + 1)[idx])
    blocks = small + [(np.array([k]), int(i1[k] - i0[k] + 1), int(j1[k] - j0[k] + 1)) for k in large]

    def e(v):
        return v[:, None, None]

    for k, w, hh in blocks:
        II = e(i0[k]) + np.arange(w)[None, :, None]  # (n, w, 1) column index along x
        JJ = e(j0[k]) + np.arange(hh)[None, None, :]  # (n, 1, hh) column index along y
        ok = (II <= e(i1[k])) & (JJ <= e(j1[k]))
        X = xs[np.minimum(II, nx - 1)]
        Y = ys[np.minimum(JJ, ny - 1)]
        a, b, c = A[k], B[k], C[k]
        d = e(det[k])
        l1 = (e(b[:, 1] - c[:, 1]) * (X - e(c[:, 0])) + e(c[:, 0] - b[:, 0]) * (Y - e(c[:, 1]))) / d
        l2 = (e(c[:, 1] - a[:, 1]) * (X - e(c[:, 0])) + e(a[:, 0] - c[:, 0]) * (Y - e(c[:, 1]))) / d
        l3 = 1 - l1 - l2
        m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0) & ok
        if not m.any():
            continue
        z = l1 * e(a[:, 2]) + l2 * e(b[:, 2]) + l3 * e(c[:, 2])
        ti, wi, hi_ = np.nonzero(m)
        col = (i0[k][ti] + wi) * ny + (j0[k][ti] + hi_)
        kz = np.clip(np.searchsorted(zs, z[ti, wi, hi_], side="left"), 0, nz)
        np.add.at(counts, (col, kz), 1)


def inscribed_depth(m: mf.Manifold, cap: float | None = None):
    """Largest distance from a point inside `m` to its boundary (the penetration depth of an intersection), and where."""
    best, where = 0.0, None
    for piece in m.decompose() if m.num_vert() else []:
        lo, hi = (np.asarray(x) for x in _bbox(piece))
        ext = hi - lo
        bound = float(ext.min()) / 2
        if bound <= best or bound <= 1e-6:
            continue
        if cap is not None and bound <= cap:
            # Cannot exceed the threshold; report the bound as an upper estimate.
            if bound > best:
                best, where = bound, (lo + hi) / 2
            continue
        h = float(np.clip(ext.min() / 14, 0.004, 0.25))
        mesh = from_manifold(piece)
        occ, glo, h = voxelize(mesh, h, lo - h, hi + h, max_cells=4_000_000)
        if not occ.any():
            continue
        dist = ndimage.distance_transform_edt(occ) * h - 0.5 * h
        k = np.unravel_index(int(np.argmax(dist)), dist.shape)
        d = float(min(dist[k], bound))
        if d > best:
            best, where = d, glo + (np.asarray(k) + 0.5) * h
    return best, where


def _bbox(m: mf.Manifold):
    b = m.bounding_box()
    return (b[0], b[1], b[2]), (b[3], b[4], b[5])


def sample_surface(mesh: trimesh.Trimesh, h: float, max_pts: int = 60000, seed: int = 7):
    """Roughly uniform surface points (spacing about h) with outward normals, deterministic."""
    area = float(mesh.area)
    n = int(min(max(area / (h * h), 50), max_pts))
    pts, fi = trimesh.sample.sample_surface(mesh, n, seed=seed)
    pts = np.vstack([pts, mesh.vertices])
    nrm = np.vstack([mesh.face_normals[fi], mesh.vertex_normals])
    return pts, nrm


def axial_inertia(g: PartGeom, M: np.ndarray, origin, axis) -> float:
    """Unit-density moment of inertia (mm^5) of a part placed by M about the world axis (origin, axis)."""
    a = xform.norm(axis)
    R = M[:3, :3]
    Iw = R @ g.inertia @ R.T
    c = xform.apply(M, g.centroid)
    q = c - np.asarray(origin, float)
    perp = q - a * q.dot(a)
    return float(a @ Iw @ a + g.volume * perp.dot(perp))
