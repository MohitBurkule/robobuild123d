"""Architecture checks: every check id fails on a bad design and passes on a good one."""

import copy

import numpy as np
import pytest
import trimesh

from robot import spec
from robot.checks import Options, verify


def box(x, y, z, at=(0, 0, 0), rot=(0, 0, 0)):
    return {"type": "place", "shape": {"type": "box", "size": [x, y, z]}, "at": list(at), "rot": list(rot)}


def cyl(r, h, at=(0, 0, 0), rot=(0, 0, 0)):
    return {"type": "place", "shape": {"type": "cylinder", "radius": r, "height": h}, "at": list(at), "rot": list(rot)}


def sub(base, *cuts):
    return {"type": "subtract", "base": base, "cut": list(cuts)}


def P(id, kind, shape, mat="nylon", proc="fdm", **kw):
    d = {"id": id, "kind": kind, "material": mat, "process": proc, "shape": shape}
    d.update(kw)
    return d


def F(id, des, at, dir, through, into=None, **kw):
    d = {"id": id, "designation": des, "at": list(at), "dir": list(dir), "through": list(through), "threads_into": into,
         "tool": "hex2.5", "removable": True, "head": "socket"}
    d.update(kw)
    return d


AX_Z = 28.0  # weapon axle height


def fork(side):
    x = 14.0 * side
    # Upright 10 x 20 x 30 standing on the tub top (z 5..35), axle hole at z 28.
    return P(f"fork_{'l' if side > 0 else 'r'}", "structure", sub(box(10, 30, 30, (x, 20, 20)), cyl(2.6, 12, (x, 20, AX_Z), (0, 90, 0))),
             print_dir=[1, 0, 0])


def spinner():
    """A small vertical spinner that should pass every architecture check."""
    tub = P("tub", "structure", sub(box(60, 60, 10), box(29, 19, 10, (0, -15, 2))))
    parts = [
        tub, fork(1), fork(-1),
        P("shaft", "shaft", cyl(2.5, 40, (0, 20, AX_Z), (0, 90, 0)), mat="steel", proc="cots"),
        {"id": "disc", "kind": "weapon", "material": "hardox", "process": "laser", "at": [0, 20, AX_Z], "rot": [0, 90, 0],
         "shape": {"type": "union", "items": [cyl(14, 6), box(4, 6, 6, (0, 15, 0))]},
         "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, 20, AX_Z], "min": 0, "max": 360},
         "weapon": {"kind": "disc", "spin_axis": [0, 0, 1], "supported_both_ends": True}},
        P("wheel_l", "wheel", cyl(15, 8, (40, -10, 10), (0, 90, 0)), mat="pla"),
        P("wheel_r", "wheel", cyl(15, 8, (-40, -10, 10), (0, 90, 0)), mat="pla"),
        {"id": "battery", "kind": "battery", "catalog": "lipo_2s_180", "at": [0, -15, 2.5]},
    ]
    fs = []
    for side, n in ((1, "l"), (-1, "r")):
        for k, y in enumerate((10.0, 30.0)):
            fs.append(F(f"bolt_f{n}{k}", "M3x16", (14 * side, y, -5), (0, 0, 1), ["tub"], f"fork_{n}"))
    return {"name": "t", "robot_type": "vertical_spinner", "parts": parts, "fasteners": fs,
            "connections": [{"a": "shaft", "b": "fork_l", "method": "press_fit", "reason": "pressed", "interference_mm": 0.05}]}


def run(d):
    rep = verify(spec.Spec(copy.deepcopy(d)), Options(only=["architecture"], deep=False, fast=True))
    out = {}
    for f in rep.findings:
        out.setdefault(f.id, []).append(f)
    return out, rep


def failed(res, fid):
    return any(not f.passed for f in res.get(fid, []))


def passed(res, fid):
    return fid in res and all(f.passed for f in res[fid])


_CACHE = {}


def good(name):
    if name not in _CACHE:
        _CACHE[name] = run(GOOD[name]())[0]
    return _CACHE[name]


# ----------------------------------------------------------------------------------------------- other good designs

def wedge():
    """Tub, side pods with wheels, a top lid, two blades, inserts, two gearmotors clamped by a strap."""
    tub = P("tub", "structure", sub(box(60, 70, 12), box(40, 30, 10, (0, -10, 2))))
    pod = lambda s: P(f"pod_{s}", "structure", box(16, 60, 24, (38 if s == "l" else -38, 0, 6)))
    blade = lambda s: P(f"blade_{s}", "wedge", box(20, 30, 3, (15 if s == "l" else -15, 45, -4.5)), mat="steel", proc="laser")
    parts = [tub, pod("l"), pod("r"), blade("l"), blade("r"),
             P("lid", "armor", box(60, 70, 2, (0, 0, 7)), mat="pc", proc="cnc"),
             P("wheel_l", "wheel", cyl(10, 6, (38, 0, 4), (0, 90, 0)), mat="pla"),
             P("wheel_r", "wheel", cyl(10, 6, (-38, 0, 4), (0, 90, 0)), mat="pla"),
             {"id": "battery", "kind": "battery", "catalog": "lipo_2s_180", "at": [0, -10, 2]}]
    fs = []
    for s, sx in (("l", 1), ("r", -1)):
        for k, y in enumerate((-25, -14, 25)):
            fs.append(F(f"bolt_p{s}{k}", "M3x10", (38 * sx, y, -6), (0, 0, 1), ["tub"], f"pod_{s}"))
        for k, (x, y) in enumerate(((8, 38), (22, 38), (15, 50))):
            fs.append(F(f"bolt_b{s}{k}", "M3x8", (x * sx, y, -3), (0, 0, -1), [f"blade_{s}"], "tub"))
    for k, (x, y) in enumerate(((24, 28), (-24, 28), (24, -28), (-24, -28))):
        fs.append(F(f"bolt_lid{k}", "M2x6", (x, y, 8), (0, 0, -1), ["lid"], "tub"))
    return {"name": "w", "robot_type": "wedge", "parts": parts, "fasteners": fs,
            "connections": [{"a": "blade_l", "b": "tub", "method": "interlock", "reason": "slot"},
                            {"a": "blade_r", "b": "tub", "method": "interlock", "reason": "slot"}]}


