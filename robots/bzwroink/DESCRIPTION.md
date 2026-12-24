# Bzwroink: what the photos show and what was built

Frame: +y forward, +x robot right, +z up, z = 0 on the axles. **[seen]** is visible in a photo, **[fit]** comes from the camera solve in `reference/camera_fit.json`, **[guess]** is an engineering answer for something no photo shows.

## Photos
| File | What it shows | Used for |
|---|---|---|
| `bzwroink.aws68.webp` | The antweight is the small robot with pale tyres and red dished hubs. It sits **on top of** a larger pink sibling, and a third pink robot stands at the left. Camera behind its right side. | likeness, camera fit |
| `bzwroink..._and_li_llest_stoink_.aws65.webp` | The upper robot, seen from its left. The lower one is Li'llest Stoink. | likeness, camera fit |
| `bzwroink...aws61.webp` | Held in a hand, seen from the front right, lip hanging down. | camera fit only: fingers cover part of the outline |

`reference/*_mask.png` were cut with `robot mask --cut`; the other robots and the floor are named under `not_robot` in `REFERENCE.json`. In aws68 the lip hangs, so that photo is scored with the lip at -50 degrees (`pose`).

## Shape
- Low pink box between four wheels, 54 mm wide, deck 18.6 mm above its belly, rear top edge a large soft roll **[seen, fit]**.
- Four equal wheels whose tyres almost touch, 26.6 x 10 mm, taller than the body on both sides so it drives inverted. Pale tyres on deep red dished hubs **[seen]**.
- The hub floor lies 4.9 mm behind the outer face, level with the shaft end **[measured in aws68]**. The red rim ellipse gives the scale and the tilt of the wheel, the offset of the shaft end from its centre gives the depth (4.8 to 5.0 mm on both near wheels). The nearly flat pink wheels with a centre screw in that photo belong to the larger sibling underneath. Two dark spots beside the front shaft may be holes; they are too blurred to settle and are not modelled.
- Ramp falls about 28 degrees from the deck. It is T-shaped: as narrow as the body between the front wheels, then 78.4 mm wide ahead of them **[seen, fit]**.
- A clear sheet lies on the ramp, its upper end standing slightly above the deck **[seen]**.
- A clear lip carries the ramp to the floor and hangs when the robot is lifted **[seen]**.
- Small dark slot at the left deck edge between the wheels, with a switch lever in it **[seen]**.

## Differences from the real robot
- The lip turns on a printed three-plus-two knuckle hinge with a 1.5 mm steel pin. The real one looks like tape.
- The ramp sheet and the belly are held by M2 screws in brass inserts. The photos show tape and no screws.

## Inside [guess]
Four N10 motors in cells across the body, 2S 180 mAh pack between the pairs, Malenki Nano under the ramp, slide switch under the deck slot. The belly plate closes everything with five screws.

All dimensions are in `src/bzwroink/params.py`. Rebuild the spec with `python3 robots/bzwroink/make_spec.py`.
