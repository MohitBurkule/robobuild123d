# AntiC: where the shape numbers come from

Photos (from PR #107):
- `antic_ref.png`: the black competition robot, cut out. This is the build that is modelled and the only photo that is scored.
- `antic_internals_1.png`, `antic_internals_2.png`: an earlier white prototype. It is another build, so it is used for the mechanism only and is not in `photos`.

## Handedness
The fill valve, the nose and the top face the camera in `antic_ref.png`; the nose points to the lower right of the image, so the camera
stands at the front right of the robot (azimuth about 33 degrees, elevation about 28 degrees). The declared view is `front_right_iso`.

## Camera and shape solve
28 points (wheel axles, rail corners, plate corners, screws, hinge, tank and valve centres, flap corners) were marked by hand and solved
together with one pinhole camera per photo (least squares, left/right symmetric body). The result was checked against the wheel, tank and
wall-hole outlines. Error of the marked points: 1.4 px rms on `antic_ref.png` (37 marks), 1.4 px and 3.1 px on the prototype photos (11 each).

| Point, before the scale step (mm) | x | y | z |
|---|---|---|---|
| rear axle / idler / front axle at the rail | 44.0 | -24.4 / -9.7 / 4.9 | 10.3 |
| front lower rail screw | 44.0 | 38.0 | 5.2 |
| flipper plate, rear corner | 24.0 | -3.1 | 41.9 |
| flipper plate, front corner | 42.8 | 37.0 | 12.8 |
| skirt tip | 44.6 | 61.2 | 0.7 |
| tank end | 30.9 | -16.1 | 21.5 |
| fill valve | 34.1 | -0.3 | 25.8 |
| rear flap, bottom corner | 33.0 | -39.7 | 15.1 |

## Scale
Photos fix proportions, not size. The size is **assumed**: everything is scaled by 1.05 so that the body fits the old 101.6 mm cube, which
also makes a standard N10 gearmotor, a 26 mm tank and M2 screws fit where the photos show them.

## Read from the photos, and guessed
- Read: wheel positions, gear between the wheels, rail outline and its four screws, plate and titanium outline with six screws, frosted clear skirt with a green-tinted edge
  (modelled as 1 mm polycarbonate),
  tank across the robot in ring walls, blue hex fill valve, open battery deck, sloping rear flap.
- Guessed (not visible): ram size and mount, 3-way valve, ESC, switch and battery place, tank volume and wall, all inside ribs and screw posts.
- Battery: the photo shows leads, a red plug and the top of the tank through the open bay, and no pack. Where the real pack sits cannot be seen.
  Ours fills the rear bay because nothing else in our layout holds a 2S 180 pack; it is in black heat-shrink, so it does not stand out.
