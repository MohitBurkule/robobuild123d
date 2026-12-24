# pla_st_is_a_perfectly_legitima: struggles

The robot has omni-directional wheels.

## What the model has
- Mecanum wheels: 8 barrel rollers at 45 degrees on a star hub. Rollers and core are drawn as one solid; on the real wheel each roller
  spins on its own pin, so the drawing says nothing about pin fit.
- Material: printed parts are PLA-ST like the original. The lifting arm is specified in PETG, because the rules check counts every PLA as
  brittle for a weapon. That is a change from the real robot.
- The servo's ears are cut off (`servo_cs07_no_ears`): a servo with ears does not fit the tower measured on the photos.
- Added over the photos: a third screw on the right tower lid, a frame that holds the battery down, screw posts standing on the floor.
- The photo check uses AWS 67 only. AWS 63 and 65 have busy backgrounds and no mask; `compare/photos_vs_model.png` shows all three.

## What the toolchain lacks
1. The spec has no wheel type field that the checks read. `wheel_type: "omni"` is carried as an extra and ignored: traction, pushing force and the fight sim treat it as a plain grippy wheel (an omni wheel has near-zero sideways grip, which is the whole point).
2. Ground contact: the contact patch is a roller, not the wheel cylinder; `ground.wheel_floating` measures the envelope and can be off by the roller sag.
3. Printability/mfg: the rollers need pins; there is no catalog omni wheel SKU at antweight size, so every roller is a free bought part (`mfg.stock`).
4. Drive layout: omni wheels usually sit at 45/90 degrees to each other; the kit only places wheels with axles along x.
