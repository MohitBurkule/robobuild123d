# Recycler struggles
- Generator has no horizontal-drum hypothesis: used hspin_bar with a box outline, then hand-replaced the weapon by a cylinder (x axis), removed wedge/top_bridge, added arms and 5 ring bands (scripted in a throwaway mk.py).
- Box outline needs exactly y -44..40, z -9..14 to find a wireable layout; narrower sizes fail with no hint which constraint binds.
- REFERENCE.json says drum axis y but the photos and the likeness doc (x = across) say x; the weapon-axis check fails for a correct lateral drum. Not edited.
- Masks for aws65/aws66 (wood background) are unusable via `robot mask`; only aws67 used.
- Silhouette IoU 0.80 (display) but fails vs stock template threshold; photo has tall wheels at rear corners that the generator cannot place outside the body.
- Per coordinator instruction, verify/fasteners not run. Likeness: FAIL (2 blockers: weapon axis, silhouette).

## Round 2
- Rebuilt with `robot kit` (kit.json); weapon-axis check now passes. Silhouette IoU stuck ~0.78 (best camera is a rear view, mirrored). Remaining differences: no ring bands, no servo/top plate, rear wheels in photo sit higher and further back, drum end plates/shaft missing. Likeness FAIL (1 blocker: silhouette).
- Kit hint: no ring-band/extra detail part and the matcher choosing a rear camera for a front-facing photo is confusing.

## Round 3
- Lowered drum, smaller wheels, added servo block, label plate, axle stub. IoU 0.74 (worse than r2 0.78 which had a taller body); mirroring y did not help (matcher picks mirrored rear view either way). Likeness FAIL (silhouette). Still missing: ring bands, pink wheels, caster, stepped top.

## Rebuild from the photos (make_spec.py replaces kit.json)
- Drum: a 1.5 mm motor shaft cannot carry the drum, so it runs on its own 4 mm titanium shaft in two MR84ZZ bearings. A printed TPU sleeve couples it to the motor, so the motor bearings see no hits. This is our choice; the photos do not show the inside.
- Four steel hook plates as in aws67. aws65 shows an older build with five bands.
- Lettering left off: 3.6 mm letters gave 0.17 to 0.6 mm walls, too thin to print. Paint it on, as on the real robot.
- `src/recycler/blend.py`: three equal fillets meeting in a corner gave open meshes. Rounding the upright edges 15 % larger first, then retrying with slightly different radii, closes them.
- Only aws67 is scored for likeness. The wood and orange backgrounds of aws65 and aws66 gave no usable outline.
- Rerun `make_spec.py` rather than editing spec.json: it also refills the screw hole records.

## Tub and lid from robot.cad.chassis
- Numbers and catalogue ids are in `src/recycler/params.py`, the tub and lid in `src/recycler/tub.py`. `WIDTH`, `BATTERY`, `DRIVE_MOTOR` and the like are masters: change one line, rerun `make_spec.py`.
- The servo's ears keep their own posts: `ServoSeat` has two posts per ear down to the floor, about 0.5 g more, and there is no room for them beside the right motor.
