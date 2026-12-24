# Dragoon — reference images

Source: AWS (Antweight World Series) fan wiki page `Dragoon` (https://aws.fandom.com/wiki/Dragoon). Photos are taken from files named for this robot, newest events first. Images only; no CAD in this PR.

- `reference/dragoon.aws72.webp` — wiki file `File:Dragoon.aws72.jpg`
- `reference/dragoon.aws74.webp` — wiki file `File:Dragoon.aws74.jpg`
- `reference/dragoon.aws76.webp` — wiki file `File:Dragoon.aws76.jpg`

Three builds: `spec.json` (AWS72), `spec_aws74.json`, `spec_aws76.json`, all written by `src/build_dragoon.py`.

## Front strength
Stress from `arch.blade_root_stress`, 300 N at the tip. The single forks (AWS74) and long prongs (AWS76) are ground forks:
they sit in the front pods and end on the floor. They were first named `blade_*`; the check now judges them under any name.

| Build | Part | Stress | Yield | Result |
|---|---|---|---|---|
| AWS72 | tines of both front pods, carbon-filled nylon | 169 MPa | 28 MPa | break; they would have to be about 15 mm tall, the photo shows about 6 |
| AWS72 | chisel tips, 1.5 mm titanium | 396 MPa | 830 MPa | hold |
| AWS74 | fork, 3 mm titanium | 636 MPa | 830 MPa | holds, below the 1.5 margin |
| AWS74 | left front pod, nylon | 7 MPa | 22 MPa | holds |
| AWS76 | prong, 2 mm titanium | 4173 MPa | 830 MPa | bends; a prong this long and thin cannot pass |
| AWS76 | left front pod, carbon-filled nylon | 5 MPa | 28 MPa | holds |
| AWS76 | right front pod, carbon-filled nylon | 26 MPa | 28 MPa | holds, with little margin |

The AWS72 tines stay as printed: `dragoon.aws72.webp` shows layer lines across the plate and both slim tines (`printed_front` in the spec).
The forks and tips look like steel in the photos. Titanium is used because it is stronger at the same mass.

## What each photo changes
Wheels: one hub with three windows and one ribbed tyre in all builds, black at AWS72, white on blue at AWS74/76. The white
tyres look smoother in the photos than the ribbed one here. The ring's rest angle follows each photo: tooth up at the front
(AWS72), tooth to the rear top (AWS74). The cheek is as wide as its round head above the bevel (AWS76).
