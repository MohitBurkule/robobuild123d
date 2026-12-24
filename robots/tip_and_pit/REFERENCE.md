# Tip and Pit — reference images

Source: AWS (Antweight World Series) fan wiki page `Tip and Pit` (https://aws.fandom.com/wiki/Tip_and_Pit). Photos are taken from files named for this robot, newest events first. Images only; no CAD in this PR.

- `reference/tip_pit.aws62.webp` — wiki file `File:Tip & Pit.aws62.jpg`
- `reference/tip_pit.aws63.webp` — wiki file `File:Tip & Pit.aws63.jpg`

## The pair

This folder is **Pit** (aluminium flap, P-I-T, black end on the robot's left). **Tip** (clear flap, T-I-P, black end on the
robot's right) is a separate robot in `robots/tip_and_pit_tip`. Body, wheels, lid screws and drive look the same in both photos,
so Tip uses Pit's part functions with its own params.

Checked against the photos on 2026-12-24 (score 4 of 5 before, 5 after):
- Fixed: the wheels were a thick tyre round a dark hollow bowl. They are now a thin white tyre (bore 0.82 of the diameter, AWS62) round a
  white recessed face with a thin dark ring and a dark three-armed mark in the middle (AWS63).
- Fixed: the black pattern runs on over the round back (both photos). Teeth and letters follow AWS62 through the four lid screws.
- Kept on purpose: three printed lugs and a pin hold the flap. The photos show clear tape along the joint.
- Not settled by the photos: the underside, and Pit's left end wall (dark in AWS62, white in AWS63; modelled white).
