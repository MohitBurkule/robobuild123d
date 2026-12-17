# Scythe Classic

150 g horizontal undercutter for the AWS 2025 rules (150 mm floor square, no height limit). The look is kept: a
sloped printed cone tub, a 1 mm PA-CF top disc, and a vertical rear pod carrying two N10 drive motors on 2 wheels.
Design, load paths and the mass budget are in [BRIEF.md](BRIEF.md). `make_spec.py` writes `spec.json`; edit the
masters in `src/scythe_classic/params.py` and regenerate, never the JSON.

## Status (last verify, this branch, after merging dev 2026-12-17)
| tier | blockers | notes |
|---|---|---|
| inner | 0 | 74 warnings; `python -m robot verify spec.json --tier inner --llm` |
| full | not run on this branch | |

Measured mass (verifier): 145.6 g of the 150 g limit (catalog uncertainty range 131.8 to 159.5 g: weigh the real parts).
Fits a 128.8 mm square. Weapon: 23940 rpm, about 62.9 J at 85 % of no-load speed, 2.18 s spin-up.
One opt-out: `tub.volume_mm3` (the integrity baseline for the redesigned tub, not a waiver).

## Design (from the masters)
- **Bar:** 3 mm steel, 116 mm tip to tip, underside 4.0 mm above the floor (`BAR_Z0`; 0.5 mm tyre squash plus a 3 deg
  seam over the 58 mm reach needs 3.6 mm, `dynamics.floor_margin`). Two M3 countersunk bolts on a 13 mm PCD into the hub,
  countersink 6.2 mm (M3 head 6.0 + 0.1). Rule 5f lock: a removable 3 mm pin through a 3 mm hole in the +X arm at
  r = 20, seated in the tub floor (`lock_pin`, orange, tethered).
- **Hub:** 7075, 1.0 mm washer gap above the bar (the sweep proxy touches it otherwise), 4.5 mm tall, bolts engage 4.5 mm.
- **Weapon motor:** GR1507 shaft down, stator clamped between the top panel and a printed seat plate (pocket ring, ribs to the cone wall) in the tub.
- **Tub:** cone (TUB_R 50, 35 deg slope) with a rear pod 70.8 mm wide. Floor at z = 8.5 (2 mm floor), top panel at
  z = 29.6 to 30.6 (TUB_TOP_Z = 30.6).
- **Drive:** 2 x N10 1000 rpm inside the pod, 34 mm wheels on the outside; wheels behind the sweep.
- **Power:** `lipo_2s_350` (36x17x11, 21.5 g, 350 mAh; the 180 mAh pack failed the 3 min fight). Strapped in the pod
  (`retained: strap`). Switch in the cone interior with a snap cradle (its key hole is in the top panel at
  SWITCH_XY); ESC velcro; RX on the floor (tape); XT30 in the pod rear with a snap holder.
- **Skid:** a stiff PA-CF `skid_arm` under the sweep carries a `skid_dome`, and an MR85 `bearing_caster` on the shaft end
  is the front contact on the spin axis (`ground.pitch_rest`).

## Not done / open
- Full tier not run. Warnings worth a look: `physics.spinup` (2.18 s against 2.0 s), `dynamics.balance` (the lock-pin
  hole moves the bar's mass centre 0.11 mm off axis), `physics.drive_speed` (~1.4 m/s on N10 1000 rpm).
- Renders in `renders/` were regenerated from this spec after the dev merge.

Struggle log: [STRUGGLES.md](STRUGGLES.md).
