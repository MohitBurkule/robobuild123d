# Stronghold in one pass

1. `src/sh_params.py` holds the measured masters and the relations. `src/build_stronghold.py` builds each part.
2. `python robots/stronghold/make_spec.py` writes `spec.json` and `spec_aws72.json`.
3. `python -m robot likeness robots/stronghold/spec.json`, then `python -m robot verify robots/stronghold/spec.json --tier full`.