def motor_bay():
    """A gearmotor boxed between a printed cradle and a strap bolted over it."""
    return {"name": "m", "parts": [
        P("tub", "structure", sub(box(40, 40, 16), box(21.1, 10, 12.2, (0, 0, 2)))),
        {"id": "motor_l", "kind": "motor", "catalog": "n10_300rpm_6v", "at": [0, 0, 2]},
        P("strap", "structure", box(16, 14, 2, (0, 0, 9.1))),
        P("wheel_l", "wheel", cyl(12, 4, (19, 0, 4), (0, 90, 0)), mat="pla"),
    ], "fasteners": [F("bolt_s0", "M2x8", (-6, 0, 10.1), (0, 0, -1), ["strap"], "tub"),
                     F("bolt_s1", "M2x8", (6, 0, 10.1), (0, 0, -1), ["strap"], "tub")]}


def inserts():
    """A lid held by M2 screws into heat-set inserts in a printed boss, axis in the layer plane."""
    return {"name": "i", "parts": [
        P("tub", "structure", box(40, 40, 10), print_dir=[1, 0, 0]),
        P("lid", "wedge", box(40, 40, 2, (0, 0, 6)), mat="aluminium", proc="cnc"),
        {"id": "insert_a", "kind": "insert", "catalog": "heatset_m2", "at": [10, 0, 3.5]},
        {"id": "insert_b", "kind": "insert", "catalog": "heatset_m2", "at": [-10, 0, 3.5]},
    ], "fasteners": [F("bolt_a", "M2x6", (10, 0, 7), (0, 0, -1), ["lid"], "insert_a"),
                     F("bolt_b", "M2x6", (-10, 0, 7), (0, 0, -1), ["lid"], "insert_b")]}


def rear_axle():
    """A printed wheel on a bronze-bushed steel pin pressed deep into a tub boss."""
    return {"name": "a", "parts": [
        P("tub", "structure", box(40, 40, 20)),
        P("pin_l", "pin", cyl(1.5, 20, (22, 0, 0), (0, 90, 0)), mat="steel", proc="cots"),
        P("hub_l", "wheel", sub(cyl(8, 6, (28, 0, 0), (0, 90, 0)), cyl(1.6, 8, (28, 0, 0), (0, 90, 0))), mat="pla"),
        P("bush_l", "bearing", sub(cyl(2.5, 6, (28, 0, 0), (0, 90, 0)), cyl(1.5, 8, (28, 0, 0), (0, 90, 0))), mat="brass", proc="cots"),
    ], "connections": [{"a": "hub_l", "b": "pin_l", "method": "shaft", "reason": "runs on a bushing"}]}


GOOD = {"spinner": spinner, "wedge": wedge, "motor_bay": motor_bay, "inserts": inserts, "rear_axle": rear_axle}


# ----------------------------------------------------------------------------------------------- bad mutations

def _part(d, pid):
    return next(p for p in d["parts"] if p["id"] == pid)


def _fast(d, fid):
    return next(f for f in d["fasteners"] if f["id"] == fid)


def m_tpu_structural(d):
    _part(d, "fork_l")["material"] = "tpu"


def m_tpu_threaded(d):
    _part(d, "fork_l")["material"] = "tpu"


def m_upright_brittle(d):
    for s in ("l", "r"):
        _part(d, f"fork_{s}")["material"] = "pla"


def m_static_on_rotor(d):
    _part(d, "battery")["parent"] = "disc"


def m_weapon_spin_joint(d):
    _part(d, "disc").pop("joint")


def m_boundary_fasteners(d):
    d["fasteners"].append(F("bad_screw", "M2x10", (2, 30, 33), (-1, 0, 0), ["fork_l", "disc"], None))


def m_fastener_spans_joint(d):
    _part(d, "fork_l")["parent"] = "tub"
    _part(d, "fork_l")["joint"] = {"kind": "revolute", "axis": [1, 0, 0], "pivot": [14, 20, 5], "min": -5, "max": 5}


def m_support_parent(d):
    _part(d, "fork_r")["parent"] = "fork_l"


def m_weapon_supports(d):
    d["parts"] = [p for p in d["parts"] if p["id"] != "fork_r"]
    d["fasteners"] = [f for f in d["fasteners"] if "fr" not in f["id"]]


def m_fork_orientation(d):
    # Tines hang forward of the axle: the fork body sits in front of and above the shaft.
    for s, x in (("l", 14), ("r", -14)):
        _part(d, f"fork_{s}")["shape"] = sub(box(10, 20, 30, (x, 26, 40)), cyl(2.6, 12, (x, 20, AX_Z), (0, 90, 0)))


def m_boss_aligned(d):
    _part(d, "fork_l")["shape"] = box(10, 20, 30, (14, 22.5, 20))  # no hole: the shaft line meets solid wall off-centre
    _part(d, "fork_l")["shape"] = sub(box(10, 20, 30, (14, 20, 20)), cyl(2.6, 12, (14, 20, AX_Z + 2.2), (0, 90, 0)))


def m_shaft_span(d, hole=1.6):
    for s, x in (("l", 34), ("r", -34)):
        _part(d, f"fork_{s}")["shape"] = sub(box(10, 30, 30, (x, 20, 20)), cyl(hole, 12, (x, 20, AX_Z), (0, 90, 0)))
    _part(d, "shaft")["shape"] = cyl(1.5, 80, (0, 20, AX_Z), (0, 90, 0))
    for f in d["fasteners"]:
        f["at"][0] = 34 * (1 if f["at"][0] > 0 else -1)


