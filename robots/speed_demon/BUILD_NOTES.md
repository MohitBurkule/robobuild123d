# Build notes

Rebuild: `python3 robots/speed_demon/make_spec.py` (dimensions in `src/speed_demon/params.py`, parts in `parts.py`, the
printed face and stripes in `decals.py`). Don't edit `spec.json` by hand.

What the photos show (this corrects `DESCRIPTION.md`):
- There is no green base plate. The green beside the wheels is the green table seen through the clear side guards.
- Robot 100 mm wide over the guards, wheels 26 mm. Dimensions come from one joint camera solve of all three photos
  (`reference/cameras.json`). Its scale is an assumption: 100 mm width, from the 4 inch cube rule of those events.
- White blocks between the wheels and ahead of the front wheels are part of the printed box and carry the side guards.
- Face and stripes are traced from the AWS 72 photo. The face plate's corners and screws map onto the solved plate within 2 mm.

Chosen here, not visible in the photos:
- Four N10 gearmotors, 2S 180 mAh, Malenki Nano. M2 screws, where the real ones look like M2.5 or M3.
- The red part under the window (AWS 71) is taken to be the removable power link.
- Battery, receiver and link sit under one printed cradle, screwed down from the belly.
- The printed films are 0.5 mm sheets clamped under the face and cover screws, so no decoration relies on glue to armour.

Not modelled: the torn holes and tape patch of the AWS 72 and AWS 74 photos, and the different wheels of AWS 71.
