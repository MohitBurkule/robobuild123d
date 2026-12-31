"""Weapon numbers come from everything that spins, servos and shared ESC channels count as loads, and part order never matters."""

import math

import numpy as np
import pytest

from robot import catalog, spec, world
from robot.checks import Ctx, Options, electrical, impact, mass, power, rotor, spin_dyn
from robot.checks.electrical import max_cells

UP = {"type": "cylinder", "radius": 6, "height": 4}


def ring(r, h=2):
    return {"type": "cylinder", "radius": r, "height": h}


def base(*parts, **extra):
    d = {"name": "t", "profile": "aws2025", "robot_type": "horizontal_spinner", "electronics": {"cells": 2},
         "parts": [{"id": "tub", "kind": "structure", "material": "pla", "shape": {"type": "box", "size": [60, 60, 3]}, "at": [0, 0, -30]},
                   {"id": "bat", "kind": "battery", "catalog": "lipo_2s_180", "at": [0, 0, -20]},
                   {"id": "rx", "kind": "esc", "catalog": "bbb_malenki_nano", "at": [-60, 0, -20]},
                   {"id": "wesc", "kind": "esc", "catalog": "bbb_brushless_esc_20a", "at": [60, 0, -20]},
                   {"id": "wm", "kind": "weapon_motor", "catalog": "bbb_be1806_2300kv__fixed", "at": [0, 0, -60]}, *parts],
         "wires": [{"id": "ph", "from": "wesc.motor", "to": "wm.phases", "kind": "motor", "awg": 22},
                   {"id": "p1", "from": "bat.xt30", "to": "rx.bat", "kind": "power", "awg": 22},
                   {"id": "p2", "from": "bat.xt30", "to": "wesc.bat", "kind": "power", "awg": 22}], **extra}
    return d


def ctx_of(d, *groups):
    s = spec.Spec(d)
    r = world.resolve(s, fast=True)
    assert not getattr(r, "load_errors", None)
    c = Ctx(r, world.World.start(r), Options(fast=True, deep=False))
    c.found = []
    for g in (mass, power, *groups):
        c.found += g.run(c)
    return c


def hub(**kw):
    return {"id": "hub", "kind": "weapon", "material": "aluminium", "shape": UP, "at": [0, 0, 0], "rotates_with": "w",
            "weapon": {"kind": "disc", "motor": "wm"}, **kw}


def disc(**kw):
    return {"id": "disc", "kind": "other", "material": "steel", "shape": ring(40), "at": [0, 0, 3], "rotates_with": "w", **kw}


def test_a_hub_with_a_disc_counts_like_the_whole():
    c = ctx_of(base(hub(), disc()))
    m = c.metrics
    assert m["tip_speed_mph"] == pytest.approx(m["weapon_rpm"] * 80 * math.pi * 60 / 1_609_344, rel=0.01)
    steel, alu = catalog.density("steel"), catalog.density("aluminium")
    want = (0.5 * steel * math.pi * 40 ** 4 * 2 + 0.5 * alu * math.pi * 6 ** 4 * 4) * 1e-12
    assert m["weapon_inertia_kgm2"] == pytest.approx(want, rel=0.02)
    # one steel part of the same shape as the disc: the same tip speed, nearly the same energy
    one = ctx_of(base(hub(material="steel", shape=ring(40)))).metrics
    assert one["tip_speed_mph"] == pytest.approx(m["tip_speed_mph"], rel=0.01)
    assert one["weapon_energy_j"] == pytest.approx(m["weapon_energy_j"], rel=0.02)


def test_the_disc_is_what_the_battery_must_clear():
    near = {"id": "bat2", "kind": "battery", "catalog": "lipo_2s_180", "at": [0, 0, 11]}
    d = base(hub(), disc())
    d["parts"] = [p for p in d["parts"] if p["id"] != "bat"] + [dict(near, id="bat")]
    c = ctx_of(d, electrical)
    assert c.metrics["electrical.battery_weapon_gap_mm"] == pytest.approx(11 - 5 - 4, abs=0.1)
    assert any(f.id == "electrical.battery_weapon_gap" and not f.passed for f in c.found)


