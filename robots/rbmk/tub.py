"""RBMK box body: a sloped-wall block hollowed by one straight-walled cavity whose every inside corner is rounded.

`outer`, `ribs` and `cuts` are ordinary spec shapes. The cavity is the rectangle `room` [x0, x1, y0, y1] minus the `islands`
(screw bosses and pads: {"circle": [x, y, r]} or {"rect": [x0, x1, y0, y1]}), with a rounded floor edge except under
the `pockets` [x0, x1, y0, y1], from `deck` up through `top`.
"""
from robot import shapes

TOUCH = 1e-3
NEARLY = 0.9                                             # floor radius over corner radius: equal radii leave sliver edges


def build(outer, ribs, cuts, room, islands, pockets, deck, top, radius):
    from build123d import Axis, Circle, Location, Plane, Rectangle, extrude, fillet

    def rect(x0, x1, y0, y1):
        return Location(((x0 + x1) / 2, (y0 + y1) / 2)) * Rectangle(x1 - x0, y1 - y0)

    plan = rect(*room)
    for i in islands:
        plan -= rect(*i["rect"]) if "rect" in i else Location(tuple(i["circle"][:2])) * Circle(i["circle"][2])

    def corner(v):
        """True where two outline edges meet at an angle (a boss runs tangentially into its web: nothing to round there)."""
        a, b = (e.tangent_at(e.param_at_point(v.center())) for e in plan.edges() if min(v.distance_to(q) for q in e.vertices()) < TOUCH)
        return a.cross(b).length > TOUCH

    plan = fillet([v for v in plan.vertices() if corner(v)], radius)
    cavity = extrude(Plane.XY.offset(deck) * plan, top - deck)
    cavity = fillet(cavity.faces().sort_by(Axis.Z)[0].edges(), radius * NEARLY)
    for x0, x1, y0, y1 in pockets:                       # square floor where a flat board or the pack lies against a wall
        cavity += extrude(Plane.XY.offset(deck) * rect(x0, x1, y0, y1), 2 * radius)
    solid = shapes.to_solid(outer) - cavity
    for r in ribs:
        solid += shapes.to_solid(r)
    for c in cuts:
        solid -= shapes.to_solid(c)
    return solid.solids()[0] if len(solid.solids()) == 1 else solid
