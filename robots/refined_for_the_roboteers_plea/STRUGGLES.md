# Refined for the Roboteers Pleasure: build notes

- Rebuilt from scratch in `src/build_refined.py`; `spec.json` is its output (`python src/build_refined.py`).
  Master numbers are in `src/refined/params.py`. Tub and top plate come from `robot.cad.chassis` (`src/refined/tub.py`); gear cheeks,
  the screw bosses outside the wall and the nose behind the plough are this robot's own solids.
- Dimensions come from `src/camera_solve.py`: 22 + 19 hand-picked points in aws74 and aws76, solved together with both cameras.
  Rms error is 11 and 14 px on photos about 1400 px high. The photos give no absolute size, so the scale is an assumption.
- aws74 matches at 0.91 with a camera (azimuth 167) close to the solved one (169). aws76 shows another weapon fit (plain arm, steel axe,
  no saw motor), so it has its own build, `spec_axe.json`, from the same script and on the same chassis. It scores 0.92 there.
- `spec_axe.json` swings its arm for real: arm and pinion are a `gears` pair. That check found the arm root hitting the pinion past about
  33 deg of swing, so the root is now cut back along the pinion's path.
- The arm is held at rest in `spec.json` because the kinematics checks handle one moving stage and the saw needs it.
  `build_refined.py --swing` writes a second spec whose arm turns 0..85 degrees; its inner sweep check found no collision.
- The arm is slender. When the motor shaft was drawn as its own part, `arch.fork_stiffness` put the tip at 12 mm of flex for a 147 N
  hit (nylon, 80 mm lever). The shape follows the photo, so it was not thickened. The check does not run without that shaft part.
- `sharp_corners_ok` is set on five printed parts with a reason each. Screw posts and wall-to-floor corners are blended in the geometry.
- The plough was a 1.8 mm skin held only by two tabs 64 mm behind the lip: 73 MPa under 300 N at the tip, nylon yields at 22 across layers.
  Now the front 14 mm is solid and four ribs lean on the tub nose, and `arch.blade_root_stress` gives 10 MPa. An earlier form of that
  check also cut the thin tip 8 mm behind the lip and gave 17 there. The lip angle in the photos limits how thick it can get.
