# Robot status

Written by the nightly `robot fleet` job, do not edit.

118 of 149 builds pass the full verify, 31 have blockers.

| Build | Blockers | Which |
|---|---|---|
| road_runner/spec.json | 65 | `assembly.blocked` 3, `contain.line_of_sight` 2, `drive.coverage` 2, `fastener_seat.cbore_depth` 4, `fastener_seat.head_bearing` 4, `kin.balance_static` 2, `kin.sweep_fastener` 16, `kin.sweep_rotating` 1, `kin.sweep_static` 22, `kin.wheel_axes_parallel` 4, `mfg.sharp_internal_corner` 1, `mfg.thin_wall` 2, `support.loose` 2 |
| i_never_asked_for_this/spec.json | 60 | `assembly.blocked` 5, `drive.coverage` 2, `fastener_seat.cbore_depth` 2, `fastener_seat.head_bearing` 6, `kin.balance_static` 2, `kin.sweep_fastener` 12, `kin.sweep_rotating` 5, `kin.sweep_static` 14, `kin.wheel_axes_parallel` 4, `mfg.sharp_internal_corner` 2, `mfg.thin_wall` 4, `support.loose` 2 |
| p_s_t_f_u/spec.json | 42 | `arch.cantilever_fastener` 2, `arch.edge_distance` 2, `arch.motor_mount` 4, `assembly.blocked` 3, `contain.line_of_sight` 5, `contain.wire_line_of_sight` 5, `electrical.esc_drive_current` 1, `fastener_seat.pilot_open` 7, `fastener_seat.thread_bite` 3, `mfg.sharp_internal_corner` 1, `mfg.thin_wall` 8, `support.loose` 1 |
| alpha/spec.json | 34 | `assembly.blocked` 4, `contain.electronics_exposed` 1, `contain.line_of_sight` 3, `contain.wire_line_of_sight` 5, `kin.balance_static` 1, `kin.joint_axis_motor` 3, `kin.motor_mount` 3, `kin.rigid_mix` 1, `kin.rotating_electronics` 1, `kin.sweep_rotating` 2, `kin.wire_to_rotor` 7, `mfg.thin_wall` 1, `support.loose` 2 |
| flippant/spec.json | 31 | `arch.motor_mount` 2, `assembly.blocked` 5, `contain.wire_line_of_sight` 3, `kin.balance_static` 1, `kin.joint_axis_motor` 2, `kin.motor_mount` 2, `kin.rigid_mix` 1, `kin.rotating_electronics` 1, `kin.sweep_rotating` 2, `kin.wire_to_rotor` 10, `mfg.thin_wall` 1, `support.loose` 1 |
| hot_flip/spec.json | 27 | `assembly.blocked` 4, `contain.electronics_exposed` 2, `kin.balance_static` 1, `kin.joint_axis_motor` 3, `kin.motor_mount` 3, `kin.rigid_mix` 1, `kin.rotating_electronics` 1, `kin.sweep_rotating` 2, `kin.wire_to_rotor` 7, `mfg.thin_wall` 1, `support.loose` 2 |
| upgraded_for_the_roboteers_ple/spec.json | 27 | `assembly.blocked` 4, `contain.electronics_exposed` 2, `kin.balance_static` 1, `kin.joint_axis_motor` 3, `kin.motor_mount` 3, `kin.rigid_mix` 1, `kin.rotating_electronics` 1, `kin.sweep_rotating` 2, `kin.wire_to_rotor` 7, `mfg.thin_wall` 1, `support.loose` 2 |
| revron/spec.json | 24 | `connector.rating` 1, `contain.wire_line_of_sight` 2, `geom.tiny_edge` 5, `internal.wire_in_solid` 1, `kin.rub_gap` 1, `likeness.no_reference` 1, `mfg.sharp_internal_corner` 5, `param.literals` 5, `process.geometry` 1, `thermal.brownout` 1, `wire.gauge_current` 1 |
| robot/templates/vspin_drisk.json | 20 | `arch.blade_root_stress` 2, `contain.line_of_sight` 2, `contain.wire_line_of_sight` 1, `cots.motor_split` 1, `fastener_seat.head_bearing` 4, `fastener_seat.pilot_open` 2, `interference.allowed_bulk` 2, `mfg.sharp_internal_corner` 4, `support.loose` 2 |
| mini_e/spec.json | 19 | `assembly.blocked` 9, `contain.line_of_sight` 2, `fastener_seat.head_bearing` 2, `fastener_seat.pilot_open` 2, `mfg.sharp_internal_corner` 1, `mfg.thin_wall` 1, `support.loose` 2 |
| zero/spec.json | 18 | `assembly.blocked` 3, `contain.electronics_exposed` 2, `contain.line_of_sight` 2, `contain.wheel_ground` 1, `fastener_seat.cbore_depth` 2, `fastener_seat.head_bearing` 2, `ground.stance` 1, `internal.wire_in_solid` 1, `mfg.sharp_internal_corner` 1, `mfg.thin_wall` 1, `support.loose` 2 |
| scythe/spec.json | 14 | `contain.line_of_sight` 3, `contain.wire_line_of_sight` 7, `electrical.wire_rotating_clearance` 1, `fastener_seat.thread_bite` 2, `wire.render_wires` 1 |
| robot/templates/hspin_bar.json | 13 | `arch.blade_root_stress` 1, `contain.line_of_sight` 2, `cots.motor_split` 1, `fastener_seat.pilot_open` 2, `interference.allowed_bulk` 2, `mass.over` 1, `mfg.sharp_internal_corner` 2, `support.loose` 2 |
| stagnant/spec.json | 9 | `arch.motor_mount` 2, `assembly.blocked` 3, `fastener_seat.thread_bite` 2, `mfg.sharp_internal_corner` 1, `mfg.thin_wall` 1 |
| ablation/spec_aws76.json | 6 | `arch.blade_orientation` 2, `legal.footprint` 1, `tool_access.nut_blocked` 2, `wiring.route` 1 |
| ripsaw/spec.json | 6 | `fastener_seat.thread_bite` 6 |
| mutant/spec.json | 5 | `interference.allowed_bulk` 5 |
| pingu/spec.json | 3 | `assembly.blocked` 2, `likeness.silhouette` 1 |
| rbmk/spec_aws74.json | 3 | `fastener.access` 1, `legal.locking_bar` 2 |
| rbmk/spec_aws76.json | 3 | `contain.wire_line_of_sight` 1, `legal.locking_bar` 2 |
| thwack_attack/spec.json | 3 | `fastener_seat.thread_bite` 3 |
| verty_little_secret/spec_aws72.json | 2 | `contain.electronics_exposed` 2 |
| antomic/spec.json | 1 | `mfg.thin_wall` 1 |
| divebomb/spec.json | 1 | `electrical.wire_rotating_clearance` 1 |
| for_box_sake/spec.json | 1 | `wire.render_wires` 1 |
| limpet_xxt/spec.json | 1 | `connection.split_cover` 1 |
| pantherk/spec.json | 1 | `arch.blade_root_stress` 1 |
| relativity/spec_aws76.json | 1 | `likeness.weapon` 1 |
| ripper_remix/spec.json | 1 | `mfg.thin_wall` 1 |
| the_undertaker/spec.json | 1 | `power.runtime` 1 |
| trapdoor/spec.json | 1 | `wire.render_wires` 1 |
