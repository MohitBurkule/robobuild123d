# Trapdoor: servo lifter behind one full-width titanium plate

![Trapdoor](renders/iso.png)

A new 150 g design, not a copy of a robot. Never built: masses, forces and clearances are computed.

| | |
|---|---|
| Verifier (aws2025, full tier) | 0 blockers, 147 warnings |
| Mass | 145.3 g computed; the verifier's range is 129 to 162 g, so weigh the prints |
| Floor plan | 111 x 95 mm |
| Drive | 2 x N10 1000 rpm on 32 mm wheels, about 1.3 m/s |
| Lifter | CS07 servo, 40 degrees; about 0.48 kgf at the lip at full stall |

## What each part is for

- **Front plate** (1.5 mm grade 5 titanium, one bent sheet): wedge, armour and lifter in one. No seam or hinge line faces the opponent. Tub ribs
  behind it take the hit, so the servo does not.
- **Lip on the floor**: the robot leans on the lip, 0.4 mm lower than anything else at the front.
- **Horn with a pin in a slotted leg**: gears the servo down 1.87 to 1 on average. Take the hinge pin out and the arm slides off forward.
- **Wheels** stand higher than the body on both sides, so it still drives upside down. Guards cover their outer sides.
- **Motors, pack and board** sit inside the tub, none is visible from outside.

## Why this design

AWS results are the main evidence: wedges and lifters (Little Sytes, Stronghold, Pantherk, Bolt) and vertical spinners fill the top places.
A plain wedge can only push, so this one also lifts.

The fight sim is weak evidence, and no dimension was chosen from it. 16 fights of 12 s, on dev 450e8bf57:

| Opponent | Result |
|---|---|
| Delta V, Th'UNDER'er | won 3 of 3 each |
| Baphomet, Pantherk | won 2 of 2 each |
| Recycler | won 1 of 1 |
| Bolt | **lost 3 of 3**, driven out of the arena each time |
| Little Sytes | 2 fights, both ended in a solver crash, no result |

The lifter fired in only 3 of the 16 fights, so the wins show the plate holding, not the lifter working. Drive torque in the `sim` block is a guess:
the vendor publishes none.

## Known weak spots

- The switch lever stands 3.7 mm above the lid. In one fight against Pantherk a 320 N hit knocked it off.
- The lid is 1.3 mm nylon: an axe goes through it.
- The sides are straight walls, good bite for an undercutter.
- Upside down the plate no longer reaches the floor, so it can drive but not wedge.
- 1.3 m/s is slow. A faster gearmotor of the same size is a change of `MOTOR_ID` (the shorter `n10_2200rpm_6v` also needs `CHAMFER_X=8.0`), plus a new verify.

## Change it

Masters are the first block of `src/trapdoor/params.py`, one per line; tub, lid and pockets follow (`robot.cad.chassis`), and parts that do not fit are
reported in mm. `python3 -m robot.cad.chassis.variant robots/trapdoor WHEEL_W=10.0` tries a change without editing. Then:

```
python3 robots/trapdoor/make_spec.py
python3 -m robot verify robots/trapdoor/spec.json --llm
python3 -m pytest robots/trapdoor/tests       # moves horn and arm together through the stroke
```

The verifier turns one joint at a time and cannot follow a pin in a slot. `allow_overlap` therefore covers horn and block, and `tests/test_linkage.py`
checks that pair instead.
