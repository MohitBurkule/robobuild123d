# Smashie & Tip: build notes

The first model (kit.json, rounds 1 to 4) was a generic 55 x 42 box and was dropped. Smashie is now rebuilt from the photos:
`make_spec.py` writes `spec.json`, `src/smashie/params.py` holds the dimensions, `tub.py`, `weapon.py` and `drive.py` the parts.

## What the photos showed
- aws74: Smashie seen from its front right, about 45 degrees down (skids, guard and slot face the camera).
- aws76: the picture's right half is Smashie, seen from its front. The left half is Tip.
- aws73: Smashie stands on a loose blue pad on a cluttered table. `robot mask`, also with `--cut`, merges the pad, so this
  photo is not scored. An outline traced by hand scored 0.90 with 15 degrees of camera roll, 0.86 without.

## Choices that no photo settles
- The motor bracket's rear screw sits behind the disc in every photo; its place is a guess.
- The deck screw is about 4 mm from its place in the photos, to leave a lane for the wires.
- The motor is a DYS BE1104 4000 kV by size; the split between bell and base was measured on aws76.
- Everything under the lid (packs, boards, drive motors) is chosen to fit, not seen.

## Struggles
- Floor fillets inside the bays failed until each bay became a rounded plan outline extruded with its own floor radius.
- The motor bracket was an open mesh until the lug was built as a side view crossed with a plan, without 3D fillets.
