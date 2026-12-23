# Jiggy Sawdust: what the model copies

Sources: wiki photos `aws62` (best), `aws63`, `aws60` in `reference/`. Low resolution, clear plastic: edges are faint.

## Size from the photos
One camera fit over about 40 points seen in both `aws62` and `aws63` (residual about 1.5 px) gives a single robot. From it:
side walls at x ±41, wheels Ø30, blade pivot at (y 22, z 52), nose tip y 75.6, top edge z 58, blades 55 mm long.
Camera `aws62`: azimuth 88, elevation 41, roll 9.5. Camera `aws63`: azimuth 124, elevation 35.

## What is where
- Clear box open at the front, sloped rear wall, tab on its rear left edge.
- Folded aluminium V nose, aluminium plate on the robot's left, taller clear plate on its right, black button screws.
- Two black jigsaw blades outside a clear yoke, swung by a servo on the pivot axis. Folded down in `aws62`, raised in `aws63`.
- Two block-tread wheels.

## Not visible, decided here
- Saw drive: the photos show a servo behind the cross bar, not how it is coupled. Modelled as a direct drive yoke.
- Axle at y 17.5; the photo fit says about 24.7. Moved back so the centre of mass sits ahead of the axle.
- Floor plate, steel plate under the nose (balance), motors, battery, ESC and wire routes.
- The steel chain on the cross bar in `aws62` is left out.
