# Elevron Red build notes

Rebuilt from scratch from the two photos. `python3 make_spec.py` writes both specs from `src/elevron_red/params.py`; never edit the JSON.

- `spec.json`: AWS74, long forks and the "0 1" on the cover.
- `spec_aws72.json`: AWS72, short pods with a raised triangle, longer blade with a steel edge.

**Shape.** 45 matching points and 12 tyre outlines marked in both photos were solved together with one pinhole camera per
photo and left/right symmetry. Both photos then agree on a feature to 1-2 mm. Scale: the fork build is as long as the
150 mm floor square allows. That puts the wheelbase at 52.8 mm.

**Read from the photos:** red side panels with pods, waist, vents and tongue; four exposed tyres; black tub and lid; red covers
with screw seats, stud and nut; black arm with red strip, hooks, pivot bolt and two cross bolts; white horn.

**Our choices (not visible):**
- The arm turns on one pivot screw. On the real robot the arm may be carried by more than one link (a four-bar); the photos
  don't show enough to copy it.
- Servo across the tub, horn beside the arm, printed push rod that pushes on a hook. The arm falls back by its own weight, 25 degrees of lift.
- Battery, ESC, four N10 gearmotors, switch hanging in the lid under the cover's opening.
- The steel edge is laid into a paused print and held by plastic through two holes.
- The covers are nearly solid: they are thin wedges.

**Moved by about 1 mm from the solved spot, to make it buildable:** rear arm bolt, cover ridge front, side screws, cover screws, "0 1".

**Rules of thumb that came out of it:** a square-cornered part in a pocket with 1.1 mm inside radii needs 0.33 mm per side and
0.95 mm under it, so battery, ESC and motors stand on low pads. `soften()` rounds all inside corners in one call.

**Tub.** `CHASSIS` in `src/elevron_red/parts.py` is a `robot.cad.chassis.Chassis`: motors, battery, ESC and servo are catalogue ids at
the top of `params.py`, and their seats follow. Tried: `CH_REAR=-34.5 MOTOR=n10_2200rpm_6v`, full verify, 0 blockers. A tub longer in
front (`CH_FRONT=37.4`) blocks on `contain.line_of_sight` for the ESC.
