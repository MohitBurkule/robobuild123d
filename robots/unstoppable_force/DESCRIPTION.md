# Unstoppable Force: what the photos show and how it is modelled

Two builds of one robot share the tub, arms, drive and weapon motor. `make_spec.py` writes both; do not edit the specs by hand.

| Build | Photos | Weapon | Lid |
|---|---|---|---|
| `spec.json` | AWS 71, AWS 72 | S-shaped aluminium blade with a window round the axle | window and switch, wide pocket |
| `spec_aws69.json` | AWS 69 | drum with two tangent tails | no window, narrow deep pocket |

Tub and lid come from `robot.cad.chassis`; the catalogue ids and body sizes to change are the first block of `src/unstoppable/params.py`.

Frame: +x robot's right, +y forward (weapon), z = 0 on the floor.

## Cameras
All sizes come from one least-squares solve of the three cameras together with the tub's plan. The hand-marked points, the
cameras and the solved lengths are in `reference/landmarks.json`. Scale is a guess: the width is set to 96 mm, which gives
M5 for the axle nut and about 39 mm wheels.

The large near wall in all three photos is the robot's **left** side: with the weapon in front, the axle nut sits at -x.
An earlier version of this file said right, which mirrored the robot.

## Seen in the photos
- Black printed tub, eight-sided in plan, with long slanted front corners and shorter rear ones. The wheels sit in wells
  inside the side walls. The lid is sunk into the rim. In AWS 69 the side and rear corners are rounded (about 8 mm).
- Upright stadium-shaped arms in front of the slanted corners, higher than the lid and almost down to the floor. Dark
  screws pass through the slanted wall into them.
- M5 nyloc nut and washer on the near arm, and a ribbed black collar between that arm and the blade.
- Wheels a little proud of the lid: salmon tyres in AWS 71 and 72, black ones in AWS 69.
- Slide switch near the middle of the lid. AWS 71 and 72 also have a square window.

## Guesses
- Everything inside the tub: gearmotors, 2S 300 mAh pack, receiver with the weapon ESC taped on top.
- The weapon motor (BE1806) sits in the far arm in both builds and its bell carries the rotor. In AWS 71 it shows as a
  black disc at the far end; the model leaves more of the bell uncovered than the photo does.
- **Known fault, AWS 69.** The photo shows red windings at the **near** (left) end of the drum, a black cap at the far end and
  no axle nut on the near arm: the weapon motor sat in the left arm. Its two arm screws also sit side by side, not one above
  the other. The model keeps the motor in the far arm with a red collar at the near end, because the mirrored weapon leaves
  fewer than 60 % of the parts in common with `spec.json`, which `likeness.build` needs for a second build of one robot.
- Tape on the lid and on the AWS 72 blade is left out. The AWS 72 blade is taken to be the AWS 71 one.
- Tongues on the arms, heat-set inserts and the tabs under the lid that hold the drive motors.

## Taking it apart
Lid off, four screws out of the slanted walls, unplug the three motor bullets, then both arms lift out with the rotor
between them. On the bench the nut comes off and the left arm slides off the axle.
