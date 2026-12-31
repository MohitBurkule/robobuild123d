# Vector: sizes taken from the photo

One photo (`reference/vector.aws71.webp`, seen from the front right). Camera and shape were solved together from hand-picked
points; the camera and every point with its error are in `reference/cameras.json`. Scale comes from the lid screw heads
(3.7 mm, M2 button) and agrees with the 13.5 mm teeth and the 31 mm wheels.

| Feature | Photo | Model |
|---|---|---|
| Wheel radius, outer face from the centre | 15.6, 39.1 | 15.6, 39.4 |
| White tub, half width | 31.5 | 31.6 |
| Fork tip: distance ahead of the wheel axle | 106.9 | 107.0 |
| Weapon axle: ahead of the wheel axle, height | 90, 29.6 | 90, 29.8 |
| Teeth: size, outer face from the axle | 13.5, 25.8 | 13.5, 25.8 |
| Horn tip: ahead, height | 77.3, 57.4 | 77.6, 57.2 |

What the photo does not show, and is our choice:
- **Second tooth row.** The photo shows one row of three teeth. One row alone puts the drum 6 mm out of balance, so the model
  has a second row on the hidden side.
- Everything inside the tub, the rear switch, the left side and the underside. The uprights are separate plates printed flat,
  so the layers do not split around the axle.
- Lock pin (red): through the left upright into the drum, taken out to fight.

Known weak points (warnings in the verifier): it does not drive upside down, printed screw threads wear, and the 180 mAh pack
runs above its 40 C rating at full load (10 A). The printed forks would break under a 300 N hit on the tip (about 125 MPa
against 22). The photo shows the real ones printed in this shape, so they stay; `printed_front` in the spec records that.

`python3 robots/vector/make_spec.py` writes `spec.json`; the parts are in `vector.py`, tub and lid from
`robot.cad.chassis`. Every size and catalogue id is in `src/vector_bot/params.py`: change a master there and run it again.
`ONESHOT.md`, `verify_r*.txt`, `pose/` and the older images in `compare/` belong to the first kit draft and are history only.
