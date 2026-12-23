# Notes from the rebuild

- Two photos, two builds. Fitting one model to both never worked; one spec per nose and `build` in REFERENCE.json did.
- Solve the cameras first (`fit/solve.py`). Screw heads and wheel centres gave the scale; the old model was about 20 % too narrow.
- Filleting after every boolean leaves slivers and open mesh shells. Round the pocket cutter before subtracting it
  (`round_pocket`), with different radii for uprights and floor, so no three equal fillets meet in a sphere corner.
- OpenCascade can hang on a fillet beside a tangent hull edge. Moving the lug 0.5 mm was quicker than any radius search.
- The verifier turns one joint at a time, so a closed linkage looks like a collision. `tests/test_linkage.py` moves the
  whole loop together instead.
