# Struggles

- Old model was a kit draft that did not look like the robot. Rebuilt from a two-photo camera solve in `make_spec.py`.
- Drum is held on one side only, by the motor (its open face is bare in both photos). `spinner.bearing` and
  `kin.bearing_count` are therefore warnings under `reference_copy`; no outer bearing was invented.
- Upright bolts: the photos show nuts on the inner side. The model has button heads there, threaded into the lug, because
  a nut or a driver on the wheel side cannot be reached past the end frame.
- Build order: drum and ring go on the motor and plate on the bench; two plate screws, outside the ring's sweep, fit the
  whole weapon module. Each hub is pressed on its gearmotor first and the pair drops into an open-topped slot.
- Rounded corners eat pocket clearance: gearbox seat, fork seat and plate root each needed a relief.
- `thermal.brownout` stays open: with an 18 A motor the shared formula needs 450 mAh or more whatever the C rating.
  Revron fails the same check. The 450 mAh pack is 13 mm high and does not fit this 12.2 mm bay.
