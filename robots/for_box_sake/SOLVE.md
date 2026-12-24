# How the dimensions were read from the photo

There is one photo (aws71). A pinhole camera and one left/right symmetric set of dimensions were fitted together to hand-picked
landmarks: plan corners, crease, leading edge, wheel rims, dome screws, the two holes in the slope. Scale: 101.2 mm across the
nose at the floor (the old 101.6 mm cube, the only absolute size available). A different true width scales everything with it.

The camera looks from the front, about 28 degrees down in this fit. The likeness check fits its own camera and finds 23.

## Solved sizes (mm, floor z = 0, y forward)

| What | Photo | Model |
|---|---|---|
| half width: flat top / wheels outside / nose | 35.8 / 46.5 / 50.6 | 35.8 / 46.3 / 50.6 |
| rear face | y -43.8 | y -47.1, so that the rear gearboxes fit |
| side blocks between the wheels | y -31.4 to -15.3 | y -28.6 to -15.3 |
| nose rear edge / leading edge | y 5 / 20 | y 5.3 / 21 |
| wheels | r 9.4, axles y -5.9 and -40 | r 9.5, axles y -5.0 and -38.9 |
| dome screws, 5 mm heads | x 33, y -11.5 and -32.5 | x 30.4, y -14.4 and -29.6, clear of the gearboxes |
| holes in the slope | x 19.6, y 4.6, 2.8 mm | same x, y 5.3, 4.2 mm so a screw head sinks in |

## Not modelled

The clear tape, the scratches, the small white tag and the dents of the leading edge. The dark lines seen through the skin look
like a printed infill lattice; the model leaves infill to the slicer.

## Designed here, not visible in the photo

Everything inside: motors, battery, board, switch, floor part, posts and heat-set inserts. The photo shows screws, so the shell is
held by the four dome screws plus two sunk screws in the slope holes.
