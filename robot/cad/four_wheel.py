"""Four-wheel box robots: one N10 gearmotor per wheel in a printed tub with a screwed lid, wheels outside the bay walls.

WHY: Road Runner, I Never Asked For This and P.S.T.F.U. are the same machine inside different outsides. A robot keeps its
master numbers in one `Drive` and its own outline in its parts module; the cradles, hold-down ribs, axle slots, fences,
switch seat, wheels, screw holes and spec records come from here.

Frame: X right, Y forward, Z up, z = 0 on the wheel axles. The tub is open upwards, the lid closes it at `lid_z`.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

import build123d as bd

from robot.cad import chassis, fastener_catalog as fc
from robot.cad.parts_lib import OVERRUN, both, one, rod_x, side_profile, span
from robot.specgen import buyer, maker, write_spec

FAR = 200.0
INSERT, INSERT_L = "heatset_m2", 3.0
AWG_POWER, AWG_MOTOR, WIRE_SLACK = 22, 26, 10
UPRIGHT = "+z"
DOWN = (0, 0, -1)


# ------------------------------------------------------------------------------------------------ bought parts
@dataclass(frozen=True)
class Gearmotor:
    """Distances from the catalog origin; `flat` lies the broad side level instead of upright, `drawn_flat` is how the catalog
    has it."""

    catalog: str = "bbb_n10_1000rpm"
    face: float = 11.25
    tail: float = 12.75
    shaft_end: float = 20.25
    long_half: float = 6.0
    short_half: float = 5.0
    shaft_d: float = 3.0
    shaft_flat: float = 0.5
    boss_d: float = 4.0
    flat: bool = False
    drawn_flat: bool = True

    @classmethod
    def of(cls, part_id: str, flat=False) -> Gearmotor:
        """The catalog motor by its id, measured from its solid."""
        m = chassis.Gearmotor.of(part_id, lying=False)
        return cls(part_id, m.face, -m.back, m.tip, max(m.width, m.height) / 2, min(m.width, m.height) / 2, 2 * m.shaft_r, m.shaft_r - m.flat,
                   2 * m.collar_r, flat, m.width >= m.height)

    @property
    def half_y(self):
        return self.long_half if self.flat else self.short_half

    @property
    def half_z(self):
        return self.short_half if self.flat else self.long_half

    def rot(self, side):
        return (0 if self.flat == self.drawn_flat else 90, 0, 0 if side > 0 else 180)


@dataclass(frozen=True)
class SlideSwitch:
    """BBB ant switch: flange face above the catalog origin, ear holes, lever and its throw."""

    catalog: str = "switch_bbb_ant_rvrn2"
    face: float = 2.25
    flange: float = 0.5
    ear: float = 7.5
    pad: tuple = (4.6, 10.6)        # each ear's pad runs from here to here along the switch, clear of the lever
    pad_w: float = 6.4
    slot: tuple = (8.0, 4.8)        # lever 2.9 x 3.0 plus 3 mm of throw


# ------------------------------------------------------------------------------------------------ the layout
@dataclass(frozen=True)
class Drive:
    """Master numbers of the inside. `bay_x` is the inner face of the bay walls, `axles` the y of the wheel axles."""

    bay_x: float
    wall: float
    axles: tuple
    floor_z: float                  # top of the belly skin
    lid_z: float                    # underside of the lid
    wheel_x: float
    wheel_r: float
    wheel_w: float
    hub_r: float
    motor: Gearmotor = Gearmotor()
    rib: float = 1.4
    snug: float = 0.15
    gap: float = 0.2                # lid ribs to what they hold
    rib_x: tuple = (-2.0, 7.0)      # cradle and hold-down ribs, from the motor origin
    stop_h: float = 5.0
    wall_top: float = 0.0           # height of the walls either side of a motor
    end_r: float = 1.0
    treads: int = 0
    tread_h: float = 0.0
    web: float = 1.8

    @property
    def motor_x(self):
        return self.bay_x - self.snug - self.motor.face

    @property
    def corners(self):
        """(name, side, y) of the four wheels, front pair first."""
        return [(f"{e}{s}", sx, y) for e, y in zip("fr", self.axles) for s, sx in (("r", 1), ("l", -1))]

    # -------------------------------------------------------------------------------------------- tub and lid
    def bay(self, front, foot_r, rear_r):
        """Cutter: the room between the bay walls from behind the rear motors to `front`, the foot of its walls and its rear
        corners round."""
        rear = self.axles[-1] - self.motor.half_y - self.snug
        s = span(-self.bay_x, self.bay_x, rear, front, self.floor_z, FAR)
        s = s.fillet(foot_r, [e for e in s.edges() if e.center().Z < self.floor_z + self.snug and e.center().Y < front - self.snug])
        return s.fillet(rear_r, [e for e in s.edges().filter_by(bd.Axis.Z) if e.center().Y < self.axles[-1]])

    def cradles(self, base: float) -> list:
        """Ribs under each motor, walls either side of it and a stop behind its can that leaves the terminals free."""
        m, t = self.motor, self.rib
        under, tail = -m.half_z - self.gap / 2, self.motor_x - m.tail - self.gap
        out = []
        for y in self.axles:
            y0, y1 = y - m.half_y - self.snug, y + m.half_y + self.snug
            if under - self.floor_z > OVERRUN / 2:
                out += [both(span(x - t / 2, x + t / 2, y0, y1, base, under)) for x in (self.motor_x + dx for dx in self.rib_x)]
            out.append(both(span(tail - t, tail, y0 - t, y1 + t, base, under + self.stop_h)))
            out += [both(span(tail - t, self.bay_x + t / 2, a, b, base, self.wall_top)) for a, b in ((y0 - t, y0), (y1, y1 + t))]
        return out

    def seats(self) -> tuple:
        """The same cradles as `chassis.MotorSeat`s, for a tub from the chassis generator."""
        m, t = self.motor, self.rib
        body = chassis.Gearmotor.of(m.catalog, lying=m.flat, upright=not m.flat)
        behind = body.tail - body.back + self.gap
        walls = (self.motor_x - m.tail - self.gap - t, self.bay_x + t / 2)
        ribs = tuple((self.motor_x + dx - t / 2, self.motor_x + dx + t / 2) for dx in self.rib_x)
        stop = chassis.Stop(-1, m.half_y + self.snug + t, t, self.stop_h - self.gap / 2, behind)
        return tuple(chassis.MotorSeat(f"motor {i}", body, self.motor_x, y, 0.0, ribs, t, self.snug, self.snug, stop, slot_gap=self.gap,
                                       grip=self.wall_top + m.half_z, under=self.gap / 2, walls=walls) for i, y in enumerate(self.axles))

    def in_seat(self, p) -> bool:
        """Is the point on the seat of a motor, where a round corner would lift it?"""
        reach = self.motor.half_y + self.snug + self.rib / 2
        return self.motor_x - self.motor.tail - self.rib < abs(p.X) < self.bay_x + self.wall and any(abs(p.Y - y) < reach for y in self.axles)

    def axle_slots(self, top: float):
        """Cutter: slots of the bay walls that the gearbox bosses and shafts drop into from above."""
        r = self.motor.boss_d / 2 + self.gap
        x0, x1 = self.bay_x - OVERRUN, self.bay_x + self.wall + OVERRUN / 2
        return [both(span(x0, x1, y - r, y + r, 0, top) + rod_x(r, x0, x1, y)) for y in self.axles]

    def hold_downs(self, root: float) -> list:
        """Lid ribs: tongues that close the axle slots, and ribs that press each motor into its cradle."""
        m, t = self.motor, self.rib
        out = []
        for y in self.axles:
            w, h = m.boss_d / 2, m.half_y - self.gap
            out.append(both(span(self.bay_x + self.gap, self.bay_x + self.wall, y - w, y + w, w + 3 * self.gap, root)))
            for x in (self.motor_x + dx for dx in self.rib_x):
                out.append(both(span(x - t / 2, x + t / 2, y - h, y + h, m.half_z + self.gap / 2, root)))
        return out

    def fence(self, centre, size, base, top, open_side="", opening=10.0):
        """Four walls round a bought part of `size` (x, y); `open_side` ("+y" ...) has a gap for its leads."""
        (x, y), (hx, hy) = centre, (v / 2 + self.snug for v in size[:2])
        t = self.rib
        ring = span(x - hx - t, x + hx + t, y - hy - t, y + hy + t, base, top) - span(x - hx, x + hx, y - hy, y + hy, base - 1, top + 1)
        if open_side:
            s, half = (1 if open_side[0] == "+" else -1), opening / 2
            lead = span(x - half, x + half, y, y + s * FAR, base - 1, top + 1) if open_side[1] == "y" else \
                span(x, x + s * FAR, y - half, y + half, base - 1, top + 1)
            ring -= lead
        return ring

    # -------------------------------------------------------------------------------------------- wheels
    def tyre(self):
        """Tyre round the X axis; `treads` cross grooves `tread_h` deep."""
        h = self.wheel_w / 2
        ring = rod_x(self.wheel_r, -h, h)
        if self.treads:
            pitch = 2 * 3.14159 * self.wheel_r / self.treads
            groove = span(-h - 1, h + 1, -pitch / 4, pitch / 4, self.wheel_r - self.tread_h, self.wheel_r + 1)
            for k in range(self.treads):
                ring -= bd.Rot(360 * k / self.treads, 0, 0) * groove
        return one(ring - rod_x(self.hub_r, -h - 1, h + 1))

    def hub(self):
        """Dished hub, open outwards: rim, web and a boss with the D bore. Drawn for the right side."""
        h, m = self.wheel_w / 2, self.motor
        s = rod_x(self.hub_r, -h, h) - rod_x(self.hub_r - self.rib, -h + self.web, h + 1)
        s += rod_x(m.shaft_d / 2 + self.rib, -h, h)
        q = m.shaft_d / 2
        return one(s - (rod_x(q, -h - 1, h + 1) & span(-FAR, FAR, -FAR, FAR, -FAR, q - m.shaft_flat)))


# ------------------------------------------------------------------------------------------------ folded front plate
@dataclass(frozen=True)
class WedgePlate:
    """Sheet lying on a sloped nose, a wing folded back at each side.

    `top` is the (y, z) of its upper edge on the back face, `foot` that of the lower one. Local frame: x across, s down the slope,
    the thickness outwards. `wing` is the wing's outline (distance from the fold, s) without its two corners on the fold."""

    top: tuple
    foot: tuple
    half: float                 # half width between the folds
    t: float
    bend_r: float
    angle: float
    wing: tuple

    @property
    def length(self):
        return math.dist(self.top, self.foot)

    @property
    def down(self):
        return tuple((b - a) / self.length for a, b in zip(self.top, self.foot))

    @property
    def out(self):
        return -self.down[1], self.down[0]

    def point(self, s, lift=0.0):
        """(y, z) of the point `s` down the slope, `lift` above the back face."""
        return tuple(o + s * d + lift * n for o, d, n in zip(self.top, self.down, self.out))

    @property
    def frame(self):
        return bd.Plane(origin=(0, *self.top), x_dir=(1, 0, 0), z_dir=(0, *self.out))

    def build(self):
        length = self.length
        fold = bd.Pos(self.half, 0, -self.bend_r) * bd.Rot(0, self.angle, 0)      # x along the wing, z out of it, at the end of the bend
        ring = bd.Rot(-90, 0, 0) * (bd.Cylinder(self.bend_r + self.t, length) - bd.Cylinder(self.bend_r, length))
        arc = bd.Pos(self.half, length / 2, -self.bend_r) * ring
        arc &= span(self.half, FAR, 0, length, -self.bend_r, FAR)
        arc &= fold * span(-FAR, 0, 0, length, -FAR, FAR)
        sheet = bd.make_face(bd.Polyline((0, 0), *self.wing, (0, length), close=True))
        wing = fold * bd.Pos(0, 0, self.bend_r) * bd.extrude(sheet, self.t)
        return one(self.frame.location * (span(-self.half, self.half, 0, length, 0, self.t) + both(arc + wing)))

    def nose(self, back_y, low, half, wall=0.0, toe=0.0):
        """Body under the plate from `back_y` forward, `low` its underside; `wall` is how far inside the slope it stays, `toe`
        the height of the blunt front end instead of a knife edge."""
        (y0, z0), (y1, z1) = self.point(0, -wall), self.point(self.length, -wall)
        slope = (z1 - z0) / (y1 - y0)
        y0, z0 = y0 + (self.top[1] - z0) / slope, self.top[1]          # up to the height of the plate whatever `wall` is
        y_low = y0 + (low - z0) / slope
        front = [(y_low + toe / slope, low), (y_low + toe / slope, low + toe)] if toe else [(y_low, low)]
        return side_profile([(back_y, low), *front, (y0, z0), (back_y, z0)], -half, half)

    def room(self, back_y, low, half, wall, toe, lid_z, lip):
        """Cutter: hollow of the nose under a lid at `lid_z`. Its upper `lip` is upright, the slope would end in a knife edge there."""
        s = self.nose(back_y, low, half, wall, toe)
        (y0, z0), (y1, z1) = self.point(0, -wall), self.point(self.length, -wall)
        y = y0 + (lid_z - lip - z0) * (y1 - y0) / (z1 - z0)
        return (s & span(-FAR, FAR, -FAR, FAR, -FAR, lid_z)) + span(-half, half, back_y, y, lid_z - lip, lid_z + lip)


