# Duck(ling)

Servo flipper, direct drive: the CS07 output shaft is the panel hinge, a 3 mm dowel carries the other side.

- `src/duck/params.py` masters (tagged PHOTO / CAT / STD) and relations, `src/duck/parts.py` one function per part, `src/duck/soften.py` rounds load corners.
- `make_spec.py` writes `spec.json` (wedge plate, photos AWS67 / AWS72); `make_spec.py fork` writes `spec_fork.json` (three-tine fork bar, photo AWS71).
- `reference/cameras.json`: solved photo cameras and landmarks the masters came from. `compare/`: model against photo outlines.

The inside is a guess: no photo shows it.
