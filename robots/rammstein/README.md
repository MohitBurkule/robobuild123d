# Rammstein

150 g four-wheel wedge, rebuilt from the AWS 70 to 72 photos.

![front](renders/iso_back.png)

- `src/rammstein/params.py`: bought parts by catalogue id and the master sizes; change one line there and the rest follows.
- `src/rammstein/core.py`: core and carbon plates, from `robot.cad.chassis`. `parts.py`: bumper, pods, ramp, wheels.
- `src/build_rammstein.py`: entry point that `spec.json` calls.
- `make_spec.py`: writes `spec.json` (parts, screws, wires, joints).
- `renders/`: current model. `compare/`: model against the photos.

## What the photos show

- **AWS 72 is the robot upside down.** The ramp's lip points up, and the nuts are on the visible plate.
  `DESCRIPTION.md` was written before this was noticed and reads that photo as right way up.
- Two carbon plates sandwich a flat core. The bolts sit either side of each motor pair and clamp the motors.
- The switch sits between the front motors. Its two ears are 15 mm apart on the real part, which sets the scale:
  95 mm wide, 132 mm long.
- The rear bumper leans back 45 degrees, so it works as a ramp when the robot is upside down.
- The front ramp is one bent sheet, screwed sideways into the front wheel guards.

## Likeness

| Photo | Verifier (needs 0.87) | Own camera fit |
|---|---|---|
| AWS 71 | 0.92 | 0.969 |
| AWS 72 | 0.93 | 0.951 (robot upside down) |

The verifier only looks at an upright robot, so its AWS 72 camera (front left) is not where the photo was taken.
The fitted-camera overlays are `compare/true_camera_*.png` (red = model only, blue = photo only).

## Chosen here, not visible in the photos

Motors (N10 2200 rpm), battery, ESC, the core's inside, the hidden screw that ties each front guard to the core,
and all material thicknesses.
