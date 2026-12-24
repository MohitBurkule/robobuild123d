"""realworld group: wire.outside and the real-build gap checks (robot/checks/realworld.py)."""
from robot import spec
from robot.checks import Options, verify


def box(x, y, z):
    return {"type": "box", "size": [x, y, z]}


def tub():
    return {"id": "tub", "kind": "structure", "shape": box(80, 80, 20), "at": [0, 0, 10], "material": "pla", "process": "fdm"}


def esc(at=(0, 0, 10), **kw):
    return {"id": "esc", "kind": "esc", "shape": box(10, 10, 4), "at": list(at), "material": "pla", "process": "cots",
            "ports": {"p": [0, 0, 0]}, **kw}


def bat(at=(20, 0, 10), **kw):
    return {"id": "bat", "kind": "battery", "shape": box(20, 10, 6), "at": list(at), "material": "pla", "process": "cots",
            "ports": {"p": [0, 0, 0]}, **kw}


def run(parts, wires=(), fasteners=()):
    d = {"name": "r", "parts": parts, "wires": list(wires), "fasteners": list(fasteners)}
    rep = verify(spec.Spec(d), Options(fast=True, only=["realworld"]))
    assert not [f for f in rep.findings if f.id == "realworld.crashed"], [str(f) for f in rep.findings if f.id == "realworld.crashed"]
    return rep


def ids(rep, fid):
    return [f for f in rep.findings if f.id == fid and not f.passed]


W = {"id": "w1", "from": "esc.p", "to": "bat.p", "kind": "signal", "awg": 30}


def test_wire_inside_passes():
    rep = run([tub(), esc(), bat()], [W])
    assert not ids(rep, "wire.outside")
    assert any(f.id == "wire.outside" and f.passed for f in rep.findings)


def test_wire_via_outside_is_blocker():
    w = dict(W, via=[[10, 60, 10]])
    assert ids(run([tub(), esc(), bat()], [w]), "wire.outside")


def test_wire_tube_radius_counts():
    # centreline 0.2 mm inside the wall plane, but a 2.2 mm thick wire sticks out
    w = dict(W, awg=20, via=[[10, 39.8, 10]])
    assert ids(run([tub(), esc(), bat()], [w]), "wire.outside")


def test_external_needs_reason():
    w = dict(W, via=[[10, 60, 10]], external=True)
    assert ids(run([tub(), esc(), bat()], [w]), "wire.outside")
    w["exposed_reason"] = "charge lead"
    assert not ids(run([tub(), esc(), bat()], [w]), "wire.outside")


def test_wire_gauge_vs_current():
    w = dict(W, kind="power", awg=30, current_a=10 * 3)
    assert ids(run([tub(), esc(), bat()], [w]), "wire.gauge_current")
    w["awg"] = 20
    assert not ids(run([tub(), esc(), bat()], [w]), "wire.gauge_current")


def test_wire_to_spinning_part():
    disc = {"id": "disc", "kind": "weapon", "shape": box(30, 30, 3), "at": [0, 0, 22], "material": "steel",
            "process": "cnc", "rotates_with": "disc", "ports": {"p": [0, 0, 0]},
            "joint": {"kind": "revolute", "axis": [0, 0, 1], "pivot": [0, 0, 0]}}
    w = dict(W, to="disc.p")
    assert ids(run([tub(), esc(), bat(), disc], [w]), "wire.spans_rotation")
    w["slip_ring"] = True
    assert not ids(run([tub(), esc(), bat(), disc], [w]), "wire.spans_rotation")


