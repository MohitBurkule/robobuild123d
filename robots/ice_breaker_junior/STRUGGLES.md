# Ice Breaker Junior: build notes

Rebuilt from scratch on 2026-12-23 as parametric build123d code. The earlier template and kit drafts are gone from the
folder and stay in git history.

## State
- Full verify: 0 blockers, 149.8 g of 150 g (62 parts, 38 screws). The estimate runs from 131 to 168 g, so weigh real parts.
- Photo check (pass mark 0.87): aws74 0.90, aws76 0.87 (just over), aws77 0.94.
- `spinner.reach` is a warning here, not a blocker, because the robot is a sourced copy.

## Known differences from the photos
- The blue switch sits near the disc in the photo (about x 14, y 8). The battery is there, so ours is in the right bay.
- Disc bolts are left out: the disc is bonded to the shaft and the motor bell.
- aws76 shows the far fork about 3 mm higher than the near one. Ours are mirror images.

- The photos show forks printed in one piece with the corner blocks. Ours are titanium in the same outline (see below). The
  flange beside the front screw is not on the real robot.

## Forks
- Printed nylon forks bend to 816 MPa under 300 N at the tip and yield at 22. No plastic section that fits the photos helps.
- Now milled Ti-6Al-4V: about 810 MPa against 830 at yield. That passes with almost no margin (`arch.blade_root_stress` warns).
- The visible front screw clamps the flange to the tub. Two hidden countersunk screws come from behind the front plate.
  Their heads sit in nylon, so the plastic seat gives before the titanium does.
- Paid for with titanium and aluminium screws, holes in the wheel hubs, and thinner tub walls, lid insides and guards.

## Weapon width label
REFERENCE.json said the weapon is 35 % of the robot's width. The bright rim in aws74 and aws76 is one plate, 2.6 to 3 mm at the
solved camera scale, so the label is now 0.03. The old number took in the two printed pods beside the disc, which do not turn.

## Lessons
- Kernel fillets work after the fact if edges are grouped into connected chains and a refused group is halved
  (`soften.py`). One big mixed group hangs or opens the solid. Test each result with the screw holes already cut.
- Real arcs read well in the corner check. Conical chamfers do not: their triangles look sharp.
- Check every added fillet against the neighbour part: a 0.1 mm overlap locks a whole module in the assembly check.
- Recessed countersunk heads need the recess as `sink` in the hole record. The check follows it down to 6 mm.
- To find which size is wrong, stretch the mesh one size at a time and refit all three cameras. Bigger round guards,
  larger wheels and horns that lean further forward came out of that.
