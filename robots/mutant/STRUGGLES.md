# mutant: struggles

What cost time on the rebuild, and what would help the next walker.

1. **Coupled motion.** The verifier turns one joint at a time, so a cam and the foot around it always "collide". `gait_check.py` turns camshaft, cams, feet and gears together through a full turn; the cam/foot pairs are in `allow_overlap` for that reason. Wanted: a joint that `follows` another one.
2. **Lifting out meshed gears.** The straight pull test holds both gears still, so the teeth catch. In the hand the loose gear rolls out. `allow_overlap` 0.6 mm covers it; the running mesh is checked by the `gears` group.
3. **Rounding every inside corner.** The kernel's own fillet is slow or crashes on a tub with 150 concave edges. `rounded.py` adds one fillet bar per edge, mitres outside corners and puts a ball where three fillets meet. Lessons: turned (revolved) corners leave a zero-thickness pole; mitres on sloped walls leave an open shell; a face that ends exactly where another starts gives slivers, so keep walls 2 x radius apart or let them overlap.
4. **Two builds in three photos.** aws76 is a white robot with another body. It is listed under `background_photos` and not scored.
- The two outer cams of each pod were drawn at the wrong phase (30 and 150 degrees swapped), 232 mm3 inside their feet; `allow_overlap` for the swept joint hid it. `gait_check.py` uses its own cam formula, so it passed: check the drawn part too.
