# Grandmaster Smash — reference images

Source: AWS (Antweight World Series) fan wiki page `Grandmaster Smash` (https://aws.fandom.com/wiki/Grandmaster_Smash). Photos are taken from files named for this robot, newest events first. Images only; no CAD in this PR.

- `reference/grandmaster_smash.aws69.webp` — wiki file `File:Grandmaster Smash.aws69.jpg`
- `reference/grandmaster_smash.aws72.webp` — wiki file `File:Grandmaster Smash.aws72.jpg`
- `reference/grandmaster_smash.aws73.webp` — wiki file `File:Grandmaster Smash.aws73.jpg`

## What the photos show

- aws72 and aws73 look at the robot from its front **right**. In both, the drum's four-screw face points at the camera
  and the gold ring and the motor sit behind it. aws73 was labelled `front_left_iso`; the label is corrected on that evidence.
- aws73 is not scored. The robot stands on a green stand over a yellow tray, so the outline mask fills almost the whole
  frame, and its forks wear printed feet. It was used for sizes only.
- aws69 is too small and blurred to measure. It shows the bare motor between the ring and the clear plate.

## Sizes

Two-photo camera solve (aws72 + aws73 sharing one set of dimensions, width set to 100 mm), then an outline fit to aws72.
The model is the solve times 1.16 (116 mm wide), so that catalogue N10 gearmotors and a 2S pack fit in the thin body.
The current rule is a 150 mm square.

| Size, mm | Solve x 1.16 | Model |
|---|---|---|
| Body rear, front | -25.5 to -27.3, 18.6 to 20.9 | -27.9, 18.2 |
| Body height | 13.5 | 14.2 (12 mm gearbox + two 1 mm skins + clearance) |
| Wheel radius | 17.9 to 18.8 | 18.4 |
| Drum radius | 18.2 | 15.8 (outline fit) |
| Drum axis forward | 20.9 to 23.2 | 23.6 |
| Drum axis height | about mid body | 5.4 above (outline fit) |
| Ring radius | 18.6 | 17.1 + 0.9 tooth |
| Upright forward, width | 15.1, 7.7 | 14.2, 7.4 |
| Fork length | 44 | 42.5 |
| Fork arm width, sheet | 2.1 to 2.6, 1.9 to 2.8 | 2.6, 1.5 (a thicker sheet takes thread length off the two M3 bolts) |
| Fork barb: height over the lower edge, behind the tip | 4.2 to 4.6, 12.7 to 12.8 | 4.5, 12.9 |

The fork rows are read off aws72 by turning its pixels back onto the fork's side face through the fitted camera, for both forks.

Best aws72 camera: azimuth 35, elevation 33, roll -4, 3.8 robot radii away, outline IoU 0.89.
The rear wall sits 0.9 mm further back than the fit, to make room for the battery.

## Guesses (nothing in the photos shows them)

Electronics, battery and drive motors, the lid's inner ribs, the plate's root in the tub, and hardened steel for the
gold-painted ring. The black figure on the lid is a sticker and is not modelled.
