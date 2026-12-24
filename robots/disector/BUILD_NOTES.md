# Disector: build notes

Rebuilt from the single AWS photo. Dimensions are in `src/disector/params.py`; `python3 src/build_disector.py` writes `spec.json`.

**From the photo.** Camera solve in `pose/camera.json` (left/right pairs of screws and corners, and the round saw). The solve leaves the
scale free; it is set so that the flared front arms just fit the 150 mm square. The photo shows the front and the robot's right side.
Blue body with a sloped front and a curved back, two wheels inside the body, pearl front sheet with googly eyes, black bat-wing strip,
green deck, ridged cover, orange side bumpers, orange tine mounts with hinged forks, flared outer arms, and a six-slot segmented saw
with its motor on a swinging arm.

**Guesses (not visible).** Everything inside the body, the left side (mirrored), the curved back's screws, the servo and the arm pivot.
The servo turns the arm 112 degrees, from parked behind the robot to in front of it.

**Differences from the real robot**

- The upper front screw of each side plate sits 5 mm further forward and 3 mm lower, so the battery can be lifted out.
- The strip and switch screws sit about 2 mm further forward, for the same reason.
- The bumper and fork mount screws are moved 1 to 2 mm from the photo, and the lower screw of each flared arm about 5 mm up and inward, to keep solid plastic round each one.
- Two clamp screws in the saw, as in the photo. The saw is modelled as a plain 1 mm steel disc.
- The flared arms have a tongue in a slot of the tub, so that bending does not hang on their two screws alone.

**Service order.** Strip and deck up, cover up, servo with the whole saw arm up, battery and boards up; back off to the rear, then each gearmotor
with its wheel to the rear.

**Known weak points.** Several masses are catalog estimates and the total sits close to the 150 g limit. The fork mounts are printed
nylon, declared from the photo; a 300 N hit on the fork tips is far above what nylon carries there, so expect them to be the first part to
break. The check reports this as a warning, not a blocker, because the real robot is built this way. The estimated peak current is above
the battery's rating. The switch direction (lever to the robot's right is on) is a guess.
