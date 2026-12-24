"""Every screw of the robot in one table: parts cut their holes from it and make_spec.py writes the same records."""
from dataclasses import dataclass

import build123d as bd

from robot.cad import fastener_catalog as fc
from robot.cad import holes

from . import params as P
from .shapes import MIN, bore, spot
from .soften import soften

fc.INSERT[2.0] = (3.2, P.INSERT_L)   # the 3 mm M2 heat-set (catalog heatset_m2)
INSERT_EXTRA = 0.3                    # the catalog bores that much deeper than the insert
CSK_CLEAR = 0.15
EPS = 0.01
TIP_CLEAR = 0.5                       # and the screw's own hole that much past its tip
POINT = 1.3                           # length of an open bore's point per radius: turns less than 45 degrees


@dataclass
class Screw:
    id: str
    size: str
    at: tuple          # point on the outer surface under the head
    axis: tuple
    through: list
    into: str          # part that holds the insert, or the motor
    grip: float
    head: str = "button"
    thread: str = "insert"
    head_clear: float = 3.0
    recess: float = 0.0        # depth of the bearing face below the surface around it
    end: str = "blind"         # insert bore: "blind" | "open" | "point"
    cleared: bool = False      # flush head partly under another feature: bore through that
    csk_clear: float = CSK_CLEAR  # countersink wider than the head by this much
    dished: bool = False       # seat next to a wall: its edge is chamfered so the bore leaves no notch

    def hole(self):
        """Catalog cutter and the record the spec carries."""
        if self.head == "csk":
            top = tuple(a - d * self.recess for a, d in zip(self.at, self.axis))
            return holes.hole_tool(top, self.axis, self.size, "csk", self.thread, grip=self.grip + self.recess, head_clear=EPS,
                                   csk_clear=self.csk_clear, sink=self.recess)
        kw = {"cbore": self.recess} if self.recess else {}
        top = tuple(a - d * self.recess for a, d in zip(self.at, self.axis))
        return holes.hole_tool(top, self.axis, self.size, self.head, self.thread, grip=self.grip + self.recess,
                               head_clear=self.head_clear, **kw)

    def tool(self):
        cutter, _ = self.hole()
        ahead = lambda d: tuple(a + k * d for a, k in zip(self.at, self.axis))  # noqa: E731
        if self.head == "csk" and (self.recess or self.cleared):
            cutter += bore(self.at, self.axis, fc.head(2.0, "csk")[0] / 2 + self.csk_clear / 2, P.FAR / 4)
        if self.thread == "insert":
            r, floor = fc.INSERT[2.0][0] / 2, bd.Plane(ahead(self.grip + P.INSERT_L + INSERT_EXTRA), z_dir=self.axis)
            if self.end == "blind":         # rounded floor corner: no notch round the bottom
                cutter += floor * bd.Rot(180, 0, 0) * bd.Pos(0, 0, -P.SOFT_R) * spot((0, 0, 0), (0, 0, -1), r - P.SOFT_R, P.SOFT_R + EPS, P.SOFT_R, draft=0)
            elif self.end == "open":        # breaks out of the back
                cutter += floor * bd.Cylinder(r, P.INSERT_L, align=MIN)
            else:                           # breaks out of the block but not of the plate beside it
                r2 = fc.clearance(2.0) / 2
                cutter += floor * bd.Cone(r, 0, r * POINT, align=MIN)
                cutter += bd.Plane(ahead(fc.parse(self.size).length + TIP_CLEAR - EPS), z_dir=self.axis) * bd.Cone(r2, 0, r2 * POINT, align=MIN)
        if self.dished:
            cutter += spot(self.at, self.axis, P.HEAD_R, P.DISH, P.SOFT_R, draft=0)
        return cutter

    def line(self):
        """Screw axis from the head face to the end of the insert."""
        return bd.Edge.make_line(self.at, tuple(a + d * (self.grip + P.INSERT_L) for a, d in zip(self.at, self.axis)))

    def insert_centre(self):
        return tuple(a + d * (self.grip + P.INSERT_L / 2) for a, d in zip(self.at, self.axis))


