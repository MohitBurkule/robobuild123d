# Slice and Dice: reference and build notes

Photos: AWS fan wiki, page `Slice and Dice` (https://aws.fandom.com/wiki/Slice_and_Dice). Images only.

| Folder | Photo | Build |
|---|---|---|
| `robots/slice_and_dice` | `File:Slice and Dice.aws72.jpg` (left robot) | black, short nose, blue motor cap |
| `robots/slice_and_dice_aws64` | `File:Slice and Dice.aws64.jpg` (right robot) | light blue, long nose, bare motor |

Slice and Dice is a cluster of two different robots that share 150 g. The triangular horizontal spinner is modelled,
at half the limit (`cluster: 2`, 75 g), in these two folders. The other robot, a box with a vertical bar, is `robots/slice_and_dice_rb`
(AWS72 build).

`python3 robots/slice_and_dice/make_spec.py` writes both specs. Both use the solids in `src/slicedice`; the numbers that
differ between the builds are the two rows of `BUILDS` in `params.py`.

## Read from the photos
One pinhole camera was fitted to each photo from plate corners, screws, eyes and wheels, with the motor's 9 mm screw circle
as the scale. Found that way: outline, window, screws, eyes, switch, wheels, bar shape and angle, struts, cable hole.

| | distance | left/right of straight ahead | above |
|---|---|---|---|
| AWS72 | 263 mm | 26.6 deg | 40.6 deg |
| AWS64 | 398 mm | 30.5 deg | 42.4 deg |

## Chosen, because no photo shows it
- Everything inside the tub: N10 gearmotors, 2S 180 mAh battery, receiver board, weapon ESC and how each is held.
- Weapon motor: a 1404 outrunner, picked for its 9 mm screw circle and its size.
- Bar in 3 mm titanium. The photos show metal; steel would go over 75 g.
- Turned hub that clamps the bar to the bell with two M2 screws from below.

## Differences that remain
- AWS64's bar is half steel, half brass and hooked at one end; the model is one colour and symmetric.
- AWS64 has a band of black tape round one arm; it is not modelled.
- AWS64's switch slot is longer than in the photo, so that the bought switch can be reached.
- The plate and motor screws are black in the photos and steel-coloured in the renders.
