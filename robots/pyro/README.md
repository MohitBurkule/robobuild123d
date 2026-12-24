# Pyro

Vertical disc spinner of the AWS antweight class, rebuilt from its one event photo (AWS 71).

| Iso, from behind | From the front |
|---|---|
| ![iso](renders/iso.png) | ![front right](renders/iso_back.png) |
| ![top](renders/top.png) | ![front](renders/front.png) |

- `pyro.py` holds the sizes and the parts, `shapes.py` the small drawing helpers, `flames.py` the painted flame cards on the wedges, `make_spec.py` writes `spec.json` (do not edit that by hand).
- `reference/MEASURED.md`: what was read off the photo, the scale, and where the model differs on purpose.
- `fit/camera.py` checks the model against the photo's landmarks.
- The printed guard tips and forks would yield under the verifier's 300 N tip load. The photo shows the real robot running them
  printed in this shape, so they are kept and stay warnings.
- Taking it apart: guards, then lid; the weapon with both uprights comes out as one after its foot screws; the gearmotors lift out with their wheels.

```
python robots/pyro/make_spec.py
python -m robot verify robots/pyro/spec.json
python -m robot likeness robots/pyro/spec.json
```
