"""One table of screws; every part cuts its own side of each hole from it."""

from dataclasses import dataclass

from robot.cad.holes import hole_tool

from . import params as P


@dataclass(frozen=True)
class Screw:
    id: str
    size: str
    at: tuple  # outer surface where the head sits (or where the counterbore starts)
    axis: tuple
    through: tuple
    host: str
    grip: float  # surface -> joint face of the threaded part
    cbore: float = 0.0
    tool: str = "hex2"

    def tool_and_record(self, lap=0.0):
        """Cutter and record; `lap` ends the clearance hole just short of the joint so no sliver step is left."""
        kw = {"head": "button", "into": "tapped", "grip": self.grip - lap}
        if self.cbore:
            kw["cbore"] = self.cbore
        return hole_tool(self.at, self.axis, self.size, **kw)


def screws():
    out = [
        Screw(f"f_lid_{i}", P.SCREW, (x, y, P.TOP), (0, 0, -1), ("lid",), "tub", P.LID_T)
        for i, (x, y) in enumerate(P.LID_SCREWS)
    ]
    out += [
        Screw(
            f"f_module_{i}",
            P.MOD_SCREW,
            (x, P.WALL_Y, P.MOD_SZ),
            (0, -1, 0),
            ("module",),
            "tub",
            P.WALL_Y - P.BODY_Y1,
            cbore=P.MOD_CBORE,
        )
        for i, x in enumerate(P.MOD_SCREWS)
    ]
    return out


def cut(part_id, shape):
    for s in screws():
        if part_id == s.host or part_id in s.through:
            shape = shape - s.tool_and_record(lap=P.LAP)[0]
    return shape
