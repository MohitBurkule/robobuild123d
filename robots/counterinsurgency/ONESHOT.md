# counterinsurgency: looks-first build notes

Built from `kit.json` (`robot kit`, plus the `extras`/`colors`/`ref` keys a small generator turns into patched parts, REFERENCE.json and masks).

## Round 1 (one-shot)
Decisions: type wedge; body box rect 50x120x14 mm, ramp 0; wheels 2 r9 inboard; weapon none; 3 forks 36 mm; extra parts: side_arm.

Likeness: aws76 0.67 (FAIL).

## Tools I wanted
- Free primitives in kit.json (`extras`). Did instead: private generator script that appends side_arm to the kit spec. ~2 min per robot plus the script.
- Colours in kit.json and `--palette spec` by default. Did instead: generator recolours parts. ~1 min.
- `robot looks SPEC` (build + iso/top + likeness + diff sheets in one pass, batchable). Did instead: four CLI calls per robot, ~3-4 min wall each.

## Round 2 (looks)
Decisions: type wedge; body box rect 50x120x14 mm, ramp 0; wheels 2 r9 inboard; weapon none; 3 forks 36 mm; extra parts: side_arm.

Likeness: aws76 0.61 (FAIL).

## Round 3 (looks: photo-matched views, attachment + detail pass: hubs, axles, shafts, bearing arms, fork mounts, screw heads; verify blockers rise because detail parts are not yet integral, fixed in round 4)
Decisions: type wedge; body box rect 50x120x14 mm, ramp 0; wheels 2 r9 inboard; weapon none; 3 forks 36 mm; extra parts: side_arm, deck.

Likeness: aws76 0.39 (FAIL).
Other likeness findings: [FAIL] likeness.view: `reference/counterinsurgency.aws76.webp` is declared `front_left_iso` (IoU 0.39 there) but the model matches it better from front_right_is

## Round 4 (verification, helper 1)
Blockers r3 -> r4: **82 -> 2** (`verify --tier inner`, full output in verify_r4.txt).
Likeness (best silhouette IoU per photo, r3 -> r4): counterinsurgency.aws76.webp 0.615 -> 0.616

What was done (script r4_h1, outside shape kept):
- fake screw/bolt heads removed; detail mounts/arms merged into the print part they sit on; axle nuts became printed hub caps
- printed parts of the chassis material declared one print (`fused_with`, a hidden 1.6 mm key where they only touched); overlaps inside the print trimmed
- catalog parts: N20 gearmotors on the drive wheels (D-bore in the hub), LiPo, Malenki Nano (receiver + drive ESCs), brushless weapon ESC and outrunner for spinners, slide switch in a closed pocket above the belly skin, reached through an 8 x 4 mm slot underneath, steel locking pin through the weapon
- pockets 0.25 mm per side round every bought part with 2 mm print walls, wheel/weapon running clearances <= 1.5 mm (no clearance cut where the kit rotor sits deep in the body: that would open the outside), hinge sweep clearances, shaft bores
- big print parts hollowed (cavity = part eroded by the wall, checked >= 1 mm inside the skin, no cavity opens to the outside); wires with gauges; print orientation, failsafe and weapon disable declared
- wiring channels (round 4b): one 4.8 mm channel per wire cut inside the print from port to port (axis >= 5 mm under the outer skin, so >= 1.5 mm of skin stays and the outside is unchanged), clear of bought parts and of every rotor/arm sweep, widened up to 6.8 mm where wires share a run
- renders: `renders/iso.png` (first photo's camera) and `renders/top.png` re-rendered with the wire routes and a render record (4 of 4 wires routed and drawn); photo comparison sheets (diff/likeness/match/pick/view) moved to `compare/`

Notes from the run:
- deck: hidden 3 mm key into chassis (one print)
- dt_axle_wheel_l0 replaced by the gearmotor shaft
- dt_axle_wheel_r0 replaced by the gearmotor shaft
- el_battery: placed with 4.0 mm of lead room round it
- el_battery: pocket wall only 1.0 mm
- el_rx_esc: placed with 4.0 mm of lead room round it
- side_arm_l: cuts split it into 2 pieces, each joined to the print
- side_arm_r: cuts split it into 2 pieces, each joined to the print
- chassis: hollowed (box wall round pockets), 61942 -> 42448 mm3
- side_arm_l: hollowed (exact wall round pockets), 11591 -> 9062 mm3
- side_arm_r: hollowed (exact wall round pockets), 11591 -> 9062 mm3
- deck: hollowed (exact wall round pockets), 16814 -> 11925 mm3
- wiring channels: 4 of 4 wires have a 4.8 mm channel inside the print, every piece >= 2 mm under the outer skin
- wiring channels: a piece of ['w_bat_sw', 'w_sw_esc'] left out where it would come within 2 mm of the outside (port close to the skin)

Left (one line each):
- legal.footprint x1: see verify_r4.txt root causes
- likeness.silhouette x1: looks (not part of this pass; outside shape kept as round 3)

## Round 5 (user notes)
- Removed the `deck` box on top (it read as a battery); the lid is the flat chassis top, as in the photo.
- Forks: 3 printed nylon triangular forks (7 mm wide, 3 mm gaps), top edge at the lid height, sloping to a tip 0.5 mm off the floor 47 mm ahead of the body; one print with the chassis.
- Side arms taper from body height to 4 mm at the tip (photo) and flare 4 mm less, so the 150 mm footprint passes.
Blockers 3 -> 1 (likeness only), IoU 0.62 -> 0.64.

## Round 6 (rebuilt from scratch, `make_spec.py` + `src/counterinsurgency/`)
The old model was a kit box with splayed arms. This one is drawn from numbers solved out of the photo; the old
`kit.json` and `verify_r*.txt` are in git history.

- **Camera solve:** 31 landmarks, 5 edge points and 12 wheel outline points of aws76, solved together with the robot's own
  sizes (left/right symmetry, parallel prongs, tips and wheels on the floor). Residual 4 px rms on a 2000 px wide photo,
  camera azimuth 58.6, elevation 37.8. The verifier's own camera search lands at azimuth 58-60, elevation 34-37.
- **What the solve showed:** the outer prongs are parallel (the photo's splay is lens perspective), the body is 38 mm
  deep, the front wall leans in 5 mm under the rim, the middle prong is off centre, wheels are 29 mm.
- **Not fixed by one photo:** the lid's slope front to back (0 to 7 deg fit equally well) and the absolute scale. Both were
  set so that a stock N10 gearmotor fits on the wheel axle under the lid: 6.4 deg, 121 mm wide. Rear wall, belly, switch
  and all internals are our own design.
- **Not modelled:** the sawtooth layer texture on the two side blades and the lid's print texture.
- **Drive:** the wheel is pressed on the motor first, the pair drops into the tub from above through an open slot and
  the lid clamps the gearbox.

Likeness 0.72 -> 0.90 on the same check.
