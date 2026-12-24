# Trappist 1: what is known, what is guessed

One photo only (aws63, from behind and above). `src/trappist_1/params.py` holds the solved sizes; run
`python3 robots/trappist_1/make_spec.py` from the repo root after a change, never edit `spec.json`.

## Read from the photo
A camera fit over about 45 points, scaled by the 5.7 mm heads of the M3 button screws, gives the carbon plate's outline, the
six plate screws, the two countersunk screws in the rear panel, wheel places, side walls, wedge edge, servo, both strips and
the cross-bar. It replaces the sizes in DESCRIPTION.md, which were estimates.

## Guessed
- Everything under the carbon: floor, motor pockets, battery left, receiver/ESC right, switch under the deck, wire runs.
- Motors, battery and ESC are catalogue parts that fit the space. The strips are aluminium (carbon this thin and long
  splits at the bolt holes); in the photo they are painted black.
- Tub and deck are ABS. The strips stand parallel; the real ones splay outward by about 1 to 2 mm.
- The brass pin at the rear left is not modelled: its use cannot be read from the photo.
- `corner_pad` is an addition: a soft pad over the battery corner beside the front left wheel notch.

## Open to view, as on the real robot
Servo front, and the leads crossing the window ahead of the servo (the photo shows a white JST plug and a red lead there).
They are declared `exposed` / `external` with that reason.

## Traps
- The old textured mask had lost the whole arm. The mask is now plain with a threshold (0.94 overlap with a hand trace).
- `contain.line_of_sight` samples mesh vertices: a box-shaped pack counts as 8 points, so one bare corner is 12 %.
- `under_wedge()` with a front face behind the slope's start gave a self-crossing outline, and the union silently lost ribs.
  Compare volumes before and after a union when a part gets lighter for no reason.
- Rounding: square blocks run into each other; steps under about 2.3 mm make the kernel refuse the fillet.
