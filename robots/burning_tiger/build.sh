#!/bin/sh
# both specs with measured hole records, then the photo overlays
cd "$(dirname "$0")/../.." || exit 1
R=robots/burning_tiger
for v in fork wedge; do python3 $R/make_spec.py $v || exit 1; done
python3 -m robot fasteners $R/spec.json --fill | tail -1
python3 -m robot fasteners $R/spec_wedges.json --fill | tail -1
python3 $R/make_spec.py seats
