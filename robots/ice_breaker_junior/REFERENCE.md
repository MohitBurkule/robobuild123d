# Ice Breaker Junior — reference images

Source: AWS (Antweight World Series) fan wiki page `Ice Breaker Junior` (https://aws.fandom.com/wiki/Ice_Breaker_Junior). Photos are taken from files named for this robot, newest events first. Images only; no CAD in this PR.

- `reference/ice_breaker_junior.aws74.webp` — wiki file `File:Ice Breaker Junior.aws74.jpg`
- `reference/ice_breaker_junior.aws76.webp` — wiki file `File:Ice Breaker Junior.aws76.jpg`
- `reference/ice_breaker_junior.aws77.webp` — wiki file `File:Ice Breaker Junior.aws77.jpg`

## Measured size

No drawing exists, so sizes come from the photos. `photofit/landmarks.json` marks the same points in the three photos and
`photofit/cameras.json` holds the camera solved for each. The scale comes from parts of known size (screw heads, motor).
`python3 photofit/overlay.py` redraws the model over the photos. Main numbers in `src/ibj/params.py`:

- tub 76 mm wide in front, 50 mm long, lids at 24.4 mm
- wheels 31 mm across, one per side at the rear, inside round guards
- disc 36 mm across, 3 mm steel, axle 30 mm above the tub's datum
- fork tips 66 mm ahead of the datum; the body rests 4.3 degrees nose down on them

The three photos show the robot at three events. Small parts differ between them.