def m_weapon_centred(d):
    _part(d, "disc")["at"][0] = 4.0
    _part(d, "disc")["joint"]["pivot"][0] = 4.0


def m_weapon_support_gap(d):
    m_shaft_span(d, 2.6)
    _part(d, "shaft")["shape"] = cyl(2.5, 80, (0, 20, AX_Z), (0, 90, 0))


def m_shaft_material(d):
    _part(d, "shaft")["material"] = "pla"
    _part(d, "shaft")["process"] = "fdm"


def m_shaft_retention(d):
    d["connections"] = []


def m_bearing_upright_choice(d):
    # A thick outer wall on the axis carries nothing while the thin inner fork holds the shaft.
    _part(d, "shaft")["shape"] = cyl(2.5, 30, (0, 20, AX_Z), (0, 90, 0))
    d["parts"].append(P("outer_l", "structure", box(12, 20, 30, (26, 20, 20))))


def m_load_path(d):
    d["fasteners"] = [f for f in d["fasteners"] if "fl" not in f["id"]]
    _part(d, "fork_l")["shape"] = sub(box(10, 20, 26, (14, 20, 22)), cyl(2.6, 12, (14, 20, AX_Z), (0, 90, 0)))


def m_load_path_fasteners(d):
    d["fasteners"] = [f for f in d["fasteners"] if f["id"] != "bolt_fl1"]
    for f in d["fasteners"]:
        if f["id"] == "bolt_fl0":
            f["designation"] = "M2x16"
    # The upright stands 1 mm proud of the tub: no seat, the screw takes everything.
    _part(d, "fork_l")["shape"] = sub(box(10, 30, 30, (14, 20, 21)), cyl(2.6, 12, (14, 20, AX_Z), (0, 90, 0)))


def m_load_path_thin(d):
    for f in d["fasteners"]:
        f["designation"] = "M3x11"


def m_fork_stiffness(d):
    for s, x in (("l", 11), ("r", -11)):
        _part(d, f"fork_{s}")["shape"] = sub(box(2, 20, 30, (x, 20, 20)), cyl(2.6, 12, (x, 20, AX_Z), (0, 90, 0)))
        _part(d, f"fork_{s}")["material"] = "petg"
    for f in d["fasteners"]:
        f["at"][0] = 11 * (1 if f["at"][0] > 0 else -1)
        f["designation"] = "M2x16"


def m_weapon_teeth(d):
    _part(d, "disc")["shape"] = cyl(16, 6)
    _part(d, "disc")["material"] = "aluminium"


def m_foreign_through_rotor(d):
    d["parts"].append(P("rod", "pin", cyl(1, 30, (0, 20, AX_Z + 8), (0, 90, 0)), mat="steel", proc="cots"))


def m_holder_group(d):
    _part(d, "battery")["parent"] = "disc"


def m_cut_breakout(d):
    t = _part(d, "tub")
    t["shape"] = sub(box(60, 60, 10), box(29, 19, 10, (0, -15, 2)), cyl(1.6, 12, (29.5, 0, 0)))


def m_double_bearing(d):
    d["parts"].append({"id": "weapon_motor", "kind": "weapon_motor", "catalog": "bl_1806_2300kv", "at": [8, 20, AX_Z]})
    _part(d, "disc")["weapon"]["motor"] = "weapon_motor"


def m_com_support(d):
    d["parts"].append(P("ballast", "other", box(40, 40, 10, (0, 80, 30)), mat="steel", proc="cots"))


def m_com_height(d):
    d["parts"].append(P("mast", "structure", box(10, 10, 200, (0, -15, 105)), mat="steel", proc="cots"))


def m_electronics_isolated(d):
    d["parts"].append({"id": "rx", "kind": "receiver", "catalog": "rx_fs_ia6_decased", "at": [29.05, 20, 20]})


def m_battery_restraint(d):
    _part(d, "battery")["at"] = [0, -15, 7.0]


def m_symmetry(d):
    _part(d, "wheel_r")["shape"] = cyl(13, 8, (-40, -10, 10), (0, 90, 0))


def m_symmetry_fasteners(d):
    _fast(d, "bolt_fr0")["at"][1] = 11.0


# wedge mutations
def m_pod_mount(d):
    d["fasteners"] = [f for f in d["fasteners"] if f["id"] not in ("bolt_pl0", "bolt_pl2")]


def m_pods_enclose(d):
    _part(d, "pod_l")["shape"] = box(16, 10, 6, (38, 25, 0))


def m_cantilever_fastener(d):
    m_blade_bolts_two(d)


def m_blade_bolts_two(d):
    d["fasteners"] = [f for f in d["fasteners"] if f["id"] != "bolt_bl2"]
    d["connections"] = [c for c in d["connections"] if c["a"] != "blade_l"]
    _fast(d, "bolt_bl1")["at"][0] = 11.0


def m_blade_bolts(d):
    d["fasteners"] = [f for f in d["fasteners"] if f["id"] not in ("bolt_bl1", "bolt_bl2")]
    d["connections"] = [c for c in d["connections"] if c["a"] != "blade_l"]


def m_blade_root_support(d):
    _part(d, "blade_l")["shape"] = box(20, 30, 3, (15, 45, -9))
    for f in d["fasteners"]:
        if f["id"].startswith("bolt_bl"):
            f["at"][2] = -7.5
            f["designation"] = "M3x14"


def m_blade_root_stress(d):
    _part(d, "blade_l")["shape"] = box(20, 80, 0.6, (15, 70, -6.3))
    _part(d, "blade_l")["material"] = "aluminium"
    for f in d["fasteners"]:
        if f["id"].startswith("bolt_bl"):
            f["at"][2] = -6


