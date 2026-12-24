# How the shape was measured

There is no drawing of this robot, only three photos, each showing both robots of the pair. That gives six views of one shape.

1. Corners were marked by hand in every view: lip ends, front screws, ear tips, the low point of the V, the guard and deck corners. They are in `reference/cameras.json`.
2. One least-squares solve found the shape and all six cameras (position, direction, focal length) at once. Most marks land within 5 px of the photo, the worst is 16 px (the soft edge of the green lip strip in the AWS 76 left robot).
3. Wheel diameter, width and position came from a second fit to the wheel outlines, with the cameras held.
4. The numbers went into `src/little_sytes/params.py`. Those marked `[photo]` come from this solve.

**Scale is an assumption.** Photos give proportions, not millimetres. The width was set to about 100 mm, which makes the wheels 30 mm and leaves room for N10 gearmotors.

**Result:** the CAD drawn through the solved cameras overlaps the photos with IoU 0.94 to 0.96 in all six views (`compare/solved_cameras.jpg`: photo, CAD, CAD outline in red on the photo). This is measured on the views the shape was fitted to, so it shows the fit is good, not an independent test.

The verifier's own likeness check fits its own camera to the left robot of each photo, separately from this solve. It scores 0.95, 0.95 and 0.94 against a limit of 0.87. The left robot is used in all three photos so the choice is the same everywhere.

## Not measured

Hidden parts are design choices: floor, motor cradles and straps, battery and ESC places, how the wedge is fixed at the back. The photos show the front screws, one switch screw and the outside.

## Lip thickness

The photos do not show the underside of the lip. It is 4.1 mm thick at the side guards here so that it stands a 300 N hit, and still tapers to about 1 mm at the front edge.

## Known differences from the photos

- The bright green lip is a separate strip in the photos. Here it is part of the black wedge.
- The lip bows down slightly in the middle on the real robot. Here it is straight.
- The switch has two screws here, one is visible in the photos.
- No tape and no ON/OFF sticker.
