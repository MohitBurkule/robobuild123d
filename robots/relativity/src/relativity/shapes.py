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


def _near_edges(solid, spots):
    """Edges of `solid` whose midpoints lie on the remembered spots."""
    tol = 0.05
    return [e for e in solid.edges() if any((e.position_at(0.5) - s).length < tol for s in spots)]


def soften(shape, radii=(1.1, 0.6), keep=None):
    """Fillet the inside corners with the largest radius each one takes. `keep(midpoint)` True leaves a corner sharp."""
    solid = single(shape)
    shortest = 1.2
    left = [e.position_at(0.5) for e in solid.edges() if e.length > shortest and _concave(solid, e) and not (keep and keep(e.position_at(0.5)))]
    for r in radii:
        todo, left = [left], []
        while todo:
            spots = todo.pop()
            edges = _near_edges(solid, spots)
            if not edges:
                continue
            try:
                out = single(bd.fillet(edges, r))
                good = out.is_valid and _meshes_closed(out)
            except Exception:  # noqa: BLE001 - OCC raises many types when a radius does not fit; split the set and retry
                good = False
            if good:
                solid = out
            elif len(spots) == 1:
                left += spots
            else:
                half = len(spots) // 2
                todo += [spots[:half], spots[half:]]
    return solid
