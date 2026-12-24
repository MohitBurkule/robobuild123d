# Vanquish: what the photo shows and what the model does

Source: `reference/vanquish.aws76.webp` (AWS 76, the only photo of this robot). The left side of the robot is on the right of the picture.

## Camera and scale

The view label (`front_left_iso`) comes from the user. Solving the camera from the photo puts it at azimuth about 131 degrees, elevation about 18 degrees,
3.5 robot radii away. It is a close-up, so near parts look much larger than far ones. Scale comes from the bought parts: a 23 mm weapon
motor, an M5 nyloc nut and N10 drive gearmotors. The earlier draft read a 28 mm motor and an M4 nut, which made the body too big.

## Visible in the photo

- Two black printed halves in a wide low bar, a wheel at each end (white hub, black tyre), a flat lid on each half.
- One upright per half, printed in one piece with it, joined to the front rail by a swept gusset. Small lugs with a hole at the foot, a lock pin ear on the head.
- A flat two-arm steel blade pressed over the bell of the outrunner. The motor is bolted to the right upright.
- A threaded shaft end with a nyloc nut on the outside of the left upright.
- A flat fork plate on edge at each front corner, held by two screws in line, with an upturned horn at the root.

## Decided here (hidden or unclear in the photo)

- The halves meet in a battery box behind the weapon. Each half carries one layer of it that reaches through the other half and is
  screwed down by a flange with two screws, above and below. The box holds a 2S 350 mAh pack across the robot.
- Right pod: drive motor, switch reached through the belly, weapon speed controller on edge. Left pod: drive motor and receiver with drive controllers.
- The weapon turns on a hollow M5 shaft glued over the motor's own 2 mm shaft, with an MR105 bearing in the left upright.
- Inside corners near a screw or a mating part have a 1 mm fillet. Where a square bought part sits in the corner, a round relief groove does the job.
- The front screw of the left lid sits further inboard than in the photo, so the receiver can be lifted out.

## Limits kept from the original

It cannot drive upside down, its wheels are open at the sides and the forks are slim: 300 N at a fork tip bends it. The verifier lists these as warnings.

## Files

`src/vanquish/params.py` holds the dimensions, `parts.py` the shapes, `make_spec.py` writes `spec.json` from them.
