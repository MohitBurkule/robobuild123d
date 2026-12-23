# Relativity: what the photos show and how it is built here

Undercutter shufflebot by Jake Randell, AWS 67 to 76 ([wiki page](https://aws.fandom.com/wiki/Relativity): "undercutter bar-using
shufflebot", category Walkerbots). It has no wheels, so the 225 g non-roller limit applies.

## 0. Measurements

All three photo cameras were solved together: 18 shared points plus the four nose screws, left/right symmetry, 2.6 px rms.
The ruler is the 1806 motor's 12 / 16 mm base screw cross on the nose. Cameras and landmarks: `compare/cameras.json`.

| | mm |
|---|---|
| Width over the guards / length nose to guard ends | 95 / 112 |
| Nose radius, nose top above the floor | 16.8, 30.5 |
| Lid: front edge, guard line, rear | 32.3, 40.8, 44.6 high |
| Guards | 41 long at the top, 6 to 47.5 high, bowed |
| Foot axis | 67 behind the weapon axis, 35.75 high |
| Blade | long fishtail arm 49.4, crescent end 35.6, 3 thick |

In AWS 72 and 74 the robot's **right** side faces the camera, in AWS 76 the **left**. The blade is stopped at a different angle in
each photo (long arm 139, 34.7 and 279.5 degrees from the robot's right). It is one blade: 72 and 74 show the fishtail arm,
76 the crescent end.

## 1. Parts

- **Tub** (`tub.py`): one print. Round nose, electronics bay, two open foot wells, bowed guards, rounded inside corners.
- **Lid** (`lid.py`): ramp plus flat rear cover, four M2 screws, switch window, sticker eyes.
- **Weapon** (`weapon.py`): 1806 outrunner hung under the nose by four M2 screws. The aluminium disc and the steel blade are
  screwed to its bell. The disc is also the front skid. The long motor shaft runs in an MR52ZZ bearing in the nose.
- **Shuffle drive** (`drive.py`): each side has one N10 gearmotor, three D-keyed eccentrics 120 degrees apart and three feet.
  An M3 guide screw through the feet's slots stops them turning. The black round parts in the rear wells of the photos are
  this stack, not tyres.
- **Self-righting arm** (`arm.py`): the L-shaped bar over the lid, swung by a servo on the left wall.

Every size is in `src/relativity/params.py`; `make_spec.py` writes the three spec files.

## 2. Guesses (not visible in any photo)

Motor and board models, the servo's place, the nose bearing, the eccentric's throw (2 mm) and how the feet are guided.
The bar over the lid is read as the self-righting arm because the wiki calls it a srimech; its pivot is partly hidden.
