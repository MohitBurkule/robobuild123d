# Ice Breaker Junior: build notes

Rebuilt from scratch on 2026-12-23 as parametric build123d code. The earlier template and kit drafts are gone from the
folder and stay in git history.

## State
- Full verify: 24 blockers, 149.8 g of 150 g (60 parts, 34 screws).
- Photo check (pass mark 0.87): aws74 0.87 (just under), aws76 0.82, aws77 0.89. With freely solved cameras
  (`photofit/overlay.py`): 0.91, 0.87, 0.92.

## Blockers left
- 11 `mfg.sharp_internal_corner`, one per printed part. Most corners at screws have a 45 degree gusset; short ends of
  gussets, insert bore floors and the feet of bosses are still sharp.
- 4 `mfg.thin_wall` (tub, both arms, cover) and 2 `geom.tiny_edge` (tub, arm_l): slivers, partly made by those gussets.
- 2 `assembly.blocked`: both ESCs. The rear outer lid posts hang over them and the front lid posts stop them sliding clear.
- 1 `contain.wire_line_of_sight`: the receiver to weapon ESC lead can be seen through the weapon opening.
- 2 `likeness.silhouette`: aws74 and aws76.
- 1 `likeness.weapon`: REFERENCE.json says the weapon is 35 % of the robot's width. The photos show one 3 mm disc, 3 %.
  The label was left alone.

## Known differences from the photos
- The blue switch sits near the disc in the photo (about x 14, y 8). The battery is there, so ours is in the right bay.
- Disc bolts are left out: the disc is bonded to the shaft and the motor bell.

## Lessons
- Rounding corners after the fact with kernel fillets breaks solids or crashes. Flat gussets are safer, but blocks drawn
  with a sloped foot from the start (`shapes.footed`) work best.
- Check every added gusset against the neighbour part: a 0.1 mm overlap locks a whole module in the assembly check.
