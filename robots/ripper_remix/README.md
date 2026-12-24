# Ripper Remix

Servo flipper of the AWS antweight class, rebuilt from the wiki photos (AWS 70, 72, 77). Only the front was ever photographed: outer facets, rails, hinge, vents and lettering follow the photos; rear wall, underside and everything inside are our own design.

![iso](renders/iso.png)
![photo, model, overlay](renders/diff_ripper_remix.aws72.png)

- `fit/solve.py` solves the three cameras and the mirror-symmetric corners together from `fit/landmarks.json`. Photos carry no scale, so `SCALE` in `src/ripper/params.py` is a choice: the smallest that fits stock N10 gearmotors in the pods.
- Shell and floor plate come from the shared generator `robot.cad.chassis`; catalogue ids are plain lines in `params.py`, parts that do not fit raise `ChassisUnfit`.
- `src/ripper/params.py` holds every dimension, `src/ripper/parts.py` the parts, `make_spec.py` writes `spec.json` (do not edit it by hand).
- Three prints: shell (pods and rails), flat floor plate that carries all the parts, hollow scoop. Nine M2 screws from below hold them together. The flipper turns on a 3 mm steel pin through both knuckles.
- The servo stands under the hinge. Horn, link and flipper form a parallelogram, so the flipper turns with the horn, 0 to 65 degrees. The verifier turns one joint at a time, so `tests/test_linkage.py` moves the whole loop and checks for collisions.
- To open: push the hinge pin out, pull the flipper up off its clip-on link, then undo the screws below.

`DESCRIPTION.md` is the older written estimate made before the camera solve; where sizes differ, `fit/solved.json` is right.

```
python robots/ripper_remix/make_spec.py
python -m robot verify robots/ripper_remix/spec.json
python -m pytest robots/ripper_remix/tests
```