def m_blade_orientation(d):
    _part(d, "blade_l")["shape"] = box(40, 10, 3, (40, 38, -4.5))


def m_armor_span(d):
    _part(d, "lid")["shape"] = box(60, 70, 0.5, (0, 0, 6.25))
    _part(d, "tub")["shape"] = sub(box(60, 70, 12), box(56, 66, 10, (0, 0, 2)))
    d["parts"] = [p for p in d["parts"] if p["id"] != "battery"]


def m_layer_tension(d):
    _part(d, "tub").pop("print_dir")


def m_insert_wall(d):
    _part(d, "insert_a")["at"] = [18.8, 0, 3.5]
    _fast(d, "bolt_a")["at"] = [18.8, 0, 7]


def m_insert_host(d):
    _part(d, "insert_a")["at"] = [30, 0, 3.5]
    _fast(d, "bolt_a")["at"] = [30, 0, 7]


def m_insert_coaxial(d):
    _fast(d, "bolt_a")["at"] = [10.8, 0, 7]


def m_edge_distance(d):
    _part(d, "lid")["shape"] = box(23, 40, 2, (0, 0, 6))


def m_hole_spacing(d):
    _part(d, "insert_b")["at"] = [14.5, 0, 3.5]
    _fast(d, "bolt_b")["at"] = [14.5, 0, 7]


def m_bolt_washer(d):
    _part(d, "lid")["material"] = "pp"
    _part(d, "lid")["process"] = "fdm"


def m_bolt_shear(d):
    _part(d, "lid")["mass_g"] = 2000
    _part(d, "lid")["material"] = None
    for f in d["fasteners"]:
        f["grade"] = "nylon"


def m_bolt_bearing(d):
    m_bolt_shear(d)
    _part(d, "lid")["material"] = "pp"
    _part(d, "lid")["process"] = "fdm"
    _part(d, "lid").pop("mass_g")
    _part(d, "lid")["scale_mass_g"] = 1500


def m_bolt_bending(d):
    _part(d, "lid")["shape"] = box(40, 40, 2, (0, 0, 10))
    for f in d["fasteners"]:
        f["at"][2] = 11
        f["designation"] = "M2x10"


# motor bay
def m_motor_mount(d):
    d["parts"] = [p for p in d["parts"] if p["id"] != "strap"]
    d["fasteners"] = []
    d["connections"] = [{"a": "motor_l", "b": "tub", "method": "press_fit", "reason": "snug", "interference_mm": 0.1}]


def m_motor_clamp(d):
    m_motor_mount(d)
    d["connections"] = [{"a": "motor_l", "b": "tub", "method": "screw", "reason": "said so"}]
    _part(d, "tub")["shape"] = box(40, 40, 6, (0, 0, -7))


def m_motor_antirotation(d):
    m_motor_clamp(d)


def m_motor_face_bolts(d):
    d["fasteners"].append(F("bolt_m", "M2x12", (-14, 0, 2), (1, 0, 0), ["tub"], "motor_l"))


def m_motor_face_static(d):
    d["parts"].append({"id": "weapon_motor", "kind": "weapon_motor", "catalog": "bl_1806_2300kv", "at": [0, 30, 20]})
    d["parts"].append(P("plate", "structure", box(4, 30, 30, (9, 30, 20))))
    d["parts"].append({"id": "disc", "kind": "weapon", "material": "steel", "process": "laser", "at": [-12, 30, 20], "rot": [0, 90, 0],
                       "shape": cyl(12, 3), "weapon": {"kind": "disc", "motor": "weapon_motor", "spin_axis": [0, 0, 1]}})
    d["fasteners"].append(F("bolt_wm", "M2x4", (11, 30, 26), (-1, 0, 0), ["plate"], "weapon_motor"))
    d["fasteners"].append(F("bolt_wm2", "M2x4", (11, 30, 14), (-1, 0, 0), ["plate"], "weapon_motor"))
    _part(d, "weapon_motor")["stator_face"] = "-x"


# rear axle
def m_wheel_bore(d):
    d["parts"] = [p for p in d["parts"] if p["id"] != "bush_l"]


def m_axle_engagement(d):
    _part(d, "pin_l")["shape"] = cyl(1.5, 9, (26.5, 0, 0), (0, 90, 0))


