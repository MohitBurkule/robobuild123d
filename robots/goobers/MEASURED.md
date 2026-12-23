# Goobers: measured from the photos

**Two robots, 75 g each.** The AWS wiki says Goobers is "a clusterbot made of two two-wheeled invertible wedge-users", and both
photos show the same two ("ROBOT" and "OTHER ROBOT"). The older draft's count of 4 was a guess. The CAD models one of them.

Method: `tools/photo_solve.py` fits one left/right symmetric shape and four cameras (two robots in each of two photos) to
hand-picked corners, edges and wheel outlines. Fit error 3.5 px on a 1000 px wide photo. `tools/overlay.py DIR` draws the CAD
back over the photos through those cameras (`compare/overlay_aws71.jpg`, `compare/overlay_aws72.jpg`).

Scale: photos carry no ruler. A 30 mm wheel is **assumed**. It makes the deck screw heads 3.7 mm (M2) and the switch frame 8.7 mm
long (common slide switch), so two unrelated parts agree.

| What | mm |
|---|---|
| Lip width / widest body width | 57 / 84 |
| Lip to rear edge | 81 |
| Width over the wheels | 106 |
| Deck height / pad top | 23.4 / 28 |
| Front band slope / ribbed panel slope | 19.5 / 25 deg |
| Wheel diameter x width | 30 x 8.6 |

Changed on purpose: deck screws sit 1.8 mm further in than measured (room for the gearbox); the lip is cut back 0.5 mm so it prints.

Not visible in any photo, so our own design: underside, rear face, drive, electronics, how the lid's front is held (two screws from
below). Not modelled: fight damage, the clear tape on the lip in the AWS 72 photo, the switch lever (catalogue part is a plain box).
`DESCRIPTION.md` is the older by-eye text; where it differs, this file is right.
