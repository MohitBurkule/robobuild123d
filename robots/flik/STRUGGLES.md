# Notes from the rebuild

- The first model hinged the plate at the front top edge. All three photos show two M3 bolts at the REAR of the deck: lid, arm and
  plate are one flipping part. Look for the pivot bolts before choosing the mechanism.
- Scale came from the two black switch screws (15 mm apart on the BBB ant switch). Check: the solved robot is 97 x 98 mm, just
  inside the old 4 inch cube, and the hinge bolts come out as stock M3x20.
- The arm sits 3.8 deg higher in the AWS 74 photo. Without that freedom the solve missed by 25 px, with it by under 9 px.
- The nose cavity gave sharp corner blockers in every version that filleted the finished tub. Rounding the cutters first and keeping
  the side screw bosses out of the sloped corner fixed all of them.
- Two holes whose edges touch exactly (switch window and screw hole) leave the mesh open. The message is `integrity.solids`.
- The tub is a `robot.cad.chassis.Chassis` (`CHASSIS` in `src/flik/parts.py`); the sloped nose goes in as `block` and `room`. Tried:
  `FRONT_X=46.2 MOTOR=n10_2200rpm_6v`, full verify, 0 blockers.
