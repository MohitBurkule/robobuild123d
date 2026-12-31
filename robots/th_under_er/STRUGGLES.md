# Th'UNDER'er build notes
Rebuilt from scratch on 2026-12-23; the old generator model (222.9 g, likeness about 0.6) is gone.

- **Sizes** come from photos 71 and 72 solved together as two pinhole cameras with left/right symmetry (about 3 px error).
  Scale: the weapon motor's 16 x 12 mm M2 bolt cross, cross-checked on the M3 nut and stud. Every size is a name in `src/th_under_er/params.py`.
- **Frame:** +y is the pointed stud end, the blade side is -y. This follows the camera picks in `REFERENCE.json`; `DESCRIPTION.md`
  is older and calls the blade side +y.
- **Not visible in any photo, so our own design:** the underside, the rear skid foot, the 300 mAh battery's belly pocket, the
  electronics layout, the pod undersides, and the exact motor, ESC and battery models.
- **Blade angle:** the two photos show the blade about 45 degrees apart. One pose has to serve both, so `BLADE_REST` is a compromise.
  That angle is the main likeness error left.
- **Not modelled:** the orange hand-painted name and ON / OFF marks.
- **Battery data gap:** the catalogue's 300 mAh pack has no capacity or resistance fields, so `power.runtime` and
  `thermal.brownout` do not judge it. By hand: a 3 min fight uses about 134 mAh, 168 with 25 % margin, against 240 usable. With the
  180 mAh pack `power.runtime` failed (3.2 min). Sag at the 17 A peak is unproven: measure it on the real pack.

## Tub and deck
`robot.cad.chassis` makes them: `CHASSIS` in `src/th_under_er/parts.py`, catalogue ids at the top of `params.py`. The robot adds its
own weapon bay with ring and skirt, lead slot, belly pocket, stud and lock-pin bosses. The nose screw boss is not a `Post`, because
the generator counts the space beside the motor's solder tabs as motor. `jog_rooms()` cuts two rooms that the generator
leaves solid: filled, they put the robot over 150 g.
Battery swaps: a longer pack stops with `ChassisUnfit` and the clashes in mm; `lipo_2s_180` still crashes in the CAD kernel (cause not looked into).

## Traps
- `reference[].image` must be the `.webp` name, not `.webp.png`, or the camera label in `REFERENCE.json` is ignored.
- Part kind `hub` always counts as weapon rotor; a drive wheel's hub must be `wheel_hub`.
- A floor fillet with the same radius as the rounded wall corner it runs into gives an open mesh: keep `ROOT_R` < `INNER_R`.
- Pockets for square parts: rounded corners plus a gap of at least 0.3 R clear the part's corners and still hold it.
- The old `round_inside` can return a "valid" solid with its hollow filled; for the tub and deck use `robot.cad.rounding.soften`,
  which checks the mesh and the volume.
