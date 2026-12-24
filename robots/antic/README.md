# AntiC

150 g rear-hinged pneumatic flipper with four-wheel gear drive, rebuilt from photos. `build123d` parts, one parameter file.

![front left](renders/iso_back.png)
![rear right](renders/iso.png)
![outline match: red = model only, blue = photo only](renders/likeness_antic_ref_mask.png)

| | |
|---|---|
| Mass | 131.7 g (149.3 g with every estimate at its high end) |
| Verifier | 0 blockers |
| Photo outline match | 0.92 (0.87 needed) |

## How it works
- N10 gearmotor on each front axle; the front hub's 14-tooth gear drives a 16-tooth idler and the rear hub. 1 mm titanium rails tie the axle ends.
- Air tank across the robot, held by the tub's ring walls and closed in by the deck. Hose to a 3-way valve on the floor, hose to the ram.
- The ram hangs under the deck and pushes a cross bar between the two nylon hinge arms. It is not tied to the bar: its spring pulls the rod
  back and the flipper falls shut by its weight.

## Files
- `src/antic/params.py`: every dimension. `src/antic/parts.py`: the made parts. `robot/cad/rounding.py` rounds the inside corners.
- `make_spec.py` writes `spec.json`: `python robots/antic/make_spec.py`, then `robot verify robots/antic/spec.json --full`.
- `reference/MEASURED.md`: how the shape was measured, and what is a guess.

## Assumptions to check before building
- Overall size is assumed (body in a 101.6 mm cube).
- Tank, fill valve, 3-way valve and ram are estimates of small parts, not bought and measured ones. The valve is a 7 mm wide type rated for
  5 bar, so the system is a 5 bar one. A 6 V coil for it is not confirmed.
- Air hoses are modelled as wires. A pressure relief and a dump valve are not modelled; check your event's rules.
- The robot does not run upside down, like the original.
- Some gaps are small: 0.3 mm between flipper and deck, 0.4 mm between idler and tyre.

## Taking it apart
The flipper comes off first (six top screws), which opens the deck's foot screws. With the deck off, the tank lifts out, and each motor slides
inwards, rises along the groove for its shaft tip and lifts out.
