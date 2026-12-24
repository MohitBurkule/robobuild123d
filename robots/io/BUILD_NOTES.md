# IO: how this model was made

Servo flipper, four driven wheels, copied from one photo (`reference/io.aws63.webp`). Edit `src/io_bot/params.py`, then run
`python3 robots/io/make_spec.py`. Do not edit `spec.json`.

## From the photo
- Camera and sizes come from one fit over 27 landmarks (`pose/io.aws63.solve.json`). Scale is a guess tied to the M3 dome heads: 100.5 mm wide.
- The old labels said front view and two wheels. Three tyres are visible and the hinge strap is at the near side, so the view is
  rear left and the wheel count is four. Evidence is in `REFERENCE.json`.
- The flipper is raised 69 degrees in the photo. `pose` in `REFERENCE.json` turns the arm and the horn for that comparison only.

## Differs from the photo
- The clear plastic film ahead of the flipper lip is not modelled.
- Lid screws sit 1 to 3 mm from their photo positions, because the motors are in the way.
- The small grey block and the servo linkage on the arm are too blurred to copy. A plain horn that slides under the arm replaces them.

## Guesses (hidden in the photo)
Motors, servo, battery, ESC, switch, both caps under the flipper, the underside, and the inner edge of the right lid.

## Declared exceptions
- The servo is marked `exposed`: the photo shows it through the open bay between the lids. The shut flipper covers it.
- `horn` and `arm` may overlap in the sweep check: the horn pushes the arm, but the check turns it with the arm held shut.

## Weak points
Cannot run upside down. The belly clears the floor by 0.8 mm, about 0.2 mm once the tyres squash. The plate is 1 mm titanium and
would bend in a hard frontal hit.
