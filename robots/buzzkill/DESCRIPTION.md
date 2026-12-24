# Buzz Kill v2

Black faceted wedge body with a self-righting hoop of nylon line, and a silver claw disc that sits like a cup over the bell of a BE1806 motor.
The motor is bolted to a round boss on the right toe. Two flat forks sit inside the weapon slot. Two hidden 25 mm wheels drive it from the rear.

- Build: `python3 robots/buzzkill/make_spec.py` writes `spec.json` from the parts in `buzzkill.py`. Do not edit `spec.json` by hand.
- Measurements: `reference/MEASURED.md`.
- Print: tub on its left side (layers square to the weapon axis), with supports. Lid top down. Forks flat.
- Take apart: pull the hoop, four lid screws, lid off, drive motors out with their wheels, then pack and boards slide back and up.
- Balance: the disc's half-moon on the far face puts its mass centre on the spin axis. `WEIGHT_AT` and `WEIGHT_SPAN` have to be solved again when the outline changes.
- Known weak points, as on the real robot: disc held on one side by the motor only, open motor. Ours: weight has no reserve, small battery sags at full weapon power, top speed about 1 m/s.
