# Stronghold: what was hard

Rebuilt from scratch on 2026-12-23 (the first model was a generic box; it is in the git history).

- **Sizes.** One set of landmarks (plate corners, slots, fork tips, shaft ends) solved with three cameras gives real proportions. Scale: plate 84 mm wide.
- **aws72 is another build.** It has a printed bar under the plate and another arm frame, raised about 42 degrees; aws74 and aws76 have neither. A camera fitted to its plate, plate screws and fork points puts the hooks at x = -18 and +9 (not centred, 27 mm apart), round instead of square, with a web between them. Its tyres are black. It is scored on `spec_aws72.json`, which `make_spec.py` derives from the same model.
- **Rounded inside corners.** `soften()` finds the concave edges and fillets them in one kernel call. When the kernel refuses the set, it splits the set and leaves out only the edges that fail. Near-coincident faces (gaps under about 2 mm) are what makes it fail, so blocks run into the walls instead of stopping short.
- **Pockets.** A 1 mm corner radius needs 0.4 mm side and 0.6 mm top clearance round a square gearbox.
- **Countersunk M2.** The verifier models a 4.4 mm head; the head family must be `countersunk`.
- **Gears.** Meshing teeth need the top-level `gears` key.
- **Corner feet.** The photos show them printed (layer lines), so metal is out. As narrow nylon wedges with a thin nose they reached 93 MPa under a 300 N tip load (yield 22). They are now 14 mm wide solid wedges in polycarbonate with a blunt chisel edge, three bolts in wells: 24 MPa (yield 30). The stress near the tip decided it, so the extra height sits at the nose, not at the plate. The photos show one bolt per foot; the other two are ours.
- **Nose bar (aws72).** At 1.1 mm thick, 3 mm in front of the plate, it bent under the same tip load (936 MPa, yield 22). It now has a 3.7 mm high upright lip in front of the plate's lower edge, so a hit goes into the plate. The lip must be upright: one that follows the plate's slope traps the belly plate.

Guesses, not visible in any photo: motor type and place, battery, ESC, inserts, base plate, everything inside.
