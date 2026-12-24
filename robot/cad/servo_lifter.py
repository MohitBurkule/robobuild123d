"""Inside of a two-wheel robot with a servo lifter: drive, servo, battery and board bays, horn and slotted lever.

Alpha, Flippant and Hot Flip have different shells and lifters over the same works, so the works are drawn here once. A robot
gives a `Core` its master numbers and the outline of its tub, and adds its own shell, lid and weapon.

    CORE = Core(half_w=48, rear_y=-20, lid_z=24, servo=(-13.5, 24.0, 14.0), battery=(14, 32), esc=(34, 33), hinge=(-18, 38), ...)
    tub = CORE.tub(outline, extra=[...], within=roof)
    lever = CORE.lever(x0, x1)          horn = CORE.horn()

Frame: X right, Y forward with Y = 0 at the wheel axle, Z up, floor Z = 0. Millimetres, degrees.
The servo lies on its side with its shaft along +X; the horn carries a pin along +X that runs in the lever's radial slot, so
servo and lifter turn about their own axles.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cached_property

import build123d as bd

from robot.cad.parts_lib import BlindBore, Tyre, both, catalog_size, hull_yz, one, plan_profile, polar_at, rect, rod_x, rod_z, side_profile, span
from robot.cad import rounding
from robot.cad.level_round import round_levels
from robot.cad.rounding import at_mid, chains, closed_mesh, combined, coves, ease, fillet_at, fills, inside_edges, no_points, soften
from robot.catalog import find

FAR = 200.0                 # beyond any robot
EPS, OVER = 0.5, 1.0        # root of a feature, overrun of a cutter
TOUCH = 0.05                # two faces that lie on each other
STEPS = 90                  # samples of the horn's travel
SERVO_CASE, SERVO_EAR, SERVO_EAR_T = 23.0, 6.9, 2.5     # CAT servo_cs07: case length, ear plane over the middle, ear thickness
FLAT_Z = 1.0                # CAT: D flat over the shaft axis
M2_CLEAR, M2_HEAD_R, M2_HEAD_H = 2.4, 1.75, 1.3
INSERT_R, INSERT_L = 1.45, 3.0


COLLAR = (1.12, 0.0), (0.42, 0.42), (0.0, 1.12)     # flats of a foot at 30 degrees to each other, in place of a fillet: (away from the wall, up)


def collar(x0, x1, y0, y1, z):
    """Flats round the foot of an upright block on a flat floor at height z. Unlike a fillet it never fails beside other edges."""
    def ring(k):
        away, up = COLLAR[k]
        return bd.Pos(0, 0, z + up) * rect(x0 - away, x1 + away, y0 - away, y1 + away)
    return bd.loft([ring(0), ring(1)]) + bd.loft([ring(1), ring(2)]) + span(x0 - COLLAR[0][0], x1 + COLLAR[0][0], y0 - COLLAR[0][0], y1 + COLLAR[0][0], z - OVER, z)


def hanging_post(x, y, foot, length, r):
    """Post for a self-tapping screw that hangs from a flat ceiling at height `foot`, with the same flats round its root."""
    out = rod_z(r, foot - length, foot + EPS, x, y)
    for (wide, high), (less, low) in zip(COLLAR, COLLAR[1:]):
        out += bd.Pos(x, y, foot - low) * bd.Cone(r + less, r + wide, low - high, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return one(out)


def side_collar(y, z, way, x0, x1, slope=0.0):
    """The same along one side: from the upright face at y to a floor that lies at height z there and falls away by `slope` per mm; `way` is +1 or -1."""
    foot = [(y + way * away, z + up - slope * away) for away, up in COLLAR]
    return side_profile([*foot, (y - way * EPS, foot[-1][1]), (y - way * EPS, z - OVER), (foot[0][0], z - OVER)], x0, x1)


@dataclass(frozen=True)
class Core:
    half_w: float                        # outside of the wheel guards
    rear_y: float                        # back of the tub
    lid_z: float                         # top of the tub's walls
    servo: tuple                         # middle x, shaft y, shaft z
    battery: tuple                       # x, y of the pack, long side along Y, or along X with `battery_across`
    esc: tuple                           # x, y of the board, long side along Y; with a third number it lies on the lid, whose top is at that height
    hinge: tuple                         # y, z of the lifter's axle
    screws: tuple = ()                   # (x, y) of the lid screws, both sides given
    battery_across: bool = False
    esc_across: bool = False             # the board's long side along X
    from_below: bool = False             # the lid screws come up through the belly instead
    horn_r: float = 13.0                 # servo shaft to drive pin
    horn_rest: float = -20.0             # angle of the horn when the weapon is down
    lift: float = 28.0                   # travel of the weapon; negative turns the front down
    shaft_front: bool = False            # servo shaft at the front end of its case
    wheel_d: float = 28.0
    wheel_w: float = 8.0
    motor_id: str = "bbb_n10_1000rpm"
    servo_id: str = "servo_cs07"
    battery_id: str = "lipo_2s_180"
    esc_id: str = "bbb_malenki_nano"
    belly: float = 1.7                   # ground clearance
    floor_t: float = 1.2
    wall: float = 1.5
    rib: float = 1.2
    pad: float = 1.3                     # foam under pack and board
    fit: float = 0.15                    # printed part next to a fixed part
    snug: float = 0.35                   # next to a square bought part
    run: float = 1.1                     # next to a moving part
    blend: float = 1.1                   # radius of the inside corners
    blend_min: float = 1.02              # for corners too tight for it
    boss_r: float = 3.2
    screw_l: float = 5.0
    lid_t: float = 1.3
    lever_wall: float = 1.8              # round the slot
    pin_r: float = 1.0                   # drive pin
    tread: tuple = (2.4, 26, 0.7)        # tyre: thickness, ribs, their height

    # -------------------------------------------------------------------------------------------- drive
    @cached_property
    def deck(self):
        return self.belly + self.floor_t

    @cached_property
    def axle_z(self):
        return self.wheel_d / 2

    @cached_property
    def motor(self):
        return find(self.motor_id)

    @cached_property
    def motor_back(self):
        return -self.motor.ports["terminals"][0]

    @cached_property
    def wheel_x1(self):
        return self.half_w - self.wall - self.run

    @cached_property
    def wheel_x(self):
        return self.wheel_x1 - self.wheel_w / 2

    @cached_property
    def well_x1(self):
        return self.wheel_x1 - self.wheel_w - self.run

    @cached_property
    def well_x0(self):
        return self.well_x1 - self.wall

    @cached_property
    def well_r(self):
        return self.wheel_d / 2 + self.run + self.fit

    @cached_property
    def motor_x(self):
        return self.well_x0 - 2 * TOUCH - self.motor.shaft["at"][0]

    @cached_property
    def motor_top(self):
        return self.axle_z + catalog_size(self.motor_id)[2] / 2

    # -------------------------------------------------------------------------------------------- servo
    @cached_property
    def servo_size(self):
        return catalog_size(self.servo_id)

    @cached_property
    def servo_at(self):
        """Middle of the servo's case."""
        x, y, z = self.servo
        out = (SERVO_CASE - self.servo_size[1]) / 2
        return x, y - out if self.shaft_front else y + out, z

    @cached_property
    def servo_rot(self):
        return [90, 0, 90] if self.shaft_front else [-90, 0, -90]

    @cached_property
    def servo_top(self):
        return self.servo[2] + self.servo_size[1] / 2

    @cached_property
    def ear_x(self):
        return self.servo[0] + SERVO_EAR

    @cached_property
    def horn_x(self):
        """Limits of the horn plate along its shaft."""
        x0 = self.servo[0] + self.servo_size[2] / 2 + 0.25
        return x0, x0 + 1.5

    @cached_property
    def battery_size(self):
        """Pack as `tray` takes it: along Y, along X, height."""
        long, wide, high = catalog_size(self.battery_id)
        return (wide, long, high) if self.battery_across else (long, wide, high)

    @cached_property
    def esc_size(self):
        """Board as `tray` takes it: along Y, along X, height."""
        long, wide, high = catalog_size(self.esc_id)
        return (wide, long, high) if self.esc_across else (long, wide, high)

    @cached_property
    def esc_on_lid(self):
        return len(self.esc) == 3

    @cached_property
    def esc_floor(self):
        return self.esc[2] if self.esc_on_lid else self.deck

    # -------------------------------------------------------------------------------------------- lifting gear
    def pin(self, deg):
        """Drive pin (y, z) with the horn at `deg`."""
        return polar_at(*self.servo[1:], self.horn_r, deg)

    def lever_deg(self, deg):
        """Direction from the hinge to the drive pin."""
        (y, z), (hy, hz) = self.pin(deg), self.hinge
        return math.degrees(math.atan2(z - hz, y - hy))

    def lifted(self, deg):
        """Turn of the weapon when the horn has gone from rest to `deg`."""
        return (self.lever_deg(deg) - self.lever_deg(self.horn_rest) + 180) % 360 - 180

    @cached_property
    def horn_top(self):
        """Horn angle at full travel."""
        way = math.copysign(1, self.lift) * math.copysign(1, self.lifted(self.horn_rest + 1))
        last = self.horn_rest
        for k in range(1, 2 * STEPS):
            deg = self.horn_rest + way * k
            if abs(self.lifted(deg)) >= abs(self.lift):
                a, b = abs(self.lifted(last)), abs(self.lifted(deg))
                return last + (deg - last) * (abs(self.lift) - a) / (b - a)
            last = deg
        raise ValueError(f"the horn cannot turn the lifter {self.lift} degrees")

    @cached_property
    def horn_travel(self):
        return self.horn_top - self.horn_rest

    @cached_property
    def ratio(self):
        """Mean gearing from servo to weapon."""
        return abs(self.horn_travel / self.lift)

    @cached_property
    def slot(self):
        """Nearest and farthest distance of the pin from the hinge."""
        runs = [math.dist(self.pin(self.horn_rest + self.horn_travel * k / STEPS), self.hinge) for k in range(STEPS + 1)]
        return min(runs) - 0.5, max(runs) + 0.5

    def lever(self, x0, x1, root=3.5, open_end=True):
        """Radial lever on the hinge with the slot for the pin; its far end is open, so it slides off the pin."""
        (y, z), (s0, s1), r = self.hinge, self.slot, self.pin_r + 0.2
        w = r + self.lever_wall
        end = s1 if open_end else s1 + w
        body = hull_yz([(y, z, root), (y + s0, z, w)], x0, x1) + span(x0, x1, y + s0, y + end, z - w, z + w)
        cut = rod_x(r, x0 - OVER, x1 + OVER, y + s0, z) + span(x0 - OVER, x1 + OVER, y + s0, y + (FAR if open_end else s1), z - r, z + r)
        if not open_end:
            cut += rod_x(r, x0 - OVER, x1 + OVER, y + s1, z)
        return one((body - cut).rotate(bd.Axis((0, y, z), (1, 0, 0)), self.lever_deg(self.horn_rest)))

    def horn(self, pin_x1):
        """Horn milled in one piece with its drive pin; the servo's own splined hub is riveted in it."""
        (x0, x1), pin = self.horn_x, self.pin(self.horn_rest)
        return one(hull_yz([(*self.servo[1:], 3.4), (*pin, 2.4)], x0, x1) + rod_x(self.pin_r, x0, pin_x1, *pin))

    # -------------------------------------------------------------------------------------------- tub
    def post(self, x0, x1, y0, y1, z1=None):
        """Wall from below the floor up to z1."""
        return span(x0, x1, y0, y1, 0, self.lid_z if z1 is None else z1)

    def wells(self):
        """Right wheel well: inner wall and the cross walls before and behind the wheel."""
        r, hw = self.well_r, self.half_w - EPS
        out = self.post(self.well_x0, self.well_x1, max(-r - self.wall, self.rear_y + EPS), r + self.wall) + self.post(self.well_x0, hw, r, r + self.wall)
        if -r - self.wall > self.rear_y:
            out += self.post(self.well_x0, hw, -r - self.wall, -r)
        return out

    def cradle(self):
        """Two notched stands under the right gearmotor and a stop behind it."""
        _, mw, mh = catalog_size(self.motor_id)
        hw, z = mw / 2 + self.snug, self.axle_z - mh / 2 - self.snug
        back = self.motor_x - self.motor_back
        out = self.post(back - self.fit - self.wall, back - self.fit, -4.6, -1.6)
        for x in (self.motor_x - 5, self.well_x0 - 5):
            out += self.post(x, x + 1.6, -hw - self.wall, hw + self.wall, self.axle_z + 2)
        return out - span(back, self.well_x0, -hw, hw, z, FAR)

    def servo_mount(self):
        """Two forks, open to the top, that take the servo's ears, and a rest under its case."""
        x, y, z = self.servo_at
        half, t = SERVO_EAR_T / 2 + self.snug, self.wall
        case, end = SERVO_CASE / 2 + self.snug, self.servo_size[0] / 2 + self.snug
        floor = z - self.servo_size[1] / 2 - TOUCH
        out = self.post(x - 6, x + 3, y - 1, y + 1, floor)
        for s in (1, -1):
            fork = self.post(self.ear_x - half - t, self.ear_x + half + t, *sorted((y + s * case, y + s * (end + t))), self.servo_top)
            out += fork - span(self.ear_x - half, self.ear_x + half, *sorted((y + s * (case - 1), y + s * end)), floor - 0.8, FAR)
        return out

    def board_tray(self):
        return self.tray(self.esc[:2], self.esc_size, self.esc_floor + self.pad + 1.6, self.esc_floor)

    def tray(self, at, size, z1, floor=None):
        """Stops round a box, one on every side near its ends, and two bars under it for the foam."""
        (x, y), (ly, lx, h) = at, size
        hx, hy, t, half = lx / 2 + self.snug, ly / 2 + self.snug, self.rib, 3.0
        ring = span(x - hx - t, x + hx + t, y - hy - t, y + hy + t, 0, z1) - span(x - hx, x + hx, y - hy, y + hy, 0, FAR)
        keep, bars = span(x - half, x + half, y - FAR, y + FAR, 0, z1), []
        for cy in (y - hy / 2, y + hy / 2):
            keep += span(x - FAR, x + FAR, cy - half, cy + half, 0, z1)
            bars.append(span(x - hx / 2, x + hx / 2, cy - 0.8, cy + 0.8, 0, (self.deck if floor is None else floor) + self.pad - TOUCH))
        return (ring & keep) + bars[0] + bars[1]

    @staticmethod
    def mirrored_plan(pts):
        """Closed outline from its right half, given from rear to front."""
        return [*pts, *((-x, y) for x, y in reversed(pts))]

    def room(self, outline):
        """Everything over the belly inside the tub's plan."""
        return plan_profile(self.mirrored_plan(outline(0)), self.belly, FAR)

    def tub(self, outline, extra=(), cuts=(), below=(), above=(), corners=lambda p: False):
        """The tub: `outline(inset)` gives its half plan from rear to front; `extra` solids join it, `above` solids are cleared first.
        `below` solids may reach under the belly, `cuts` are taken away last.
        `corners(p)` picks the inside corners the plan leaves, by the middle of the edge."""
        def half_plan(inset, z0, z1):
            return plan_profile(self.mirrored_plan(outline(inset)), z0, z1)
        body = half_plan(0, 0, self.lid_z) - half_plan(self.wall, self.deck, FAR)
        body += both(self.wells() + self.cradle()) + self.servo_mount()
        body += self.tray(self.battery, self.battery_size, self.deck + self.pad + 3)
        if not self.esc_on_lid:
            body += self.board_tray()
        for solid in extra:
            body += solid
        body = body & self.room(outline)
        body -= both(span(self.well_x1, self.wheel_x1 + self.run, -self.well_r, self.well_r, -1, FAR))
        body = self.level_rounded(body)
        for solid in (part for shape in above for part in shape.solids()):
            body = combined(body, solid, cut=True)
        for solid in (part for shape in below for part in shape.solids()):
            body = combined(body, solid)
        body = self.rounded(body, at_mid(corners))
        slot = 2.4
        body -= both(rod_x(slot, self.well_x0 - 1, self.well_x1 + 1, 0, self.axle_z)
                     + span(self.well_x0 - 1, self.well_x1 + 1, -slot, slot, self.axle_z, FAR))
        for sx, sy, *z in self.screws:
            hole = self.shank(sx, sy, FAR) if self.from_below else self.bore(sx, sy, *z)
            body = combined(body, hole, cut=True)
        for hole in (part for solid in cuts for part in solid.solids()):
            body = combined(body, hole, cut=True)
        return one(body)

    def level_rounded(self, body):
        """Upright walls and posts with their upright inside corners rounded in the plan."""
        return round_levels(body, rounding.UPRIGHT_R * self.blend) if rounding.ROUND else body

    def rounded(self, body, pick=None):
        if not rounding.ROUND:
            return one(body)
        radii = sorted((self.blend * k for k in (1.0, 0.97, 1.05)), reverse=True) + [self.blend_min]
        checks = (fills, closed_mesh(), no_points)
        groups = chains(inside_edges(body, pick))              # corners that meet are rounded together
        if len(groups) > 1 and pick is not None:               # all at once first: chains that end on one face spoil it for each other
            groups = [sum(groups, []), *groups]
        for mids in groups:
            body = next((new for new in (fillet_at(body, mids, r, checks=checks) for r in radii) if new is not None), body)
        for _ in range(2):
            body = ease(body, radii, pick, checks=checks)
        return coves(body, self.blend_min, pick, checks=checks)

    def lid_rounded(self, body, top):
        """A lid whose ribs reach down from its flat top face, with rounded inside corners."""
        return self.rounded(self.level_rounded(one(body)), at_mid(lambda p: p.Z < top - self.fit))

    def bore(self, x, y, z=None):
        """Hole for a heat-set insert, straight down from the lid."""
        return BlindBore(INSERT_R, self.screw_l - self.lid_t + 0.5, 0.5).at((x, y, self.lid_z if z is None else z), (0, 0, -1))

    @cached_property
    def seat(self):
        """Height of the seat of a screw that comes up through the belly; its head stays clear of the floor."""
        return self.belly + M2_HEAD_H - 0.3

    def shank(self, x, y, top):
        """Clearance hole and head pocket of a screw from below."""
        return rod_z(M2_CLEAR / 2, 0, top, x, y) + rod_z(M2_HEAD_R + 0.3, 0, self.seat, x, y)

    def boss(self, x, y, z1=None):
        return rod_z(self.boss_r, 0, self.lid_z if z1 is None else z1, x, y)

    # -------------------------------------------------------------------------------------------- lid ribs, wheels
    def holders(self, z1, servo=True, battery=True, pack_y=None):
        """Ribs that reach down from a lid at z1 and hold the motors, the servo and the pack (at `pack_y`, else in its middle)."""
        out = []
        for s in (1, -1):
            x = s * (self.motor_x + 4)
            if z1 - self.motor_top > OVER:
                out.append(span(x - 3, x + 3, -self.rib / 2, self.rib / 2, self.motor_top + self.fit, z1))
        if servo:
            x, y, _ = self.servo_at
            out.append(span(x - 6, x + 6, y - self.rib / 2, y + self.rib / 2, self.servo_top + self.fit, z1))
        if battery:
            (x, y), (_, _, h) = self.battery, catalog_size(self.battery_id)
            y = y if pack_y is None else pack_y
            out.append(span(x - 6, x + 6, y - self.rib / 2, y + self.rib / 2, self.deck + self.pad + h + self.fit, z1))
        return out

    @cached_property
    def hub_r(self):
        return self.wheel_d / 2 - self.tread[0]

    def hub(self):
        """Rim, web with windows and a boss with a D bore; the shaft comes from -X."""
        half, r, rim, boss, web = self.wheel_w / 2, self.hub_r, 1.4, 3.4, 2.0
        body = rod_x(r, -half, half) - rod_x(r - rim, web - half, half + 1) + rod_x(boss, -half, half)
        body = soften(one(body), 0.8)
        mid, hole = (r - rim + boss) / 2, (r - rim - boss) / 2 - 1.2
        for k in range(5):
            body -= bd.Rot(72 * k, 0, 0) * rod_x(hole, -half - 1, web - half + 1, mid, 0)
        shaft = rod_x(self.motor.shaft["dia"] / 2 - 0.02, -half - 1, half + 1) & span(-FAR, FAR, -FAR, FAR, -FAR, FLAT_Z)
        return one(body - shaft)

    def tyre(self):
        _, ribs, high = self.tread
        return Tyre(self.wheel_d / 2, self.wheel_w, self.hub_r, rib_h=high, ribs=ribs).build()

    def wheel_parts(self):
        """Model functions of the wheels, by part name."""
        return {"hub_r": self.hub, "hub_l": lambda: one(bd.mirror(self.hub(), bd.Plane.YZ)), "tyre": self.tyre}
