"""Every screw of the robot in one table: parts cut their holes from it and make_spec.py writes the same records."""
from dataclasses import dataclass

import build123d as bd

from robot.cad import fastener_catalog as fc
from robot.cad import holes

from . import params as P
from .shapes import DRAFT, spot
from .soften import soften

fc.INSERT[2.0] = (3.2, P.INSERT_L)   # the 3 mm M2 heat-set (catalog heatset_m2)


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
    dished: bool = False       # seat next to a wall: its edge is chamfered so the bore leaves no notch

    def hole(self):
        """Catalog cutter and the record the spec carries."""
        kw = {"cbore": self.recess} if self.recess else {}
        top = tuple(a - d * self.recess for a, d in zip(self.at, self.axis))
        cutter, rec = holes.hole_tool(top, self.axis, self.size, self.head, self.thread, grip=self.grip + self.recess,
                               head_clear=self.head_clear, **kw)
        if self.recess:
            rec.hole["cbore_d"] = 2 * (P.HEAD_R + P.SOFT_R + DRAFT * self.recess)      # as widened by `tool`
        return cutter, rec

    def tool(self):
        cutter, _ = self.hole()
        deep = self.head_clear > P.HEAD_OPEN
        if deep or self.dished:
            cutter += spot(self.at, self.axis, P.HEAD_R, self.head_clear if deep else P.DISH, P.SOFT_R)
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
        out.append(Screw(f"fork_{n}_front", "M2x6", (s * x, P.FORK_FACE, z), (0, -1, 0), [fork], "tub",
                         P.FORK_FACE - P.TUB_FRONT))
        y, z = P.SS_SCREW
        out.append(Screw(f"fork_{n}_side", "M2x5", (s * P.FORK_SIDE, y, z), (-s, 0, 0), [fork], "tub", P.PLATE))
        for i, (y, z) in enumerate(P.GUARD_SCREWS):
            seat = P.GUARD_SEAT[i]
            face = P.TUB_HALF_W + seat
            out.append(Screw(f"guard_{n}_{i}", "M2x8" if seat > P.GUARD_FOOT else "M2x6", (s * face, y, z), (-s, 0, 0),
                             [guard], "tub", seat, head_clear=14.0, recess=P.guard_face(y) - face))
        strap = P.STRAP_T if s > 0 else 0.0
        for i, (y, z) in enumerate(P.ARM_SCREWS):
            out.append(Screw(f"arm_{n}_{i}", "M2x6" if s > 0 else "M2x5", (s * (P.ARM_X1 + strap), y, z), (-s, 0, 0),
                             ["strap", arm] if s > 0 else [arm], "core", strap + P.ARM_X1 - P.CORE_X))
        for i, (y, z) in enumerate(P.HORN_SCREWS):
            out.append(Screw(f"horn_{n}_{i}", "M2x5", (s * (P.ARM_X1 + P.HORN_T), y, z), (-s, 0, 0), [horn], arm,
                             P.HORN_T))
        x, y = P.HT_SCREW
        out.append(Screw(f"cover_{n}", "M2x6", (s * x, y, P.cover_seat()), down, ["cover"], arm,
                         P.cover_seat() - P.cover_land()))
    for i, (x, y) in enumerate(P.CORE_SCREWS):
        out.append(Screw(f"core_{i}", "M2x5", (x, y, P.CORE_Z0 + P.CORE_FLOOR_T), (0, 0, -1), ["core"], "tub",
                         P.CORE_FLOOR_T, dished=True))
    for i, a in enumerate(P.WM_BOLT_DEG):
        y, z = P.polar(P.WM_BOLT_R, a)
        out.append(Screw(f"wmotor_{i}", "M2x5", (P.POD_WALL_X1, y, z), (-1, 0, 0), ["arm_r"], "weapon_motor_stator", P.PLATE,
                         thread="tapped", head_clear=14.0, recess=P.WM_RECESS[i]))
    return out


TABLE = None


def cut(part, pid, keep=None):
    """Fill the inside corners at the screws (staying out of the neighbour `keep`) after cutting every hole of `pid`."""
    global TABLE
    TABLE = TABLE or table()
    mine = [s for s in TABLE if pid in s.through or pid == s.into]
    holes = [s.tool() for s in mine]
    for h in holes:
        part = part - h
    return soften(part, [s.line() for s in mine], P.SOFT_R, P.SOFT_REACH, holes, keep)