def test_drive_hubs_and_fixed_parts_are_not_the_rotor():
    s = spec.Spec(base(hub(), disc(), {"id": "rim", "kind": "hub", "shape": UP, "material": "pla", "at": [50, 0, 0]},
                       {"id": "spacer", "kind": "other", "shape": UP, "material": "pla", "at": [0, 0, -9], "parent": "hub", "rotates_with": "fixed"}))
    assert rotor.partners(s, "hub") == {"hub", "disc"}


def test_two_weapons_keep_the_stronger_ones_numbers_whatever_the_order():
    small = {"id": "small", "kind": "weapon", "material": "steel", "shape": ring(15), "at": [0, 80, 0], "weapon": {"kind": "disc", "motor": "wm"}}
    seen = []
    for parts in ((hub(), disc(), small), (small, disc(), hub())):
        m = ctx_of(base(*parts)).metrics
        assert m["weapon_main"] == "hub" and m["weapon_energy_j.small"] < m["weapon_energy_j"]
        seen.append((m["weapon_energy_j"], m["weapon_rpm"], m["tip_speed_mph"]))
    assert seen[0] == pytest.approx(seen[1])


def test_spin_up_uses_the_weapons_own_esc():
    d = base(hub(), disc())
    got = []
    for parts in (d["parts"], d["parts"][::-1]):
        c = ctx_of(dict(d, parts=parts))
        got.append(spin_dyn._motor_torque_nm(c, next(p for p in c.r.spec.parts if p.id == "hub")))
    assert got[0] == got[1] and got[0][1] == 15.0      # the motor takes 15 A, its ESC gives 20 A, the drive board 1 A
    assert got[0][0] == pytest.approx(60 / (2 * math.pi * 2300) * 15)


def test_gyro_lift_matches_the_hand_value():
    from types import SimpleNamespace as N

    w = 10000 * 2 * math.pi / 60
    bodies = [N(kind="wheel", fastener=False, M=np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])) for x in (-40, 40)]
    c = N(r=None, world=N(bodies=bodies), not_checked=[],
          metrics={"weapon_energy_j": 0.5 * 1e-5 * (0.85 * w) ** 2, "weapon_rpm": 10000.0, "mass_total_g": 150.0, "weapon_orientation": ""})
    impact.run(c)
    assert c.metrics["gyro_lift_yaw_rad_s"] == pytest.approx(5.62, abs=0.01)


def servo(catalog_id="servo_cs07"):
    return {"id": "sv", "kind": "servo", "catalog": catalog_id, "at": [0, 40, 0]}


def supply(d):
    return next(f for f in ctx_of(d, electrical).found if f.id == "electrical.servo_supply")


def test_servo_needs_a_supply_it_can_take():
    d = base(servo())
    f = supply(d)
    assert not f.passed and f.severity == "blocker" and "no wire" in f.message
    pulses = {"id": "s", "from": "rx.wpn", "to": "sv.signal", "kind": "signal"}
    f = supply(dict(d, wires=d["wires"] + [pulses]))
    assert not f.passed and f.severity == "warning" and "no regulator" in f.message
    raw = {"id": "s2", "from": "bat.xt30", "to": "sv.signal", "kind": "power", "awg": 26}
    f = supply(dict(d, wires=d["wires"] + [pulses, raw]))
    assert not f.passed and f.severity == "blocker" and "8.4 V" in f.message
    high = base(servo("servo_kst_ds215mg"))
    assert supply(dict(high, wires=high["wires"] + [pulses, raw])).passed
    bec = base(servo())
    bec["parts"][2]["catalog"] = "bbb_dual_esc_v31"
    assert supply(dict(bec, wires=bec["wires"] + [dict(pulses, **{"from": "rx.rx"})])).passed


def motors(n, cat="bbb_n10_1000rpm"):
    parts = [{"id": f"m{i}", "kind": "motor", "catalog": cat, "at": [30, 20 * i, 0]} for i in range(n)]
    wires = [{"id": f"w{i}", "from": f"rx.m{i % 2 + 1}", "to": f"m{i}.terminals", "kind": "motor", "awg": 28} for i in range(n)]
    d = base(*parts)
    return dict(d, wires=d["wires"] + wires)


def test_motors_on_one_channel_add_up():
    def judged(d):
        return next(f for f in ctx_of(d, electrical).found if f.id == "electrical.esc_drive_current")
    one, two = judged(motors(2)), judged(motors(4))
    assert one.passed and "1.2 A per channel" in one.message
    assert not two.passed and two.severity == "warning" and "2.5 A per channel" in two.message
    assert judged(motors(4, "bbb_hpn20_1000rpm")).severity == "blocker"


