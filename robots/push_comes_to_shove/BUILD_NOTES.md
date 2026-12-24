# Build notes

Rebuild: `python3 robots/push_comes_to_shove/make_spec.py` (dimensions in `src/pcts/params.py`, parts in `src/pcts/parts.py`).

Chosen here, not visible in the photos:
- N10 gearmotors instead of N20, 1 mm floor and top, M2 screws instead of M3: all for the 150 g limit.
- Motor blocks are open below. The gearbox is held by its two M1.6 face screws.
- One printed cover pins battery and receiver to the floor. The real robot has them loose or taped.
- Switch under the floor on a 1.5 mm pad, so its lever stays above the ground when the tyres squash.
- The black name tape of Mk 1 and the extra screw in the Mk 2 front plate are left out.

Weak points of the original design, kept: the top is held by two screws only, the battery comes out through the floor
(many screws), the front plate is steep and blunt, and it clears the floor by 0.5 mm.

Masks: the robot is clear plastic on wood, so colour alone cannot find its outline. `not_robot` in `REFERENCE.json`
names the wood all round the robot, with a margin of about 1 % of the photo width.
