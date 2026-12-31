# Trappist 1: what is known, what is guessed

One photo only (aws63, from behind and above). `src/trappist_1/params.py` holds the solved sizes; run
`python3 robots/trappist_1/make_spec.py` from the repo root after a change, never edit `spec.json`.

## Read from the photo
`pose/solved_cameras.json` holds the camera (same format as Bolt: world mm, x robot right, y forward, z up from the floor).
`robot pose-photo` picks a wrong side here because the depth term outvotes the outline, so it was solved by hand: 15 points
on the plate and rear panel, four points on the red walls, wheel outlines, the square carbon weave and the round
countersunk heads (both give 50 deg of elevation without using the model). Error 2.6 px rms, about 0.5 mm. The focal length
is weak (2500 to 9000 px fit almost equally), which moves lengths along the robot by under 1.5 mm. Scale: the 5.7 mm heads
of the M3 button screws.

Agrees within about 1 mm: plate outline, plate screws, wheel places, side walls, cross-bar bolts, strip tips, size of the clear blobs.

## Still longer than the photo
- Wedge top edge: photo y = 31, model 34.4 (was 37.6). The front motors, their bulkhead and the wedge screws need the rest.
- Rear panel: photo y = -31.6, model -35.3. The rear motors, the tub's rear wall and the 2 mm panel fill that space.
- Wheels: photo about 14.2 mm, model 15.4. The gearmotor is 10 mm high on the axle and the floor under it 1 mm, so 14.2 mm
  wheels leave 0.5 mm over the arena, under the 1.0 mm the checks ask for (now 1.1).
- Arm: one photo cannot split lean from length. The hand-solved camera gives 23 deg for 84 mm strips or 15 deg for 91 mm; the
  outline check (its own camera) gives 0.90 for 15 deg and 84 mm, 0.88 for both others. The model stays at 15 deg and 84 mm.

## Guessed
- Everything under the carbon: floor, motor pockets, battery left, receiver/ESC right, switch under the deck, wire runs.
- Motors, battery and ESC are catalogue parts that fit the space. The strips are aluminium (carbon this thin and long
  splits at the bolt holes); in the photo they are painted black.
- Tub and deck are ABS. The strips stand parallel; the real left one stands up to 2 mm further out.
- The brass pin at the rear left is not modelled: its use cannot be read from the photo.
- `corner_pad` is an addition: a soft pad over the battery corner beside the front left wheel notch.

## Open to view, as on the real robot
Servo front, and the leads crossing the window ahead of the servo (the photo shows a white JST plug and a red lead there).
They are declared `exposed` / `external` with that reason.

## Chassis
The tub comes from `robot.cad.chassis` (`CHASSIS` in `parts.py`): change a bought part by its id in `params.py`. The side walls, front lip,
idler and panel posts are this robot's own. The generator's lid is the deck's strap over the servo, as the servo stands up through the
carbon; so the generator does not test whether motors and packs stay under the carbon, only the verifier does.

## Traps
- The old textured mask had lost the whole arm. The mask is now plain with a threshold (0.94 overlap with a hand trace).
- `contain.line_of_sight` samples mesh vertices: a box-shaped pack counts as 8 points, so one bare corner is 12 %.
- `under_wedge()` with a front face behind the slope's start gave a self-crossing outline, and the union silently lost ribs.
  Compare volumes before and after a union when a part gets lighter for no reason.
- Rounding: square blocks run into each other; steps under about 2.3 mm make the kernel refuse the fillet.
