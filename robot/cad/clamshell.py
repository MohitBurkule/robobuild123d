"""Open-top printed tub closed by one screwed lid: the drive wedge layout that several robots share.

WHY: a closed shell with parts "inside" cannot be assembled. Here everything drops in from above and the lid clamps it:

  tub    plan outline, floor, walls, motor cradles, lid-screw columns, battery and ESC fences, switch posts
  lid    sits down inside the walls (they locate it), pads hold the motors, pack and board, tongues fill the shaft slots

A robot gives its outline and the places of its components as a `Clamshell`; `tub()` and `lid()` draw the two prints from the same
numbers, `records()` writes the bought parts, screws, connections and wires that belong to them. Frame: +X right, +Y forward,
+Z up, z = 0 on the axles. Only the right-hand motors are given; the left ones are the same turned half a turn.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import build123d as bd

from robot import catalog
from robot.cad import fastener_catalog
from robot.cad.parts_lib import BASE, catalog_size, extrude_z, rod_along, span
from robot.specgen import rounded

STEPS = 20              # samples along an edge when a corner filler is fitted
EPS = 0.05
INSERT_R, INSERT_L, INSERT_PRESS = 1.6, 3.0, 0.1     # M2 heat-set; the bore is undersize per side
HEAD_DK, HEAD_K, CLEAR_D = 3.5, 1.3, 2.4             # M2 ISO 7380 button head and its clearance hole
TAP_R = fastener_catalog.tap_drill(3.0) / 2           # pilot of an M3 screw that cuts its own thread
CLEAR_D3 = fastener_catalog.clearance(3.0)          # and its clearance hole
ROUND = 1.1             # inside corners in the load paths
BOSS_R = 3.2            # half width of the square column round an insert
LOAD_REACH = 4.5        # inside corners this close to a screw are rounded


# ------------------------------------------------------------------------------------------------ load-path corners
def _corner_fill(solid, edge, faces, r):
    """Quarter-round filler for a straight 90 degree inside corner between two flat faces, or None."""
    if edge.geom_type != bd.GeomType.LINE or len(faces) != 2 or any(f.geom_type != bd.GeomType.PLANE for f in faces):
        return None
    mid, (u, v) = edge @ 0.5, [f.normal_at(f.center()) for f in faces]
    if abs(u.dot(v)) > EPS or solid.is_inside(mid + (u + v) * EPS):
        return None
    if not solid.is_inside(mid + u * EPS - v * EPS) or not solid.is_inside(mid + v * EPS - u * EPS):
        return None
    lands = [u * (r - EPS) - v * EPS, v * (r - EPS) - u * EPS]
    inner = [min(max(t / STEPS, EPS / STEPS), 1 - EPS / STEPS) for t in range(STEPS + 1)]
    run = [t / STEPS for t, s in enumerate(inner) if all(solid.is_inside(edge @ s + p) for p in lands)]
    if len(run) < 2:
        return None                                  # a face narrower than the radius
    a, b = edge @ run[0], edge @ run[-1]
    pl = bd.Plane(origin=a, x_dir=u, z_dir=b - a)
    side = 1 if pl.y_dir.dot(v) > 0 else -1
    size, length = r + EPS, (b - a).length
    block = bd.Pos(size / 2 - EPS, side * (size / 2 - EPS), length / 2) * bd.Box(size, size, length)
    return pl * (block - bd.Pos(r, side * r, -1) * bd.Cylinder(r, length + 2, align=BASE))


def soften_near(part, points, reach=LOAD_REACH, r=ROUND):
    """Round the square inside corners within `reach` of a load point by fusing quarter-round fillers into them."""
    solid, targets, owners = part.solid(), [bd.Vertex(*p) for p in points], {}
    for f in solid.faces():
        for e in f.edges():
            owners.setdefault(e, []).append(f)
    near = [(e, fs) for e, fs in owners.items() if min(e.distance_to(t) for t in targets) <= reach]
    fills = [c for c in (_corner_fill(solid, e, fs, r) for e, fs in near) if c is not None]
    return solid.fuse(*fills).solid() if fills else solid


def screw_line(at, direction, length=6):
    """Load points every 1 mm down a screw."""
    return [tuple(c + d * i for c, d in zip(at, direction)) for i in range(length + 1)]


def insert_bore(at, direction, depth=INSERT_L + ROUND, r=INSERT_R - INSERT_PRESS):
    """Blind heat-set bore with a rounded end, entering at `at` along `direction`."""
    c = bd.Pos(0, 0, -1) * bd.Cylinder(r, depth + 1, align=BASE)
    return bd.Plane(origin=at, z_dir=direction) * c.fillet(ROUND, c.edges().group_by(bd.Axis.Z)[-1])


def poly(points, r=0.0):
    """Closed (x, y) outline as a sketch, every corner rounded by r."""
    face = bd.make_face(bd.Polyline(*points, close=True))
    return bd.fillet(face.vertices(), r) if r else face


def mirror_plan(right):
    """Whole outline from its right half, listed from the front centre line to the rear one."""
    return [*right, *((-x, y) for x, y in reversed(right) if abs(x) > EPS)]


# ------------------------------------------------------------------------------------------------ bought parts
@dataclass(frozen=True)
class Motor:
    """A right-hand gearmotor: gearbox face against the wall at `face_x`, axle at (y, 0)."""

    id: str
    y: float
    face_x: float
    part: str = "bbb_n10_600rpm"

    @property
    def shaft(self):
        return catalog.find(self.part).shaft

    @property
    def x(self):
        return self.face_x - self.shaft["at"][0]

    @property
    def tip_x(self):
        return self.face_x + self.shaft["len"]


@dataclass(frozen=True)
class Box:
    """A battery, board or switch: centre (x, y) and a quarter turn or not."""

    part: str
    x: float
    y: float
    turned: bool = False
    pad: tuple = (8.0, 10.0)      # x, y size of the lid pad on top of it
    pad_at: tuple = (0.0, 0.0)
    standing: bool = False        # on its long edge instead of flat

    @property
    def size(self):
        x, y, z = catalog_size(self.part)
        if self.standing:
            y, z = z, y
        return (y, x, z) if self.turned else (x, y, z)


# ------------------------------------------------------------------------------------------------ the two prints
@dataclass
class Clamshell:
    outer: object                  # sketch of the tub's outside, wheel wells already taken out
    bay: object                    # sketch of the room inside the walls, its corners rounded
    z0: float                      # underside of the tub
    z1: float                      # top of the walls, flush with the lid
    motors: list
    battery: Box
    esc: Box
    switch: Box
    lid_screws: list               # (x, y) or (x, y, angle of the column in degrees)
    front_screws: list = field(default_factory=list)      # (x, z) of the inserts in the front wall
    front_y: float = 0.0           # outside of the front wall
    front_tapped: bool = False     # slotted M3 screws cutting their own thread instead of M2 in inserts
    front_depth: float = 7.2       # front columns reach this far back from it
    wall: float = 2.0
    floor_t: float = 1.6
    lid_t: float = 2.0
    fit: float = 0.1               # snug pocket, per side
    clear: float = 0.2             # sliding fit, per side
    rib: float = 1.4
    rib_top: float = 2.0           # cradle ribs end this far above the axle
    slot_r: float = 2.2            # U slot for the shaft in the side wall
    pad_wall: float = 1.2
    slot_open: tuple = ((-1.2, 2.2), (-3.0, 6.2))          # lid opening over the switch, across and along it
    can_half: tuple = (6.0, 5.0)   # motor half width (Y) and half height (Z)
    stop_w: float = 4.4            # the rear stop reaches the can between the solder tabs
    back: float = 11.3             # motor origin to the rear of the can

    @property
    def in_z(self):
        return self.z0 + self.floor_t

    @property
    def lid_z(self):
        return self.z1 - self.lid_t

    @property
    def switch_z(self):
        return self.lid_z - self.clear / 2 - self.switch.size[2] / 2

    def standing_z(self, box):
        return self.in_z + box.size[2] / 2

    # ---- tub
    def _room(self, z):
        """The space between the walls above height z, its bottom edge rounded."""
        room = extrude_z(self.bay, z, self.z1 + 2 * self.wall)
        return room.solid().fillet(ROUND, room.edges().group_by(bd.Axis.Z)[0])

    def _column(self, x, y, turn=0.0):
        side = 2 * BOSS_R
        return bd.Pos(x, y, self.in_z - EPS) * bd.Rot(0, 0, turn) * bd.Box(side, side, self.z1 - self.in_z + EPS, align=BASE)

    def _cradle(self, m):
        (hy, hz), rib, z = self.can_half, self.rib, self.in_z - EPS
        x0, x1 = m.x - self.back - rib, m.face_x + EPS
        out = None
        for s in (-1, 1):
            face, y = m.y + s * (hy + self.fit), m.y + s * (hy + self.fit + rib)
            side = span(x0, x1, face, y, z, self.rib_top)
            rail = span(x0, x1, face, face - s * rib, z, -hz)
            out = side + rail if out is None else out + side + rail
        out += span(x0, x0 + rib, m.y - hy - self.fit, m.y + hy + self.fit, z, -hz + 1.0)
        return out + span(x0, x0 + rib, m.y - self.stop_w / 2, m.y + self.stop_w / 2, z, self.rib_top)

    def _shaft_slot(self, m, r, bottom):
        x0, x1 = m.face_x - EPS, m.face_x + self.wall + EPS
        cut = span(x0, x1, m.y - r, m.y + r, bottom, self.z1 + 1)
        return cut + rod_along((x0, m.y, bottom), (1, 0, 0), r, x1 - x0) if bottom == 0 else cut

    def _fence(self, box, height=3.0, wall=1.2):
        """Low ring round a part on the floor, open in the middle of its short ends where the leads leave."""
        sx, sy, _ = box.size
        hx, hy, z = sx / 2 + 2 * self.fit, sy / 2 + 2 * self.fit, self.in_z
        ring = span(-hx - wall, hx + wall, -hy - wall, hy + wall, z - EPS, z + height)
        ring -= span(-hx, hx, -hy, hy, z - 1, z + height + 1)
        gap = min(sx, sy) - 6.0
        if gap <= 0:
            return bd.Pos(box.x, box.y, 0) * ring                    # too narrow to open: the leads leave upwards
        along_x = sx > sy
        ring -= span(-hx - 5, hx + 5, -gap / 2, gap / 2, z, z + 9) if along_x else span(-gap / 2, gap / 2, -hy - 5, hy + 5, z, z + 9)
        return bd.Pos(box.x, box.y, 0) * ring

    def _switch_posts(self):
        """Two posts that carry the ends of the switch; its tags hang free between them."""
        length, width, h = catalog_size(self.switch.part)
        hl, hw, seat = length / 2 + self.fit, width / 2 + self.fit, self.switch_z - h / 2
        post = span(hl - self.rib, hl + self.rib, -hw - self.rib, hw + self.rib, self.in_z - EPS, self.lid_z)
        post -= span(0, hl, -hw, hw, seat, self.z1)
        return self._at_switch(post + bd.Rot(0, 0, 180) * post)

    def _at_switch(self, shape):
        return bd.Pos(self.switch.x, self.switch.y, 0) * bd.Rot(0, 0, 90 if self.switch.turned else 0) * shape

    def loads(self):
        pts = [p for s in self.lid_screws for p in screw_line((s[0], s[1], self.z1), (0, 0, -1))]
        return pts + [p for x, z in self.front_screws for p in screw_line((x, self.front_y + 2, z), (0, -1, 0))]

    def tub(self, add=(), cut=(), loads=(), reach=LOAD_REACH):
        """The printed tub. `add` is fused before the load-path corners are rounded, `cut` is taken away at the end."""
        hull = extrude_z(self.outer, self.z0, self.z1)
        body = hull - self._room(self.in_z)
        inside = [self._column(*s) for s in self.lid_screws]
        for x, z in self.front_screws:
            inside.append(span(x - BOSS_R, x + BOSS_R, self.front_y - self.front_depth, self.front_y - EPS, self.in_z - EPS, z + BOSS_R))
        for m in self.motors:
            c = self._cradle(m)
            inside += [c, bd.Rot(0, 0, 180) * bd.Pos(0, -2 * m.y, 0) * c]
        inside += [self._fence(self.battery), self._fence(self.esc), self._switch_posts()]
        for piece in inside:
            body += piece & hull
        for piece in add:
            body += piece
        body = soften_near(body, [*self.loads(), *loads], reach)
        body -= self._room(self.lid_z)
        for m in self.motors:
            c = self._shaft_slot(m, self.slot_r, 0)
            body -= c + bd.mirror(c, bd.Plane.YZ)
        for s in self.lid_screws:
            body -= insert_bore((s[0], s[1], self.lid_z), (0, 0, -1))
        for x, z in self.front_screws:
            size = {"depth": self.front_depth - self.pad_wall, "r": TAP_R} if self.front_tapped else {}
            body -= insert_bore((x, self.front_y, z), (0, -1, 0), **size)
        for piece in cut:
            body -= piece
        return _single(body)

    # ---- lid
    def _pad(self, x, y, w, l, z):
        """Hollow rectangular hold-down pad from the lid's underside to height z."""
        t = self.pad_wall
        outer = span(x - w / 2, x + w / 2, y - l / 2, y + l / 2, z, self.lid_z + 0.5)
        return outer - span(x - w / 2 + t, x + w / 2 - t, y - l / 2 + t, y + l / 2 - t, z - 1, self.lid_z)

    def lid(self, add=(), cut=()):
        plate = extrude_z(bd.offset(self.bay, -self.clear), self.lid_z, self.z1).solid()
        plate = plate.chamfer(ROUND, None, plate.edges().group_by(bd.Axis.Z)[0])     # clears the round of the tub's ledge
        r = self.slot_r - self.clear
        for m in self.motors:
            x0 = m.x - 2.0
            piece = span(m.face_x - self.clear - self.pad_wall, m.face_x + self.wall, m.y - r, m.y + r, self.lid_z, self.z1)
            piece += span(m.face_x + self.clear, m.face_x + self.wall, m.y - r, m.y + r, self.slot_r + 0.7, self.z1)
            pad_z = self.can_half[1] + self.fit
            if self.lid_z - pad_z > 0.3:
                piece += self._pad(x0, m.y, 14.0, 7.0, pad_z)
            plate += piece + bd.mirror(piece, bd.Plane.YZ)
        for box in (self.battery, self.esc):
            top = self.in_z + box.size[2] + 1.5 * self.fit
            if self.lid_z - top > 0.3:
                plate += self._pad(box.x + box.pad_at[0], box.y + box.pad_at[1], *box.pad, top)
        for piece in add:
            plate += piece
        (x0, x1), (y0, y1) = self.slot_open
        plate -= self._at_switch(bd.Rot(0, 0, -90) * span(x0, x1, y0, y1, self.lid_z - 1, self.z1 + 1))
        for s in self.lid_screws:
            plate -= rod_along((s[0], s[1], self.lid_z - 1), (0, 0, 1), CLEAR_D / 2, self.lid_t + 2)
        for piece in cut:
            plate -= piece
        return soften_near(_single(plate), [p for s in self.lid_screws for p in screw_line((s[0], s[1], self.z1), (0, 0, -1))])


