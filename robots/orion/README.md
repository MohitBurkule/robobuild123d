# Orion

Servo flipper of the AWS antweight class, rebuilt from the wiki photos. The newest build (AWS 72) is modelled.

![iso](renders/iso.png)
![rear, exploded](renders/exploded.png)

- `fit/solve.py` solves camera and mirror-symmetric corners from `fit/landmarks.json`; `python solve.py aws72` gives the camera and corners used here. Photos carry no scale: one unit (half width at the floor corner = 50) is taken as 1 mm, which makes the wheels 23 mm and lets stock gearmotors fit.
- `src/orion/params.py` holds the dimensions, `src/orion/parts.py` the parts, `make_spec.py` writes `spec.json` (do not edit it by hand).
- From the photo: ramp that turns level near the hinge, flipper with round upper leaf and ORION logo, sloped side panels, round wheel bites with open arms outside the wheels, sloped pods with three slots, ribbed thrusters along the pods pointing backwards.
- Our own design, never photographed: rear wall, underside, everything inside.
- AWS 69 and AWS 70 show older bodies with a straight, higher ramp. They are not modelled or scored.
- Simplified: the pod's front tip ends about 2 mm higher than in the photo to clear the wheel, and both thrusters are mirror images although the real ones sit slightly differently.
- Servo lies above the two motors. Horn, link and flipper form a parallelogram, 0 to 60 degrees. The verifier turns one joint at a time, so `tests/test_linkage.py` moves the whole loop.
- To open: push the hinge pin out, pull the flipper up off its clip-on link, undo the six screws below.

`DESCRIPTION.md` is the older written estimate made before the camera solve. Where it differs (thruster direction, wheel guards, sizes), this folder's `params.py` is right.

```
python robots/orion/make_spec.py
python -m robot verify robots/orion/spec.json
python -m pytest robots/orion/tests
```
