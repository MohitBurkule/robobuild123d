# Blue Terror: how the numbers were found

One photo exists (`reference/blue-terror.aws72.webp`). `src/blue_terror/params.py` holds the numbers; `make_spec.py` writes `spec.json` (don't edit that by hand).

**Camera.** Pinhole camera and the robot's sizes fitted together, using left / right symmetry: lid screws, scoop screws, lid and scoop corners, wheel rims and hub holes. Most landmarks land within 3 to 7 px on the 1469 px photo. The camera stands at the front right, azimuth 50 to 58, elevation 35 to 42 (0 = robot's right, 90 = front), which agrees with the label `front_right_iso` in REFERENCE.json.

**Scale (assumed).** A photo alone gives no size. The scoop is taken as 101.6 mm wide, the 4 inch cube of the AWS rules of that event. The wheels then come out at 33 mm and the lid at 68 x 90 mm.

**Read from the photo:** tub outline, two lugs that carry the scoop, rear motor bay that is lower than the lid and has an ear each side, lid with five screws (three at the rear, two at the front), scoop as one bent sheet with a flap folded back at each end and four screws, wheel size and pitch, ribbed tyres, open hub middle with round and flat pegs behind it, black tape with the name in blue marker, battery across the front.

**Clear and green.** Lid and scoop are clear polycarbonate. The green in the photo is the floor seen through them and mirrored in the black wheel faces; the wheels are black.

**Scoop brackets.** Two plain blue triangles in front of the tub, the same width from top to foot, two screws each. The photo shows them through the clear scoop with nothing beside their feet. `renders/front_right.png` is the model from the photo's side with lid and scoop drawn see-through.

**Not visible, chosen here:** motors (four N10 gearmotors, middle and rear axles), the front wheels running free on screws (the battery takes their motors' place), receiver / speed controller, belly switch, wiring, rear face and belly, the bridge that holds the middle motors down, hollows in the lugs and posts for weight. The scoop sheet is 2 mm so that its lip holds the 300 N hit of the verifier.

`DESCRIPTION.md` is an older text made before this solve. Where the two differ, this file is right.
