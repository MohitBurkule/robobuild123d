# I SAW that!: build notes

Rebuilt from the single AWS 76 photo. Dimensions are in `src/isaw/params.py`; `python3 src/build_i_saw_that.py` writes `spec.json`.

**From the photo.** Camera solve in `pose/camera.json`, scaled by the 50 mm saw (its label reads 50 x 10 mm). Two wheels,
blue box with a lattice lid, black jaw with toothed sides, two barbed steel forks, saw on a swinging arm.

- The photo shows the robot's left side. `DESCRIPTION.md` says right; the jaw and wheel positions in the solve say otherwise.
- `REFERENCE.json` said 8 weapon teeth. The disc has six keyhole slots, so six rim segments; corrected to 6.

**Guesses (not visible).** Everything inside the box, the right side (mirrored), the rear wall, the servo and the arm pivot.

**Differences from the real robot**

- Two clamp screws in the saw, not four: M2 heads overlap on this motor's 5 mm bolt circle.
- The saw is modelled as a plain 1 mm steel disc, without its carbide grit.
- Lid windows stay clear of screws and the switch, so a few are missing next to the photo.

**Known weak points.** Mass has about 9 g to spare, but several bought parts are estimates. The 180 mAh pack is over its rated current at the estimated
10 A peak. The robot cannot drive or self-right upside down, like the original.

**Jaw strength (open weakness).** 300 N on the tip of one side wall gives 591 MPa (check revision 58). The jaw is now polycarbonate, which
yields at 30 MPa across layers (nylon: 22), so it still breaks at that load. It stays a warning because the photo shows layer lines: the real
part is printed in this shape. Repairs that were ruled out: side walls thickened until they touch the forks only double the section, and
aluminium (240 MPa) in this shape would yield too and adds about 25 g, which is over 150 g.
