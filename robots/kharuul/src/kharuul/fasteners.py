"""One table of screws; every part cuts its own side of each hole from it."""

from dataclasses import dataclass

from robot.cad.holes import hole_tool

from . import params as P


@dataclass(frozen=True)
class Screw:
    id: str
    size: str
    at: tuple  # outer surface where the head sits
    axis: tuple
    through: tuple
    host: str
    grip: float  # surface -> joint face of the threaded part
    head: str = "button"
    into: str = "insert"
    tool: str = "hex1.3"
    reason: str = ""

    def tool_and_record(self, lap=0.0):
        """Cutter and record; `lap` ends the clearance hole just short of the joint so no sliver step is left."""
        return hole_tool(self.at, self.axis, self.size, head=self.head, into=self.into, grip=self.grip - lap)

    def insert_centre(self):
        d = self.grip + P.INSERT_L / 2
        return [a + d * v for a, v in zip(self.at, self.axis)]


def screws():
    down = (0, 0, -1)
    out = [
        Screw(f"f_lid_{i}", "M2x6", (x, y, P.LID_TOP), down, ("lid",), "tray", P.LID_T)
        for i, (x, y) in enumerate(P.LID_SCREWS)
    ]
    out += [
        Screw(f"f_top_{i}", "M2x6", (x, y, P.TOP), down, ("shell",), "tray", P.SHELL_T)
        for i, (x, y) in enumerate(P.TOP_SCREWS)
    ]
    n = P.LIP_T + P.PLATE_T
    inward = tuple(-v for v in P.SLOPE_N)
    out += [
        Screw(
            f"f_plate_{i}", "M2x8", (x, *P.slope(s, n)), inward, ("plate", "lip", "shell"), "tray", n + P.SHELL_T
        )
        for i, (x, s) in enumerate(P.PLATE_SCREWS)
    ]
    out += [
        Screw(
            f"f_switch_{i}",
            f"M2x{P.SW_SCREW_L:.0f}",
            (s * P.SW_EAR_X, -P.TRAY_HY - P.SW_FLANGE_T, P.SW_Z),
            (0, 1, 0),
            ("switch",),
            "tray",
            P.SW_FLANGE_T,
            into="tapped",
            reason="self-taps across the layers into the rear wall boss; the switch stays in for the robot's life",
        )
        for i, s in enumerate((-1, 1))
    ]
    return out


def cut(part_id, shape):
    for s in screws():
        if part_id == s.host or part_id in s.through:
            shape = shape - s.tool_and_record(lap=P.LAP if s.into == "tapped" else 0.0)[0]
    return shape
