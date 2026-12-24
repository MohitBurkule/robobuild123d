# Ablation — reference images

Source: AWS (Antweight World Series) fan wiki page `Ablation` (https://aws.fandom.com/wiki/Ablation). Photos are taken from files named for this robot, newest events first. Images only; no CAD in this PR.

- `reference/ablation.aws72.webp` — wiki file `File:Ablation.aws72.jpg`
- `reference/ablation.aws74.webp` — wiki file `File:Ablation.aws74.jpg`
- `reference/ablation.aws76.webp` — wiki file `File:Ablation.aws76.jpg`

## The model

`python3 robots/ablation/src/build_ablation.py` regenerates `spec.json` (AWS 72 and 74) and `spec_aws76.json`; dimensions live in
`src/ablation/params.py` (`BUILDS` holds what changed between the two), screws in `src/ablation/fasteners.py`.

AWS 74 is the AWS 72 robot with the hook parked at another angle. AWS 76 is a later build: wider wedges, long thick outer forks,
shorter inner forks a rest foot under the weapon motor and tape over the leads on the arm. The photo shows it with the arm laid back,
which is over 150 mm long; its spec starts with the arm up, which fits the square, and `pose` in REFERENCE.json turns the arm back for the photo.

`cameras.json` holds the camera solved for each photo, `compare/photo_match.png` the overlays (purple = both, red = model only,
blue = photo only).

The disc has one hook: every photo shows the whole ring and a single hook on it, so `REFERENCE.json` now says `teeth: 1` (was 2).
