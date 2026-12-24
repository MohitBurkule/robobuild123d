#!/bin/sh
# spec.json with measured hole records
cd "$(dirname "$0")/../.." || exit 1
R=robots/pla_st_is_a_perfectly_legitima
python3 $R/make_spec.py || exit 1
python3 -m robot fasteners $R/spec.json --fill | tail -1
python3 $R/make_spec.py seats
