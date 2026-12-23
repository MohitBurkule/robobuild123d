# DiveBomb: rebuild notes (2026-12-23)

Rebuilt from scratch; the earlier kit model was a generic box. Sizes in `src/divebomb/params.py` come from a pinhole
camera solve of the one photo (`pose/divebomb.aws67.camera.json`).

- **Likeness.** The photo is a close-up (camera about 210 mm away). The check, which now fits a perspective camera, gives
  0.91 (needs 0.87). Through the separately solved camera the same model gives 0.93, see `compare/perspective_overlay.png`
  (purple = both, red = model only, blue = photo only).
- **Taking the arm off.** Its gear sector is in mesh with the servo gear, so a pull straight up or forward clashes. With
  the pivot pin out it leaves along the line from gear to pivot; `teardown` in the spec says so. No overlap is waived.
- **Gear tooth roots.** The arm's module 1 teeth have gaps about 1 mm wide, so the 1 mm root radius rule cannot be met
  there. That is the one `sharp_ok` entry.
- **Tub mesh.** A switch post edge that lands exactly on the seam of the idler boss leaves the mesh open by one edge. Keep
  them apart (`SWITCH_POST_HALF`).
- **Leads to the motor on the hinged arm.** The router only searches inside the box round `structure` parts, so with the
  arm labelled `weapon` the space round it did not exist. The arm is now `structure` (it is the load-bearing beam, as on
  Disector) and still carries its joint and weapon block, so its full 112 degree sweep still blocks wires. The leads run
  behind the arm, outside that sweep, as in the photo.
- **Blade.** Build it in its own frame with the origin on the spin axis; in world coordinates sweep, balance and tip
  speed all came out wrong.
- **Guesses (hidden in the photo):** right side, rear, belly, internals, and the two blade corners behind the motor
  (placed so the blade balances).
