# The Golden Nuggets: how the numbers were found

One photo exists (`reference/the_golden_nugget.aws67.webp`). `src/nuggets/params.py` holds the numbers; `make_spec.py` writes `spec.json` (don't edit that by hand).

**Camera.** Pinhole camera and the robot's sizes fitted together, using left / right symmetry: plate screws, corners of the rim, slope edges, hub centres, hinge. Landmarks land within about 3 px on the 1660 px photo. Camera: azimuth 125.7, elevation 31.5 (0 = robot's right, 90 = front), about (-144, 200, 164) mm from the middle of the floor. So the camera stands at the robot's front LEFT, which agrees with the label `front_left_iso` in REFERENCE.json. The labelled elevation (45) is rounder than the solve; it was left alone.

**Scale (assumed).** A photo alone gives no size. The feet of the two front pods are taken as 101.6 mm wide together, the 4 inch cube of the AWS rules of that event. Wheels then come out at 21.8 mm.

**Read from the photo:** body outline, front slope and corner facets, lid and its nose, hinge knuckles, two top plates with two screws each, wheel size and pitch, one gear on every wheel plus an idler between wheels. The lid stands about 3.5 degrees open in the photo, so its rear edge is 4 mm high (`pose`).

**Not visible, chosen here:** motors (one N10 gearmotor per side on the middle axle, geared to the other wheels), servo pushing the lid up from below, battery, receiver / speed controller, switch, wiring, belly and rear face, how the wheels are held on (screws as axles).

**Mechanism.** The lid is hinged at the front, at the foot of its nose, and its rear edge lifts.

`DESCRIPTION.md` is an older text made before this solve. Where the two differ, this file is right.
