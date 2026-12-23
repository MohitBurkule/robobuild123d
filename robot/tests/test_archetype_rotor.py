"""Swept volume of a rotor made of a wide blade and a narrow motor bell."""
import numpy as np
import trimesh

from robot.checks.archetype import rotor_cylinders


def test_each_rotor_body_sweeps_its_own_cylinder():
    from types import SimpleNamespace
    blade = SimpleNamespace(mesh=trimesh.creation.box((100, 10, 2)))
    bell = SimpleNamespace(mesh=trimesh.creation.cylinder(11, 12, sections=64).apply_translation((0, 0, 7)))
    (b0, b1, br), (m0, m1, mr) = rotor_cylinders([blade, bell], np.zeros(3), np.array([0, 0, 1.0]))
    assert np.allclose([b0, b1, br], [-1, 1, np.hypot(50, 5)]) and np.allclose([m0, m1, mr], [1, 13, 11], atol=0.05)
