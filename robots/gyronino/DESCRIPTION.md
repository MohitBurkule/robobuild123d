# GYROniNO: how it is built, read from the photos

Three AWS photos (72, 74, 76) in `reference/`. All show the robot's **right side and front from above**. An earlier version
of this file read them as the left side and took the drive for a tilting gyro; the photos rule that out.

## Mechanism

One fixed cross shaft (left to right) is held by two arms, one on each side of the box. From the right arm inwards sit:

1. **ring weapon**: steel rim with one straight spoke across it and a tooth lug at each end of that spoke, bolted to
2. a **bevel gear** (about 22 to 24 teeth visible, modelled with 24), teeth facing left;
3. the **orange housing**, which bridges the motor and holds the middle of the shaft;
4. a second **bevel gear**, teeth facing right, bolted to
5. the **bar weapon**: a hook on an eye at one end, a fishtail at the other.

The motor stands upright under the housing. Its bevel pinion meshes with both gears, so ring and bar turn in **opposite
directions**. AWS 76 shows the black motor through the ring.

There are no wheels and no other actuator in sight. **Inferred, not seen:** it walks by changing the speed of the two
rotors, whose reaction and gyro torque rock it over its two feet and the rear skids.

| Photo | What it settles |
|---|---|
| AWS 72 | screws in the front of the housing; fishtail up; bar fitted the other way round, so the hook points down and forward |
| AWS 74 | full hook outline with its round eye; shape of the fishtail; cap of the left arm |
| AWS 76 | teeth on both gears facing each other across the housing; motor under the ring; straight front of the housing |

## Evidence behind the numbers

- **Cameras** are solved per photo by the likeness check (perspective, within 15 deg of the declared view).
- **Bar outline** comes from outline pixels of AWS 74 and AWS 76 projected back through those cameras onto the bar's own
  plane. Both photos agree: fishtail radius 42 to 44 mm, flare from 31 mm, hook radius 38 to 40 mm.
- **Scale** is an assumption: the ring is taken as 52 mm across, and no size of the real robot is published. All other
  sizes follow from that, so they may be off together.
- Values marked `[photo]` in `src/gyronino/params.py` are fitted to the photos; the rest follows by relation.

## Two builds

`spec.json` is the robot of AWS 74 and 76. `spec_aws72.json` differs only in the bar, turned round on the shaft, and in
the direction both weapons spin. REFERENCE.json assigns the AWS 72 photo to it.

## Not visible, decided here

- Electronics and their places in the box; the 5 mm shaft, bearings and spacer tubes; all insert positions.
- The bar's hub disc sits off centre behind the gear. It balances the bar on the shaft.
- Where the horns, floor plate and feet are screwed on.

## Where the model still differs

- The real housing is a wider drum of about the ring's size; ours is a 10 mm bridge, so more of the motor shows.
- The gap between housing and left gear is wider on the real robot, so more of its teeth show.
- The top of the real box has an open bay in front of the horns; ours is closed.
- The right arm of the real robot has two thin ribs and seems to be one piece with the box; ours is flat and screwed on.

`compare/photo_match.png` shows photo and model side by side.
