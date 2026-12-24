# Infernal

Beetle-shaped servo lifter, 150 g class. Rebuilt from two wiki photos: `infernal.aws71` (seen from front right, lifter down) and `infernal.aws69` (seen from front left, lifter up).

`make_spec.py` writes `spec.json`; all dimensions are in `src/infernal/params.py`. Don't edit `spec.json` by hand.

## Read from the photos
- `fit/solve.py` finds both cameras and the shared corners together (`fit/solved.json`, about 1 mm). Scale: body 100 mm wide, which makes the washers 5.0 mm, a stock M2 size.
- Same lifter in both photos: two clear 2 mm fins, a black printed beam between them, an empty slot in each fin. In aws69 it is raised by 74 degrees.
- Black faceted body, thin aluminium top plate with a servo window and a tab over each motor, aluminium front plate held by two screws, clear guard outside each wheel.
- White horn with two bolts and outside nuts on the left fin; the right fin turns on its own screw.
- `fit/photo_match.py` draws the model on both photos (`compare/photo_match.png`).

## Guessed (not visible)
- Motors, battery, ESC and switch models and where they sit; the switch works through the belly.
- The low wall behind the bay, which hides the wires from the servo window.
- Bracket behind the servo that carries the right fin.

## Differs from the real robot
- The black sticker with the red eyes is left out: the verifier has no way yet to stick a decal on a front plate. It is traced and ready in the code (`STICKER` in `params.py`).
- The thin clear film that lies on the table under the front plate in aws69 is left out.
- aws69 is not scored: its raised fins are clear and the mask tool cannot see them (0.86 with the fins counted against the model). Without the clear parts the body covers that photo's mask with IoU 0.92, and aws71 with 0.94.
