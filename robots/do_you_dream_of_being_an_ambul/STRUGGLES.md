# What was hard

- The old draft was a generic box; its likeness stuck at 0.71-0.76 because the body was too short and the prongs were guessed.
  Fitting one camera and the sizes together to 21 landmarks gave 0.96 on the first render.
- One photo only: the rear, belly and inside are engineering guesses (four N10 motors, 2S 180 mAh pack, Malenki Nano).
- The open lid window shows wires, which is a blocker. A printed well under it, with lead tunnels in its end walls, hides them.
- The red plug pair (JST RCY) is rated 3 A; the verifier's continuous load is 4.2 A. Kept because the photo shows it; warning stays.
- `pip install -e .[robot]` is needed: without `rtree` and `shapely` some check groups crash as blockers.
