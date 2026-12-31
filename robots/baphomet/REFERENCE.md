# Baphomet: reference photos and how the sizes were found

Source: Antweight World Series wiki, page `Baphomet` (https://aws.fandom.com/wiki/Baphomet), files `Baphomet.aws74.jpg`, `Baphomet.aws76.jpg` and
`Baphomet.aws77.jpg`, kept in `reference/`. Images only, there is no CAD of the real robot.

## Camera solve
One shape and three perspective cameras were fitted together to landmarks picked in the photos (plate nuts, plate and skirt corners, skirt screws,
arm outline, ring centres, tooth tips, spike tips).

| photo | view from | azimuth | elevation | tooth angle at the photo |
|---|---|---|---|---|
| aws74 | front left | 116 | 31 | -42 deg (the pose drawn) |
| aws76 | front left, high | 144 | 56 | 113 deg |
| aws77 | front right | 49 | 38 | -14 deg |

Azimuth is counted from +x towards +y; the tooth angle from +y towards +z.

## Ring outline
The edge of the ring faces, traced in all three photos and turned back by each photo's tooth angle, gives one curve: tip at 22.4 mm, front down to
15 mm within 7 deg, waist 12 to 13 mm (level with the 12.8 mm drum), lobe with a sharp front corner at 124 to 138 deg and up to about 19 mm high.

## Scale
The bare weapon motor gives it: a 23 mm bell and a 12 mm bolt circle are a BE1806. At that scale the parts came out over 150 g with sensible wall
thicknesses, so the model is drawn 5 % smaller. The bought parts keep their real size.

## Differences from the photos
- The flat sides of the real rings are black and only the rim is bright. The model draws that as thin paint patches on the tooth and the lobe.
  Turn the drum to the photo's tooth angle before comparing: at the pose drawn (aws74) the teeth of aws76 look too tall, at its own angle they match.
- The two narrow windows inside each ring are a guess that balances it.
- The front wall of the tub is 5 mm further back than solved, so that the turning teeth clear it by 1.3 mm.
- The skirt's front screw is a guess; the lip hides how the real one is held.
- The spikes are drawn as thin as they look: 1.5 mm titanium bends at the root in a full 300 N hit on the tip (a warning in the verifier).
