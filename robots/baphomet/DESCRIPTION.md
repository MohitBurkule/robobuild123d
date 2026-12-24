# Baphomet

150 g drum spinner from the Antweight World Series, rebuilt from its three wiki photos (`reference/`).
Frame: +x robot right (weapon motor side), +y forward (drum), +z up, floor at z = 0.

## What the photos show
- **Tub and plate.** A plain box under a red and black carbon plate. Four screws come up through the plate, nuts on top. An orange-red `ON | OFF`
  label sits behind the switch window, a round black sticker with the Sigil of Baphomet in front of it.
- **Skirt.** A black C-shaped skirt of flat panels stands clear of the tub, leans out towards the floor and is open at the drum. Two screws one above
  the other hold it to each of four webs that stick out of the tub, in front of and behind each wheel.
- **Wheels.** Two, inside the skirt: black printed hubs with ribbed grey tyres.
- **Arms.** Two separate black horn-shaped side plates carry the drum high above the floor. The right one shows the four silver screws of the
  weapon motor's base, the left one a small flanged bearing.
- **Drum.** On the robot's right a bare BE1806 motor bell, then a silver ring, a black drum body, a second silver ring and a short black end cup. Each
  ring has one short hooked tooth with a steep front, a waist level with the drum, and a lower lobe on the other side that balances it.
- **Spikes.** A thin needle spike on the inside of each arm, down to the floor.

## Guesses (not visible in any photo)
Everything inside the tub (battery, receiver, ESC, gear motors), how the rings are clamped (four long M2 screws into the motor bell), the axle, the
pillars the arms are screwed to, the spike screws, material thicknesses.

Sizes and how they were found: `REFERENCE.md`. All numbers: `src/baphomet/params.py`. Screws: `src/baphomet/screws.py`.
`python robots/baphomet/make_spec.py` writes `spec.json`.