def test_cell_ranges_are_read():
    assert [max_cells({"cells": c}) for c in ("2-4S", "4S", 2, 2.0, None)] == [4, 4, 2, 2, None]
    assert max_cells({"cells": "3-6S", "max_cells": 4}) == 4


def test_catalogue_numbers_are_possible():
    for c in catalog.catalog():
        p = c.props
        if c.kind == "motor" and p.get("stall_torque_gcm") and p.get("stall_current_a"):
            out = p["stall_torque_gcm"] * 9.81e-5 * p["rpm_nominal"] * 2 * math.pi / 60
            assert out < 0.7 * p["nominal_v"] * p["stall_current_a"], c.id        # no gearmotor turns more into motion
        if c.kind == "servo":
            assert "cells" not in p, c.id
        if c.kind == "weapon_motor" and not c.id.startswith("c_") and p.get("cells"):
            assert p["max_cells"] <= 8, c.id
    nano = [c.props["burst_current_a"] for c in catalog.catalog() if "malenki" in c.id and "burst_current_a" in c.props]
    assert len(set(nano)) == 1 and nano[0] == 1.8                                # one board, one rating


def test_a_phase_lead_may_pass_its_own_motors_bell_and_nothing_else():
    from types import SimpleNamespace as N
    bell = {"id": "bell", "kind": "other", "catalog": "bbb_be1806_2300kv__bell", "at": [0, 0, -60], "rotates_with": "w"}
    d = base(hub(), bell)
    d["parts"][4]["rotates_with"] = "base"
    c = ctx_of(d)
    rot = rotor.spinners(c)[0]
    assert "bell" in rot.ids
    b = next(x for x in rot.discs() if x[0].id == "bell")
    r, z = b[2], b[1][2]

    def near(points, wire="ph"):
        c.routes = [N(id=wire, od_mm=1.0, points=points)]
        F = {}
        electrical._routes(c, F)
        return F["wire_rotating"]
    x = r + 0.5 + 0.8                                                       # 0.8 mm of air beside the bell
    assert not near([[x + 40, 0, z], [x + 20, 0, z], [x, 0, z]])            # ends there: its own motor
    assert near([[x, 0, z], [x + 20, 0, z], [x + 40, 0, z]])                # passes it far from the motor end
    assert near([[x + 40, 0, z], [x + 20, 0, z], [x, 0, z]], wire="p1")     # somebody else's wire
    assert near([[x + 40, 0, z], [x + 20, 0, z], [x - 1.0, 0, z]])          # touches the bell


def wheels(z=0.0, r=20):
    return [{"id": f"wh{x}", "kind": "wheel", "material": "pla", "shape": {"type": "cylinder", "radius": r, "height": 5},
             "at": [x, 0, z], "rot": [0, 90, 0]} for x in (-60, 60)]


def test_upside_down_the_disc_touches_not_the_hub():
    """The disc stands 10 mm above the hub: with a lid between the two heights the robot lands on the disc."""
    tall = disc(at=[0, 0, 12])
    lid = {"id": "lid", "kind": "structure", "material": "pla", "shape": {"type": "box", "size": [10, 10, 2]}, "at": [0, 80, 8]}

    def judged(*parts):
        c = ctx_of(base(*parts, can_run_inverted=True))
        return spin_dyn.invert_weapon(c), c.metrics["weapon_inverted_gap_mm.hub"]
    bad, gap = judged(hub(), tall, lid)
    assert [f.id for f in bad] == ["dynamics.invert_weapon"] and gap == pytest.approx(0, abs=0.05)
    good, gap = judged(hub(), tall, dict(lid, at=[0, 80, 20]))
    assert not good and gap == pytest.approx(7, abs=1.1)


