# DanTomThor: how it was built, what is known and what is a guess

**Shape from the photos.** About 90 corner points of aws72 and aws70 were fitted together with one camera per photo and left/right
symmetry (typical error 2-3 px of 1400). The corners live in `src/dantomthor/params.py`; `body.py` turns them into planes, so the
inside of the shell stays parallel to the outside. Size: the shell's print layers are visible, and 0.2 mm layers give the scale 1.43.

**Seen in the photos:** faceted shell, arm slot, pocket in front of the arm, sloping seam between red shell and black base, scoop with
wings, notch and pale front band, grey arm and uprights, green blade crosswise in the arm with one bolt.
`DESCRIPTION.md` calls the head a flat-landing hammer plate. The fit shows otherwise: it is a thin axe blade standing in the plane of
the swing. The CAD follows the photo.

**Guesses (no photo shows them):** the whole inside. Two N20 gearmotors, a CS07 servo under the pivot with one gear pair, a 2S 180 mAh
pack, a Malenki Nano, the switch under the right side, all screws except the blade bolt, and the rear wall below the arm.

**Photos not scored:** aws70 has the same shell with another scoop and the arm up; aws65 is an older robot without a scoop.

**Lessons**
- The wheels sit inside the base, so they could not come off. The panel beside each wheel is now part of the shell print: lift the shell,
  pull the wheel, then undo the motor.
- The shell only comes off with the arm swung upright and the blade out (`service_pose`).
- `robot.cad.rounding.soften_strict` rounds inside corners one connected group at a time. What made the kernel refuse was always two edges closer than about
  2.2 mm: join the blocks or move them apart, and it works. A corner rounded on the cutting tool also works.
- Knife edges: every sloped face that ends on a flat needs a square lip (`blunt`), 1.3 mm here.
- Check that `git status` shows no `UU` files before `git add -A` in a merge; merge markers got committed once and were taken out again.
- Front strength (check revision 58): the base's scoop bed bent at its front edge (92 MPa against 22). The bed now reaches 4 mm further under
  the scoop and the scoop has a solid nose on it. The scoop and its pale band are two spec parts of one print, so the check sees each held by
  the other; judged as one piece the scoop reads 6 MPa.