def _single(shape):
    """The one solid of a shape; anything else is a drawing mistake."""
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"expected one solid, got {[round(s.volume, 1) for s in solids]} at {[tuple(s.center()) for s in solids]}")
    return solids[0]


def d_wheel(motor, wheel_x, radius, width, *, tread=(0, 0.0), dish=(0.0, 0.0), shaft_gap=-0.1, blind=0.4):
    """Right-hand one-piece TPU wheel in its axle frame, bored for the motor's D shaft (flat up).

    tread = (number of grooves, depth); dish = (radius, depth) of the hollow in the outer face."""
    w = rod_along((-width / 2, 0, 0), (1, 0, 0), radius, width)
    n, depth = tread
    if n:
        groove = bd.Pos(0, 0, radius) * bd.Box(width + 2, radius * math.pi / n, 2 * depth)
        w -= [bd.Rot(360 / n * i, 0, 0) * groove for i in range(n)]
    if dish[0]:
        c = rod_along((width / 2 - dish[1], 0, 0), (1, 0, 0), dish[0], dish[1] + 1)
        w -= c.fillet(1.0, [c.edges().sort_by(bd.Axis.X)[0]])
    r = motor.shaft["dia"] / 2 + shaft_gap
    end = motor.tip_x - (wheel_x - width / 2) + blind
    bore = rod_along((-width / 2 - 1, 0, 0), (1, 0, 0), r, end + 1) & span(-width, width, -3, 3, -3, 0.95)
    return _single(w - bore)


