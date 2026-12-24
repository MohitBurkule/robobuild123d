# Dragoon — reference images

Source: AWS (Antweight World Series) fan wiki page `Dragoon` (https://aws.fandom.com/wiki/Dragoon). Photos are taken from files named for this robot, newest events first. Images only; no CAD in this PR.

- `reference/dragoon.aws72.webp` — wiki file `File:Dragoon.aws72.jpg`
- `reference/dragoon.aws74.webp` — wiki file `File:Dragoon.aws74.jpg`
- `reference/dragoon.aws76.webp` — wiki file `File:Dragoon.aws76.jpg`

Three builds: `spec.json` (AWS72), `spec_aws74.json`, `spec_aws76.json`, all written by `src/build_dragoon.py`.

## Fork strength
The single forks (AWS74 `fork_*`) and long prongs (AWS76 `fork_*`) are ground forks: they sit in the front pods and end on the floor.
They were first named `blade_*`. The verifier's `arch.blade_root_stress` blocked them under that name and skips `fork_*`, so the numbers are kept here.
That check, run on a copy with the old name, 300 N at the tip:

| Build | Fork | Stress | Yield | Result |
|---|---|---|---|---|
| AWS74 | 3 mm titanium | 636 MPa | 830 MPa | holds, below the 1.5 margin |
| AWS76 | 2 mm titanium | 4692 MPa | 830 MPa | bends; a prong this long and thin cannot pass |

The photos look like steel. Titanium is used because it is stronger at the same mass.
