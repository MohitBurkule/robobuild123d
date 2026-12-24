# rbmk: struggles

RBMK has NO wheels and NO legs. It moves only by the gyroscopic effect and vibration of its TWO spinning weapons: changing the two spinner speeds makes the body precess and skate on its skids.

## What the model has
- Body, two spinners (`weapon`, `bar2`) with their motors, two skids. No wheel parts, no leg parts. `locomotion` is tagged "walker" only because the profile offers no other non-wheeled value.

## What the toolchain lacks: a "gyro-vibration locomotion" mode
1. `locomotion` values are roller / walker (shuffler). Needed: `gyro` (or `vibration`): movement from weapon reaction, no drive train.
2. Checks that assume wheels and fail or mislead here: `ground.wheel_floating` / stance (looks for wheel contact), drive speed / torque / pushing force (need wheel radius and drive motors), `power` drive current budget, `drive_recess`, `retention.axial` for wheels, `legal` mobility demonstration (controlled movement), the "2 drive motors" assumption in the electronics check, and the kit itself (`wheels.n: 0` works, but motors and the receiver mix are still laid out for a 2-wheel drive).
3. Fight sim: no model where translation comes from spinner speed difference and floor friction on skids; the robot is simulated as a static box with weapons.
4. Wanted check instead: with both spinners at speed, net yaw torque from the speed difference must exceed skid friction torque; and the robot must still be controllable when one weapon stalls.
5. Two weapons: the kit takes one `weapon`; the second is a hand-added part. Wanted: `weapons: [...]`.

## Rebuild from solved cameras (2026-12-23)
The kit draft (pentagon box, two wheels) was thrown away: `gen_spec.py` and `tub.py` build the robot from the sizes in `pose/`.

- Eyeballed sizes were up to 20 % off, because the photos are taken 164-300 mm away. Landmarks in three photos, one shared robot and
  a pinhole camera each settled the sizes in one go. Overlay the CAD with `pose/landmark_fit.py --score` after each change.
- The bars spin freely, so they sit at different angles in each photo. `gen_spec.py` writes those angles as `pose` in `REFERENCE.json`;
  `spec.json` parks them close to photo aws71 (within 1 deg right, 7 deg left). Two extra specs with turned bars failed the full verify:
  the locking pins only fit the parked bars, and with the right bar turned away the motor leads showed through their hole.
- The second one was a real gap: the wall is now thicker round the lead holes. A collar outside does not fit, the bell turns 1 mm away.
- The first solve left the motor height open (rms 8.1 to 9.0 px between 18 and 21 mm) and came out 7 % too small. Fixing the height to
  the known motor, and adding what must fit (bell clear of the wall, screw heads off the floor), gave sizes that can be built.
- Still different from the photos: wing fold 14.5 deg, where the photos alone say 12-14 (screw-head ground clearance).
- The outer roller plates are taken as black anodised aluminium; the photos do not settle steel or aluminium.
- Edge-by-edge fillets on the tub gave open shells. Filleting the cavity outline in 2D and extruding it is fast and valid.
