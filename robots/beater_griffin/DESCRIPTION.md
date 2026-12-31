# Beater Griffin: what the photos show and how the CAD copies it

Frame: +x robot right (weapon motor side), +y forward (beater), +z up, z = 0 on the floor. Sizes in mm. Every number lives in
`src/griffin/params.py`; the values here are for reading only. `make_spec.py` writes `spec.json`; don't edit that file by hand.

## How the shape was measured
aws67 and aws70 were solved together: landmarks seen in both photos (lid, screws, pods, legs, beater corners, motor outline) give
one free camera per photo and one set of sizes. The scale comes from the weapon motor, whose label reads "Quantum BE1806": its bell is
23 mm across. `cameras.json` holds the cameras, `compare/` the CAD drawn over each photo through them.

The earlier description guessed the sizes from the photos by eye; the solve replaced them (wheel 41, not 30; pods 91 wide overall, not 84).

## Seen in the photos
- **Body**: white printed box behind the weapon, flat white lid, four screws, one near each corner.
- **Power link**: red two-pin plug standing in a hole in the lid, front right.
- **Cheeks**: two white plates reaching forward, top edge level with the lid, round nose; the chin is cut back, so the beater's lower
  bar shows ahead of it when it stops low.
- **Pods**: orange guards outside the wheels, long bevels on the outer edges (the lower one runs out towards the rear), a rounded rear
  corner, tapering in towards the nose, each ending in a small leg
  that slides on the floor.
- **Wheels**: orange hub with round holes, black ribbed tyre, standing slightly above the lid.
- **Beater**: one steel block. Two long bars are the striking edges, two cross webs join them, one window. The bars run on past the inner
  web on both sides of the motor bell, and two black screws hold that web to the bell.
- **Weapon motor**: BE1806, magenta bell with a black printed label round its middle (aws67), with its base on the right cheek. The other end of the beater turns on a stub in the left cheek.

## Chosen, not seen
| Item | Choice | Why |
|---|---|---|
| Rear of the body | the lid bends down over a sloped back | the rear is in neither photo; the battery has to lift straight out |
| Cheek to body | separate flat-printed plates, tongue through the front wall, 3 screws | layers lie across the hit instead of peeling |
| Bearing | MR84 against a lip in the left cheek, 4 mm turned stub | biggest that fits the seat; a side hit pushes it on the lip |
| Drive | 2 x N10 1000 rpm, dropped in through slots that tabs on the lid close | fits in line under the lid |
| Battery | Tattu 2S 300 mAh HV | fits across the back and the weight |
| Electronics | Malenki Nano, small weapon ESC | small enough for the floor under the motors |
| Pods | hollow, open below and towards the cheek, 3 screws from inside | weight; no screw heads outside, none are visible in the photos |

It is entered as not able to drive upside down: the plug stands higher than the wheels, as in the photos.
