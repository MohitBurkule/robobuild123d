# Pyro: sizes taken from the photo

One photo (`pyro.aws71.webp`, seen from the front right). Camera and shape were solved together from 60+ hand-read marks:
corners, straight edges, the outlines of disc, collar and motor, and left/right symmetry of pods and forks.
`python robots/pyro/fit/camera.py` puts the finished model back into that camera: 12 landmarks land 9 px off on average, 16 px
at worst (1683 px wide photo, about 14 px per mm).

**Scale (assumption).** A photo has no scale. The weapon motor's proportions fit a Repeat 2004 (24.7 mm bell, 14.8 mm long),
and that sets every size. The robot then comes out 99 x 90 mm with 22 mm wheels.

**Which side is which.** We look at the front, so the picture's left is the robot's right. The description this folder used to
hold had it the wrong way round. Proof: both forks and the pods' blunt noses point at the camera, the wheels are at the far end, and a
camera solve only closes with +x to the picture's left. So the motor and the clear upright are on the robot's left, the black
upright with the round cap and the visible slide switch are on its right.

| Feature | mm |
|---|---|
| Weapon axis: ahead of the origin, above the floor | 15.4, 30.5 |
| Disc: mean radius, over the teeth, thickness | 26.9, 28.9, 2.0 |
| Disc windows: two, radii, span | 12.3 to 21.3, 151 degrees |
| Pods: inner side, outer side, front (from the middle) | 6.3, 38.7, 30.0 |
| Deck height, tail | 17.7, 58.3 behind the origin |
| Fork: width, tip ahead of the pods | 4.5, 11.8 |
| Wheels | 22 x 6.4 |
| Side guards | 2.2 thick, toed in 2 degrees |
| Name block | 7.4 wide, top at 43.8 |

Where the model differs from the photo on purpose:
- Forks are 5.06 mm wide instead of 4.5 at the heel, so an M2 insert keeps a wall round it, and stand 2 mm proud of the pod.
- The rail dips in front of its screw and that screw sits 2 mm further back, so the head has a flat seat and meets an insert.
- Eight more small screws hold uprights and forks from below, out of the photo's sight.
- The flame cards are cut out round our longer fork heels and the uprights' feet, and end at the lid's seam. What the disc and the motor hide on the left card is left out.
- The raised letters on the name block and the tyre studs are left out.

Never photographed, so our own design: the underside, the rear wall and everything inside.
