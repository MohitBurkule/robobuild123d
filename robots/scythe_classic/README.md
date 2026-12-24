# Scythe Classic

150 g horizontal undercutter for the AWS 2025 rules (150 mm floor square, no height limit). The look is kept: a
sloped printed cone tub, a 1 mm PA-CF top disc, and a vertical rear pod carrying two N10 drive motors on 2 wheels.
Design, load paths and the mass budget are in [BRIEF.md](BRIEF.md). `make_spec.py` writes `spec.json`; edit the
masters in `src/scythe_classic/params.py` and regenerate, never the JSON.

## Status (2026-12-23, check revision 55)
`python -m robot verify robots/scythe_classic/spec.json`: **full tier, 0 blockers, no opt-outs**, 144.5 g of the 150 g limit
(catalogue uncertainty is about 14 g either way: weigh the real parts), 128.8 mm square. Weapon 23940 rpm, about 60 J, 2.08 s spin-up.

## Design (from the masters)
- **Bar:** 2.5 mm O1 tool steel (cut, then hardened), 116 mm tip to tip, two square-faced teeth that lead the arms by 2.5 mm,
  underside 5.0 mm above the floor (`BAR_Z0`; 0.5 mm tyre squash plus a 3 deg
  seam over the 58 mm reach needs 3.6 mm, `dynamics.floor_margin`). Two M3 countersunk bolts on a 13 mm PCD into the hub,
  countersink 6.2 mm (M3 head 6.0 + 0.1). Rule 5f lock: a removable 3 mm pin pushed up through the bar at r = 20 and
  through the tub floor (`lock_pin`, orange, tethered). Both arms have the hole, so the bar stays balanced.
- **Hub:** 7075, 1.0 mm washer gap above the bar (the sweep proxy touches it otherwise), 4.5 mm tall, bolts engage 4.5 mm.
- **Weapon motor:** GR1507 shaft down, stator clamped between the top panel and a printed seat plate (pocket ring, ribs to the cone wall) in the tub.
- **Tub:** cone (TUB_R 50, 35 deg slope) with a rear pod 70.8 mm wide. Floor at z = 8.5 (2 mm floor), top panel at
  z = 29.6 to 30.6 (TUB_TOP_Z = 30.6).
- **Drive:** 2 x N10 1000 rpm inside the pod, 34 mm wheels on the outside; wheels behind the sweep. Each N10 stands on a tub
  shelf and a post under the top panel holds it down.
- **Power:** `lipo_2s_350` (36x17x11, 21.5 g, 350 mAh; the 180 mAh pack failed the 3 min fight). Strapped in the pod
  (`retained: strap`). Switch in the cone interior with a snap cradle (its key hole is in the top panel at
  SWITCH_XY); ESC velcro; RX on the floor (tape); XT30 in the pod rear with a snap holder.
- **Skid:** a stiff PA-CF `skid_arm` under the sweep carries a `skid_dome`, and an MR85 `bearing_caster` on the shaft end
  is the front contact on the spin axis (`ground.pitch_rest`).

## Known weak points (warnings, inherent to this layout)
- Nose heavy: the centre of mass is 37 mm ahead of the axle, so most weight rides on the skid arm and the wheels have little grip
  (`traction.com_outside_patch`); top speed is about 1.4 m/s (`physics.drive_speed`).
- The skid arm clears the bar by 1.1 mm; a hard hit can make the bar touch it (`wobble.clearance`).
- The pack is run past its C rating at peak (20 A against 10.5 A, `physics.c_rating`); ramp the weapon ESC up slowly.

Struggle log: [STRUGGLES.md](STRUGGLES.md).
