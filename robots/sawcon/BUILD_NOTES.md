# Sawcon build notes

Rebuilt from scratch from the photos. `DESCRIPTION.md` and `REFERENCE.md` are earlier photo descriptions; where they differ
from `src/sawcon/params.py`, the params win.

**Shape.** One least-squares solve over landmarks in aws67 and aws66 (same build), left/right symmetry and two pinhole
cameras, about 5 px error on a 1400 px wide image. The cameras are in `pose/`. Scale comes from the M2 lid screw heads.
Overall 110 mm wide over the plough, 24 mm wheels, 66 mm wheelbase.

**Photos.** Only aws67 is scored. aws66 is a small photo with another robot beside it, so it was used for the solve only.
aws70 is a later build (printed front, different arm ears) and is not modelled.
`REFERENCE.json` said 8 teeth (automatic label). aws66 and aws67 show a smooth loop with one hooked spur, so it now says 1.

**Read from the photos:** H-shaped orange tub, two clear lids with four screws each, notched bent plough with two screws, saw
arm with its gear, spool and motor cup, loop blade on the motor bell, orange spoked wheels, red link beside the arm.

**Our choices (not visible):**
- Only the rear wheels are driven (N10 gearmotors); the front wheels turn freely on headed axles. This saves about 15 g.
- Servo, receiver, saw ESC, battery and switch, and where they sit in the pods.
- Plough: 1 mm titanium. Blade: 3 mm steel. Its hub tab is sized by a solver so the mass centre lies on the spin axis.
- The red part is a guard fin for the switch lever, standing where the real robot has its link plug.
- The green blade lock is for the pits and comes off before a fight.
- The plough screws sit about 4 mm higher than in the photo, so their tips stay inside the tub.
- The +x pivot ear is cut short at the back, so the servo lifts out with its gear.

**Known weak points (warnings, not blockers):**
- The 180 mAh pack is rated 7.2 A and the estimated peak is about 10 A.
- The robot cannot drive or right itself upside down.
- The blade runs only on the motor's own bearings, as on the real robot.
- The lid screws thread straight into printed plastic and wear with use.

**Lessons**
- Two opposite 1.05 mm fillets on a 2.1 mm step crash the kernel; keep steps longer than twice the radius.
- `mfg.sharp_internal_corner` chains neighbouring corners. It prints the worst corner of the chain, which can be far from the
  screw. Look for the corner within 3 mm of the screw and move that one.
- A wire lane needs about 1.4 mm more width than the wire.
- The groove between the inner lid post and the servo post was too narrow to round, so the two are one block now.

**Tub and lids:** made by `robot.cad.chassis` from the plans, seats and lid ribs in `chassis.py` (`_seats`, `_lid_plan`). Try another size or motor with
`python -m robot.cad.chassis.variant robots/sawcon Y_REAR=-45.0 MOTOR=bbb_n10_1000rpm --tier full`.

Regenerate the spec: `python3 robots/sawcon/src/build_sawcon.py`.
