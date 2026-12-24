# Valkyrie: what the photos show and how the CAD copies it

Frame: +x robot right (the wall with the VALKYRIE lettering), +y forward (drum), +z up, z = 0 at the drive axle, floor
at z = -12.5. All sizes in mm. Every number lives in `src/valkyrie/params.py`; the values below are for reading only.

## How the shape was measured
Three photos (aws70, aws71, aws74) were solved together: 21 landmarks, one free camera each, mean error about 5 px.
`cameras.json` holds the cameras. A photo has no absolute scale, so the shell is set to 104 wide, the width the project's
reference notes give. `tools_perspective.py` overlays the CAD on the photos through those same cameras, with nothing fitted.

## Seen in the photos
- **Shell**: one green aluminium strip, two side walls and a rear wall with folded rear chamfers. Wheels are inside it.
- **Lid**: clear polycarbonate, front edge folded down, a notch over each tyre, one screw at each rear corner.
- **Clip**: a bent metal strip whose two tabs lean over the lid's folded front edge.
- **Drum**: one aluminium bar with four square windows on one pair of faces and pairs of black screws on the other. The
  screw heads are the teeth.
- **Drum drive**: a blue outrunner at each end. The drum hangs between them; there is no belt and no separate bearing.
- **Cheeks**: clear polycarbonate block with a green plate outside it, two screws per side, and a foot folded under the motor.
- **Inside**: two white motor mount blocks, green receiver board, battery across the rear, red weapon leads.

## Chosen, not seen
| Item | Choice | Why |
|---|---|---|
| Weapon motors | 2 x BrotherHobby TC1404 | closest stock outrunner to the blue cans' size |
| Drive | 2 x N10 gearmotor, 25 mm wheels | fits under the lid at the measured wheel positions |
| Battery | Tattu 2S 300 mAh HV | fits the rear bay and the weight |
| Floor | printed ASA tray, 1 mm | hidden in every photo; it holds the bays, bulkheads and screw bosses; tray and lid come from `robot/cad/chassis` |
| Rod through the drum | 1.5 mm steel | ends sit in the cheek blocks, so they catch the drum if a motor flexes or fails |
| Lead tunnels | printed, between tray and cheek block | keep the motor leads off the spinning cans |

The lettering is not modelled.
