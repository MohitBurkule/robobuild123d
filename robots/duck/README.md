# Duck(ling)

Servo flipper, direct drive: the CS07 output shaft is the panel hinge, a 3 mm dowel carries the other side.

- `src/duck/params.py` masters (tagged PHOTO / CAT / STD) and relations, `src/duck/parts.py` one function per part, `robot/cad/rounding.py` rounds load corners.
- `make_spec.py` writes `spec.json` (wedge plate, photos AWS67 / AWS72); `make_spec.py fork` writes `spec_fork.json` (three-tine fork bar, photo AWS71).
- `reference/cameras.json`: solved photo cameras and landmarks the masters came from. `compare/`: model against photo outlines.

The inside is a guess: no photo shows it.

The fork bar differs from the photo in one way: AWS71 shows it printed in blue plastic, here it is blue anodised aluminium, because
the printed bar yields under a 300 N hit on the tips. Same outline, deeper tine roots.

The tub is a `robot.cad.chassis.Chassis` (`CHASSIS` in `src/duck/parts.py`): motors, battery and receiver are catalogue ids in `params.py`
and their seats follow; the tilted servo keeps its own posts. Tried: `BODY_W=102 MOTOR_ID=bbb_n20_600rpm`, full verify, 0 blockers. At
`BODY_W=101` that longer motor touches the servo (the verifier says so, the chassis check does not: it only knows upright boxes).