# ------------------------------------------------------------------------------------------------ switch
def switch_seat(sw: SlideSwitch, x, y, seat_z, base, turn=90.0):
    """Two pads for the ears of a switch at (x, y) whose flange lies at `seat_z`; `turn` sets its long side along Y."""
    (a, c), b = sw.pad, sw.pad_w / 2
    pads = [span(s * a, s * c, -b, b, base, seat_z) for s in (-1, 1)]
    return [bd.Pos(x, y, 0) * bd.Rot(0, 0, turn) * p for p in pads]


def lever_slot(sw: SlideSwitch, x, y, z0, z1, r, turn=90.0):
    a, b = sw.slot
    return bd.Pos(x, y, z0) * bd.Rot(0, 0, turn) * bd.extrude(bd.RectangleRounded(a, b, r), z1 - z0)


# ------------------------------------------------------------------------------------------------ screws
def cut_holes(solid, name: str, rows: Iterable[fc.ScrewRow], host: str = ""):
    """The holes of `rows` in part `name`: clearance and head recess where it is clamped, a round-ended bore where it takes
    the thread or (for `host`, the part all inserts sit in) the insert."""
    for s in rows:
        hole = s.record().hole
        if name in s.through:
            solid = solid - s.head_cutter(s.grip)
        elif s.thread == "insert" and name == host:
            depth, r = max(hole["insert_depth"], s.length - s.grip), hole["insert_d"] / 2
            solid = solid - bd.Plane(origin=bd.Vector(*s.point(s.grip)), z_dir=s.axis).location * bd.Pos(0, 0, depth / 2) * bd.Cylinder(r, depth)
            solid = solid - bd.Pos(*s.point(s.grip + depth)) * bd.Sphere(r)
        elif name == s.into:
            solid = solid - s.thread_cutter()
    return solid


