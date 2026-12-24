# Doubletap: twin-disc drum spinner with its weapon motor inside the body

![Doubletap](renders/iso.png)

A new 150 g design, not a copy of a robot. Never built: masses, forces and clearances are computed.

| | |
|---|---|
| Verifier (aws2025, full tier) | 0 blockers, 241 warnings |
| Mass | 149.6 g computed, 0.4 g under the limit; parts can come out heavier, so weigh the prints |
| Longest side | 127.5 mm |
| Drive | 2 x N10 1000 rpm on 40 mm wheels, about 1.7 m/s |
| Weapon | TC1404 3800 kv, belt 1.25 to 1, 8.7 J at 85 % speed |

## What each part is for

- **Two Hardox discs with two teeth each**, a quarter turn apart: a tooth comes round every 90 degrees, and each hit goes into one 3 mm steel tooth.
- **Weapon motor in the front box**, an O-ring to the drum: nothing of the motor is open to a hit. The belt is, in front of the box.
- **Side plates** (3 mm carbon) carry a fixed 5 mm titanium axle. The motor's four screws run through the left plate as well.
- **Feet** on the side plates, above and below: tipped forward, the robot lands on them, and the discs stay off the floor.
- **Same height either way up**: 40 mm wheels, drum axle at 20 mm. Reverse the weapon when upside down; the teeth are symmetrical.
- **Lock**: a 2 mm pin through the right plate and disc.

## Why this design

AWS results are the main evidence: vertical spinners and drums fill many of the top places. On many of the AWS replicas the weapon motor is out in the
open; here it is closed in.

The fight sim is weak evidence, and no dimension was chosen from it. 12 fights of 12 s, two against each robot, on dev 1371b0c45:

| Opponent | Won |
|---|---|
| Delta V, Th'UNDER'er, Recycler | 2 of 2 each |
| Baphomet, Pantherk | 1 of 2 each |
| Bolt | **0 of 2** |

In all four losses it left the arena. Many sim fights still end early that way, so read this as "hits work", not as a win rate.
Drive torque in the `sim` block is a guess: the vendor publishes none.

## Known weak spots

- Half the weight rests on the feet (51 % on the wheels), so it pushes badly and scrapes on seams.
- 8.7 J is a light hit for a 150 g spinner; the verifier warns below 15 J.
- Peak current is 10.1 A against the pack's 7.2 A rating.
- Walls are 1.3 mm nylon and the lid 1.1 mm: a direct hit goes through. The switch lever stands 3.7 mm proud.
- No skirt or fork in front of the discs: a low wedge can get under it.
- With the drum dead there is no second weapon.

## Exemptions in the spec

- `rotor_ok` on the weapon motor's leads: they leave the motor 1 mm behind its own bell, as sold.
- `allow_overlap`: bearing press fit 0.1 mm, D bore on the D shaft, and neighbouring M2 heads on the bell (the checker draws them 0.3 mm too wide).

## Change it

Masters are the first block of `src/doubletap/params.py`; everything else follows. Tub and lid come from `robot.cad.chassis`, the wheel hub from
`robot/cad/ant_base.py`. Then:

```
python3 robots/doubletap/make_spec.py
python3 -m robot verify robots/doubletap/spec.json --llm
```