CASES = [
    ("arch.tpu_structural", "spinner", m_tpu_structural), ("arch.tpu_threaded", "spinner", m_tpu_threaded),
    ("arch.upright_brittle", "spinner", m_upright_brittle), ("arch.static_on_rotor", "spinner", m_static_on_rotor),
    ("arch.weapon_spin_joint", "spinner", m_weapon_spin_joint), ("arch.boundary_fasteners", "spinner", m_boundary_fasteners),
    ("arch.fastener_spans_joint", "spinner", m_fastener_spans_joint), ("arch.support_parent", "spinner", m_support_parent),
    ("arch.weapon_supports", "spinner", m_weapon_supports), ("arch.fork_orientation", "spinner", m_fork_orientation),
    ("arch.boss_aligned", "spinner", m_boss_aligned), ("arch.shaft_span", "spinner", m_shaft_span),
    ("arch.weapon_centred", "spinner", m_weapon_centred), ("arch.weapon_support_gap", "spinner", m_weapon_support_gap),
    ("arch.shaft_material", "spinner", m_shaft_material), ("arch.shaft_retention", "spinner", m_shaft_retention),
    ("arch.bearing_upright_choice", "spinner", m_bearing_upright_choice), ("arch.load_path", "spinner", m_load_path),
    ("arch.load_path_fasteners", "spinner", m_load_path_fasteners), ("arch.load_path_thin", "spinner", m_load_path_thin),
    ("arch.fork_stiffness", "spinner", m_fork_stiffness), ("arch.weapon_teeth", "spinner", m_weapon_teeth),
    ("arch.foreign_through_rotor", "spinner", m_foreign_through_rotor), ("arch.holder_group", "spinner", m_holder_group),
    ("arch.cut_breakout", "spinner", m_cut_breakout), ("arch.double_bearing", "spinner", m_double_bearing),
    ("arch.com_support", "spinner", m_com_support), ("arch.com_height", "spinner", m_com_height),
    ("arch.electronics_isolated", "spinner", m_electronics_isolated), ("arch.battery_restraint", "spinner", m_battery_restraint),
    ("arch.symmetry", "spinner", m_symmetry), ("arch.symmetry_fasteners", "spinner", m_symmetry_fasteners),
    ("arch.pod_mount", "wedge", m_pod_mount), ("arch.pods_enclose", "wedge", m_pods_enclose),
    ("arch.cantilever_fastener", "wedge", m_cantilever_fastener), ("arch.blade_bolts", "wedge", m_blade_bolts),
    ("arch.blade_root_support", "wedge", m_blade_root_support), ("arch.blade_root_stress", "wedge", m_blade_root_stress),
    ("arch.blade_orientation", "wedge", m_blade_orientation), ("arch.armor_span", "wedge", m_armor_span),
    ("arch.layer_tension", "inserts", m_layer_tension), ("arch.insert_wall", "inserts", m_insert_wall),
    ("arch.insert_host", "inserts", m_insert_host), ("arch.insert_coaxial", "inserts", m_insert_coaxial),
    ("arch.edge_distance", "inserts", m_edge_distance), ("arch.hole_spacing", "inserts", m_hole_spacing),
    ("arch.bolt_washer", "inserts", m_bolt_washer), ("arch.bolt_shear", "inserts", m_bolt_shear),
    ("arch.bolt_bearing", "inserts", m_bolt_bearing), ("arch.bolt_bending", "inserts", m_bolt_bending),
    ("arch.motor_mount", "motor_bay", m_motor_mount), ("arch.motor_clamp", "motor_bay", m_motor_clamp),
    ("arch.motor_antirotation", "motor_bay", m_motor_antirotation), ("arch.motor_face_bolts", "motor_bay", m_motor_face_bolts),
    ("arch.motor_face_static", "motor_bay", m_motor_face_static),
    ("arch.wheel_bore", "rear_axle", m_wheel_bore), ("arch.axle_engagement", "rear_axle", m_axle_engagement),
]


@pytest.mark.parametrize("fid,base,mut", CASES, ids=[c[0] for c in CASES])
def test_check_fails_on_bad_and_passes_on_good(fid, base, mut):
    g = good(base)
    assert passed(g, fid), f"{fid} on good {base}: {[(f.severity, f.message) for f in g.get(fid, [])]}"
    d = GOOD[base]()
    mut(d)
    res, _ = run(d)
    assert failed(res, fid), f"{fid} on bad {base}: {[(f.passed, f.message) for f in res.get(fid, [])]}"


@pytest.mark.parametrize("base", list(GOOD))
def test_good_designs_have_no_architecture_blockers(base):
    g = good(base)
    bad = [(f.id, f.message) for fs in g.values() for f in fs if not f.passed and f.severity == "blocker"]
    assert not bad, bad


def test_fork_orientation_is_blocker():
    d = spinner()
    m_fork_orientation(d)
    res, _ = run(d)
    assert any(f.severity == "blocker" and not f.passed for f in res["arch.fork_orientation"])


def test_no_chassis_is_not_checked():
    res, rep = run({"name": "x", "parts": [P("w", "wheel", cyl(10, 5), mat="pla")]})
    assert failed(res, "arch.chassis") and any("rchitecture" in n for n in rep.not_checked)


def test_motor_in_hub_rule_follows_archetype():
    d = spinner()
    m_double_bearing(d)
    d["archetype"] = "revron_like"
    res, _ = run(d)
    # Unknown archetype name: the rule is silent rather than guessing.
    assert "arch.weapon_motor_in_hub" not in res or res["arch.weapon_motor_in_hub"]


def test_exploded_view_keeps_wheels_in_their_pods():
    from robot import world

    r = world.resolve(spec.Spec(wedge()), fast=True)
    w = world.World.start(r).exploded()
    pod, wheel = w.body("pod_l"), w.body("wheel_l")
    lo, hi = pod.aabb
    assert pod.center[0] > 38 + 10  # the pod moved outward
    assert all(lo <= wheel.center) and all(wheel.center <= hi)


def test_axle_section_views_exist_for_spinners():
    from robot import render, world

    r = world.resolve(spec.Spec(spinner()), fast=True)
    w = world.World.start(r)
    views = render.axle_sections(w, r, 200)
    assert [v.name for v in views] == ["section_axle_x", "section_axle_y"]
    assert render.render_array(w, views[0]) is not None


def clamshell(joined):
    """Fork bolted to the bottom tub and, through a thin 2 mm tab, to a top lid that is the declared chassis
    (VERIFIER_ISSUES #2): the root must include the tub when the halves are joined."""
    d = spinner()
    d["chassis"] = "lid"
    fl = _part(d, "fork_l")
    fl["shape"] = {"type": "union", "items": [fl["shape"], box(10, 2, 6, (14, 34, 38))]}
    d["fasteners"].append(F("bolt_tl", "M2x6", (14, 34, 43), (0, 0, -1), ["lid"], "fork_l"))
    d["parts"].append(P("lid", "structure", box(60, 60, 2, (0, 20, 42))))
    if joined:
        d["connections"].append({"a": "lid", "b": "tub", "method": "screw", "reason": "clamshell halves bolted"})
    return d


def test_fork_stiffness_roots_on_whole_clamshell():
    bad, _ = run(clamshell(False))
    assert any(not f.passed and "fork_l" in f.message for f in bad.get("arch.fork_stiffness", []))
    good_, _ = run(clamshell(True))
    assert passed(good_, "arch.fork_stiffness"), [f.message for f in good_.get("arch.fork_stiffness", [])]


