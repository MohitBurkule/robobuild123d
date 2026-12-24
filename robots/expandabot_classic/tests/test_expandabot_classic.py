"""Smoke tests for Expandabot Classic CAD (`robots/expandabot_classic`)."""
import os
import sys

import build123d as bd

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.abspath(os.path.join(HERE, "..", "src"))
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from expandabot_classic import assembly, params, parts  # noqa: E402


def test_params_and_solids():
    assert params.check() == []
    made = assembly.made_parts()
    for name, (solid, _kind) in made.items():
        assert len(solid.solids()) == 1, f"{name} produced {len(solid.solids())} solids"
        assert solid.is_valid, f"{name} is not valid"
    assert assembly.mass_report(made) <= params.MASS_LIMIT_G


def test_lifter_drive_moves_together():
    """Turn horn and wedge together through the whole lift: the tip stays on the tail and nothing else touches."""
    p = params
    wedge, horn, tub = parts.wedge(), parts.horn(), parts.tub()
    servo = parts.catalog_solid(p.SERVO_ID).moved(parts.servo_pose())
    steps = 8
    angles = []
    for i in range(steps + 1):
        lift = p.WEDGE_LIFT_MAX * i / steps
        angles.append(p.horn_angle(lift))
        w = bd.Pos(0, p.WEDGE_Y0, p.WEDGE_Z0) * bd.Rot(p.WEDGE_REST_DEG + lift, 0, 0) * wedge
        h = bd.Pos(p.SERVO_OUT_X, p.SERVO_OUT_Y, p.SERVO_Z) * bd.Rot(0, angles[-1], 0) * horn
        assert 0 < w.distance_to(h) < 2 * p.TAIL_GAP, f"horn tip off the tail at {lift} deg"
        assert w.distance_to(tub) > p.CLEAR and h.distance_to(tub) > p.CLEAR, f"rubs the tub at {lift} deg"
        assert w.distance_to(servo) > p.CLEAR, f"tail hits the servo at {lift} deg"
    assert angles == sorted(angles, reverse=True)       # the servo turns one way only


def test_wings_fold_clear():
    """Bracket and wing keep clear of tub, side plate and wedge from deployed to stowed."""
    p = params
    arm = parts.bracket_left() + parts.wing_left()
    still = [parts.tub(), bd.Pos(*parts.side_at(1)) * parts.side_left(),
             bd.Pos(0, p.WEDGE_Y0, p.WEDGE_Z0) * bd.Rot(p.WEDGE_REST_DEG, 0, 0) * parts.wedge()]
    steps = 6
    for i in range(steps + 1):
        yaw = -(p.WING_DEPLOY_DEG + p.WING_FOLD_DEG * i / steps)
        posed = bd.Pos(p.WING_PIVOT_X, p.WING_PIVOT_Y, p.WING_PIVOT_Z) * bd.Rot(0, 0, yaw) * arm
        assert min(posed.distance_to(s) for s in still) > 0, f"wing touches at {yaw} deg"
