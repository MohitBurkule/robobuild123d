# Rammstein struggles

- Earlier rounds built a generic wedge because AWS 72 was read as an upright robot. A landmark fit with one shared 3D
  model over both photos failed until that photo was flipped, then settled at once. Fit two photos together early.
- `likeness` has no camera for a photo of an upside-down robot, and the photo's declared view (front left) does not
  match where it was taken. The model passes anyway; the label was left alone.
- `robot render` shows wires only after `verify --only wiring` has found a route for each one.
- Sheet stickers need an inside corner radius of at least the laser kerf, so letters are strokes with filleted corners.
- Square motors need square pockets, but a printed inside corner needs a 1 mm radius. A pocket 0.33 mm larger per side
  lets the gearbox corner pass a 1.08 mm fillet, so no relief cuts or opt-outs are needed.
- `bd.fillet` fails when a floor fillet runs round a post with sharp edges. Rounding the plan first (offset out, then in)
  and the post corners made it work.