# ------------------------------------------------------------------------------------------------ spec records
def screw(id, at, direction, through, into, length, grip, *, head="button", k=HEAD_K, dk=HEAD_DK, d="M2"):
    """A removable M2 screw through clearance holes into a heat-set insert; `at` is the underside of its head."""
    return {"id": id, "designation": f"{d}x{length}", "material": "steel", "at": rounded(at), "dir": rounded(direction),
            "through": [through] if isinstance(through, str) else list(through), "threads_into": into, "tool": "hex1.3", "removable": True,
            "head": head,
            "hole": {"d": 2.0, "clearance_d": CLEAR_D, "into": "insert", "side": "head", "length": float(length), "head": head,
                     "head_std": "ISO 7380-1", "head_dk": dk, "head_k": k, "grip": grip,
                     "insert_d": 2 * (INSERT_R - INSERT_PRESS), "insert_len": INSERT_L}}


def slotted(id, at, direction, through, into, length, grip, depth, d=3.0):
    """A slotted cheese head screw that cuts its thread in the print `into`, `depth` of pilot hole."""
    dk, k = fastener_catalog.head(d, "cheese")
    return {"id": id, "designation": f"M{d:g}x{length}", "material": "steel", "at": rounded(at), "dir": rounded(direction),
            "through": [through], "threads_into": into, "tool": "slotted", "removable": True, "head": "cheese",
            "hole": {"d": d, "clearance_d": fastener_catalog.clearance(d), "into": "tapped", "side": "head", "length": float(length),
                     "head": "cheese", "head_std": fastener_catalog.head_standard(d, "cheese"), "head_dk": dk, "head_k": k, "grip": grip,
                     "tap_d": fastener_catalog.tap_drill(d), "thread_depth": depth}}


