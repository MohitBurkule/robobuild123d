# Robot status

Written by the nightly `robot fleet` job, do not edit.

133 of 146 builds pass the full verify, 13 have blockers.

| Build | Blockers | Which |
|---|---|---|
| alpha/spec.json | 34 | `assembly.blocked` 4, `contain.electronics_exposed` 1, `contain.line_of_sight` 3, `contain.wire_line_of_sight` 5, `kin.balance_static` 1, `kin.joint_axis_motor` 3, `kin.motor_mount` 3, `kin.rigid_mix` 1, `kin.rotating_electronics` 1, `kin.sweep_rotating` 2, `kin.wire_to_rotor` 7, `mfg.thin_wall` 1, `support.loose` 2 |
| flippant/spec.json | 31 | `arch.motor_mount` 2, `assembly.blocked` 5, `contain.wire_line_of_sight` 3, `kin.balance_static` 1, `kin.joint_axis_motor` 2, `kin.motor_mount` 2, `kin.rigid_mix` 1, `kin.rotating_electronics` 1, `kin.sweep_rotating` 2, `kin.wire_to_rotor` 10, `mfg.thin_wall` 1, `support.loose` 1 |
| hot_flip/spec.json | 27 | `assembly.blocked` 4, `contain.electronics_exposed` 2, `kin.balance_static` 1, `kin.joint_axis_motor` 3, `kin.motor_mount` 3, `kin.rigid_mix` 1, `kin.rotating_electronics` 1, `kin.sweep_rotating` 2, `kin.wire_to_rotor` 7, `mfg.thin_wall` 1, `support.loose` 2 |
| upgraded_for_the_roboteers_ple/spec.json | 27 | `assembly.blocked` 4, `contain.electronics_exposed` 2, `kin.balance_static` 1, `kin.joint_axis_motor` 3, `kin.motor_mount` 3, `kin.rigid_mix` 1, `kin.rotating_electronics` 1, `kin.sweep_rotating` 2, `kin.wire_to_rotor` 7, `mfg.thin_wall` 1, `support.loose` 2 |
| revron/spec.json | 24 | `connector.rating` 1, `contain.wire_line_of_sight` 2, `geom.tiny_edge` 5, `internal.wire_in_solid` 1, `kin.rub_gap` 1, `likeness.no_reference` 1, `mfg.sharp_internal_corner` 5, `param.literals` 5, `process.geometry` 1, `thermal.brownout` 1, `wire.gauge_current` 1 |
| ablation/spec_aws76.json | 6 | `arch.blade_orientation` 2, `legal.footprint` 1, `tool_access.nut_blocked` 2, `wiring.route` 1 |
| expandabot_classic/spec_lifted.json | 3 | `contain.line_of_sight` 2, `kin.sweep_rotating` 1 |
| expandabot_classic/spec.json | 2 | `contain.line_of_sight` 2 |
| expandabot_classic/spec_stowed.json | 2 | `contain.line_of_sight` 2 |
| antomic/spec.json | 1 | `mfg.thin_wall` 1 |
| ripper_remix/spec.json | 1 | `mfg.thin_wall` 1 |
| the_undertaker/spec.json | 1 | `power.runtime` 1 |
| trapdoor/spec.json | 1 | `contain.line_of_sight` 1 |
