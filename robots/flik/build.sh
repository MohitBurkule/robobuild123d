#!/bin/sh
# both specs with measured hole records
cd "$(dirname "$0")/../.." || exit 1
R=robots/flik
python3 $R/make_spec.py || exit 1
python3 $R/make_spec.py tabs || exit 1
for s in spec spec_tabs; do python3 -m robot fasteners $R/$s.json --fill | tail -1; done
python3 $R/make_spec.py seats
