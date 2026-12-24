# Verty Big Secret

Vertical spinner, two wheels, two forks, by the same team as Verty Little Secret. Sizes below are measured: one camera bundle over the
three photos of this robot and the three of Verty Little Secret, scaled on the BE1806 bolt pattern (`reference/cameras.json`).

- **Chassis**: the one of Verty Little Secret. Lid screws, nose corners, fork bolts and fork tips land on the same points in all six photos.
  A low tub about 97 mm wide and 58 mm long with an open slot for the weapon, two lids, each printed with its upright and horn.
- **Axle height** (above the underside of the tub): 39 mm in AWS 74 and 76, 30 mm in AWS 72. So AWS 72 has the low uprights of Verty Little
  Secret and the later events have taller ones.
- **Drive**: motor on the robot's right upright, BE1806 with the weapon bolted on its bell, 5 mm axle in a bearing in the left upright.
- **Weapon**: one steel plate, another shape at each event.

| Event | Weapon | Nose | Forks | Fork bolts | Spec |
|---|---|---|---|---|---|
| AWS 76 | tall fin with two claws under it | small wedge at each corner | straight wedges | nuts outside | `spec.json` |
| AWS 74 | saw: hooked teeth on the front, spoked ring behind | corner blocks with wheel guards | straight wedges | nuts outside | `spec_aws74.json` |
| AWS 72 | two spiral arms, each ending in a step | small wedge at each corner | thin, a cove off the nose, chisel tip | heads outside | `../verty_big_secret_aws72/spec.json` |

AWS 72 has a folder of its own: with other uprights, forks, bolts and weapon it shares too few parts to be a second spec of the later robot.

## Guessed, not visible in the photos

Everything under the lids (N10 gearmotors, 2S 180 mAh pack in the centre bay, Malenki Nano, weapon ESC), wall thickness (1.2 mm), the
battery cover's inside, and the plain slide switch in the left lid. The red JST plug on the AWS 72 lid is not modelled.
