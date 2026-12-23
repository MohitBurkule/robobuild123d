# Ablation — reference images

Source: AWS (Antweight World Series) fan wiki page `Ablation` (https://aws.fandom.com/wiki/Ablation). Photos are taken from files named for this robot, newest events first. Images only; no CAD in this PR.

- `reference/ablation.aws72.webp` — wiki file `File:Ablation.aws72.jpg`
- `reference/ablation.aws74.webp` — wiki file `File:Ablation.aws74.jpg`
- `reference/ablation.aws76.webp` — wiki file `File:Ablation.aws76.jpg`

## The model

`python3 robots/ablation/src/build_ablation.py` regenerates `spec.json`; dimensions live in `src/ablation/params.py`, screws in
`src/ablation/fasteners.py`. It copies the AWS 72 robot. AWS 74 is the same robot (hook parked at another angle); AWS 76 is a
later one with wider wedges, plate forks and a rest foot.

`cameras.json` holds the perspective camera solved for each photo, `compare/photo_match.png` the overlay for AWS 72 and 74
(purple = both, red = model only, blue = photo only).

The disc has one hook in all three photos, so the spec says `teeth: 1`; `REFERENCE.json` says 2.
