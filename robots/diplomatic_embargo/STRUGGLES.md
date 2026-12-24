# Notes from the build

- Two photos, two different robots: AWS 76 and AWS 72 have different bodies, so each has its own folder.
- Wheels in closed side pods: motor, hub and tyre leave upwards as one unit, so the axle slot, the well and (AWS 72) the
  nose above the well stay open. Parent the hub to the motor so the assembly check moves them together.
- Hinged forks and blades are kind `other`; `fork` counts as a fixed part and fails the kinematics group.
- A 2 mm belly is too thin to thread into: the switch sits on flared pads with brass inserts.
- Blind bores: a full point cone breaks the mesh; use a truncated cone, a ball end, or drill through.
- Letters inlaid in the red plate opt out of the thin-wall and sharp-corner checks (`INLAY` in the AWS 72 `make_spec.py`):
  the two colours print as one solid plate.
- One long hinge pin showed as a bare rod across the notches; the photo has a flush pin end in every cheek. Three short pins now, pushed
  in from the right one after the other.
