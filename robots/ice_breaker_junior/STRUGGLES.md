# Ice Breaker Junior: build notes

Rebuilt from scratch on 2026-12-23 as parametric build123d code. The earlier template and kit drafts are gone from the
folder and stay in git history.

## State
- Full verify: 0 blockers, 149.6 g of 150 g (60 parts, 34 screws). The estimate runs from 130 to 169 g, so weigh real parts.
- Photo check (pass mark 0.87): aws74 0.90, aws76 0.87 (just over), aws77 0.93.
- `spinner.reach` is a warning here, not a blocker, because the robot is a sourced copy.

## Known differences from the photos
- The blue switch sits near the disc in the photo (about x 14, y 8). The battery is there, so ours is in the right bay.
- Disc bolts are left out: the disc is bonded to the shaft and the motor bell.
- aws76 shows the far fork about 3 mm higher than the near one. Ours are mirror images.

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
