# Tip (of Tip and Pit): reference images

Source: AWS (Antweight World Series) fan wiki page `Tip and Pit` (https://aws.fandom.com/wiki/Tip_and_Pit). Same two photos as `robots/tip_and_pit` (Pit).

- `reference/tip_pit.aws62.webp`: Tip is the left robot, seen whole from the front. Used for the likeness check.
- `reference/tip_pit.aws63.webp`: Tip is the far robot, partly under Pit's flap. Used for the wheel face, back pattern and end wall only.

## What makes Tip a robot of its own
| | Tip | Pit |
|---|---|---|
| Flap | clear plastic, rounded front corners | aluminium, square corners |
| Lid | T-I-P, black end on the robot's right, teeth lean back | P-I-T, black end on the left, teeth lean forward |
| Right end wall | black | white |

Body, wheels, lid screws and layout look the same in both photos, so `src/tip` takes Pit's part functions and dimensions
(`../tip_and_pit/src/tip_and_pit`) and changes only these points in `src/tip/params.py`.

- Kept on purpose, as on Pit: three printed lugs and a pin hold the flap. The photos show clear tape along the joint.
- Not settled by the photos: underside, the back below the axle, flap thickness (0.75 mm polycarbonate assumed), all inner parts.

The written description of both robots is `robots/tip_and_pit/DESCRIPTION.md`.