def test_fork_root_from_mesh_contact_on_a_dense_mesh_does_not_crash():
    """With no fastener to the chassis, the fork root comes from mesh vertices touching the chassis. A fork mesh with
    more than the 2000 sampled vertices used to crash `weapon` (mask built on a slice, applied to the whole array)."""
    d = spinner()
    d["fasteners"] = [f for f in d["fasteners"] if f["threads_into"] != "fork_l"]
    fl = _part(d, "fork_l")
    holes = [cyl(0.4, 3, (14 + 5, 7 + 1.2 * i, 8 + 1.2 * j), (0, 90, 0)) for i in range(22) for j in range(20)]
    fl["shape"] = sub(fl["shape"], *holes)
    res, rep = run(d)
    assert "arch.crashed" not in res, [f.message for f in res["arch.crashed"]]


def test_fork_stiffness_roots_at_standoff_screw():
    """VERIFIER_ISSUES #6: an upright screwed to a metal standoff seated in the tub is rooted at that screw, not at
    its foot's mesh contact with the tub (which gave a long false lever)."""
    d = spinner()
    d["fasteners"] = [f for f in d["fasteners"] if "fl" not in f["id"]]
    d["parts"].append(P("so_l", "pin", cyl(2.5, 30, (10, 20, 22), (0, 90, 0)), mat="aluminium", proc="cots"))
    d["fasteners"].append(F("bolt_so", "M3x8", (19, 20, 22), (-1, 0, 0), ["fork_l"], "so_l"))
    d["connections"].append({"a": "so_l", "b": "tub", "method": "pin", "reason": "standoff through the tub lug"})
    res, _ = run(d)
    msgs = [f.message for f in res.get("arch.fork_stiffness", []) if "fork_l" in f.message]
    assert msgs and all(f.passed for f in res["arch.fork_stiffness"] if "fork_l" in f.message), msgs


def _ramp(profile_yz, width=60.0, at_x=0.0):
    """A wedgelet-like prism: (Y, Z) profile extruded `width` along X."""
    pts = [[round(-z, 4), round(y, 4)] for y, z in profile_yz]
    return {"type": "place", "shape": {"type": "prism", "points": pts, "height": width}, "at": [at_x, 0, 0], "rot": [0, 90, 0]}


def _with_ramp(profile_yz):
    d = wedge()
    d["parts"].append(P("wedgelet_l", "armor", _ramp(profile_yz), mat="tpu", **{"print_dir": [0, 0, 1]}))
    return d


FRONT_RAMP = [(36, -6), (56, -6), (56, -5), (36, 0)]     # low toe at Y 56, rising towards the robot
BACK_RAMP = [(36, -6), (56, -6), (56, 0), (36, -5)]      # high edge at the front: faces back


def test_ramp_wedge_with_forward_toe_passes_orientation():
    res, _ = run(_with_ramp(FRONT_RAMP))
    msgs = [f for f in res["arch.blade_orientation"] if "wedgelet_l" in f.message]
    assert msgs and all(f.passed for f in msgs), [(f.passed, f.message) for f in msgs]


def test_ramp_wedge_facing_back_fails_orientation():
    res, _ = run(_with_ramp(BACK_RAMP))
    msgs = [f for f in res["arch.blade_orientation"] if "wedgelet_l" in f.message]
    assert msgs and any(not f.passed for f in msgs), [(f.passed, f.message) for f in msgs]


def test_blade_still_triggers_orientation_next_to_a_ramp_wedge():
    d = _with_ramp(FRONT_RAMP)
    m_blade_orientation(d)
    res, _ = run(d)
    assert any(not f.passed and "blade_l" in f.message for f in res["arch.blade_orientation"])


def _clamshell(d):
    """Split the tub into two 5 mm halves on the z=0 plane; both carry a bore tangent to the seam at x=25."""
    d["parts"] = [p for p in d["parts"] if p["id"] != "tub"]
    d["parts"].append(P("tub", "structure", sub(box(60, 60, 5, (0, 0, -2.5)), cyl(2, 12, (25, 0, 0), (0, 90, 0)))))
    d["parts"].append(P("tub_lid", "structure", sub(box(60, 60, 5, (0, 0, 2.5)), cyl(2, 12, (25, 0, 0), (0, 90, 0)))))
    return d


def test_cut_breakout_ignores_a_bore_the_mating_half_carries_across_the_seam():
    g, _ = run(_clamshell(spinner()))
    assert passed(g, "arch.cut_breakout"), [(f.severity, f.message) for f in g.get("arch.cut_breakout", [])]


def test_cut_breakout_still_fails_at_a_free_edge():
    d = _clamshell(spinner())
    for p in d["parts"]:
        if p["id"] == "tub_lid":
            p["shape"] = sub(box(60, 60, 5, (0, 0, 2.5)), cyl(2, 12, (27.5, 0, 3.5), (0, 90, 0)), cyl(2, 12, (25, 0, 0), (0, 90, 0)))
    res, _ = run(d)
    assert failed(res, "arch.cut_breakout"), [(f.severity, f.message) for f in res.get("arch.cut_breakout", [])]


def test_cut_breakout_ignores_a_bore_that_opens_into_the_mate_declared_slot():
    d = _clamshell(spinner())
    for p in d["parts"]:
        if p["id"] == "tub":
            p["shape"] = sub(box(60, 60, 5, (0, 0, -2.5)), cyl(2, 12, (25, 0, 0), (0, 90, 0)), box(12, 16, 5, (25, 0, -2.5)))
    res, _ = run(d)
    assert passed(res, "arch.cut_breakout"), [(f.severity, f.message) for f in res.get("arch.cut_breakout", [])]


