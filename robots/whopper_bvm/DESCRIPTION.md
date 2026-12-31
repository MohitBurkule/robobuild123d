# Whopper BVM: what the photo shows and how the model answers it

One photo: `reference/whopper.aws76.webp` (AWS 76, cut out by the wiki), taken from in front and above.
Camera and shape were solved together from 23 mirror pairs of landmarks (`pose/landmarks.json`), then scaled so the
robot fits the 150 mm square. The rear, the underside and everything inside are inferred.

| Seen in the photo | Model |
|---|---|
| Wide low bar, ribbed grey wheel showing through the lid at each end | `tub` 148 mm wide, about 14 mm high; N10 gearmotors, 16.8 mm wheels in open wells |
| Long side ramps falling to the floor at both ends | one print with the tub |
| Two screwed lids with raised cross ribs, slotted gusset beside the arm | `lid_r`, `lid_l`; the raised rear pocket on the right lid holds the switch |
| Curved black horns on screwed brackets | `hook_r`, `hook_l` |
| Bright steel forks on edge with a worn step at the tip | `fork_r`, `fork_l`, 3 mm steel, each clamped in a printed `carrier` by two cross screws |
| Grey arm with chamfered flanks, two tines, scoop, shark fins | `arm`, one print, hinged at the rear on a 2 mm steel pin |
| Smooth chevron plate with two screws | `plate` |
| Hidden | CS07 servo with a horn that pushes a leg inside the arm; 2S 180 mAh pack right, Malenki Nano left |

Left out: the grooves on the arm's flanks and the engraved triangles on the ramps.

Rebuild: `python3 robots/whopper_bvm/make_spec.py` writes `spec.json`; sizes live in `src/whopper_bvm/params.py`.
Tub and lids come from `robot.cad.chassis`; the masters are at the top of `params.py` (motor, battery, body width). Try a change with
`python3 -m robot.cad.chassis.variant robots/whopper_bvm BODY_HW=73`.