def by_screws(rows: Iterable[fc.ScrewRow], reach: float):
    """Edge picker for `soften`: corners that come within `reach` of the axis of a screw."""
    axes = [bd.Edge.make_line(s.point(0), s.point(s.length)) for s in rows]
    return lambda e: any(e.distance_to(a) < reach for a in axes)


# ------------------------------------------------------------------------------------------------ spec
class Kit:
    """Collects the records of one robot's spec."""

    def __init__(self, drive: Drive, shim: str, material: str):
        self.drive, self.material = drive, material
        self.parts, self.connections, self.wires = [], [], []
        self.made = maker(shim, "model", into=self.parts)
        self.cots = buyer("at", "rot", into=self.parts)

    def printed(self, pid, kind, model, color, label, up=UPRIGHT, **kw):
        return self.made(pid, kind, model, material=kw.pop("material", self.material), process="fdm", print_orientation=up, color=color,
                         label=label, **kw)

    def join(self, a, b, method, reason, **kw):
        extra = {"press_fit": {"interference_mm": 0.05}, "shaft": {"clearance_mm": 0.3}}.get(method, {})
        self.connections.append({"a": a, "b": b, "method": method, "reason": reason, **extra, **kw})

    def wheels(self, tyre_color, hub_color, body="tub"):
        """Motors, hubs, tyres, their joints and their wires."""
        d = self.drive
        for n, sx, y in d.corners:
            at = [sx * d.wheel_x, y, 0]
            self.cots(f"motor_{n}", "motor", d.motor.catalog, [sx * d.motor_x, y, 0], d.motor.rot(sx))
            self.made(f"hub_{n}", "other", "hub", material=self.material, process="fdm", print_orientation="+x", color=hub_color,
                      label="printed hub, D bore", at=[d.wheel_x - d.motor_x, 0, 0], rot=[0, 0, 0], parent=f"motor_{n}", rotates_with=f"hub_{n}")
            self.made(f"tyre_{n}", "wheel", "tyre", material="tpu", process="fdm", print_orientation="+x", color=tyre_color, tyre_of=f"hub_{n}",
                      at=at, rot=[0, 0, 0], rotates_with=f"hub_{n}", label="soft printed tyre glued on the hub")
            self.join(f"motor_{n}", body, "interlock",
                      "gearbox between bay wall, cradle walls and end stop; ribs of the screwed lid close the cradle from above")
            self.join(f"hub_{n}", f"motor_{n}", "press_fit", "D bore pressed on the 3 mm output shaft carries drive torque and side load")
            self.join(f"tyre_{n}", f"hub_{n}", "glue", "tyre bonded on the hub rim, carries traction only")
            self.wire(f"w_{n}", "esc.m2" if sx > 0 else "esc.m1", f"motor_{n}.terminals", AWG_MOTOR, "motor")

    def wire(self, wid, a, b, awg, kind, **kw):
        self.wires.append({"id": wid, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": WIRE_SLACK, **kw})

    def power(self, battery_port="xt30"):
        self.wire("w_bat_sw", f"battery.{battery_port}", "switch.in", AWG_POWER, "power")
        self.wire("w_sw_esc", "switch.out", "esc.bat", AWG_POWER, "power")

    def inserts(self, rows: Sequence[fc.ScrewRow], host="tub"):
        """The heat-set inserts that `rows` thread into, all upright."""
        for s in rows:
            if s.thread == "insert":
                self.cots(s.into, "insert", INSERT, s.insert_centre(INSERT_L), (0, 0, 0))
                self.join(s.into, host, "press_fit", "knurled brass insert melted into a printed post takes the pull of its screw")

    def spec(self, rows, **head) -> dict:
        return {"profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "generator": "make_spec.py", **head,
                "parts": self.parts, "fasteners": fc.spec_records(rows), "connections": self.connections, "wires": self.wires,
                "electronics": {"failsafe": True, "weapon_remote_disable": False, "radio": "Malenki Nano, 2.4 GHz AFHDS 2A", "cells": 2},
                "renders": {"dir": "renders", "views": ["iso.png", "top.png"]},
                "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150}]}

    def write(self, folder, rows, **head):
        return write_spec(folder, self.spec(rows, **head), end="\n")
