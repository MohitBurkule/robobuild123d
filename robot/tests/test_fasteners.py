"""Fasteners: driver access, thread engagement, head seat."""

from robot import spec
from robot.checks import Options, verify
from robot.checks.fasteners import tool_radius

BOX = lambda x, y, z: {"type": "box", "size": [x, y, z]}  # noqa: E731


def run(fast, extra=()):
    parts = [
        {"id": "plate", "kind": "structure", "material": "pla", "process": "fdm", "shape": BOX(30, 30, 2), "at": [0, 0, -1]},
        {"id": "block", "kind": "structure", "material": "pla", "process": "fdm", "shape": BOX(30, 30, 6), "at": [0, 0, -5]},
        *extra,
    ]
    return verify(spec.Spec({"name": "t", "parts": parts, "fasteners": [fast]}), Options(only=["fasteners"], deep=False, fast=True))


F = {"id": "s", "designation": "M2x8", "at": [0, 0, 0], "dir": [0, 0, -1], "through": ["plate"], "threads_into": "block", "tool": "hex1.5"}


def test_tool_radius():
    assert abs(tool_radius("hex1.5") - (1.5 * 0.5 * 1.16 + 0.4)) < 1e-9 and tool_radius("torx6") == 1.5


def test_good_screw():
    assert run(F).get("fastener.ok").passed


def test_blocked_driver():
    cover = {"id": "cover", "kind": "plate", "material": "pla", "process": "fdm", "shape": BOX(30, 30, 2), "at": [0, 0, 8]}
    f = run(F, [cover]).get("fastener.access")
    assert f and not f.passed and "cover" in f.parts


def test_short_engagement_and_no_seat():
    rep = run(dict(F, designation="M2x3"))
    assert rep.failed("fastener.engagement")
    rep = run(dict(F, at=[0, 0, 3]))
    assert rep.failed("fastener.head_seat")


def test_countersunk_head_is_seated_by_its_cone():
    from robot.world import csk_dims

    dk, k = csk_dims(2.0)

    def seat(top_r, low_r):
        """An M2 countersunk screw in a 2 mm plate whose hole is top_r at the face and low_r from depth k on."""
        hole = {"type": "revolve", "profile": [[0, -1.1], [low_r, -1.1], [low_r, 1 - k], [top_r, 1.0], [top_r, 1.1], [0, 1.1]]}
        plate = {"id": "plate", "kind": "structure", "material": "pla", "process": "fdm", "at": [0, 0, -1],
                 "shape": {"type": "subtract", "base": BOX(30, 30, 2), "cut": [hole]}}
        block = {"id": "block", "kind": "structure", "material": "pla", "process": "fdm", "shape": BOX(30, 30, 6), "at": [0, 0, -5]}
        s = spec.Spec({"name": "t", "parts": [plate, block], "fasteners": [dict(F, head="countersunk")]})
        return verify(s, Options(only=["fasteners"], deep=False, fast=True))

    assert not seat(dk / 2 + 0.1, 1.1).failed("fastener.head_seat")   # cone cut with 0.1 mm clearance
    assert seat(dk / 2 + 0.1, dk / 2 + 0.1).failed("fastener.head_seat")   # the head drops through a straight hole


def test_no_tool_and_no_thread():
    rep = run({"id": "s", "designation": "M2x8", "at": [0, 0, 0], "through": ["plate"]})
    assert rep.failed("fastener.no_tool") and rep.failed("fastener.no_thread")


def test_drive_recess_and_hex_nut_shapes():
    from robot import catalog
    from robot.cad import fastener_catalog as fc
    from robot.world import fastener_shape

    for head in (None, "button", "countersunk"):
        assert catalog.has_drive_recess(fastener_shape(3.0, 10.0, head=head))
    plain = catalog.union([catalog.cyl(2.75, 3.0), catalog.cyl(1.5, 10.0)])  # bad: the old drive-less cylinder head
    assert not catalog.has_drive_recess(plain)
    assert catalog.is_hex_nut(catalog.hex_nut(5.5, 2.4, 3.0))
    assert not catalog.is_hex_nut(catalog.minus(catalog.cyl(2.75, 2.4), [catalog.cyl(1.5, 3.0)]))
    assert fc.drive_key(3.0, "cap")[0] == 2.5 and fc.drive_key(3.0, "button")[0] == 2.0 and fc.drive_key(3.0, "countersunk")[0] == 2.0


def test_drive_check_good_and_bad():
    rep = run(F)
    assert rep.get("fastener.drive").passed and not rep.failed("fastener.drive_key")
    nut_ok = {"id": "n", "kind": "nut", "material": "steel", "catalog": "nut_m2", "at": [20, 20, 10]}
    assert run(F, [nut_ok]).get("fastener.drive").passed
    nut_bad = {"id": "n", "kind": "nut", "material": "steel", "process": "cots",
               "shape": {"type": "subtract", "base": {"type": "cylinder", "radius": 2.0, "height": 1.6},
                         "cut": [{"type": "cylinder", "radius": 1.0, "height": 3.0}]}, "at": [20, 20, 10]}
    assert run(F, [nut_bad]).failed("fastener.nut_hex")
    assert run(dict(F, tool="hex2")).failed("fastener.drive_key")  # M2 cap has a 1.5 socket


def test_motor_bell_half_uses_the_motor_tap_limit():
    """The bell of a split catalog outrunner has the maker's shallow taps: 0.8 d is enough there, less is not, and a bell
    that is no half of a motor entry keeps the full rule."""
    def bell(length, cat="repeat_2004_2800kv__bell"):
        from robot import catalog
        top = float(catalog.find("repeat_2004_2800kv__bell").shaft["at"][0])
        b = {"id": "bell", "kind": "other", "at": [0, 0, -2 - top], "rot": [0, -90, 0]}
        b |= {"catalog": cat} if cat else {"material": "steel", "process": "turned",
                                           "shape": {"type": "place", "shape": {"type": "cylinder", "radius": 11.0, "height": 8.0}, "at": [top - 4, 0, 0], "rot": [0, 90, 0]}}
        return run(dict(F, designation=f"M2x{length}", at=[7.0, 0, 0], threads_into="bell"), [b])
    assert not bell(4).failed("fastener.engagement")    # 2 mm in the bell: 1.0 d
    assert bell(3).failed("fastener.engagement")        # 1 mm: 0.5 d
    assert bell(4, None).failed("fastener.engagement")  # a home-made hub keeps 1.5 d