def arm_wire(joint=None, slack=None, weapon=None):
    """A wire from the ESC to a part 20 mm from its hinge: 45 degrees of travel is a 15.7 mm arc."""
    arm = {"id": "arm", "kind": "weapon", "shape": box(30, 6, 3), "at": [0, 20, 10], "material": "steel", "process": "cnc",
           "rotates_with": "arm", "ports": {"p": [0, 0, 0]}, "weapon": weapon or {"kind": "lifter"},
           "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, 0, 10], **(joint or {})}}
    w = dict(W, to="arm.p", **({} if slack is None else {"slack_mm": slack}))
    return ids(run([tub(), esc(), bat(), arm], [w]), "wire.spans_rotation")


LIMITED = {"min": 0, "max": 45, "default": 0}


def test_wire_to_limited_hinge_with_enough_slack_passes():
    assert not arm_wire(LIMITED, 16)


def test_wire_to_limited_hinge_with_too_little_slack_is_blocker():
    f, = arm_wire(LIMITED, 15)
    assert f.severity == "blocker" and "15.7 mm" in f.message


def test_wire_to_limited_hinge_without_declared_slack_is_blocker():
    assert arm_wire(LIMITED)


def test_wire_to_unlimited_or_full_turn_joint_is_blocker_whatever_the_slack():
    assert arm_wire(None, 500)
    assert arm_wire({"min": 0}, 500)
    assert arm_wire({"min": 0, "max": 360}, 500)


def test_wire_to_spinner_with_joint_limits_is_blocker():
    assert arm_wire(LIMITED, 500, weapon={"kind": "vertical_spinner"})


def test_connector_rating():
    rep = run([tub(), esc(), bat(connector="JST-PH")], [])
    assert not ids(rep, "connector.rating")   # no peak current known -> not judged


def test_battery_near_wall():
    assert ids(run([tub(), bat(at=(29.5, 0, 10))]), "battery.armour_gap")
    assert not ids(run([tub(), bat(at=(0, 0, 10))]), "battery.armour_gap")


def test_heat_neighbour():
    mot = {"id": "m", "kind": "motor", "shape": box(10, 10, 10), "at": [0, 15, 10], "material": "steel", "process": "cots"}
    assert ids(run([tub(), esc(at=(0, 5.2, 10)), mot]), "heat.neighbour")
    assert not ids(run([tub(), esc(at=(0, -10, 10)), mot]), "heat.neighbour")


def test_screw_lock_on_rotor():
    disc = {"id": "disc", "kind": "weapon", "shape": box(30, 30, 3), "at": [0, 0, 22], "material": "steel",
            "process": "cnc", "rotates_with": "disc", "joint": {"kind": "revolute", "axis": [0, 0, 1], "pivot": [0, 0, 0]}}
    hub = {"id": "hub", "kind": "structure", "shape": box(10, 10, 3), "at": [0, 0, 25], "material": "aluminium",
           "process": "cnc", "rotates_with": "disc"}
    f = {"id": "b", "designation": "M2x6", "at": [0, 0, 27], "dir": [0, 0, -1], "through": ["hub"], "threads_into": "disc",
         "tool": "hex1.5", "head": "socket"}
    assert ids(run([tub(), disc, hub], fasteners=[f]), "fastener.lock")
    assert not ids(run([tub(), disc, hub], fasteners=[dict(f, lock="threadlock")]), "fastener.lock")


def test_no_crash():
    rep = run([tub(), esc(), bat()], [W])
    assert not [f for f in rep.findings if f.id == "realworld.crashed"]


def _amps(wires, battery="lipo_2s_180_turnabot", peak=21.2):
    """The two current checks on a small robot: switch-less pack, Malenki with two N10, 12 A weapon ESC with a GR1507."""
    from robot import world
    from robot.checks import Ctx, realworld

    cat = lambda id, kind, c, at: {"id": id, "kind": kind, "catalog": c, "at": at}
    d = {"name": "r", "wires": wires, "parts": [
        cat("bat", "battery", battery, [0, 0, 0]), cat("rxesc", "esc", "malenki_nano_rvrn2", [0, 0, 20]), cat("wesc", "esc", "bbb_ant_esc_rvrn2", [0, 0, 40]),
        cat("ml", "motor", "n10_2200rpm_spicy", [40, 0, 0]), cat("mr", "motor", "n10_2200rpm_spicy", [-40, 0, 0]),
        cat("wm", "weapon_motor", "gr1507", [0, 40, 0])]}
    r = world.resolve(spec.Spec(d), fast=True)
    ctx = Ctx(r, world.World.start(r), Options(fast=True))
    ctx.metrics["peak_current_a"] = peak
    return {(f.id, p): f.severity for fn in (realworld.gauge_current, realworld.connector_rating_check) for f in fn(ctx) if not f.passed for p in f.parts}


def _wire(id, a, b, kind, awg, **kw):
    return {"id": id, "from": a, "to": b, "kind": kind, "awg": awg, **kw}


DRIVE = [_wire("ml", "rxesc.m1", "ml.terminals", "motor", 28), _wire("mr", "rxesc.m2", "mr.terminals", "motor", 28)]


def test_wire_to_the_drive_esc_carries_the_drive_motors_only():
    assert ("wire.gauge_current", "w_rx") not in _amps([_wire("w_rx", "bat.jst_rcy", "rxesc.bat", "power", 26), *DRIVE])
    assert _amps([_wire("w_rx", "bat.jst_rcy", "rxesc.bat", "power", 32), *DRIVE])[("wire.gauge_current", "w_rx")]


def test_wire_that_feeds_more_or_a_weapon_still_counts_all():
    on = _wire("w_on", "rxesc.bat", "wesc.bat", "power", 24)
    assert _amps([_wire("w_rx", "bat.jst_rcy", "rxesc.bat", "power", 26), on, *DRIVE])[("wire.gauge_current", "w_rx")] == "blocker"
    weapon = [_wire("w_w", "bat.jst_rcy", "wesc.bat", "power", 28), _wire("wm", "wesc.motor", "wm.phases", "motor", 24)]
    assert _amps(weapon)[("wire.gauge_current", "w_w")] == "blocker"


def test_plug_sold_with_the_pack_has_the_makers_rating():
    w = [_wire("w_b", "bat.jst_rcy", "wesc.bat", "power", 20, connector="jst_rcy")]
    assert _amps(w)[("connector.rating", "w_b")] == "warning"
    assert _amps(w, peak=30.0)[("connector.rating", "w_b")] == "blocker"
    assert _amps([dict(w[0], **{"from": "bat.xt30"})], battery="lipo_2s_180")[("connector.rating", "w_b")] == "blocker"


def test_three_phase_wires_are_one_motor():
    """Ripsaw wires its weapon motor with three single leads."""
    w = [_wire("w_w", "bat.jst_rcy", "wesc.bat", "power", 22), *[_wire(f"p{i}", "wesc.motor", "wm.phases", "motor", 24) for i in range(3)]]
    assert ("wire.gauge_current", "w_w") not in _amps(w)
