# Tritongue: reference images

Source: https://aws.fandom.com/wiki/Tritongue
- `reference/tritongue.aws71.webp`: wiki file `Tritongue.aws71.jpg`
- `reference/tritongue.aws73.webp`: wiki file `Tritongue.aws73.jpg`

## Camera solve
18 landmarks and two pinhole cameras in one least-squares fit, robot assumed left/right symmetric.
aws71: azimuth 37, elevation about 30. aws73: azimuth 11, elevation about 61.
Scale: M3 button head 5.7 mm; the plates then come out 4.0 mm and the bearing flange 8.1 mm.

## Labels corrected
- aws71 was "front_left_iso", elevation 45. The nearest plate, with the switch, is the robot's right one: the solve only
  converges right-handed that way, and the claws point forward with that plate on the right. Now `front_right_iso`.
- The robot type was "lifter"; the photos show a belt-driven drum.

## Not scored
aws73 is not in `photos`: both automatic masks fill the grey table between the claws and the tongues, so an outline score
would compare the robot with the floor. It was used for the camera solve only.
