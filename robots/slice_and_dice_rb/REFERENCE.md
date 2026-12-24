# Slice and Dice, the box with the vertical bar: reference and build notes

Photo: AWS fan wiki, page `Slice and Dice` (https://aws.fandom.com/wiki/Slice_and_Dice), `File:Slice and Dice.aws72.jpg`, right-hand
robot. The left-hand robot, the triangle with the horizontal bar, is `robots/slice_and_dice`.

The two robots are one cluster entry and share 150 g. This one is modelled at half the limit (`cluster: 2`, 75 g), like the triangle.

`python3 robots/slice_and_dice_rb/make_spec.py` writes `spec.json`; the numbers are in `src/rbbot/params.py`.

## Read from the photo
Both robots stand on the same table in one picture. One pinhole camera was fitted to the triangle, whose sizes are known, and to
this robot on the same floor plane, so the triangle gives the scale. All corners, lid screws and bar tips fit within 2 pixels
of 2000.

- Box 92 x 45 mm, 19 mm high, 2 mm off the floor; wheels 25 mm across and 6 mm wide, near the back of the ends.
- Slot 16 mm wide, open to the front and below; the lid steps back beside the motor mount.
- Bar: 45 mm tip to tip, arc-shaped tips, two holes in each arm: the same plate as the triangle's bar.
- Motor: 14 mm bell, so an 1104 or 1106 size outrunner; the bolts sit on a 9 to 10 mm circle and are turned about 60 deg.
- Two forks, 10.5 mm wide, each with a flange towards the slot and one screw; a 3 mm plate tine off centre in a slot at the tip.
- Four lid screws (modelled within 0.4 mm of the photo, so that their posts stand clear of the walls), two eyes, the opening beside each wheel where the gearmotor drops in, an opening low in the left end wall.

One number is not settled: how far the bar sits along its axis. A bar 1 mm nearer the camera and 1.4 mm higher looks the same.
It was placed so that its tips clear the floor and it runs between the slot's wall and the motor.

`DESCRIPTION.md` in `robots/slice_and_dice` calls the image's left side the robot's left. The robot faces the camera, so it is its
right: the bar is on the right of the motor, the mount on its left.

`REFERENCE.json` says `position: middle` for the weapon: in the photo its axis is 14 mm in front of the middle of the box, with the
forks reaching 32 mm further than the box.

## Chosen, because no photo shows it
- Everything inside: N10 gearmotors, 2S 180 mAh battery, receiver board, weapon ESC, and how each is held.
- The opening in the left end wall holds the power switch. In the photo it is one larger hole between two small ones; the
  switch is turned to slide forwards and back, because up and down could switch off in a hard landing.
- Bar and tines in 3 mm titanium. The photo shows bright metal; steel would go over 75 g.
- Turned hub that clamps the bar to the bell with two M2 screws.
- Two locating pegs behind each fork, the foot and floor groove of the motor mount.

## Differences that remain
- The lid is one part. The photo shows a seam behind the bar, so the real lid has two halves.
- Screws are black in the photo on the lid and the forks, and steel-coloured in the renders.
- The AWS64 robot of this pair (dark blue, narrow slot, one wide scoop with a window) is another design and has no model.