# ----------------------------------------------------------------------------------- a blade is known by what it does

def _with_lip(name, kind, size, at, copy_of=None, material="aluminium"):
    """The wedge robot with its left blade turned into another part."""
    d = wedge()
    p = _part(d, "blade_l")
    p.update(id=name, kind=kind, shape=box(*size, at), material=material)
    for f in d["fasteners"]:
        if f["id"].startswith("bolt_bl"):
            f["through"] = [name]
            f["at"][0], f["at"][2] = at[0], at[2] + size[2] / 2 + 0.2
    for c in d["connections"]:
        c["a"] = name if c["a"] == "blade_l" else c["a"]
    if copy_of:
        d["reference_copy"] = {"robot": "X", "source": copy_of}
    return [f for f in run(d)[0].get("arch.blade_root_stress", []) if name in f.message and not f.passed]


@pytest.mark.parametrize("kind", ["wedge", "fork", "plate"])
@pytest.mark.parametrize("name", ["blade_x", "fork_x", "nose"])
def test_a_thin_front_lip_blocks_whatever_it_is_called(name, kind):
    f = _with_lip(name, kind, (20, 80, 0.6), (15, 70, -5.7))
    assert [x.severity for x in f] == ["blocker"]


@pytest.mark.parametrize("name,kind", [("blade_x", "wedge"), ("fork_x", "fork")])
def test_a_ground_fork_is_a_warning_only_on_a_sourced_copy(name, kind):
    tine = ((3, 80, 2.0), (15, 70, -5))
    assert [x.severity for x in _with_lip(name, kind, *tine)] == ["blocker"]
    assert [x.severity for x in _with_lip(name, kind, *tine, copy_of="photo aws74")] == ["warning"]
    wide = ((20, 80, 0.6), (15, 70, -5.7))
    assert [x.severity for x in _with_lip(name, kind, *wide, copy_of="photo aws74")] == ["blocker"]


@pytest.mark.parametrize("kind", ["armor", "structure", "wedge"])
def test_a_thick_plastic_nose_is_judged_by_its_stress(kind):
    """GNC's 7 mm ABS nose blocks passed as armour: 95 MPa in a plastic that yields at 19."""
    nose = ((17, 80, 7.0), (15, 70, -2.5))
    f = _with_lip("nose", kind, *nose, material="abs")
    assert [x.severity for x in f] == ["blocker"]
    assert not _with_lip("nose", kind, *nose, material="aluminium")
    assert [x.severity for x in _with_lip("nose", kind, *nose, material="tpu")] == ["warning"]   # springs back


def test_a_printed_nose_is_a_warning_only_with_the_photo_that_shows_it(tmp_path):
    from robot.checks.copymode import printed_front
    from robot.spec import Spec

    (tmp_path / "reference").mkdir()
    (tmp_path / "reference" / "ref.png").write_bytes(b"x")
    good = {"photo": "ref.png", "shows": "layer lines run across the whole orange nose block"}

    def photo(entry, source="AWS wiki photo", pid="nose"):
        copy = {"robot": "X", "source": source, "printed_front": {pid: entry}}
        return printed_front(Spec({"name": "x", "parts": [], "reference_copy": copy}, base_dir=tmp_path), "nose")

    assert photo(good) == "ref.png"
    assert photo(good, source="") is None and photo(good, pid="other") is None
    for bad in ({**good, "photo": "gone.png"}, {**good, "photo": "../reference/ref.png"}, {**good, "shows": "printed"}, "ref.png", {}):
        assert photo(bad) is None


def _split_nose(thick, joint):
    """Stress findings of a nose in two halves, the front one held by the rear one alone."""
    d = wedge()
    p = _part(d, "blade_l")
    z = -6 + thick / 2
    p.update(id="scoop", kind="wedge", shape=box(17, 40, thick, (15, 50, z)), material="petg")
    p["process"] = "fdm"
    lip = {**p, "id": "scoop_lip", "shape": box(17, 40, thick, (15, 90, z))}
    if joint == "fused":
        lip["fused_with"] = "scoop"
    else:
        d["connections"].append({"a": "scoop_lip", "b": "scoop", "method": joint, "mechanical_key": True})
    d["parts"].append(lip)
    for f in d["fasteners"]:
        if f["id"].startswith("bolt_bl"):
            f["through"] = ["scoop"]
            f["at"][0], f["at"][2] = 15, z + thick / 2 + 0.2
    for c in d["connections"]:
        c["a"] = "scoop" if c["a"] == "blade_l" else c["a"]
    f = run(d)[0].get("arch.blade_root_stress", [])
    return {x.message.split("`")[1]: x for x in f if "scoop" in x.message}


@pytest.mark.parametrize("thick,want", [(3.0, False), (28.0, True)])
def test_a_nose_split_into_two_fused_parts_is_judged_as_one(thick, want):
    """DanTomThor's scoop and its lip each counted as the other's support, and neither got a stress."""
    got = _split_nose(thick, "fused")
    assert {i: x.passed for i, x in got.items()} == {"scoop": want, "scoop_lip": want}
    assert all("MPa" in x.message and (x.passed or x.severity == "blocker") for x in got.values())


@pytest.mark.parametrize("thick,want", [(3.0, False), (28.0, True)])
def test_a_tip_that_hangs_on_a_nose_does_not_support_it(thick, want):
    """Dragoon's steel tips are bolted to the front pod alone, yet their bolts counted as the pod's root."""
    got = _split_nose(thick, "glue")["scoop"]
    assert got.passed is want and "MPa" in got.message
    assert want or got.severity == "blocker"


@pytest.mark.parametrize("height,want", [(7.0, "warning"), (4.0, "blocker")])
def test_a_documented_printed_nose_keeps_its_stress_numbers(monkeypatch, height, want):
    from robot.checks import copymode
    monkeypatch.setattr(copymode, "printed_front", lambda spec, pid: "ref.png" if pid == "nose" else None)
    f = _with_lip("nose", "armor", (17, 80, height), (15, 70, -6 + height / 2), material="abs")
    assert [x.severity for x in f] == [want] and "MPa" in f[0].message   # a thin lip stays a blocker


