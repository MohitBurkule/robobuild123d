# Struggles

- Old model was a kit draft that did not look like the robot. Rebuilt from a two-photo camera solve in `make_spec.py`.
- Drum is held on one side only, by the motor (its open face is bare in both photos). `spinner.bearing` and
  `kin.bearing_count` are therefore warnings under `reference_copy`; no outer bearing was invented.
- Upright bolts: the photos show nuts on the inner side. The model has button heads there, threaded into the lug, because
  a nut or a driver on the wheel side cannot be reached past the end frame.
- Build order: drum and ring go on the motor and plate on the bench; two plate screws, outside the ring's sweep, fit the
  whole weapon module. Each hub is pressed on its gearmotor first and the pair drops into an open-topped slot.
- Rounded corners eat pocket clearance: gearbox seat, fork seat and plate root each needed a relief.
- Battery sag: a 180 mAh pack drops too far at 20 A. The 350 mAh pack (36 x 17 x 11 mm) passes the 2.75 V per cell limit
  at 3.19 V. To fit it the rear wall moved back 0.9 mm and the weapon ESC hangs in a snap cradle under the lid, above the
  receiver. The lid lifts with the ESC on its wires. Still warnings: sag under 3.5 V, and 20 A peak is over the pack's 10.5 A rating.
- Fork outline: read off aws72 through the fitted camera (REFERENCE.md). The arm is only 2.6 mm wide, so it yields under the
  300 N side-hit check like the first model did; that stays a warning on a sourced copy. The photo suggests a sheet nearer
  2 mm, but M3x12 then has 7.0 mm of thread in the printed lug (7.5 needed), so the sheet stays 1.5 mm.
- The front lugs moved 0.5 mm inboard: the outline fits aws72 better there (IoU 0.888 before, 0.892 now).
