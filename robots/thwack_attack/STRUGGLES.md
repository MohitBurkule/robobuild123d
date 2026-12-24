# Thwack Attack: what was hard

- One camera solve over all three photos (pose/solve.py) settled the wrong view label, the size and which side each part is on.
- Scale: photos have none. The 4 mm M2 pan heads give 1.25 mm per solve unit; body plus forks is then 144 mm.
- The arm lies back in the photos but must be up for the 150 mm size check. Screws do not follow a joint's default angle, so the
  arm is modelled upright and `REFERENCE.json` `pose` turns it 90 degrees for the photo match.
- A quarter turn of a 26-tooth sector is 6.5 teeth, so the pinion phase is half a tooth off between the two poses.
- Belt stretch is judged on the pulley part's outside size: keep pulley and wheel hub as separate, keyed parts.
- Round the tub's rooms in plan (2D) first, then the floor edge. One 3D fillet call on the whole cutter skipped edges silently.
- Arm motor and pinion leave upward together; that needs an open shaft slot through the right cheek.

Not visible in any photo, so chosen: battery, receiver, ESC and gearmotor layout, motor type (TC1404; the real one looks like a flatter
2004, which is not in the catalogue), titanium for forks and hammer plate (steel would go over 150 g), blade windows behind the cap.
- The three hammer screws sat in clearance holes in the printed arm and held nothing. Pilots now run right through the bosses; a blind one leaves a 0.3 mm floor. The weapon lead passes an eye in the hammer plate, clear of the turning bell.