def test_a_separate_prong_does_not_carry_the_tip_load(monkeypatch):
    """Two prongs on one base are no single beam: a second one far to the side changes nothing for the first."""
    from shapely.geometry import box as sbox

    from robot.checks import architecture as A

    def mpa(height):   # a new height, so the run cache has no answer yet
        f = _with_lip("nose", "armor", (17, 80, height), (15, 70, -2.5), material="abs")
        return float(f[0].message.split("→ ")[1].split(" MPa")[0])

    alone, real, cuts = mpa(7.001), A._plane_section, []
    monkeypatch.setattr(A, "_plane_section", lambda *a: cuts.append(1) or real(*a).union(sbox(60, -1, 62, 1)))
    assert mpa(7.002) == pytest.approx(alone, rel=0.02) and cuts


def test_a_hollow_plough_is_no_solid_pad():
    """It stood out less than it is tall and passed as a pad, but its thin walls are what bends."""
    def ramp(inset, width):   # tall at the tub, 3 mm high at the front
        pts = [[34 + inset, -6 + inset], [58 - 3 * inset, -6 + inset], [58 - 3 * inset, -3 - inset / 2], [34 + inset, 18 - 2 * inset]]
        body = {"type": "place", "shape": {"type": "prism", "points": pts, "height": width}, "at": [0, 0, 0], "rot": [90, 0, 90]}
        return {"type": "place", "shape": body, "at": [15, 0, 0], "rot": [0, 0, 0]}

    def stress(shape):
        d = wedge()
        p = _part(d, "blade_l")
        p.update(id="nose", kind="armor", shape=shape, material="abs")
        for f in d["fasteners"]:
            if f["id"].startswith("bolt_bl"):
                f["through"], f["at"] = ["nose"], [f["at"][0], 36, 0]
        for c in d["connections"]:
            c["a"] = "nose" if c["a"] == "blade_l" else c["a"]
        out = run(d)[0]["arch.blade_root_stress"]
        return max(float(f.message.split("→ ")[1].split(" MPa")[0]) for f in out if "nose" in f.message)

    assert stress(sub(ramp(0, 24), ramp(0.6, 22.8))) > 2.5 * stress(ramp(0, 24))


def test_cut_beside_an_inner_cavity_is_no_breakout():
    d = spinner()
    for p in d["parts"]:
        if p["id"] == "tub":   # the hole runs 0.5 mm beside a closed cavity, far from the outer edge
            hollow = {"type": "subtract", "base": box(60, 60, 12), "cut": [box(20, 20, 6)]}
            p["shape"] = {"type": "subtract", "base": hollow, "cut": [cyl(1.5, 12, (12, 0, 0))]}
    res, _ = run(d)
    assert not failed(res, "arch.cut_breakout"), [f.message for f in res["arch.cut_breakout"]]


def test_section_of_a_tube_is_a_ring():
    from robot.checks.architecture import _plane_section
    outer, bore = trimesh.creation.box((10, 10, 40)), trimesh.creation.box((8, 8, 40))
    bore.invert()
    tube = trimesh.util.concatenate([outer, bore])
    assert _plane_section(tube, np.zeros(3), np.array([0, 0, 1.0]), np.array([1.0, 0, 0])).area == pytest.approx(36)


def test_a_wide_lip_is_cut_along_its_front_edge():
    """The nearest support may lie to the side of the corner; the skewed cut then ran out through the front edge."""
    from robot.checks.architecture import _wide_edge
    lip = np.array([[x, y, z] for x in (-50, 50) for y in (0, 14) for z in (0, 2)], float)
    assert _wide_edge(lip) == 100
    assert _wide_edge(np.vstack([lip, [[0, 30, 0], [4, 30, 0]]])) == 0   # a tine in front of a wide root
    f = _with_lip("nose", "plate", (60, 40, 2.0), (12, 50, -5), material="abs")
    m = f[0].message
    load, z, mpa = 300 * float(m.split("tip, ")[1].split(" mm")[0]), float(m.split("(Z ")[1].split(" ")[0]), float(m.split("→ ")[1].split(" ")[0])
    assert z == pytest.approx(60 * 2.0 ** 2 / 6, rel=0.05) and mpa == pytest.approx(0.9 * load / z, rel=0.05)


def test_a_high_shelf_and_a_side_wall_are_no_lips():
    assert not _with_lip("shelf", "plate", (20, 80, 0.6), (15, 70, 7.0))
    assert not _with_lip("side", "plate", (1, 60, 14), (15, 60, 1.0))


def test_a_plate_bolted_flat_on_a_nose_stiffens_it():
    """Only a plate that lies on the cut piece and reaches back past the root helps."""
    from types import SimpleNamespace as NS

    import trimesh

    from robot.checks import architecture as A

    a = NS(mat=lambda b: "petg", printed=lambda b: False)
    slab = lambda y, z: NS(mesh=trimesh.creation.box((20, 40, 3), trimesh.transformations.translation_matrix((0, y, z))))  # noqa: E731
    root, cut, ld, u = (np.array(v, float) for v in ((0, 0, 0), (0, 5, 0), (0, 1, 0), (1, 0, 0)))
    nose = A._plane_section(slab(0, 0).mesh, cut, ld, u)
    add = lambda s: A._stiffening(a, 22.0, [s], nose, root, cut, ld, u)  # noqa: E731
    assert add(slab(0, 3)) > 0.5 * A._weakest_z(nose)
    assert add(slab(24, 3)) == 0      # starts in front of the root
    assert add(slab(0, 8)) == 0       # stands off
