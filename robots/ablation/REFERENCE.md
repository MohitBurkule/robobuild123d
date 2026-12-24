# Ablation — reference images

Source: AWS (Antweight World Series) fan wiki page `Ablation` (https://aws.fandom.com/wiki/Ablation). Photos are taken from files named for this robot, newest events first. Images only; no CAD in this PR.

- `reference/ablation.aws72.webp` — wiki file `File:Ablation.aws72.jpg`
- `reference/ablation.aws74.webp` — wiki file `File:Ablation.aws74.jpg`
- `reference/ablation.aws76.webp` — wiki file `File:Ablation.aws76.jpg`

## The model

`python3 robots/ablation/src/build_ablation.py` regenerates `spec.json` (AWS 72 and 74) and `spec_aws76.json`; dimensions live in
`src/ablation/params.py` (`BUILDS` holds what changed between the two), screws in `src/ablation/fasteners.py`.

AWS 74 is the AWS 72 robot with the hook parked at another angle. AWS 76 is a later build: wider wedges, long thick outer forks,
shorter inner forks a rest foot under the weapon motor and tape over the leads on the arm. Its spec shows the pose of the photo (arm up, hook out to the rear),
which is over 150 mm long; it exists to compare that photo, `spec.json` is the robot to build.

`cameras.json` holds the camera solved for each photo, `compare/photo_match.png` the overlays (purple = both, red = model only,
blue = photo only).

The disc has one hook: every photo shows the whole ring and a single hook on it, so `REFERENCE.json` now says `teeth: 1` (was 2).

`spec_aws76.json` is the later build as it starts a match: with its long forks it only fits the 150 mm square with the arm raised 60 degrees.
The photo shows the arm down and the disc turned; those angles are `pose` in `REFERENCE.json`, written by the same script.
