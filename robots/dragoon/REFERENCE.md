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
| AWS74 | fork, 3 mm titanium | 636 MPa | 830 MPa | holds, below the 1.5 margin |
| AWS74 | right front pod, nylon | 18 MPa | 22 MPa | holds, below the 1.5 margin |
| AWS76 | prong, 2 mm titanium | 4296 MPa | 830 MPa | bends; a prong this long and thin cannot pass |
| AWS76 | left front pod, carbon-filled nylon | 21 MPa | 28 MPa | holds, below the 1.5 margin |
| AWS76 | right front pod, carbon-filled nylon | 11 MPa | 28 MPa | holds |

The forks look like steel in the photos. Titanium is used because it is stronger at the same mass.
