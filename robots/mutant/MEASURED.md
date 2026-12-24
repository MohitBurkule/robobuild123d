# Mutant: what was measured from the photos

A camera (azimuth, elevation, roll, focal length, distance, shift) for each of `aws72` and `aws74` was solved together with one shared
box model (hull, front bend, weapon slot, skirts, foot windows, guard fins). 41 named points, 7.7 px rms on 1200 px photos.
Photos give proportions, not size: the scale is set by assuming 104 mm over the side walls.

| feature | mm | feature | mm |
|---|---|---|---|
| lid length | 71 | hull height, lid top to floor | 45.4 |
| front bend below the lid | 21 | lower front set back | 10.4 |
| weapon slot width | 9 | skirt tip ahead of the front | 8.6 |
| foot window, x | 22 to 47 | foot window, y | -30 to -61.5 |
| guard fin height | 20.4 | fin peak, y | -13 to -19 |
| camshaft nut, y / below lid | -50 / 22 | guide rod, y / below lid | -50 / 6.4 |

y is measured from the front plate's face. The camshaft sits 4 mm further forward in the CAD so the feet clear the rear wall screws.

## Cameras
| photo | azimuth | elevation | declared |
|---|---|---|---|
| aws72 | 28 | 34 | front right |
| aws74 | 138 | 27 | front left, 25 (was 45) |

The declared elevation of `aws74` was 45, read by eye. That does not agree with the solve. With the elevation pinned and all else free:

| elevation | 20 | 25 | 27 | 30 | 35 | 40 | 45 |
|---|---|---|---|---|---|---|---|
| rms on aws74, px | 18.9 | 9.5 | 8.1 | 10.4 | 19.7 | 29.8 | 39.5 |

The depth-based fit in `pose/mutant.aws74.pose.json` says 35, so the two estimates differ, but both rule out 45. The label is now 25, the camera ring
nearest the solve. This matters for the likeness check: the photo scores 0.76 at ring 45 and 0.86 at ring 25.

## Two builds
`aws76` is a different build of the robot (white, round nose, other foot windows, no side fins). This CAD copies the blue build of
`aws72` and `aws74`. The white photo stays in `reference/` as background and is not scored; it scored 0.61 against the blue CAD.

## Guessed, because no photo shows it
- Inside the pods. Seen: three white feet per side with green tread, one steel rod and one nut through the side wall, a toothed black
  part and a red disc in the foot window. Read as: gearmotor, spur gears, camshaft with three eccentrics at 120 degrees, guide rod.
  `gait_check.py` turns that linkage through a full revolution and measures the clearances.
- Electronics, battery and wiring positions, the weapon motor type.

## Name label

White strip with MUTANT in black on the left front plate, read from aws74 with the plate's four flat corners as the scale:
strip 37.8 x 12.9 mm, 3.1 mm in from the slot side and 2.4 mm below the top edge; letters 5.7 mm tall, about 29.5 mm long.
The font (DejaVu Sans) is a stand-in, the scratches in the photo are not copied.