def insert(id, host, at, rot=(0, 0, 0)):
    """(part, connection, allowed overlap) of one heat-set insert."""
    part = {"id": id, "kind": "insert", "catalog": "heatset_m2", "at": rounded(at), "rot": rounded(rot), "retained": "press_fit",
            "label": f"M2 heat-set in `{host}`"}
    join = {"a": id, "b": host, "method": "press_fit", "interference_mm": INSERT_PRESS,
            "reason": "brass heat-set melted into its undersize printed bore; the knurls key it against pull-out and spin"}
    return part, join, {"a": id, "b": host, "max_depth_mm": 0.2, "reason": "knurls of the insert sink into its undersize bore"}


def records(c: Clamshell, wheel_x, *, front=None, front_t=0.0, front_screw_len=5, wheel_color="#26272a", tub="tub", lid="lid"):
    """The spec records that belong to a clamshell: its inserts, screws, motors, wheels, electronics and wires.

    `front` names the part that the front screws hold, `front_t` thick. Wheels are the models `wheel` (one print, both sides)."""
    parts, fasteners, joins, allow, teardown = [], [], [], [], []

    def add_insert(*a):
        part, join, overlap = insert(*a)
        parts.append(part)
        joins.append(join)
        allow.append(overlap)

    for i, s in enumerate(c.lid_screws):
        add_insert(f"ins_lid{i}", tub, (s[0], s[1], c.lid_z - INSERT_L / 2))
        fasteners.append(screw(f"s_lid{i}", (s[0], s[1], c.z1), (0, 0, -1), lid, f"ins_lid{i}", 5, c.lid_t))
    for i, (x, z) in enumerate(c.front_screws if front else ()):
        if c.front_tapped:
            fasteners.append(slotted(f"s_front{i}", (x, c.front_y + front_t, z), (0, -1, 0), front, tub, front_screw_len, front_t,
                                     c.front_depth - c.pad_wall))
            continue
        add_insert(f"ins_front{i}", tub, (x, c.front_y - INSERT_L / 2, z), (90, 0, 0))
        fasteners.append(screw(f"s_front{i}", (x, c.front_y + front_t, z), (0, -1, 0), front, f"ins_front{i}", front_screw_len, front_t))
    for m in c.motors:
        for tag, s in (("r", 1), ("l", -1)):
            mid, wid, turn = f"motor_{m.id}{tag}", f"wheel_{m.id}{tag}", [0.0, 0.0, 0.0 if s > 0 else 180.0]
            parts.append({"id": mid, "kind": "motor", "catalog": m.part, "at": rounded((s * m.x, m.y, 0)), "rot": turn,
                          "retained": "press_fit", "label": "gearmotor in its printed cradle, clamped by the lid pad"})
            parts.append({"id": wid, "kind": "wheel", "material": "tpu", "process": "fdm", "print_orientation": "+x",
                          "at": rounded((s * wheel_x, m.y, 0)), "rot": turn, "color": wheel_color,
                          "label": "one-piece TPU wheel, D bore on the motor shaft",
                          "shape": {"type": "model", "file": "src/build.py", "params": {"part": "wheel"}}})
            joins.append({"a": mid, "b": wid, "method": "press_fit", "interference_mm": 0.1, "mechanical_key": True,
                          "reason": "TPU D bore stretched over the 3 mm D shaft: the flat carries the drive torque and the grip keeps the wheel on"})
            joins.append({"a": mid, "b": tub, "method": "interlock", "mechanical_key": True,
                          "reason": "cradle ribs, rails and rear stop hold the motor on five sides, the screwed lid closes the top"})
            allow.append({"a": mid, "b": wid, "max_depth_mm": 0.6,
                          "reason": "the wheel turns with the shaft: a full-turn sweep of the D bore crosses the standing D shaft"})
            teardown.append({"parts": [mid, wid], "dir": [0, 0, 1]})
    for id, box, kind, text in (("battery", c.battery, "battery", "2S LiPo pack"), ("esc", c.esc, "esc", "receiver and dual brushed ESC")):
        parts.append({"id": id, "kind": kind, "catalog": box.part, "at": rounded((box.x, box.y, c.standing_z(box))),
                      "rot": [90 if box.standing else 0, 0, 90 if box.turned else 0], "retained": "pocket", "label": f"{text} in its fence, under the lid pad"})
        joins.append({"a": id, "b": tub, "method": "interlock", "mechanical_key": True,
                      "reason": "drops into a printed ring on the floor; the pad under the screwed lid closes it from above"})
    sw = c.switch
    parts.append({"id": "switch", "kind": "switch", "catalog": sw.part, "at": rounded((sw.x, sw.y, c.switch_z)),
                  "rot": [0, 0, 90 if sw.turned else 0], "retained": "press_fit", "tool_free": True, "marked": True,
                  "off_dir": [0, -1, 0] if sw.turned else [-1, 0, 0], "label": "slide switch under the lid slot, marked ON / OFF"})
    joins.append({"a": "switch", "b": tub, "method": "press_fit", "interference_mm": 0.05,
                  "reason": "both ends of the switch are pushed into snug printed posts and shut in by the screwed lid"})
    wires = [{"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": "power", "slack_mm": 8.0},
             {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "awg": 22, "kind": "power", "slack_mm": 8.0}]
    for m in c.motors:
        for tag, port in (("r", "m1"), ("l", "m2")):
            wires.append({"id": f"w_m_{m.id}{tag}", "from": f"esc.{port}", "to": f"motor_{m.id}{tag}.terminals", "awg": 26,
                          "kind": "motor", "slack_mm": 6.0})
    return {"parts": parts, "fasteners": fasteners, "connections": joins, "allow_overlap": allow, "teardown": teardown, "wires": wires}


def merge(spec, *groups):
    """Append each group's lists to the spec's own."""
    for g in groups:
        for key, items in g.items():
            spec.setdefault(key, []).extend(items)
    return spec