def test_the_blade_that_wobbles_is_the_disc():
    """A plate 0.4 mm over the disc's rim is out of the hub's reach and well within the disc's."""
    plate = {"id": "plate", "kind": "structure", "material": "pla", "shape": {"type": "box", "size": [8, 8, 2]}, "at": [30, 0, 5.4 + 1]}

    def judged(z):
        c = ctx_of(base(hub(), disc(), dict(plate, at=[30, 0, z])))
        return [f for f in spin_dyn.blade_wobble(c, -200.0) if not f.passed]
    top = max(b.aabb[1][2] for b in ctx_of(base(hub(), disc())).world.bodies if b.id == "disc")
    bad = judged(top + 0.4 + 1)
    assert [f.id for f in bad] == ["dynamics.blade_wobble"] and set(bad[0].parts) == {"disc", "plate"}
    assert not judged(top + 12)


def vertical(*parts):
    d = base(*parts, robot_type="vertical_spinner", can_run_inverted=True, ground_z=-40.0)
    d["parts"] = [p for p in d["parts"] if p["id"] not in ("tub", "wm")] + [
        {"id": "wm", "kind": "weapon_motor", "catalog": "bbb_be1806_2300kv__fixed", "at": [20, 0, 0], "rot": [0, 90, 0]}]
    return d


def test_a_vertical_disc_reaches_the_floor_though_its_hub_does_not():
    from robot.checks import spinner

    side = {"rot": [0, 90, 0]}
    def gap(*parts):
        c = ctx_of(vertical(*parts, *wheels(r=40)), spinner)
        return c.metrics["weapon_floor_gap_upright_mm"], {f.id for f in c.found if not f.passed}
    whole, found = gap(hub(**side), disc(at=[3, 0, 0], **side))
    assert whole == pytest.approx(0, abs=0.2) and "spinner.invert" not in found
    bare, found = gap(hub(**side))
    assert bare == pytest.approx(34, abs=0.2) and "spinner.invert" in found


@pytest.mark.parametrize("kind", ["vertical_disc", "drill", "saw", "disc"])
def test_a_kind_nobody_listed_is_still_a_spinner(kind):
    from robot.checks import spinner

    c = ctx_of(base(hub(weapon={"kind": kind, "motor": "wm"}), disc()), spinner)
    assert [r.part.id for r in rotor.spinners(c)] == ["hub"]
    assert "spinner.bearing" in {f.id for f in c.found}
    for still in ("lifter", "wedge", "none"):
        assert not rotor.spins(type("W", (), {"kind": still}))


def test_one_weapons_numbers_never_stand_in_for_another():
    from types import SimpleNamespace as N

    two = N(metrics={"weapon_rpm": 9000.0, "weapon_rpm.a": 9000.0})
    assert rotor.rpm(two, "a") == 9000.0 and rotor.rpm(two, "b") is None
    assert rotor.rpm(N(metrics={"weapon_rpm": 9000.0}), "a") == 9000.0


def test_worst_of_two_weapons_whatever_the_order():
    from robot.checks import spinner

    small = {"id": "small", "kind": "weapon", "material": "steel", "shape": ring(15), "at": [0, 80, 0], "weapon": {"kind": "disc", "motor": "wm"}}
    seen = []
    for parts in ((hub(), disc(), small), (small, disc(), hub())):
        m = ctx_of(base(*parts), spinner).metrics
        assert m["weapon_mass_g"] == m["weapon_mass_g.hub"] > m["weapon_mass_g.small"]
        assert m["weapon_reach_lead_mm"] == min(m["weapon_reach_lead_mm.hub"], m["weapon_reach_lead_mm.small"])
        seen.append((m["weapon_mass_g"], m["weapon_reach_lead_mm"], m["weapon_sweep_floor_gap_mm"]))
    assert seen[0] == pytest.approx(seen[1])


def test_two_weapon_parts_on_one_rotor_spin_up_once():
    ring2 = disc(kind="weapon", weapon={"kind": "disc", "motor": "wm"})
    one, two = ctx_of(base(hub(), disc())).metrics, ctx_of(base(hub(), ring2)).metrics
    assert two["weapon_energy_j"] == pytest.approx(one["weapon_energy_j"])
    assert two["runtime_min"] == pytest.approx(one["runtime_min"])


def test_a_weapon_esc_must_hold_the_steady_current():
    from robot.tests.test_electrical import WESC

    def judged(typ):
        return electrical.r_esc_weapon_current({"escs": {"w": dict(WESC, weapon_typ=typ)}})
    assert judged(11.0)[0] is True
    passed, msg = judged(13.0)
    assert passed == "warn" and "continuous 12.0 A vs typical 13.0 A" in msg
