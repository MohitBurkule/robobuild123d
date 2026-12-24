# Smashie & Tip: build notes

The first model (kit.json, rounds 1 to 4) was a generic 55 x 42 box and was dropped. Smashie is now rebuilt from the photos:
`make_spec.py` writes `spec.json`, `src/smashie/params.py` holds the dimensions, `tub.py`, `weapon.py` and `drive.py` the parts.

## What the photos showed
- aws74: Smashie seen from its front right, about 45 degrees down (skids, guard and slot face the camera).
- aws76: the picture's right half is Smashie, seen from its front. The left half is Tip.
- aws73: Smashie stands on a loose blue pad on a cluttered table. `robot mask`, also with `--cut`, merges the pad, so this
  photo is not scored. An outline traced by hand scored 0.90 with 15 degrees of camera roll, 0.86 without.

- Disc: one camera fit over aws73, aws74 and aws76 puts the round body at 13.5 to 15 mm radius and the one tooth's tip at 20 to
  22 mm (scale: lid 88 mm wide). The rim opposite the tooth is plain in aws74 and aws76, so it is not a two-tooth disc.

## Choices that no photo settles
- The disc's three balance holes: the photos show dark openings near the hub, not their shape. They are sized to balance the tooth.
- The motor bracket's rear screw sits behind the disc in every photo; its place is a guess.
- The deck screw is about 4 mm from its place in the photos, to leave a lane for the wires.
- The motor is a DYS BE1104 4000 kV by size; the split between bell and base was measured on aws76.
- Everything under the lid (packs, boards, drive motors) is chosen to fit, not seen.

## Struggles
- Floor fillets inside the bays failed until each bay became a rounded plan outline extruded with its own floor radius.
- The motor bracket was an open mesh until the lug was built as a side view crossed with a plan, without 3D fillets.

## Tip (`tip/`)
Tip is its own robot with its own spec, 75 g share, and sources under `tip/src/tip/`.
- Three cameras and one mirrored shape were fitted together to 51 marks on aws73, aws74 and aws76 (about 1 mm mean miss).
  The photos give no scale; the shell is assumed to be 80 mm wide.
- The black plate stands at 37 degrees in aws74 and aws76 and at 23 degrees in aws73, with its front edge in the same
  place, so it tips about a front hinge. A screw head shows on each cheek at that line.
- The drive under the plate is not visible. A servo lying under the plate, pushing it up with its horn, is a guess.
- aws73 is not scored: the plate is at another angle and the mask merges the blue pad behind one prong.
- The notch in the plate's front edge gives the plate room to swing; the photos do not show one.
- Bays failed with blind fillets here too; they are cut with rounded plans and rounded roofs instead.
- Wheels only came out in the service check once hub, tyre and gearmotor left the shell as one module.
