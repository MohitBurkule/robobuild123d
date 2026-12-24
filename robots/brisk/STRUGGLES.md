# Brisk: what the photos say and what was hard

- **Not a rear-hinged flipper.** The plate has no hinge. The lime link runs from the lid's clevis through the plate's slot
  to a bracket under the plate, and the servo's arm is the second bar: a four-bar. DESCRIPTION.md was written before that
  and guesses a rear hinge; `src/brisk/params.py` wins where they differ.
- **Four wheels.** The AWS 76 photo shows a second tyre, its axle hole and a belt in the near tray, so `wheels` went from 2 to 4.
- **Same side in both photos.** AWS 78 was labelled front left; the open tray and the clevis sit on the same side as in AWS 76.
- **AWS 78** is a 248 px thumbnail. The plate's corners are cut a little further there and its front edge has a chip; the
  model follows the sharp AWS 76 photo.
- **The verifier turns one hinge at a time**, which breaks a four-bar, so seven part pairs carry an `allow_overlap`.
  `check_linkage.py` closes that hole: it moves arm, link and plate together through the real path and measures the gaps.
- **Guesses.** Everything inside (servo size, N10 motors, battery, wiring) is ours; the photos show only a blue servo behind the slot.
- **Rounding the tub.** Blending one connected run of edges at a time, uprights first, then a second pass, takes seconds.
  One big set makes the kernel refuse or crash.

Checks: `python3 make_spec.py`, `python3 check_linkage.py`, `python3 pose/solve_camera.py`, `robot verify spec.json`.
