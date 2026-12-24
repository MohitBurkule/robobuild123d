# Smart Ant 5: what the photos show and what was built

Photos (AWS fan wiki, in `reference/`):
- `aws61`: front, high, door shut. Best view.
- `aws63`: front-left, high, door shut. The near side wall is the robot's **left** one: the lip points to the lower left of the picture and
  the hinge to the upper right. An earlier version of this file called it the right one.
- `aws58`: an earlier build with a blue door, standing open. Used only for the insides (servo, link, battery, brass floor), not scored.

Frame: +X robot right, +Y forward (the lip end), +Z up, floor z = 0, wheel axle y = 0.

## Seen in the photos
- Two-wheel servo **lifter**: the whole sloped top is a grille door, hinged at the rear, pushed open by a servo through a horn and a white link.
- `fit/solve.py` solves both cameras and the shape together; most points land within 1 to 4 px. That fixes proportions, handedness and slope (20 degrees).
- Door: narrow at the hinge, bend in each side at 40 % of its length, five parallel fins, two cross ribs with ends that stand out, three rows of
  windows, narrow slots over the link.
- Body: leaning side walls (about 20 degrees), triangular shoulders, flat rear, wheel cut-outs, raised name "SmartAnt 5 V2.x" low on the left
  side, black "5" above it.
- Hinge with five knuckles, steel pin whose end shows. White ribbed tyres, blue five-spoke hubs.
- Aluminium strip across the front over a clear sheet that runs on to the floor. Brass floor and the battery and servo show through the grille.

## Chosen, not seen
- **Scale**: the photos have none. A wheelbox 100 mm wide fits the old 4 inch cube and also agrees with the size of the servo's label.
- Hinge depth is only weakly fixed by the photos; it sits 4 mm further back than the solve puts it, clear of the door's rear edge.
- Bought parts: KST DS215MG servo, 2S 180 mAh pack, two 1000 rpm N20 motors, Malenki-Nano, ant switch under the belly.
- Name and number are cut film (the real name is raised print) and are on both sides.
- Four flush screws in the lip, the screwed base panel, FR4 straps, heat-set inserts, all wall thicknesses, ABS as material.
- Door travel 70 degrees, horn 15 mm, link 21 mm. `tests/test_linkage.py` moves the closed loop and measures the clearances.

## Taking it apart
Base off from below (six screws): motors, receiver board and switch come out. Hinge pin and door screw out: the door comes off. Then the two
straps: battery and servo lift out square to the slope.

`spec.json` is written by `make_spec.py`; do not edit it by hand.
