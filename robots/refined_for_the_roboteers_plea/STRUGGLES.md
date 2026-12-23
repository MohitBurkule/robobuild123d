# Refined for the Roboteers Pleasure: build notes

- Rebuilt from scratch in `src/build_refined.py`; `spec.json` is its output (`python src/build_refined.py`, then `robot fasteners spec.json --fill`).
- Dimensions come from `src/camera_solve.py`: 22 + 19 hand-picked points in aws74 and aws76, solved together with both cameras.
  Rms error is 11 and 14 px on photos about 1400 px high. The photos give no absolute size, so the scale is an assumption.
- aws74 matches at 0.91 with a camera (azimuth 167) close to the solved one (169). aws76 stays at 0.72: it shows another weapon fit
  (axe head, plain arm, no motor) with the arm swung about 32 degrees. The same body with the arm swung that far scores 0.83.
- The arm is held at rest in `spec.json` because the kinematics checks handle one moving stage and the saw needs it.
  `build_refined.py --swing` writes a second spec whose arm turns 0..85 degrees; its inner sweep check found no collision.
- The arm is slender. When the motor shaft was drawn as its own part, `arch.fork_stiffness` put the tip at 12 mm of flex for a 147 N
  hit (nylon, 80 mm lever). The shape follows the photo, so it was not thickened. The check does not run without that shaft part.
- `sharp_corners_ok` is set on five printed parts with a reason each. Screw posts and wall-to-floor corners are blended in the geometry.