def table():
    out = []
    for s, n in ((1, "r"), (-1, "l")):
        lid, fork, arm, guard, horn = f"lid_{n}", f"fork_{n}", f"arm_{n}", f"guard_{n}", f"horn_{n}"
        down = (0, 0, -1)
        for k, (x, y), into in (("fo", P.LID_FO, fork), ("ro", P.LID_RO, "tub"), ("ri", P.LID_RI, "tub"),
                                ("fi", P.LID_FI, "tub")):
            out.append(Screw(f"lid_{n}_{k}", "M2x5", (s * x, y, P.LID_TOP), down, [lid], into, P.LID_T))
        x, z = P.FS_SCREW
        out.append(Screw(f"fork_{n}_front", "M2x6", (s * x, P.FORK_FACE, z), (0, -1, 0), [f"tine_{n}", fork], "tub",
                         P.FORK_FACE - P.TUB_FRONT))
        y, z = P.SS_SCREW
        out.append(Screw(f"fork_{n}_side", "M2x5", (s * P.FORK_SIDE, y, z), (-s, 0, 0), [fork], "tub", P.PLATE))
        for i, (y, z) in enumerate(P.GUARD_SCREWS):
            seat = P.GUARD_SEAT[i]
            face = P.TUB_HALF_W + seat
            out.append(Screw(f"guard_{n}_{i}", "M2x8" if seat > P.GUARD_FOOT else "M2x6", (s * face, y, z), (-s, 0, 0),
                             [guard], "tub", seat, head="csk", end="open", recess=P.guard_face(y) - face))
        for i, (dx, z) in enumerate(P.TINE_SCREWS):
            out.append(Screw(f"tine_{n}_{i}", "M2x5", (s * (P.FORK_X + dx), P.TUB_FRONT, z), (0, 1, 0), [fork], f"tine_{n}",
                             P.FORK_FACE - P.FLANGE_T - P.TUB_FRONT, head="csk", thread="tapped", cleared=True, csk_clear=0.4))
        strap = P.STRAP_T if s > 0 else 0.0
        for i, (y, z) in enumerate(P.ARM_SCREWS):
            out.append(Screw(f"arm_{n}_{i}", "M2x6" if s > 0 else "M2x5", (s * (P.ARM_X1 + strap), y, z), (-s, 0, 0),
                             ["strap", arm] if s > 0 else [arm], "core", strap + P.ARM_X1 - P.CORE_X, end="open"))
        for i, (y, z) in enumerate(P.HORN_SCREWS):
            out.append(Screw(f"horn_{n}_{i}", "M2x5", (s * (P.ARM_X1 + P.HORN_T), y, z), (-s, 0, 0), [horn], arm,
                             P.HORN_T, end="open"))
        x, y = P.HT_SCREW
        out.append(Screw(f"cover_{n}", "M2x6", (s * x, y, P.cover_seat()), down, ["cover"], arm,
                         P.cover_seat() - P.cover_land(), end="point"))
    for i, (x, y) in enumerate(P.CORE_SCREWS):
        out.append(Screw(f"core_{i}", "M2x5", (x, y, P.CORE_Z0 + P.CORE_FLOOR_T), (0, 0, -1), ["core"], "tub",
                         P.CORE_FLOOR_T, dished=True))
    for i, a in enumerate(P.WM_BOLT_DEG):
        y, z = P.polar(P.WM_BOLT_R, a)
        out.append(Screw(f"wmotor_{i}", "M2x5", (P.POD_WALL_X1, y, z), (-1, 0, 0), ["arm_r"], "weapon_motor_stator", P.PLATE,
                         head="csk", thread="tapped", cleared=True))
    return out


TABLE = None


def cut(part, pid, keep=None, also=()):
    """Round the inside corners at the screws and the points `also` (staying out of the neighbour `keep`), then cut every hole of `pid`."""
    global TABLE
    TABLE = TABLE or table()
    mine = [s for s in TABLE if pid in s.through or pid == s.into]
    tools = [s.tool() for s in mine]
    part = soften(part, [s.line() for s in mine] + [bd.Vertex(*p) for p in also], P.SOFT_R, P.SOFT_REACH, keep, tools)
    for t in tools:
        part = part - t
    return part
