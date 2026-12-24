# Vampire build notes

Rebuilt from scratch from three photos (aws71, aws74, aws76). `DESCRIPTION.md` and `REFERENCE.md` are the earlier
photo descriptions; where their sizes or left/right differ from `src/vampire/params.py`, the params win.

**Shape.** One bundle adjustment over 35 landmarks, left/right symmetry and three pinhole cameras; most residuals are under
10 px. Azimuth/elevation: aws71 54/40, aws74 128/32, aws76 27/25. Scale: body width 101.6 mm (4 inch cube rule), which
gives a 27.7 mm motor bell; the BrotherHobby Tornado T2 in the photos is 27.5 mm.
The photos differ only in where the bar stopped, so `spec_aws74.json` and `spec_aws76.json` are the same robot with the bar turned.

**Read from the photos:** folded aluminium wall, carbon base with bat-wing front, clear top with two folded legs, asymmetric
bar with four cap screws, wheels, nuts on the carbon, front outrunner.

**Our choices (not visible):**
- Bar material: titanium, 2 mm (its edge measures about 2 mm). The same bar in steel weighs about 14.5 g more, 155 g in total.
- Motor: EMAX ECO 2207 from the catalogue stands in for the Tornado T2 (31.5 g against 30.8 g). Its shaft is also a
  separate part, so about 2 g is counted twice.
- Electronics, switch, printed cradle and printed gear brackets. A curtain and two shields on the cradle hide the boards
  from the open front; a wall in front of each drive motor can closes the gap between bracket and weapon motor (dark in the photos).

**Known weak points (warnings, not blockers):**
- The 180 mAh 40C pack is rated 7.2 A; the estimated peak is 17 A and the continuous load 9.7 A. `lipo_2s_350` (10.5 A) has nearly
  the same size and adds 9 g, 149.4 g in total.
- The bar runs only on the motor's own bearings, as on the real robot.
- The drive is slow, about 1 m/s with 1000 rpm motors.
- The VAMPIRE lettering is not modelled.
- `arch.motor_face_bolts` reads 0 mm engagement on the motor face screws; by the spec's numbers they reach 1.7 mm (drive) and
  3 mm (weapon motor).

Regenerate the specs: `python3 robots/vampire/make_spec.py`.
