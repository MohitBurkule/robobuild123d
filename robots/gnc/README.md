# GNC

150 g antweight: two printed drive pods with a servo-driven five-tine rake between them that swings over the front and clamps
an opponent down on two hinged forks. Copy of the robot in `reference/ref.png` (AWS wiki photo).

- Rebuild: `python robots/gnc/make_spec.py` (writes `spec.json`; don't edit that by hand).
- Sizes: `src/gnc/params.py`. Values marked PHOTO come from a camera solve on the photo (`pose/camera.json`).
- Layout: right pod holds ESC, battery and switch, left pod holds the servo, each pod two N10 gearmotors. Wires to the left
  pod run in a closed duct at the rear.

The nose blocks are aluminium, anodised black: in the ABS of the photo they would yield five times over at the 300 N tip load.

Guesses the photo can't settle: overall scale (the nose blocks are taken as 101.6 mm wide), motor, battery and ESC models, the
materials, and how the servo is held. The white part in the right lid is modelled as the power switch.
