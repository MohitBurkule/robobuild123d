"""Small sketch and solid helpers shared by the Relativity parts."""
import build123d as bd


def poly(points):
    return bd.make_face(bd.Polyline(*points, close=True))


def prism_z(points, z0, z1):
    return bd.extrude(bd.Pos(0, 0, z0) * poly(points), z1 - z0)


def prism_x(points_yz, x0, x1):
    """(y, z) outline extruded along +x from x0 to x1."""
    plane = bd.Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return bd.extrude(plane * poly(points_yz), x1 - x0)


def cyl_z(r, x, y, z0, z1):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def cyl_x(r, y, z, x0, x1):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def mirrored(shape):
    return bd.mirror(shape, about=bd.Plane.YZ)


def both(shape):
    """The shape plus its mirror image on the left side."""
    return shape + mirrored(shape)


def single(shape):
    """Largest solid of a boolean result."""
    return max(shape.solids(), key=lambda s: s.volume)


def _concave(solid, e):
    """True when the material wraps more than half way round edge e."""
    faces = [f for f in solid.faces() if any(e.is_same(x) for x in f.edges())]
    if len(faces) != 2:
        return False
    m = e.position_at(0.5)
    n1, n2 = (f.normal_at(m) for f in faces)
    if abs(n1.dot(n2)) > 0.94:   # nearly flush faces: nothing to round
        return False
    probe = 0.02
    return solid.is_inside(m + (n1 - n2) * probe) and solid.is_inside(m + (n2 - n1) * probe)


def _meshes_closed(solid):
    """OCC can call a fillet valid whose faces no longer meet; the triangle mesh shows it."""
    import trimesh
    tol = 0.1
    verts, faces = solid.tessellate(tol)
    mesh = trimesh.Trimesh([tuple(v) for v in verts], faces)
    return mesh.is_watertight and mesh.is_winding_consistent


def _chains(edges):
    """Edges grouped into runs that share end points, so one difficult corner does not spoil the others."""
    def ends(e):
        return {tuple(round(c, 2) for c in e.position_at(t)) for t in (0, 1)}
    runs = []
    for e in edges:
        pts, group = ends(e), [e]
        for run in [r for r in runs if r[0] & pts]:
            runs.remove(run)
            pts, group = pts | run[0], group + run[1]
        runs.append((pts, group))
    return [g for _, g in runs]


def _fillet_spots(solid, spots, r):
    """Fillet the edges whose midpoints are at `spots`; None when OCC cannot."""
    tol = 0.05
    edges = [e for e in solid.edges() if any((e.position_at(0.5) - s).length < tol for s in spots)]
    if not edges:
        return solid
    try:
        out = single(bd.fillet(edges, r))
        return out if out.is_valid and _meshes_closed(out) else None
    except Exception:  # noqa: BLE001 - OCC raises many types when a radius does not fit
        return None


def _round_pass(solid, wanted, radii):
    shortest = 0.8
    edges = [e for e in solid.edges() if e.length > shortest and wanted(e) and _concave(solid, e)]
    for run in _chains(edges):
        todo = [[e.position_at(0.5) for e in run]]
        while todo:
            spots = todo.pop()
            for r in radii:
                out = _fillet_spots(solid, spots, r)
                if out is not None:
                    solid = out
                    break
            else:
                if len(spots) > 1:
                    todo += [[s] for s in spots]
    return solid


def soften(shape, radii=(1.1, 0.6)):
    """Fillet the inside corners with the largest radius each takes: uprights first, so that the corner loops they meet
    at floors and ceilings are smooth when their turn comes."""
    def upright(e):
        return e.geom_type == bd.GeomType.LINE and abs(e.tangent_at(0.5).Z) > 0.99
    solid = _round_pass(single(shape), upright, radii)
    return _round_pass(solid, lambda e: not upright(e), radii)
