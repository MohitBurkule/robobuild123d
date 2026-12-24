# Stronghold in one pass

1. `src/stronghold/params.py` holds the catalogue ids, the measured masters and the relations. `src/stronghold/parts.py` builds each part; the tub and the belly plate come from `robot.cad.chassis`.
2. `python robots/stronghold/make_spec.py` writes `spec.json` and `spec_aws72.json`.
3. `python -m robot likeness robots/stronghold/spec.json`, then `python -m robot verify robots/stronghold/spec.json --tier full`.
