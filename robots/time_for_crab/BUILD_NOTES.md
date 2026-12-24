# Time for Crab!: build notes

`src/crab/params.py` holds every size, `make_spec.py` writes `spec.json`, `tools/photo_solve.py` is the camera solve the
outline comes from.

## How the robot works
A sideways grabber, not a lifter. Two arms with crab claws turn about vertical M3 screws at the lid's front corners. A 7 mm
tube is clamped in each arm. An M5 leadscrew, left hand thread on one half and right hand on the other, runs in both tubes
and pulls the claws together or pushes them apart.

Evidence: the brass thread shows between gearbox and tube in aws71; the arms stand 3 to 9 degrees more open there than in
the other photos; claw height never changes. The builder describes a leadscrew on an N20 motor and a "floating gearbox
that's prevented from turning by the chassis" (forum.bristolbotbuilders.com/t/211).

## Decisions
- **Gears**: module 1.25, 8:11, tips cut back to 0.9 module. The first pair (module 0.75) had 0.55 mm teeth, too thin to print.
- **Claw motor** stands on its narrow side, so a driver passes the big gear to its lower and upper face screw.
- **Taking it apart**: lid off, then arms, tubes, leadscrew and gearbox lift off the two posts in one piece.
- **Rear lid screws** sit 5.2 mm deep. The photos show dark holes; the depth is a guess.
- **Switch** is in the middle of the rear wall with a screw on each side (aws73). It slides sideways.

## Guessed, not visible in the photos
Drive motors (N10, 1000 rpm), battery (2S 180 mAh), board (Malenki Nano), gear sizes, everything inside the tub.

## Limits
- Jaw is drawn as in aws67. The other photos show the arms a few degrees off.
- aws73 is not scored: the robot was solved from it, but it has no clean mask.
- Stuck when flipped, as built: the claws stand above the wheels.
