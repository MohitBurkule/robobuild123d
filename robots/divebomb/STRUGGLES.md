# DiveBomb: rebuild notes (2026-12-23)

Rebuilt from scratch; the earlier kit model was a generic box. Sizes in `src/divebomb/params.py` come from a pinhole
camera solve of the one photo (`pose/divebomb.aws67.camera.json`).

- **Likeness.** The photo is a close-up (camera about 210 mm away). The flat-camera gate gives 0.69; through the solved
  camera the same model gives 0.92 (0.90 with the gate's normalisation), see `compare/perspective_overlay.png`
  (purple = both, red = model only, blue = photo only). The model was not bent to suit the flat camera.
- **Leads to the motor on the hinged arm.** The router only searches inside the box round `structure` parts, so with the
  arm labelled `weapon` the space round it did not exist. The arm is now `structure` (it is the load-bearing beam, as on
  Disector) and still carries its joint and weapon block, so its full 112 degree sweep still blocks wires. The leads run
  behind the arm, outside that sweep, as in the photo.
- **Blade.** Build it in its own frame with the origin on the spin axis; in world coordinates sweep, balance and tip
  speed all came out wrong.
- **Guesses (hidden in the photo):** right side, rear, belly, internals, and the two blade corners behind the motor
  (placed so the blade balances).
