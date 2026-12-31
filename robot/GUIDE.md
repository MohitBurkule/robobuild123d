# Antweight robot builder guide

> Small model? Read robot/docs/FACTS.md first: the verifier's rules and the tools that measure things for you.

You design a 150 g UK antweight combat robot as a JSON file (`spec.json`). The verifier (`robot verify`) measures the solid model
and fails anything unbuildable. Work in a loop: edit the spec, run `python3 -m robot verify spec.json`, read each failure (it names the parts,
a position and a fix), repeat until there are no blockers. Then `robot render` and `robot export`.
Every solid is an exact build123d (OpenCascade) B-rep; the checks run on its tessellation and the export writes real STEP.
`robot` below means `python3 -m robot`.

Start from a working design: `robot template wedge_2wd > spec.json` (run `robot templates` to list). Change it, do not guess the
format from scratch. Units are mm and degrees. X is lateral (left +x), Y is forward, Z is up. Wheel centres are at z = 0 and the floor
is the lowest wheel point.

## Commands
- `robot guide` this text.  `robot catalog` bought parts with sizes and ports.  `robot materials` materials and densities.
- `robot template <name>` prints a spec.  `robot verify spec.json [--full]` checks it (default shows failures only).
- `--fast` coarse tessellation for quick iteration (verdicts near limits may move); `--quick` skips the slow sweeps (wiring, assembly);
  `--json report.json` also writes the report.
- FAST LOOP (use this while editing): `robot verify spec.json --tier inner --llm` (~30 s cold, ~5 s cached). The default full
  tier takes 1 to 3 min; run it once at the end, only that run can pass. A run that leaves groups out (`--tier inner`, `--only`, `--skip`,
  `--failing`) and finds nothing says `ok=PARTIAL` and exits 3 (0 = pass, 2 = blockers). `--only GROUP` reruns one group (`--list-tiers` for times).
  Each part build and group prints a `[ran]`/`[cached]` line; cache lives in `ROBOT_CACHE` (default per-user), so reruns are fast.
- `robot fasteners spec.json --fill` writes a measured `hole` record (grip from the geometry) for every fastener missing one
  (fixes `fastener.hole_record`). Without `--fill` it only prints them.
- `robot render spec.json <view> out.png [--markers]` (~5 s; skips verify unless `--markers`/`--checks`) views: iso, iso_back, top, bottom, front, back, side, exploded, section_z,
  section_x. `--markers` draws numbered red rings on every failure that has a position (the numbers are printed).
- `robot export spec.json <slug> <dir>` writes `<dir>/<slug>/`: spec.json, report.json, REPORT.md (with NOT CHECKED), README.md
  (iso render on top), renders/, stl/ per part, step/ per part plus step/assembly.step (exact B-rep, start pose).
- `robot fleet plan|run|report` verifies many robots; CI runs it for the robots a pull request touches (all of them when `robot/` changes) and
  every night. `robots/STATUS.md` lists the red ones; a blocker not listed there fails the pull request.
- `robot profiles` lists the rules profiles; `robot profile <name>` prints one. The spec's `profile` key selects it
  (`robot/profiles/<name>.json`): `aws2025` (competition, the default), `dev` (loose engineering margins for the first
  iterations - legality numbers stay strict), `strict` (tournament-hard margins). A run under `dev` is PARTIAL, never a pass. Unknown profile or unknown key in the
  JSON fails loudly instead of falling back to a default.
- `robot llm-pack [dir]` regenerates the LLM pack (`llm/`: SKILL.md plus examples/) from the live verifier sources;
  the drift test (robot/tests/test_llm_pack.py) fails if the checked-in copy is stale.
- `robot gallery [dir] [-o out.html]` writes one self-contained HTML page with a card per robot subdir that has a
  spec.json: iso render embedded, verdict and mass from report.json when present, "not verified" when not.

## Spec layout (all keys optional except parts)
A value of the wrong type is an error that names its part and field (`"failsafe": "false"`, `"solid_fraction": "0.4"`: write `false` and `0.4`).
`name, profile ("aws2025"), robot_type (wedge|horizontal_spinner|vertical_spinner|drum|lifter|flipper), locomotion (roller),
parts[], fasteners[], wires[], connections[], allow_overlap[], electronics{failsafe, weapon_remote_disable, radio, cells}, claims[]`.

### parts[]
`{id, kind, catalog?, shape?, material?, process?, at:[x,y,z], rot:[rx,ry,rz], retained?, fused_with?, ...}`
- `kind`: structure, armor, wedge, motor, weapon_motor, wheel, battery, esc, receiver, servo, switch, weapon, locking_bar, insert, nut,
  bearing, plate, fork, tyre, pulley, belt, shaft, pin, spring, other. The first `structure` part is the chassis root.
- Bought parts use `catalog` (id from `robot catalog`): size, mass and ports come from there, give only `at` and `rot`.
- Made parts need `shape`, `material` (`robot materials`) and `process` (fdm, resin, cnc, laser, waterjet, cast, bought).
  Printed parts get mass = volume x density x `solid_fraction` (default 0.85 for printed parts, 1.0 otherwise; shells with 20-45% infill need it set explicitly; per-part mass shows as `part_mass_g.<id>` in metrics).
  Give `slicer_mass_g` or `scale_mass_g` when you have a real number; they narrow the mass uncertainty.
  A declared mass has to fit the model (`mass.declared_value`, BLOCKER): `solid_fraction` 0.3 to 1.05 for a print (0.12 for TPU), 1.0 for
  everything else; `slicer_mass_g` between those and 1.1 x solid; `scale_mass_g` within 25 % of the catalogue or the model, or with
  `scale_source` (a photo in the robot's folder, the date of the weighing as YYYY-MM-DD, or the address of the shop page); `mass_g` on a part
  without a known `material` needs the same in `mass_source`; `calibration` 0.9 to 1.1. A motor's own shaft drawn as a part: `"shaft_of": "<motor id>"`.
- `retained`: how a part with no screw stays put (`tape`, `adhesive`, `press_fit`, `velcro`). Otherwise it must be captive in a pocket.
- `fused_with`: printed as one piece with that part (same material, both printed). A wedge in PETG on a nylon shell is NOT fused.
  Walls and inside corners are judged on the whole print, so a colour inlay 0.5 mm deep in a thick plate is fine; one in a plate that is thin itself is not.
- Spinners: `weapon: {kind, motor, cells, reduction, spin_axis (3-element local axis array such as [0,0,1], not a letter), locking_bar}` on the weapon part; the weapon motor,
  the weapon and a `locking_bar` part must exist. Tip speed is limited to 600 mph.
- Moving parts: `parent` plus `joint: {kind (revolute|prismatic), axis, pivot, min, max, default}`; the verifier sweeps it. `pivot` and `axis` are in the parent's declared frame: the parent's `at`/`rot` composed with its own parents (and their joints), the same frame the child's `at`/`rot` uses, never the catalog model's internal origin. Under a rotated parent (e.g. a servo at `rot: [90, 0, 90]`) write them in that rotated frame; with no `parent` they are world coordinates.

### shape (build123d solids)
JSON with `"type"`; everything is centred on its own origin, use `place` to move it inside a shape:
- `box {size:[x,y,z]}`, `cylinder {radius,height}` (axis z), `sphere {radius}`.
- `prism {points:[[x,y]..],height}`: straight-edged outline extruded along z (centred). Must not self-intersect.
- `spline_prism {points:[[x,y]..],height}`: the points are threaded by a closed smooth B-spline, then extruded. Use it for
  rounded shells and organic outlines (8 to 30 points is plenty).
- `loft {sections:[{points:[[x,y]..], z, spline (default true)}], ruled (default false)}`: skin through 2+ planar outlines at
  increasing z. Give every section the same number of points in the same winding. Good for tapered wedges and domes.
- `revolve {profile:[[r,z]..], angle (default 360)}`: profile in the r-z half plane (r >= 0) turned about z (wheels, hubs, discs).
- `tube {points:[[x,y,z]..],radius}`: swept round bar through the points.
- `union {items}`, `intersect {items}`, `subtract {base, cut:[..]}`, `place {shape, at, rot}`, `offset {shape, d}` (d in +-50 mm).
- `round_inside {shape, radius, axis}`: fillet every inside (concave) corner edge parallel to `axis` (default z): pockets, channels, wall joins. Use it on printed tubs to cut `mfg.sharp_internal_corner` regions. CAUTION: wrapping a big union of boxes can ADD regions
  (wedge_2wd chassis: 15 -> 21); re-run `--only sharp_corner` and keep it only if the count drops.
- `fillet {shape, radius}`, `chamfer {shape, length}`: round or bevel every edge of the child (keep radius below half the thinnest
  wall or the kernel fails, which becomes a `geometry failed` blocker).
- `mirror {shape, axis:"x"|"y"|"z"}`: reflect across the plane normal to that axis.
- `model {file, params}` (or `"model": "file.py", "params": {...}` on the part): a Python file next to the spec defining
  `build(**params)` that returns a build123d solid (or a BuildPart). Use it when JSON gets awkward; it is cached by file content.
  It runs in a process of its own (`robot/isolate.py`): only the solid comes back, so nothing it does to `robot.*` reaches the checks.
  That is no sandbox: verify a stranger's robot folder as you would run a stranger's program.
Build pockets by subtracting boxes from the housing. A part at `at` is that shape moved to that position.

### fasteners[]
`{id, designation "M2x16", at (underside of the head), dir (direction the shank points), through [part ids with clearance holes],
threads_into (insert, nut or structure part id), tool "hex1.5", removable, head "socket"}`. Heat-set inserts are parts of kind `insert`
(catalog `heatset_m2`) in a bore that is OPEN to a face so they can be pushed in. The verifier slides every part out along a straight
path; closed cavities, shafts through solid walls and screws under overhangs fail.

### wires[]
`{id, from:"part.port", to:"part.port", awg, kind (power|motor|signal), slack_mm}`. Ports come from the catalog or from `ports`
on the part. Wires are routed as tubes of real thickness through free space inside the chassis: you must cut channels (about 2.5 mm
wide, 3+ mm tall) between pockets.

### connections[]
Every part must be attached to the chassis. Screws, a shared print (`fused_with`), a pocket that captures it on all sides, a joint or
a `connections` entry `{a, b, method, reason}` counts. Methods: screw, shaft, pin, press_fit (add `interference_mm` 0.05 to 0.4),
glue, tape, snap, interlock, velcro, none (loose on purpose). The reason must be real engineering (30+ characters, say what load it carries).
A low front part (front edge under 8 mm tall and within 3 mm of the floor: blade, fork, nose block) must take 300 N at its tip without
yielding, whatever it is called and however thick it is (`arch.blade_root_stress`). Printed ABS noses usually fail; use aluminium. Parts joined by `fused_with` are
also judged as one piece, so splitting a nose in two does not shorten its overhang, and a tip that
hangs on the nose alone (glued or bolted) does not count as its support; a plate
that lies on it and reaches back past the root counts as stiffening. A narrow ground fork (up to 10 mm wide, 3 times as long) that yields is
a warning on a `reference_copy` with a `source`, else a blocker; TPU parts, folded sheet wedges, printed noses the photo shows (`printed_front`, see `reference_copy`) and parts held without bolts get a warning. Shorten the overhang, support it nearer the tip or use thicker, harder metal.
A thin sticker (kind `other`, up to 0.15 mm and 0.5 g, one tape or glue connection, nothing else fixed to it) is only a warning anywhere.
Glue and tape are rejected on wedges, weapons, armour, forks and on HDPE, PP, nylon (unless `mechanical_key`). Bolt impact parts.

### claims[]
`{id, text, metric, op, value}` e.g. `{"id":"c_mass","text":"150 g or less","metric":"mass_total_g","op":"<=","value":150}`.
Metrics include mass_total_g, mass_hi_g, footprint_mm. An unknown metric is a blocker.

## Rules checked (AWS 2025)
150 g (roller), fits a 150 mm square at any height, tool-free marked power switch, failsafe, weapon remote disable, locking bar on spinners,
sharp edges covered, tip speed <= 600 mph, no entanglement/flame/etc. Mass is reported as a range: the heaviest realistic value must not
exceed the limit by a lot, and the lightest must be under it.

## Common mistakes the verifier catches
Wedge not attached; glue on nylon/HDPE; parts floating next to each other; motor shaft through a closed wall; inserts in closed cavities;
screw heads under overhangs; wires with no channel; wheel not touching the floor; wedge tip too high or low; centre of mass outside the
wheels; parts too thin to print (min wall about 0.9 mm FDM); brittle material for weapons; no locking bar; switch can be knocked by the
robot's own motion or when inverted.

## Outline details and windows from the photo (looks)
- `robot outline spec.json PART --edge=+y-x --chamfer A [B]` (or `--step A [B]`, `--span=LO,HI`) bevels or notches one
  edge of a static printed part's box: front corners in plan (`+y+x`, `+y-x`: a taper), top edges (`+z+x`), the nose
  (`+y+z`). A hollow part keeps a `--wall` skin behind the new face, so the cavity never opens. It refuses when the cut
  or the skin would meet another part. A corner that is already empty removes nothing.
- Side and plan profiles from 2-3 numbers, with the same skin and refusal rules:
  - `--round A [B]`: a rounded corner (a quarter circle, or a quarter ellipse with B). Use it for a soft rear or a
    rounded end cap.
  - `--stairs A B --n 3`: equal steps inside the corner, for a stepped flank.
  - Face cuts: the first face of `--edge` is cut, and the second face only names the axis the cut runs along.
    - `--notch DEPTH WIDTH [--at C]`: a square slot or channel.
    - `--vnotch DEPTH WIDTH`: a V slot, such as cat ears or a slot for an arm.
    - `--arc SAG [--along=LO,HI]`: the edge becomes an arc. `+SAG` drops both ends for a bowed top. `--arc=-SAG` sinks
      the middle for a concave side.
  - These cut only static parts, never a jointed weapon. On a big hollow chassis a run takes 1-2 minutes.
- **Photo graphics (eyes, stripes, emblems, the robot's name):** use
  `robot decal spec.json HOST --face +z --shape circle|ellipse|almond|star|ring|rect|stripe|poly|text --size W [H]
  [--at U,V] [--angle DEG] [--pair D] [--text STR] --color #hex`.
  - Each graphic becomes its own coloured part, flush with HOST's face, so it shows in renders and the outline does
    not change.
  - How it is built: HOST gets a pocket `--depth` deep (default 0.8 mm), and the graphic fills the pocket, running
    0.25 mm deeper than the pocket floor.
  - On a printed HOST the graphic is `fused_with` HOST (a multi-colour print) and follows HOST's joint.
  - HOST must be printed. A pocket in a cut or machined plate is a blind feature (`process.geometry`), so give sheet
    plates their photo colour with `robot colors` instead.
  - A graphic placed over an earlier one on the same face replaces the earlier one there and takes its depth. Build
    layers this way, for example an iris on an eye, or a head and beak on a disc.
  - Several pieces in one call (`--pair`, or the letters of a text) are joined into one solid by a hidden web inside
    HOST.
  - It refuses when:
    - the face under the graphic is not one plane;
    - the graphic would not lie inside HOST with 0.15 mm of HOST left under it.
  - Text takes `--size H [W]`. On a top face, `--angle 180` makes it read from the front.
  - To sample the colour from the photo instead, leave out `--color` and run
    `robot colors spec.json --parts ID --force`.
  - Check `robot verify` (groups `geom`, `integrity`, `interference`) after each robot. A pocket that clips a screw
    hole can make HOST an invalid solid; move the graphic.
- `robot window spec.json PART --over el_battery [--face +z] [--lip 2]` opens a see-through window over a battery, ESC
  or PCB where the photo shows the electronics, keeping a rim so the component stays captive. It refuses when anything
  but wires lies between the component and the outside.
- `robot electronics spec.json [--kinds battery,esc,receiver] [--only el_battery] [--lip 2] [--dry]` does the window
  for every battery / ESC / receiver at once, through *all* the static prints over it (a tub's deck and a `top_plate`
  together): one box over the component's footprint less the rim. It skips a component with a screw, a moving or
  bought part, or any other body in that box, and it only opens shells (structure, plate, armor, a lid or cover),
  never a weapon or arm; openings under 60 mm2 are skipped. The real parts and their routed wires show, nothing faked.
- `robot brackets spec.json [--wheels wheel_l0,..] [--spokes 5]` puts a hub cap on each wheel's printed hub
  (`tyre_of`): a ring on the hub's outer face, around the axle stub and inside the hub rim, never standing past the
  stub (so the wheel's width and the footprint stay the same), with shallow lug pockets. It is part of the hub print,
  so mass and BOM stay true. It refuses when the ring would touch the tyre or anything else. Outboard wheel brackets
  change how the axle is carried: design those by hand.
- `robot hollow spec.json [--part chassis] [--wall 2]` turns a solid printed block (kit chassis, wheels) into a shell:
  each core prism/box is shrunk by the wall, minus a wall-thick keep box round every part and screw inside it, so
  pockets keep their walls and the outside (likeness) is unchanged. Use it when `mass.over` lists the chassis as
  "solid block?"; it typically removes 70-75 % of a kit chassis. Panels fused to the chassis (`fused_with`, one print)
  need no cover screws.
- Both change the outline on purpose: keep a change only if the likeness IoU does not drop, and re-run verify.

## Tips
- Keep a 0.2 to 0.5 mm gap around pockets (printing tolerance) but snug enough to capture parts.
- Moving parts need at least 1 mm of running clearance. Wheels need walls cut away to slide on from outside.
- Fix blockers first, then warnings. Re-run `robot verify spec.json --tier inner --llm` after every change (seconds); the full tier takes minutes.

## Rules the tool enforces that are easy to miss
- Wires only route through `structure` parts. A port outside that volume gives "got within N mm" errors; make the holding part `structure`.
- Catalog part ports and axes: `robot catalog <id>` lists port names; the weapon motor's `phases` port is on its local +z face and its shaft runs along local z.
- Spinners: the disc must sit on a `shaft` part running through structure on BOTH sides (`spinner.bearing`); declaring `supported_both_ends` is checked, not trusted.
- Hinged weapons (`weapon.kind` lifter, flipper, axe, hammer, arm, grabber, crusher, clamp, self_right; `robot/checks/arm_sweep.py`) are judged as arms, not spinners. Any other kind, or no kind, is a spinner, and the spinner rules apply.
  - Sweep: when the joint's `min`..`max` is under a full turn, `wire.rotor_clearance`, `battery.rotor_gap`, `electrical.battery_weapon_gap`, the wire router and `proxy.wiring` keep out of the volume the arm and the parts that move with it sweep over that range, not a full revolution or the arm's box. Wires and the battery can sit under a lifter's plate. A wire or LiPo the arm passes through on its way up still fails, so declare the joint's real range (a range of 360 or more is swept as a full turn).
  - Actuator (`power.weapon_motor`): `weapon.motor` (or the part's `actuated_by`) must name a catalog servo (e.g. `servo_cs07`), a geared DC motor, or a brushless motor behind `weapon.reduction` >= 10. A hinged weapon with no actuator, or on a direct-drive brushless motor, is a blocker. A spinner still needs a catalog brushless motor with a kV. A servo's stall current counts toward the battery peak.
  - Printed arms are allowed: `process.weapon_printed` (printed weapon with no hardened insert teeth) applies to spinners only. Arm loads are judged by the strength group.
- `robot verify` prints `check set revision N`; compare it with `CHECKS_REVISION` in robot/checks/__init__.py.
- A check group that is missing or crashes is never a silent pass: it shows as `checks.missing` (warning) or `checks.crashed` (blocker) and in NOT CHECKED.
- Geometry is cached under `~/.cache/robot` (override with `ROBOT_CACHE`); a changed model file, import, rules file or check is noticed, so it never has to be deleted.
- The report ends with NOT CHECKED: those items were not judged, a pass says nothing about them.

## Process (how each made part is manufactured)
Every non-catalog part declares `process`; the `process` group checks the exact B-rep against it.
- `laser` / `waterjet` / `sheet_cut` / `wire_edm`: one 2D profile extruded to one thickness (two parallel faces, every
  other face perpendicular). Thickness must be a stock gauge for the material (`catalog.SHEET_STOCK_MM`), holes
  dia >= t (steel, spring steel, Hardox, Ti) or 0.5 t, internal corner radius >= kerf (laser 0.1, waterjet 0.5 mm; a
  sharp internal corner fails), web between cut features >= t. Pockets, chamfers and countersinks need
  `secondary_ops: ["pocket"|"chamfer"|"countersink"]`. Spinner teeth are part of the outline, never a block on top.
- `sheet_bent`: planar + cylindrical faces only, bends as cylindrical folds with inside radius >= k t (k = 1, spring
  steel 2, Ti 2.5, Hardox 3), flange >= 3 t + r, holes >= 2 t from a bend. Sharp folds fail.
  An inside radius >= 10 t counts as rolled: straight ends >= 3 t or none at all, and holes may sit in the arc.
- `turned` / `lathe`: surfaces of revolution about one axis; flats, keyways, cross holes and off-axis drillings need
  `secondary_ops: ["flat"|"keyway"|"cross_hole"|"drilled"]`.
- `milled` / `cnc`: internal corner radius >= 1 mm, no sharp internal corner a tool cannot reach along a face normal,
  every face reachable along +-X/Y/Z (no undercuts).
- `fdm` / `resin`: geometry is judged by `mfg` and `printability`; `print_orientation` (+x/-x/+y/-y/+z/-z, the
  part-frame axis pointing up off the bed) is required. Printed parts carrying the weapon axle must be printed with the
  spin axis as build direction (`mfg.layer_load`). A printed spinner weapon without metal teeth is a blocker.
- `bought` / `cots` with free geometry: must match a stock rod diameter, a bearing named in `label`/`stock`
  (684, MR84, ...) or an O-ring belt; otherwise use a catalog part (`mfg.stock`).
- `molded` / `cast`: accepted, geometry listed under NOT CHECKED.
Missing `process` is `process.undeclared` (blocker). `export` writes `dxf/<part>.dxf` for every cut part; a part that
cannot be flattened (including bent parts, unfold not yet implemented) is an `mfg.export` blocker.

## Reference photos (does it look like the real robot?)

COPYING A REAL ROBOT (folder has `reference/` photos or `REFERENCE.json`): group `likeness` (inner tier, BLOCKERS) gates it.
It fails a spec that is still a stock template or another robot's spec (`likeness.template_copy`), has the wrong
`robot_type`/wheel count vs `REFERENCE.json` (written by the photo collector, never edit it), has no photo comparison,
uses a mask not cut from the photo (`likeness.mask_source`), or whose silhouette from the best phone camera (azimuth,
elevation, roll and distance are searched within 15 deg of the declared `view`, never mirrored) is below IoU 0.87 or worse
than the closest stock template (`likeness.silhouette`). A model true to the photo reaches 0.90-0.97. Recipe: pick the template / `robot gen
build --hypothesis` that matches the weapon, `robot mask reference/<p> reference/<p>_mask.png` per photo, add the
`reference` entries (view iso, approximate true), then reshape until `likeness` passes. Never edit the masks by hand.
REFERENCE.json (collector only): {robot_type, wheels, weapon: {kind disc|drum|bar|lifter|flipper|wedge, axis x|y|z,
position front|middle|rear, width_frac, teeth}, photos: [usable files], mask_thr: {file: thr}, crop: {file: [x0,y0,x1,y1] 0..1}}. Use the
`robot mask ... --thr T --crop x0,y0,x1,y1` the file gives. Busy floor: `--textured` (wood, carpet) or `--cut` (glossy wood,
glare, several colours), recorded as `mask_mode` {file: "textured"|"cut"}. When another object touches the robot
(a neighbour robot, a box), name it: `not_robot` {file: [{"what": "neighbour robot", "poly": [[x, y], ...]}]}, a rough polygon in
fractions 0..1 of the whole photo, then `robot mask --cut`. Draw it round the other object only: `likeness.not_robot` blocks a polygon
that cuts through the robot. When a wheel sits near the photo's edge or the floor has the robot's colours, name the floor all round
the robot too, a little way off it. When the photo shows a joint moved, turn it for that photo: `pose` {file: {"flipper": 68}}, an angle inside
the joint's min..max. Clear polycarbonate or PETG parts the photo hardly shows: `see_through` {file: ["fin_l", "fin_r"]} leaves them out of
the outline (`likeness.see_through`); with them drawn the match must still reach 0.77. A black robot on a black table has no outline to
read: leave that photo out of `photos`.
PHOTO OF ANOTHER BUILD (other nose or weapon fitted, arm swung, guard torn off): never bend one model to fit both. Write a
sibling spec for it and name it in REFERENCE.json: `"build": {file: {"spec": "spec_wedges.json", "why": "wedge nose"}}`.
Another weapon goes in the same entry, `"weapon": {kind, axis, ...}`. Photos not named show `spec.json`. The photo is scored on that build at the same 0.87; the builds must share 60 % of their
parts in the same place and 70 % of the main body (shared volume over joint volume), and each spec needs one photo of its own (`likeness.build`).
GENERATOR INTENT KEEPS YOUR ADDITIONS: put `reference`, `robot_type`, and hand-made `extra_parts` / `extra_fasteners` /
`extra_connections` (e.g. idler wheels) in intent.json; every `robot gen build --intent` re-adds them, so no patch scripts.
LOOKS FIRST: `robot kit kit.json spec.json` builds a shape draft from named numbers (body box / twin pods with a centre
slot + front ramp, weapon disc/drum/bar size+position+axis+teeth, 2 or 4 wheels anywhere, forks); see `robot/kit.py` doc.
Only `likeness` judges it; iterate kit numbers with `robot likeness` until the photos match, then do the full build.
FORKS: do not hand-roll tines. Use the shared fork set (`robot/modules/forks.py`): kit.json `"forks": {"style": "plate"
| "sheet", "n", "length", "width", "taper", "thick", "pitch" | "spread", "tilt_deg", "tab", "holes", "hole_d", "x",
"mirror", "hinge": {"pin_d", "range": [min, max]}, "lift": {"servo"}}` (no `style` = the old plain tines), or
`{"part": "fork_set", ...}` in `use` (robot/KITPARTS.md). plate = one laser plate per tine with its own screw tab;
sheet = one comb. `hinge` adds a knuckle tube on a pin (`kind: pin`, the axle), static lugs + a screw tab, a joint
limited to `range`; `lift` adds a catalog servo coaxial with the hinge and a horn link. `mirror` + `x` makes a pair
either side of a centre disc. Hinged forks are kind `other` with no `weapon`, so `kin.*` sweeps only the joint range:
never model hinged forks as `kind: weapon` on a spinner, the verifier then sweeps them a full turn (long forks block).
WHAT TO CHANGE: `robot diff-photo spec.json` writes renders/diff_<photo>.png = photo | model from the matching camera |
overlay, and (with ANTHROPIC_API_KEY) a Haiku-written list of concrete differences. Read the sheet every loop.
CLUSTERBOTS: model ONE bot and set top-level `"cluster": N` in the spec: the mass limit becomes 150/N g per bot
(footprint stays per bot). REFERENCE.json `crop` keeps one bot in each photo.
FIRST PROPORTIONS: `robot fit-photo spec.json --length 120 [--weapon-axis x|z]` fits a box + front ramp + weapon
cylinder to the photo masks (~5 s) and prints width/height/ramp/weapon radius and position in mm. Build to those.
FAST SHAPE LOOP: `robot likeness spec.json` (~10 s) runs only this gate, names the best camera, the closest template,
the worst third and height/length vs the photo, and writes overlays to renders/likeness_*.png (red = model only, blue =
photo only). Run `robot` from the repo you installed (`pip install -e .` in it), or another checkout's code may run.


Optional `reference: [{image, view, mask, scale_hint?, dir?, approximate?}]`. `view` is `side` (looking along +x, front on
the LEFT), `front`, `top` (front left), `iso` (front-left from above) or `iso_back`; `dir` overrides the camera direction.
`mask` is a binary PNG traced from the photo (white = robot, holes filled), path relative to the spec; e.g.
`robots/revron/reference/side_mask.png` from `photos/ref3.png`. The model's orthographic silhouette and the mask are cropped to
their bounding boxes, scaled to the same length and aligned at ground line + front tip, then compared: IoU overall and per
third (front/middle/rear) plus outline Hausdorff (mm). `reference.silhouette`: IoU < 0.80 blocker, 0.80-0.88 warning
(`approximate: true`, for perspective renders, caps at warning). The message names the worst third; the overlay PNG
(model red, photo blue) goes to `$ROBOT_REFERENCE_OUT` (default `<tmp>/robot_reference/`, path in metrics `reference`) and
`export` writes `renders/compare_<view>.png`, linked from README. A missing/unreadable mask is `reference.unusable` + NOT CHECKED.
Typical catches: fork/disc on the wrong end (front third fails), boxy pods (rear/middle), wrong height/length ratio.

## Engineering defaults (screwed joints; checked by `joints.*`)
Decide each joint like a mechanical engineer before placing screws. Off-default choices need `"reason"` on the fastener.
- **Screw direction = how the two parts meet.** Find the face where part A sits on part B; screws run along that face's
  normal, head on the part being attached, insert/nut in the base. Example: a side pod meeting the tub on its side wall is
  bolted sideways through that wall, not down through small tabs. >30 deg off the mating face normal is a blocker
  (`joint.axis_vs_interface`) unless `reason` (e.g. "shear pin"). Screws parallel to the contact faces clamp nothing
  (`joint.parallel_interface`); the screw must pass through the faces it clamps (`joint.through_contact`).
- **Top screws need a reason.** Drive screws along the direction the part slides on during assembly (`joint.assembly_dir`)
  and keep the driver line clear without removing other parts (`joint.service_access`); a removable cover is fine.
- **Locate, then clamp.** Add a lip, step, spigot or dowel so parts register; screws are not locators (`joint.no_locator`).
- **Pattern:** >= 2 screws per joint unless keyed (`joint.single_fastener`), spread >= 3d (`joint.bolt_spread`),
  centred on the interface (`joint.bolt_symmetry`).
- **Stack:** clearance hole >= d+0.2 in every head-side part (`joint.clearance_hole`); counterbore >= head dia+0.4 and
  head height deep (`joint.counterbore`); edge/boss: insert boss OD >= 2x insert OD (`joint.insert_boss`), insert length
  >= 1.5d (`joint.insert_length`); tapped plastic >= 2d engagement (`joint.plastic_engagement`) and >= 3d boss
  (`joint.thin_wall`).
- **Printed parts:** removable joints use heat-set inserts, not self-tapping (`joint.selftap_removable`); never self-tap
  along the print Z axis (`joint.layer_tension`); spread head load on plastic with a washer / flange head (`"washer": true`,
  `joint.head_bearing`).
- **Armour and covers are bolted** (`connection.cover_fasteners`, blocker): every armour / cover / lid / panel part, and
  every part declared `retained: screws` (e.g. a switch with M2 holes in its housing), needs >= 2 real fasteners through
  or into it. A snap, press fit or tape alone peels off on the first hit.
- **Nuts** sit in hex traps (captive) or are replaced by inserts (`joint.loose_nut`).
- **Outside surfaces:** no proud heads on armour or exterior (`joint.head_proud`), never on the ground plane
  (`joint.head_ground`): counterbore flush or countersink.
- **Visible screws the photo shows** (looks): `robot screws spec.json PART --face +z --pattern corners|row|ring|at
  [--n N] [--inset MM] [--at "u,v;u,v"] [--plug] [--dry]` puts real M2 button-head screws, flush in counterbores,
  on that face of a static printed part. Each one clamps PART to the printed part under it (or, with `--plug`, threads
  into PART itself when nothing is under it; one-print pairs are recorded as plugs). On a thin shell wall it grows a
  6 mm boss behind the wall, inside the cavity only. It skips, and says why, any spot with a blocked driver line, no
  material, or another part in the way, then fills the hole records. Use it instead of printed dots or cylinders;
  `--dry` first, then re-run verify and likeness. Face coordinates: +-z (x, y), +-x (y, z), +-y (x, z). Thin plates
  (wedges, blades under 4 mm with air behind) get no screw: they need a nut, which shows on the far side.
- **Kit:** <= 3 thread sizes (`joint.screw_sizes`), <= 5 distinct screws (`joint.screw_variety`), stock ISO lengths
  (`joint.standard_length`).

## Material placement (checked by `material.*`)
- **Shape material to loads in all axes; no chunky bosses.** A screw into a part (even sideways into the tub) needs only
  its boss: insert boss OD 2x insert OD, tapped plastic 3d, clearance hole d/2 + one wall. The ring 2 walls outside it
  must not be solid for more than 3 walls (6 mm) along the screw, nor > 35% thicker than 2 walls (`material.boss_excess`).
- Printed parts are shells at the design wall (2 mm, `"design_wall_mm"` to override): <= 10% of volume deeper than 2 walls
  (`material.solid_core`), p99 wall away from fasteners <= 3 walls (`material.thick_wall`), <= 0.3 g of thick material
  more than 10 mm from every fastener/insert/contact face (`material.load_free`). Grams saveable per part and in total
  are reported (`material.saving`, metric `material.saveable_g`).
- Intentional mass is exempt: kind armor/weapon/wedge/wedgelet/skirt, elastomers, or `"solid_reason": "..."`.

## Combat design rules (ground game; checked by `combat.R*`)
Whoever gets under the other wins. Full rules with rationale, thresholds and applicability: `robot/rules/combat_rules.md`
(112 rules, 83 measured as `combat.Rnnn`, the rest listed under NOT CHECKED). Family from `archetype`, else `robot_type`.
- **Skirt every edge.** Something within 1-1.5 mm of the floor across >= 80% of the front (R001-R002), within 3 mm on
  >= 60% of each side (R003-R004) and >= 50% of the rear (R005); corners <= 5 mm (R006-R009); no open arc > 45 deg
  (R011), no 8 mm gap in the front edge for forks (R015). A wheel at the outline counts as open.
- **Lip:** 0.2-1.0 mm off the floor (R020-R021; hinged skirts rest <= 0.5 mm with >= 10 deg travel, R035-R036), ramp
  10-35 deg with a <= 25 deg entry (R022-R023), <= 1.2 mm thick 1 mm back and no vertical nose (R024-R026), metal or
  laminate (R027), the front-most part (R029), lowest at the tip (R030), level (R031), bends <= 1 mm under 50 N
  (R032-R034), clear of the wheels (R037), >= 2 screws (R038).
- **Forks:** >= 2 tines, gaps <= 25 mm unless the weapon/skirt closes them, tips level and leading (R040-R043).
- **Weapon vs floor:** vertical sweep 0.8-6 mm (R050), never through the floor (R051, blocker), horizontal blade 1-15 mm
  (R052), no open door under the weapon (R053), lip leads the disc by 0-12 mm (R054).
- **Weight and drive:** >= 70% on driven wheels, <= 15% on the lip (R060-R061); CoG/track <= 0.5, CoG/wheelbase <= 0.6,
  lower half of the body, centred (R062-R066); grippy tyres >= 20 mm dia, >= 6 mm wide (R067-R069); traction-limited
  drive, 1.5-8 m/s (R073-R074).
- **Floor contact:** only wheels touch (R080-R081); belly >= 1 mm, interior >= 1.5 mm, no flat drag area, screw heads and
  switch off the floor (R082-R086).
- **Inverted:** drive upside down or self-right (R090); keep a lip on the top side too (R091-R094).
- **Wheels hidden:** none at the front edge, <= 25% of sides/rear, <= 10% overall (R110-R113); body ahead of and outboard
  of the wheels (R114-R115). Battery >= 10 mm from the front, >= 5 mm from the sides (R120-R121).

## Reference proportions and reference CAD (checked by `reference.feature_ratio`, `reference_cad.*`, `plausibility.density`)
- `reference_ratios` (or `reference.ratios`): `[{name, num, den?, value, tol | tol_frac, severity?, source, lesson?, fix?}]`.
  Terms: `overall.L|W|H`, `part:<glob>.<q>`, `kind:<glob>.<q>` (q = L W H cx cy cz mass vol count), `mass.total`,
  `count.fasteners`, `metric:<report metric>` (any earlier group's metric), or a number; a list is summed. Ratios cancel
  photo scale. Off by more than tol → warning (or `severity: blocker`); a term that cannot be measured → NOT CHECKED.
- `reference_cad: {dir, parts: [{part, file, mode: shape|envelope, tol_mm, tol_vol_frac, hole_tol_mm, at?, at_tol?}]}`
  compares our part with a reference STL by pose-independent fingerprint: oriented-box extents, volume, through-hole count,
  and for plates the mid-plane holes (diameter, radius from centre: bores, bolt circles, pockets), plus optional placement.
  Reference CAD is for MEASURING only: a model mesh that is triangle-for-triangle the reference (Hausdorff ≈ 0 after
  alignment, same face count) is `reference_cad.copied` BLOCKER. Build every part from parametric code.
- `plausibility.density`: bought-in parts (battery, motors, ESC, switch) must have mass / modelled volume in a physical range
  (LiPo 1.0-2.6 g/cm3). A wrong envelope hides a packaging problem; a wrong mass hides a budget problem.

## Design rules learned from reference matching (Revron/RVRN audit, 2026-10)
1. **Budget the rotor first.** A spinner puts ≥20 % of the robot mass in the rotating stack; everything else gets what is
   left. If the rotor fraction is low, look for mass in the drive, shell and fasteners, not in the weapon.
2. **Wrap the rotor around the motor can (drisk).** Two discs on a spacer around an outrunner bell: the can becomes rotating
   mass, the stack width becomes impact width, and two plates on a spacer form a stiff box section. Bolt the disc to the
   can's own mount holes; no spider, no pins.
3. **Support the weapon motor on both sides** on the strongest shaft available (the 5 mm prop mount), bearing on one
   upright, clamp on the other.
4. **Make one part do several jobs.** RVRN's 4 Al standoffs clamp the weapon module, are the front-wheel axles and carry
   the wedglets and side panels. Count parts and fasteners against the reference; each joint costs flanges, screws and inserts.
5. **Direct drive where possible.** Driven wheels sit straight on the gearmotor shafts; idler wheels run on a structural
   standoff via a belt. Every axle, bearing and hub you delete is mass and a failure point gone.
6. **Size the battery to the duty cycle, not "biggest that fits".** A 150 g drisk runs 3 min on 2S 180 mAh.
7. **Calibrate verifier models on a robot that is known to work.** A check that fails a proven winner (the old runtime model
   failed RVRN on 180 mAh) is wrong; anchor it with a test.
8. **Use vendor/reference CAD envelopes for bought-in parts**, and sanity-check mass against volume.
9. **Thin covers, ribs in the tub.** The base panel is a 1 mm plate; stiffness comes from the tub's X-rib and walls.
10. **Compliant armour on hard nodes.** TPU wedglets and side panels hang on the standoffs and press-fit nuts, so hits go
    straight into structure; forks sit inside the pods, just outside the disc.
11. **Inserts only where screws come out often.** RVRN uses 5 (base panel); the rest are standoffs and press-fit nuts.
12. **Keep paired supports matched** and plates loaded in their own plane (4 mm uprights printed flat).
13. **Centre the rotor between its supports**, so both bearings and the chassis see symmetric loads.

## Modelling a part from a reference STEP (lessons from review/code/MISSES.md, 2026-10)
Read the reference with `robot/cad/blend_finder.py` (every fillet / chamfer as a tangent chain: kind, size to 0.05 mm,
convex / concave, the faces and corners that carry it) and `robot/cad/sketch_extract.py` (a section's lines, arcs,
relations and named dims; `section_planes` proposes where to cut). Then:
1. **No measured coordinate tables.** A profile is lines and arcs with dims and relations (tangent, equal, concentric,
   symmetric), never a list of (Y, Z) points read off a mesh. Take the dims from `sketch_extract`, not the vertices.
2. **Build each outline from its own section.** Cut the reference normal to the feature's axis and model what the section
   shows; never a convex hull of guessed circles or a shape "close enough" to an STL silhouette.
3. **Blends go on the corners that carry them.** Apply a fillet or chamfer to exactly the edge chain `blend_finder` reports.
   Never generalise it to every corner of a sketch, and never select blend edges with a length or position threshold.
4. **Measure every radius; don't derive it.** A radius written as a formula of a master (`3 * SKIN / 2`) must equal the
   radius `blend_finder` measured on that corner. If it doesn't, the measured value wins.
5. **Size pockets from the drawn section, not the catalogue.** A nut pocket, a slot or a seat is the shape the reference
   cuts (clearance included); the bought-in part's catalogue size is only the check that it fits.
6. **A design change keeps the designer's blends.** When you alter a feature on purpose (a deeper pad, an opened slot),
   keep its fillet / chamfer sizes and record the change as a `deviations` entry with its reason. Don't shrink or drop
   the blend silently.

## Sharp internal corners are opt-OUT (`mfg.sharp_internal_corner`, robot/checks/sharp_corner.py)
Every fdm / sla / molded / cast part is scanned; nothing has to be listed (milled and cut parts: `process`). Each concave
mesh edge is sectioned normal to its direction and its local radius measured (arc / turn; 0 = sharp).
- BLOCKER: r < 1.0 mm in a load path: within 3 mm of a fastener, of another `structure` part it joins (mount bases,
  bulkhead-to-deck), or of a declared `sharp_corner_loads` / `load_interfaces` entry `{part, near: [x,y,z], r_mm}`.
- WARNING: r < 0.5 mm anywhere else. Flexible materials (TPU, rubber) cap at WARNING unless the reference is rounder at a bolt.
- INFO "matches original": the `reference_cad` part measured at the same spot has r <= ours + 0.2 mm.
  Reference files that may not be in the repository: name a file in `reference_cad.corners` and write it where they are at hand with
  `python -m robot.checks.sharp_corner SPEC --record`; CI then judges by the measured corners. Write it again after the part changes. Never by hand.
- Opt out only with a reason: part `"sharp_corners_ok": "reason"` or spec `"sharp_ok": [{part, near, r_mm, reason}]`.
  A missing or empty reason is a BLOCKER (`mfg.sharp_ok_reason`) and the opt-out is ignored.
- Tune with spec `"sharp_corner": {min_r_mm, load_min_r_mm, load_dist_mm, ref_tol_mm, window_mm, grid_mm, link_mm}`.

## Design intent: check what a feature is FOR (`intent.*`, `intent` list in the spec)
A part can match the reference outline and still not work. List each purposeful feature in `intent` with a `why`; the
probe tests the function (robot/checks/intent.py has the keys). BLOCKER unless `"severity": "warning"`.
1. **Keyed drive** (`keyed_bore`): a hub on a D-shaft has a D in its bore over its whole length. A round printed bore slips at stall.
2. **No supports** (`support_free`): in the declared build direction, overhang steeper than 45 deg that is wider than a
   6 mm bridge and a 1 mm ledge is <= 2 % of the area. Use 45 deg chamfers under ledges and flanges.
3. **Walls >= 1.8 mm** (`min_wall`, `envelope` for the outer skin): 4 perimeters at 0.45 mm.
4. **Fillet concave load corners** (`fillet`): no sharp inside corner where a hit loads PLA. Also enforced without listing
   anything by `mfg.sharp_internal_corner` (below); a corner declared here is reported only here.
5. **Insert columns reach the bed** (`insert_column`): solid material from each heat-set insert back to the first layers.
6. **Tyre retention** (`tyre_retention`): the seat crest is >= 1 mm over the relaxed tyre ID on diameter.
7. **Captive nuts** (`captive_nut`): with the screw out, the nut moved 0.3 mm in any of 14 directions hits its pocket.
8. **Wheels run clear** (`wheel_clearance`): >= 1 mm from every body except its own hub, axle and belt. A rub is a brake.
9. **Flush heads** (`flush_head`): countersunk heads are no more than 0.2 mm proud of the face they sit in.
10. **Notch bears, bolts clamp** (`notch_bears`): pushed along the hit reaction, the plate meets the chassis tab before
    it meets any bolt shank.
11. **Seats locate** (`seat_locates`): a gearmotor in its keyhole cannot shift 0.15 mm radially or turn 2 deg.
12. **Small pit kit** (`tool_count`): two hex keys for the full teardown, one for the weapon-module swap.
13. **Wires clear the rotor** (`wire_clear_rotor`): every wire (straight proxy between ports) stays >= 2 mm outside the
    rotor's swept cylinder.

## Bought-in sizes, fit, containment, disassembly and coverage (`cots.*`, `fit.*`, `contain.*`, `disasm.*`, `coverage.*`)

- **No unlisted sizes** (`cots.unlisted`, BLOCKER): every motor, ESC, battery, RX, switch, servo, bearing, insert, nut and
  tyre (or any part with `cots: true`) uses a catalog id; a bearing may instead carry a standard designation (e.g.
  `MF85ZZ`) in `designation` or `label`. `cots.dims_mismatch` (BLOCKER): a declared `dims` or own shape/bearing model
  differs from the listed size by > 0.3 mm. `cots.fastener_size` (BLOCKER): screws are M1.6/2/2.5/3/4/5/6 in stocked lengths.
- **Snug fit** (`fit.*`): a component with walls within 3 mm on two or more faces is in a pocket; gaps are ray-measured on
  all six faces. Per axis with walls on both sides the clearance must be in the wall process's band (printed 0.1-0.5 mm
  per side, machined 0.05-0.3; override with `fit: {min_mm, max_mm}`, opt out with `fit: "none"`). `fit.loose` and
  `fit.tight` warn, `fit.interference` blocks; `clearance_mm` declared on the part must match the model (`fit.declared_mismatch`).
- **Containment by role** (`contain.*`): electronics inside the convex envelope of chassis/armour parts (a shaft inside its
  own wheel/hub/weapon is fine; deliberately exposed parts declare `exposed: true`); wheels protrude below the body and,
  when `can_run_inverted`, above it; routed wires stay inside unless the wire has `external: true`; the power switch has a
  clear straight tool line from outside (`contain.switch_access`).
- **Disassembly graph** (`disasm.*`, shared builder `robot/analysis/disassembly.py`): nodes are parts and screws; an edge
  X -> Y means X must come off first (X in Y's driver line, a screw clamping a part, a part trapped by another; mutually
  trapped clamped stacks come off as one). The graph must be acyclic (`disasm.cycle`), every screw reachable
  (`disasm.unreachable`), and battery, weapon, wheels, armour (or `serviceable: true`) reachable within
  `service.max_removals` (default 8, `disasm.service_depth`). O-rings/elastic belts are not "trapped" when they can be
  stretched over the largest flange within the material limit (nitrile 50 %, viton 30 %; `disasm.elastic_stretch`);
  installed tension is `tension.belt_stretch`.
- **Gear pairs** (`gear.*`): meshing gears always "collide" when one is turned and the other held, so declare the pair:
  `"gears": [{"a": "pinion", "b": "wheel", "teeth_a": 12, "teeth_b": 24, "module": 1.0}]`, spur (parallel shafts) or bevel
  (crossing shafts). Only those two parts leave the one-at-a-time sweeps; the `gears` group turns them together at the tooth
  ratio instead and blocks on a wrong centre distance (`gear.axes`), clashing teeth or ratio (`gear.clash`), teeth that do
  not reach (`gear.engage`), and a weapon `reduction` that is not driven / driving teeth (`gear.ratio`). A declared pair also
  carries torque from motor to weapon (`kin.torque_path`). Build the teeth with `robot.cad.gears.spur` / `bevel`: one member
  with a tooth on its local +x axis, the other with `gap=True`.
- **Linkages** (`link.*`): a servo horn that lifts a wedge also "collides" when one side is turned and the other held. Declare
  the pair with matching joint angles, from one end of the travel to the other:
  `"linkages": [{"a": "horn", "b": "wedge", "angles": [[0, 0], [30, 12], [60, 22]]}]`. Take the angles from the mechanism,
  not from what passes. Only that pair leaves the one-at-a-time sweeps; it is turned together instead and blocks on overlap
  (`link.clash`), on parts that are apart in most poses (`link.contact`) and on rows that miss part of a joint's `min`..`max`
  (`link.spec`).
- **Coverage** (`coverage.uncovered`, WARNING): lists any part kind only generic checks touch, made parts with no
  material/process, rotating parts of a kind no balance/clearance check knows, and part pairs within 0.5 mm with no
  declared relation (screw, connection, allow_overlap, parent/fused/cover, captive pocket, belt/pulley, tyre/rotating group).

## Template engine (`robot gen`)

`robot/gen` turns a design hypothesis into a complete spec that passes `robot verify` with zero blockers.

- **Hypothesis space** (`robot/gen/hypothesis.py`): axes weapon, mount, orientation, attachment, front, drive layout,
  drive motor, wheel size, transmission, guards, invertible, battery, ESCs, receiver. Values follow
  `research/antweight_taxonomy.json` (copied to `robot/gen/data/`). `robot/gen/rules.py` prunes the space with small
  named rules (one function each, each tested), including a mass and size lower bound (`budget.py`).
- **Layout CSP** (`robot/gen/layout/`): places battery, ESCs, receiver and switch inside the outline around fixed
  keep-outs (drive, weapon, screw bosses). It uses forward-checking DFS and returns the top-K distinct layouts, scored on
  wire length, centre-of-mass offset and compactness.
- **Generators** (`robot/gen/external/`): clamshell shell halves, housings and snug pockets with port notches, drive
  pods, clamshell screws with heat-set inserts, A*-routed wire channels, power switch, wedge, and weapon modules
  (`vspin_drisk`, `hspin_bar`, `lifter`).
- **Assembler + gate** (`build.py`, `gate.py`): `gate()` builds, verifies, and on blockers retries other layouts and
  seeds. It never returns a spec that has a blocker; if no variant passes it raises `Rejected`.

```
python3 -m robot gen list-hypotheses --fix weapon=vspin_drisk --limit 5
python3 -m robot gen build --hypothesis vspin_drisk --out out/ --fast   # gated: 0 blockers or exit 2
python3 -m robot gen build --hypothesis "weapon=wedge,wheel_dia=25" --out out/
python3 -m robot gen build --intent cone.json --out out/          # intent JSON: shape box|oval|round, taper/profile (robot/gen/INTENT.md)
python3 -m robot gen layouts spec_inputs.json -k 5    # LayoutInputs JSON (outline, components, keepouts, ...)
python3 -m robot gen layouts hspin_bar -k 3           # or the layout problem of a hypothesis
```

## Reference BOM and build-guide details (`bom` group)
- **Match the build guide's BOM** (`reference.bom`, blocker): list the guide's rows in `reference_bom`
  (`role`, `kind` fastener/part/wire, `match` id globs, `count`, `designation`, `head`, `threads_into`
  nut/insert/standoff/motor/tapped, `material`, `catalog`, `connector`, `optional`). A row that differs fails unless it
  carries `deviation` with the engineering reason (e.g. a 1 mm panel cannot take a 1.3 mm CSK head). Screws in no row
  are a warning (`reference.bom_extra`).
- **The weapon lock is a real part** (`legal.weapon_lock_part`): name it in `weapon.locking_bar`; a declared virtual
  pin cannot be weighed, printed or checked against the rotor (enforced when `weapon_lock.require_part` is set). A printed tooth stop that hugs a tip (<= 0.3 mm, no
  overlap at rest) is fine; give it `role: weapon_lock` (not kind locking_bar) when it is TPU.
- **O-ring belts are stock sizes** (`kin.belt_stock`): set `belt.stock: {id_mm, cs_mm}` from the stock list,
  `length_mm = pi x ID`, `width_mm = CS`; 5-15 % stretch over the pulleys.
- **Modules unplug** (`disasm.wire_cut`): a wire that crosses a `modules` boundary needs `connector` (bullets on the
  weapon phases), or removing the module means desoldering.
- **Switch OFF direction** (`electrical.switch_direction`): declare `off_dir` on every switch (missing = warning, wrong = blocker); OFF must be the outward
  (pulled) direction through the face it sits in. A catalogue slide switch (named so, or with a `lever_travel_mm`) lying flat in a face may declare its sideways throw instead.
- **Reference notes stay current** (`reference.doc_consistency`): `reference_doc: {path, must_mention, must_not_mention}`
  names the parts the write-up must describe and the retired ones it must no longer claim.

## Combat failure modes (checked by `threat.CF-*`, `threat.CFX-*`)

How an opponent, the arena or the robot's own weapon breaks the robot (research/combat_failure_modes.json). Each failing
finding names the weak point, WHY it matters and the FIX. Measured once per run in `robot/checks/threat/` against a
reference attack model (`attack.py`: spinner 25 J / 40 m/s tip, 6 mm bite, 5 J hammer, debris bands 1.5-15 mm wheel /
1.5-10 mm weapon, attack bearings and height bands per weapon type). Blockers: **CF-GD08** (wire within 3 mm of the
weapon's swept volume; needs `--full` wiring routes) and **CF-OW01** (weapon touches the floor at 5 deg nose-down pitch).
Everything else is a warning or info. Assumptions where the catalogue leaves a number open are in each rule docstring
(`robot/checks/threat/rules.py`), e.g. CF-WL06 uses 0.65 N/100 g because 1.3 N/100 g needs mu > 1.3.

| id | sev | check | WHY |
|---|---|---|---|
| CF-VS01 | warning | Bite-edge exposure to vertical spinner | A tooth needs a horizontal-ish edge or step to catch; any step >= tooth bite depth lets it transfer full energy instead of glancing. |
| CF-VS02 | warning | Front lip survives a vertical-spinner hit | Thin wedge/fork tips meet the teeth first; a printed or 0.8 mm lip shatters or bends up, leaving a gap the spinner then exploits. |
| CF-VS03 | info | Forks vs spinner (sacrificial spacing) | Forks present less bite; if tine gaps are wider than tooth width they still let the disc reach the body, but they should break off before the chassis. |
| CF-VS04 | info | Launch arm: CG height vs contact point | Hit below CG flips/launches robot; impulse J = sqrt(2*m_opp_weapon_I*E)/r. Rotational launch more likely when contact far below CG. |
| CF-VS05 | warning | Top edge catch for drum | Drums hit the top front edge of tall robots; vertical face above the lip is a catch. |
| CF-VS06 | warning | Gyro of own vertical weapon on hit (stall/reaction) | Opposite reaction torque on hit pitches robot; if weapon motor mount or belt slips, weapon dead. |
| CF-HS01 | warning | Side armour bite by horizontal spinner | Undercutters hit 0-15 mm high at the side; vertical side walls give full bite. |
| CF-HS02 | warning | Wheel exposure to horizontal blade | A wheel touched by an undercutter is torn off or stalls the drive. |
| CF-HS03 | warning | Overcutter top exposure | Bar at 30-60 mm clears low wedges and hits tops; protruding top features (switches, weapon pulleys) get ripped. |
| CF-HS04 | info | Being launched sideways (recoil spin-out) | Hit imparts lateral impulse; if traction low robot spins out and the side wall then gets hit. |
| CF-HS05 | warning | Skirt edge lift into undercutter | A flexible skirt rising >3 mm gives the blade an edge. |
| CF-HA01 | warning | Top plate penetration by axe | Pointed axe tip punches printed top plates; damage lands on internals underneath. |
| CF-HA02 | warning | Critical part directly under thin top | Damage path from top: what is within 10 mm below a thin region. |
| CF-HA03 | warning | Hammer-saw / top saw abrasion of wires | Saw dwells on top; any wire within top 3 mm cut. |
| CF-WL01 | warning | Get-under margin vs reference opponents | Whoever is lower wins; compare edge gap distribution to reference opponents from taxonomy. |
| CF-WL02 | info | Lift torque needed (resistance to being lifted) | A lifter must raise CG; heavy front & low CG increase required lift work. |
| CF-WL03 | warning | Grab points for grabbers/crushers | Grabbers need a gripable section; overhangs and narrow waists help them. |
| CF-WL04 | warning | Crusher clamp load on shell | Clamp crushes printed shell onto battery. |
| CF-WL05 | info | Flip landing recovery | Once flipped you must work inverted. |
| CF-WL06 | info | Wedge-on-wedge stalemate push | When both are equal, pushing force decides. |
| CF-WL07 | warning | Side approach / T-bone get-under | Sides usually higher than front. |
| CF-AR01 | warning | Wall pinning | Robot pinned with weapon side to wall loses mobility. |
| CF-AR02 | info | Pit/out-of-arena drift | Low traction or slow robot is pushed out. |
| CF-AR03 | warning | Stuck on the side | Robot resting on side cannot recover. |
| CF-LD01 | warning | Landing impact on printed chassis | Drop energy m*g*h = 0.15*9.81*1 = 1.5 J concentrates on corners. |
| CF-LD02 | warning | Landing on wheels/shaft | Landing on a wheel bends a 3 mm shaft or N20 output. |
| CF-LD03 | warning | Component ejection on landing | Loose battery/receiver moves and rips connectors. |
| CF-DB01 | warning | Wheel-to-guard gap jam band | Debris wedges between rotating tyre and static guard and stalls the wheel. |
| CF-DB02 | warning | Weapon-to-frame jam band | Debris caught between spinning weapon and frame stops it or breaks belt. |
| CF-DB03 | warning | Belt/pulley pinch point exposure | Debris into belt nip throws belt. |
| CF-DB04 | info | Open vents/holes admitting debris | Holes >2 mm over electronics let shards in. |
| CF-DB05 | info | Exposed gearbox/motor shaft | N20 output exposed gets debris in gears. |
| CF-DB06 | info | Tyre debris trap (treads) | Tyre grooves 2-4 mm pack with dust. |
| CF-ST01 | warning | Layer-direction weakness at hit points | FDM inter-layer strength ~ 30-60% of in-plane; hits loading layers in tension delaminate. |
| CF-ST02 | warning | Thin wall at hit point | Wall thickness < 2 mm fails on any spinner hit. |
| CF-ST03 | info | Stress concentration at sharp internal corners | Sharp internal corners crack. |
| CF-ST04 | warning | Bolt boss pull-out under hit | Bosses in PLA tear out. |
| CF-ST05 | warning | Brittle material on impact face | PLA shatters; TPU/PETG/Nylon absorb. |
| CF-ST06 | warning | Global frame torsion / split | Hits split the chassis at narrow cross-sections. |
| CF-GD01 | warning | Chunk-removal survivability | Remove 20 mm sphere at each hit-point; check if drive, weapon, power and radio subgraph remain connected. |
| CF-GD02 | warning | Single-point-of-failure wire | One wire supplying everything near the skin. |
| CF-GD03 | warning | Battery near impact face | LiPo puncture -> fire / disqualification. |
| CF-GD04 | warning | Receiver/antenna exposure | Receiver damage = dead robot; antenna cut = failsafe. |
| CF-GD05 | info | Drive redundancy | 2WD with one wheel lost is crippled; 4WD survives. |
| CF-GD06 | warning | Switch/link accessibility and protection | Removable link needed per rules; exposed switch may switch off when hit. |
| CF-GD07 | info | Connector strain relief | Shock tears unrelieved solder joints. |
| CF-GD08 | blocker | Weapon motor wires near spinning parts | Wire touching weapon is cut. |
| CF-GD09 | info | ESC thermal/mechanical isolation | ESC boards crack under shock. |
| CF-AS01 | warning | Splinter/gouge snag vs fork tip angle | A tip that meets a raised splinter at a steep angle hooks it and stops/pivots the robot; a shallow tip rides over. Trade-off: lower tip wins the under race but meets more splinters. |
| CF-AS02 | warning | Floor-panel seam/step catch | Lip at 0.2 mm meets a 1 mm step head-on and stops dead (or pivots if only one side catches). Trade-off: lip below step height maximises get-under but guarantees seam strikes. |
| CF-AS03 | warning | Lip stiffness vs dig-in | A very stiff lip pressed down by robot weight/opponent digs into soft wood; a too-flexible lip folds under. Trade-off: stiff = consistent low edge, but digs; flexible = conforms, but folds or lifts. |
| CF-AS04 | warning | Flexible tine wedging into floor-wall gap | Narrow flexible tines enter the gap under/beside the wall and jam; robot is self-pinned. Trade-off: thin, narrow, flexible tines are best at getting under and worst for this. |
| CF-AS05 | info | Snag on arena screws/hazard plates | Low edges hook raised screws; side skirts snag hazard plates. Trade-off: same as floor seams. |
| CF-AS06 | info | Pit-edge hang-up | Long overhanging forks bridge a pit edge and lever robot in, or hang it. Trade-off: long forks reach under further. |
| CF-AS07 | info | Asymmetric snag pivot | Single tine snagging makes robot spin, presenting its side. Trade-off: multiple independent tines = more snag points. |
| CF-AS08 | info | Floor wear rounding over time | Lip wear rounds the edge raising effective height after 2-3 fights. Trade-off: soft lips conform but wear. |
| CF-OW01 | blocker | Weapon self-damage on floor strike when hopping | Hop on hit lowers weapon into the floor. |
| CF-OW02 | info | Gyro bounce onto back while turning | Gyro torque lifts one side on turns. |
| CF-OW03 | warning | Belt slip/derail on hit | Hit shock derails belt. |
| CF-OW04 | info | Weapon bearing support after shell damage | If an upright is chunked, weapon falls out. |
| CF-OW05 | info | Power-on after inversion (battery shift) | Battery shift pulls connector. |

Extended clusters (combat_failure_modes_ext.json, uncalibrated, all warnings): **CFX-SWITCH** switch hit first from the
side or dragging on the floor when inverted; **CFX-ANTENNA** modelled antenna on the outer skin; **CFX-FRICTION** pins/tyres
held only by friction/press fit; **CFX-TAPE** electronics held only by tape/velcro; **CFX-STATE** no answer when inverted,
one drive side dead, weapon dead, radio failsafe, or on its side.

## Design-review gates (groups `ref_map`, `cots_fidelity`, `wire_review`, `fastener_record`, `belt_wrap`, `print_orient`)

From the Revron 2.0 CAD review: findings a reviewer had to spot by eye are now checks. Run them alone with
`python3 -m robot verify spec.json --only ref_map,cots_fidelity,wire_review,fastener_record,belt_wrap,print_orient`.

- **reference.unmapped_part**: every part and fastener maps to a part in the reference STEP parts index
  (`reference_cad.dir`): a reference_cad entry, `ref_part: "<stem glob>"`, or a `reference_bom` row that cites an index
  part (`ref_parts` globs or a role word such as `FS8`/`RV15`/`spider`). Our own BOM rows (no cited part, or "not in the
  STEP") do not count. Otherwise write `deviation: "why"` on the part, fastener or row. WHY: disc nuts and a lock pin
  were invented and nobody asked why.
- **cots.fidelity**: motors carry their identifying features (outrunner bell, stator base, shaft, mount bolt circle;
  gearmotor can and shaft) within 0.3 mm of `cots_fidelity.FEATURES` or the part's `features`. WHY: the GR1507 model had
  no stator holes and "looked wrong". Screw drive recesses are cut by `fastener_shape`, not judged here.
- **wire.rotating_clearance**: every fastener and nut that turns with the weapon sweeps a ring; each wire bundle
  (`count` x (OD + 0.3)) along port -> via -> port, and the motor phase exit, keeps >= `review.wire.rotating_clearance_mm`
  (3). WHY: the phase leads ran next to the disc nuts.
- **likeness.part_colour** (warning): the median photo colour of each large part, through the fitted camera, against its spec
  colour. Light, floor reflections, clear sheet and bare metal are allowed for; a hit is a wrong colour or a wrong part there.
- **wire.render_look** (warning): a stored picture shows every part where it is now, as large and in its spec colour. `robot render`
  draws the spec's colours whenever parts have a `color`; `--palette material` pictures do not count as the robot's look.
- **wire.render_present**: every wire end resolves to a current port, and with `renders: {dir, views}` at least one
  render draws the wires (the `<png>.json` record `robot render` writes), newer than the spec, with each drawn end
  within 3 mm of the port now. WHY: the final renders had no wires and the only wiring view predated the switch move.
- **fastener.hole_record**: every fastener has a `hole` record, and a screw into a printed part (not an insert or nut)
  has length - grip >= `review.fastener.min_engagement_d` x d (2.5 d). WHY: switch screws had no hole record; M2x4 into
  PLA strips.
- **cots.belt_wrap**: an O-ring belt is one closed loop (Euler number 0) with a run on both sides of each pulley centre.
  WHY: the belts were flat strips.
- **print.orientation_declared**: every FDM part declares `print_orientation` and its overhang/bridge is judged in THAT
  orientation (limit `review.print.max_overhang_mm2`, default 60 mm²), not the best of six. WHY: the electronics cage
  only works deck-down, which turns the floor lugs into overhangs.

## Support in every orientation (`support.loose`)

Every part not held to the chassis by a declared hold (screw through/into it, press_fit, clamp, strap, glue, pin, shaft,
fused; chains of holds count, and a group held only to itself moves as one body) is slid along all six axis directions:
gravity with the robot upright, inverted and on each side. More than 0.2 mm of free travel before hitting another part is
a blocker naming the part, direction and travel. WHY: robots are flipped and shaken every match, so "it rests in the
pocket" is not retention; a part held by gravity alone drops out or hammers itself and its wires apart the first time the
robot is upside down. `retained: pocket`, tape/kapton/velcro and `interlock` are measured, not trusted (tape peels once
the part hammers). Joints and tensioned belts are left to `kinematics.*`/`tension.*`. Fix by closing the open side to
<= 0.2 mm (lid, rib, clip) or adding a real hold to the chassis.

## CAD authoring tools (`robot/cad`): remove recurring modelling mistakes

**One table of screws** (`robot.cad.fastener_catalog.ScrewRow`). WHY: every robot had its own screw class, drill loop and
record writer. Write only the rows; `drill(solid, part, rows)` cuts each part's side of every hole and
`spec_records(rows)` writes the spec's `fasteners`. A robot whose holes differ passes `drill` its own `passing=`,
`threaded=` or `hosting=` cutter, or subclasses `ScrewRow`. The hex key follows from size and head. `bolt_circle` gives
the centres of a ring of screws; `robot.shapes` has the boxes, rods, prisms and mirror helpers the model files draw with.

**Refactoring robots**: `python3 tools/robot_regress.py record NAME...` before, `compare NAME...` after. It checks the
regenerated specs and every part's volume, area, bounding box and topology, without a verify.

**Holes from the fastener catalog** (`robot.cad.holes.hole`). WHY: holes sized by eye gave countersinks too small
(head proud or clashing), counterbores the wrong depth, tap holes at clearance size and nut pockets that fall out.
`part, rec = hole(part, at, axis, "M2x6", head="csk"|"button"|"cap", into="through"|"tapped"|"insert"|"nut", grip=...)`
cuts ISO 273 clearance, tap drill, heat-set insert bore, ISO 10642/14581 90 deg countersink, ISO 7380/4762
counterbore (cap: flush by default) and ISO 4032/4035 hex pockets (`nut_fit="press"` +0.05 AF, `"drop"` +0.3). Nut on the outside
of a wall with no pocket: `"nut_fit": "surface"` in the `hole` record; the wall under the nut is probed instead.
`at` is the surface point, `axis` points head -> tip; `side="head"|"thread"` cuts one part of a two-part joint.
`rec.to_spec(id, through=[...], threads_into=..., M=part_to_world)` gives the `fasteners[]` entry, including a
`hole` record. The `fastener_seat.*` group then probes the real geometry: csk flush (+-0.25 mm), counterbore floor
depth, head clash with material, head bearing, thread bite / pilot open, insert bore, nut pocket. With a `hole`
record a mismatch is a BLOCKER; without one, only head-type defaults are checked (WARNING).

**Shared part builders** (`robot.cad.parts_lib`). WHY: each robot had its own copy of the same box, rod, profile, mirror
and tyre code. Boxes, rods, profiles and mirrors live in `robot.shapes`; this module adds small parts described by their
master numbers and names both: import `span`, `rod_x`, `side_profile`, `both`, `one`, ... or build a
`Tyre(radius, width, bore_r, rib_h=, ribs=).build()`, `DShaftWheel`, `BlindBore`, `Fence`, `SwitchSeat`. Do not copy them.

**Tub and lid** (`robot.cad.chassis`). WHY: every robot drew its own tub, so a new battery, a longer motor or a wider body
meant redrawing it. Describe the tub instead: `Chassis(Shell(Plan.rect(...) or Plan.tee(...), wall, bottom, floor, top, posts),
Lid(...), motors=(MotorSeat(...),), bays=(Rails or Cradle, ...), presses=(Press(...),), clamp=Clamp(...))`; `.tub(adds, cuts)`
and `.lid(adds, cuts)` give the solids, with the robot's own odd shapes added or cut. Pockets, shaft slots, ways out, posts that
grow into a near wall and rounded corners follow from the parts, which are measured from the catalogue (`Gearmotor.of(id)`, with `upright=True` on its narrow side,
`Pack.of(id, yaw)`, `Servo.of(id, rot)`). `ServoSeat` holds a servo that lies on its side by its ears, `Rails(lap=)` stands round
the corners of a part (`lap="ring"` closes them), `Plan(half, bow=)` bows the rear edge, `Rails(lifts=False)` holds one that goes in from beside under a sloped roof, `MotorSeat(walls=)` runs its
cheeks on as one wall, `.tub(..., block=, room=)` takes the robot's own outside and a solid that bounds the hollow (a sloped
nose). `Window(bay, "+x", ...)` lets a part slide out through the side wall instead of lifting out, `MotorSeat(..., sides=(-1,))` seats a motor on one side only, `Clamp(0, ...)` leaves out the lid's finger. Parts that cannot go in raise `ChassisUnfit` with every clash in mm. For a new robot, `Intent(motor=,
battery=, board=, wheels=((y, radius), ...), rear=, front=).chassis()` lays the whole thing out. Keep the ids and the masters
as plain `NAME = value` lines in params.py; then
`python3 -m robot.cad.chassis.variant robots/NAME BODY_Y0=-42 MOTOR=... BATTERY=... [--tier full]` verifies a changed robot
without editing it. The generator's `spec()` may return `(spec, hole_fixes)`; missing hole records are measured.
Examples: immovable_object (box), elevron_red (wheel wells, servo), do_you_dream_of_being_an_ambul (sunk lid), smashie_tip and
time_for_crab (stepped plan, `Stop` behind the motors instead of a lid clamp), i_saw_that (packs under cable ties: `Strap`;
screw blocks that hang from the rim: `Bracket`), i_never_asked_for_this (four motors, sloped nose: `Drive.seats()` of
`robot.cad.four_wheel` gives the motor seats), ice_breaker_junior (own well, pockets and hanging posts as adds and cuts), iceberg (a frame
open below, `Shell(floor=)` at or under its `bottom`, between two bolted carbon plates), speed_demon (sloped nose: `Shell(side=Side(...))`; motors bolted to the wall:
`MotorFace`), goobers (bowed rear, room under a sloped front band), gnc (two pods with a channel between them: `keep` over the
channel, the pods as `block`), divebomb (motors at opposite corners), dragoon (bevel and shoulders, pack behind a side window),
diplomatic_embargo (one chassis for two bodies with wheels in wells), antic (a wall that stays closed over the shaft:
`MotorSeat(out=, rise=)` slides the motor in and up a groove), boss_baby (two pods with a wheel in a well of each), burning_tiger (sunk lid with a
round seat: `Lid(seat_r=, relief=)`), brisk (wheel trays as `block=`).
Less usual tubs, all options of the same classes:
- **Sunk lid**: `Lid(plan.inset(WALL), bottom, top, play, seat_r=, relief=, all_round=True)` rounds the foot of its seat on all four
  sides; `relief` is the plate's (in, up) bevel, or one radius. `Clamp(bridge=)` joins the tongues in the shaft slots to such a lid.
  If the fillers of `finish` run up into the seat, `.tub(seat="last")` cuts it after them, `"both"` before and after.
- **Sloped lid**: `Lid(..., tilt=8, pivot=y)` rises towards +Y by 8 degrees and is at `bottom` at `pivot`; the walls, posts and lid
  ribs end at it by themselves (give the shell a `top` over its highest point), `rim=` lets the walls stand up beside it.
- **Motors**: `MotorSeat(exit="-y")` slides out through the rear, so an arm channel may stay over it; `wall_x=` puts a `MotorSeat` or
  `MotorFace` on a bulkhead (wheel well, gear tower) and leaves the side of the tub whole.
- **Boards on edge**: `Pack.of(id, on_edge=True)`, or any `rot=` of quarter turns; `spec_rot` is what the spec needs.
- **Posts**: a `Post` or `Bracket.at_wall` at a point outside the plan becomes an ear on the outside of the wall; `Post(corner_r=)`
  rounds the free corners of a square one.
- **Rails**: `sides=(RailSide("+x", gap=, up=, t=, share=, at=),)` for one wall unlike the others. `Press(ribs=((offset, t, length), ...),
  axis=)` for lid ribs of your own. `SwitchPosts` carries a slide switch under its slot in the lid.
- **Servos**: `ServoSeat` also takes one with its ear plate level (it rests on the posts), `hold=(1,)` leaves out a post;
  `ServoFrame` holds one that stands on end, screwed on by both ears.
- **Other fronts**: `Stance("+x")` turns solids, boxes and spec poses for a robot that looks along X, `Stance(inverted=True, level=z)` for
  one whose lid is its belly.
- **Spec records**: `robot.cad.chassis.records.records(CHASSIS, LidScrews(...), Drive(wheel_x), {"battery": Held(PACK, ...), ...})` writes the
  motors, wheels, packs, inserts, screws and wires from the chassis itself; `inserts(...)` does the same for screws on any face.
An outline that crosses itself, or has no room inside its wall, is a `ChassisUnfit`. A `finish` whose fillet silently takes the rim or the
floor of the tub with it (the kernel calls that a success) raises `FilletLost` with the mm; one that cuts the tub lower on purpose says
`.tub(trims=True)`.
`.tub(finish=)` and `.lid(finish=)` take a function that rounds the inside corners before the cuts, usually
`soften`; give the shell `corner_r=0, notch_r=0` then. A tub that is a sculpture (my_first_bot: tilted lid, wheels in wells
inside the body; infernal: facets on slanted planes round such wells; io: a rounded bumper round a flat floor, no walls; jiggy_sawdust:
all hangs from a leaning rear wall and goes in from below) keeps its own code.

**Rounded inside corners** (`robot.cad.rounding`). WHY: a sharp inside corner is where a print cracks, and the kernel
refuses or silently breaks many fillets, so each robot carried its own retry code. `soften(part, r, pick)` rounds every
inside corner chain by chain and leaves what cannot take the radius; `ease(solid, radii, pick)` goes edge by edge with
fallback radii; `round_inside` does the print axis first; `rounded(cutter, r)` and `round_notches(sketch, r)` round
cutters and sketches. Choose edges with `at_mid`, `somewhere`, `everywhere`, `near`, `along`. Do not copy this code into
a robot: bind its options once with `functools.partial`.

**Assembly mates** (`robot.cad.mates`, applied on spec load). WHY: hand-typed world coordinates drift when the part
they sit on moves. A part with `"mate": {"to": "plate", "constraints": [{"type": "face", "a": "top", "b": "face",
"offset": 0}, {"type": "coaxial", "a": "bore", "b": "shaft"}]}` gets its `at`/`rot` solved from the target's
current pose (features in each part's own frame, by name from `"features"` or inline). Types: face, coaxial (+axial
offset), point_on_plane, point, angle. Sequential rigid solve; mates chain, so moving a part moves its dependents.

**Smooth parts** (`robot.cad.smooth`). WHY: stacked extrusions at measured heights leave stair steps (90 deg creases)
that fail section/silhouette matching. `loft_stations([Station(z, profile), ...])` lofts exact B-spline / ellipse /
rounded-rect sections; `sweep_profile`, `fillet_all`. `smoothness(solid)` reports max crease angle, section-radius
curvature and step count; a loft scores ~0 steps, a stack scores one per tread. Test new organic parts with it.

**Curve fitting** (`robot.cad.fit`, `measure-ref --fit`). WHY: organic outlines were copied as dense polylines (a copy
and a stair source) or guessed. `fit_bspline(points)` finds the FEWEST control points (4..8, capped) meeting RMS
<= 0.3 mm; `segments()` splits an outline into lines and arcs; `fillet_radii()`. The ctrl lists go straight into a
`{"type": "bspline", "ctrl": [...]}` profile for `loft_stations`.

**Reference measuring** `python3 -m robot measure-ref ref.stl|step [--part NAME] [--sections N] [--fit]
[--stations "z:2,5;x:0"] [--md]`. WHY: params were guessed from renders. Prints numbers only: bbox, per-axis section
sizes/areas/hole counts, holes (diameter, shape round/D/hex/slot, shapes along the axis, axis, through/depth, csk
angle + dia, cbore dia + depth), wall thickness stats, fillet radii, and with --fit low-DOF sketches. A guard
refuses to print any point list longer than 8 (no polygons/meshes): type the numbers into params.

**Incremental verify** `python3 -m robot verify spec.json --changed`. WHY: full verifies take minutes, so people
skipped them. Each check group's actual reads of part geometry are recorded; a group is reused only if the spec
(minus geometry fields), code, options, earlier groups' outputs and every part it read are unchanged. Equivalence with
a full run is tested. It takes the same options as `verify` (`--tier`, `--only`, `--skip`, `--failing`, `--llm`) and a partial run says so.

**Done gate** `python3 -m robot gate spec.json [--renders DIR] [--views iso.png,top.png]`. WHY: "matches the
reference" was claimed on partial evidence. Prints PASS/FAIL for: full verify 0 blockers, every
`reference_cad.diff`/`.features` passing (and present), every `intent.support_free`/`printability.*` passing (and
present), render PNGs present and newer than the spec. Exit 0 only when all pass. Run it before claiming a match.

## Parametric build code (`param.*`, group `param`, opt out with `review.param.enabled: false`)

Rule: **dims come from params + relations; raw numbers only in organic tables.** Declare every dimension once as a
named module-level constant (or spec param), then place features by relation: centre of X, offset from a corner/face of
Y, mirror of Z. `param.literals` (BLOCKER) fires when a build function holds more than `review.param.max_literals`
(default 3) unexplained numeric literals; trivial values (0, 1, 2, 0.5, -1, 90, 180, 360), subscript indices and
default-argument values do not count. `param.duplicate` (WARNING) fires when one value appears in >= 3 places: make it
one param. Genuinely organic data (B-spline control points traced from a reference) is marked
`# param: organic <reason>` on/above the `def`, or around a region closed by `# param: end`, or in spec
`param_exempt: [{"func": ..., "reason": ...}]`; an exemption without a reason is a BLOCKER. Metric:
`param.literal_count`. Per-function table: `python -m robot.checks.param_lint <spec.json> [N]`.
Structure warnings in the same group: `param.pattern` (>= 3 literal points on a row/grid/circle: use
`GridLocations`/`PolarLocations` from a named pitch/radius/count), `param.mirror` (a `*_left`/`*_right` or `_l`/`_r`
function pair both built from literals with no `mirror()`: build one side and mirror it), `param.placement`
(`translate`/`moved`/`Location`/`Pos` with all-literal coords: place by Joint/mate or relative to a named feature).

## Geometry sanity (`geom.*`, group `geom`, per check opt out with `geom_ok`)

Rule: **a made part is one clean solid — no degenerate edges, slivers, near-miss steps or holes, off-axis faces, open
shells or zero-thickness bodies.** `geom.tiny_edge` (BLOCKER) fires on an edge shorter than `review.geom.min_edge_mm`
(default 0.05 mm, scaled by part size): a boolean left a knife edge that no cutter or printer resolves. `geom.sliver_face`
(BLOCKER) on a face thinner than `review.geom.min_face_mm` relative to its extent: split the boolean differently.
`geom.near_coplanar_step` (WARNING) on two nominally coplanar faces offset by less than `review.geom.step_mm`
(default 0.02 mm): make them exactly one plane. `geom.near_miss_hole` (WARNING) on two holes closer than
`review.geom.hole_gap_mm` (default 0.1 mm) edge to edge, or a hole within that of an edge: move or merge them.
`geom.off_axis_face` (WARNING) on a face whose normal is a few degrees off an axis (default `review.geom.skew_deg` 0.5):
snap the sketch or the rotation. `geom.open_shell` (BLOCKER) on a mesh with boundary or non-manifold edges: the solid is
not closed (a missing face, or two bodies touching edge to edge). `geom.zero_thickness` (BLOCKER) on a body with (almost)
no extent or volume: a boolean removed the whole part or an extrude had ~0 depth. Parts whose geometry did not load are
NOT CHECKED, never a pass.

## What an exception can and cannot do

- `waive` on a fastener: key = the exact check id (`fastener_seat.csk_flush`; a group name does nothing), reason of 20 characters or more naming a
  part id of THIS robot's own `reference_cad` / `reference_bom`, whose file (`reference_doc.path` or `reference_cad.corners`) and photos are in the
  robot's folder. Measured strength is never waived: `fastener.engagement`, `fastener_seat.thread_bite`,
  `fastener_seat.pilot_open`, `strength.bolt_pullout`. `loose_ok`, `gap_ok` and intent `exempt` need the same kind of reason.
- Weapon shaft, bearings and uprights (`strength.shaft`, `.bearing`, `.upright`): the load is the robot stopped at 100 g, and
  more when the weapon hits harder than 0.4 N s, the usual hit of real spinners of this class (`design_hit_n.<weapon>` in the
  metrics). A shaft that yields blocks, on a sourced copy it warns. A weapon that runs only on its motor's bearings is noted,
  not judged. Nobody publishes hit forces of this class: a pass means it holds that static load, not that it survives a fight.
- `allow_overlap` is for fits. Where the parts stand it counts to 2 mm deep; more counts only while a joint is swept (linkages).
  `interference.allowed_bulk` (BLOCKER): a listed pair shares over 20 mm3 that is over 0.5 mm thick on average, so one part runs through the other.
- `reference_copy` / `proven_design` need `source` (or `evidence`) and photos in `reference/` (`validity.copy_unsourced`).
- A reason (`thin_wall_deviation`, `sharp_corners_ok`, `retained_reason`, ...) is a sentence: 20 characters, four different words. A tick is ignored.
- A threshold in `review.<group>` moves between half and twice its default at most; `integrity` cannot be switched off.
- `mass.rolls` (BLOCKER): `locomotion: walker` with a round part on the floor about a turning axle is a wheeled robot, whatever the part's `kind`.
  `mass.non_roller` (WARNING) names the 225 g limit when it is used.
- `validity.ratings` (BLOCKER): a rating that is no positive number, a `ratings_source` that is no address, or `max_cells` above the maker's range
  without one.
- `ratings` better than the catalogue's are ignored without `ratings_source` (the datasheet's http address).
- `fastener_seat.thread_bite` under 20 % is a blocker whatever `hole.into` says: the screw turns in air. A nut, insert or
  standoff without a catalogue entry has only the thread that is modelled: bore it no wider than the screw.
- `validity.robot_type`, `validity.locomotion`, `validity.joint`: a misspelt word or a joint without axis, pivot or range (under 1 deg or 0.2 mm) is an error, not a skipped check.

## Waiver audit (`waiver.*`, group `waiver_audit`)

Rule: **every opt-out is dated, individual and budgeted.** The group inventories EVERY waiver a spec carries
(`waiver.inventory`, note, metric `waiver.count`) and counts the keys taken on the author's word, such as `solid_fraction` or `exposed`
(metric `waiver.declared`). `waiver.no_expiry` (WARNING): a waiver without an `expires` date —
end the reason with ` [expires YYYY-MM-DD]`. `waiver.expired` (BLOCKER): the date has passed — fix the design and delete
the waiver, or re-argue it with a new date. `waiver.budget` (WARNING): more than `review.waiver_audit.max` (25, at most 50) waivers
in one spec, or more than `max_per_part` (4, at most 8) on one part — redesign instead of waiving. `waiver.blanket` (BLOCKER for a
reasonless group switch, WARNING otherwise): `enabled: false` for a whole group without a written reason (>= 20 chars),
or a waive key that is a bare group prefix (`joint`, `fastener`, `*`) instead of one check id. `waiver.duplicate_reason`
(WARNING): the same reason text pasted on >= 4 waivers — say what was measured at each place.

## Manufacturability drafts (`dfm.*`, group `dfm`, per check opt out with `dfm_ok`)

Rule: **a printed part must print, and a cut part must cut.** `dfm.bed_contact` (WARNING): less than
`review.dfm.min_bed_area_mm2` (20 mm2, or 8% of the footprint) of flat face rests on the bed for the declared
`print_orientation` — add a foot or turn the part. `dfm.tall_thin` (WARNING): taller than `review.dfm.max_aspect`
(6x) its smallest footprint side — lay it down or widen the base. `dfm.horizontal_hole` (WARNING): a round hole wider
than `review.dfm.max_horizontal_hole_mm` (6 mm) lies in the layer plane — teardrop it, flatten its roof, or reorient.
`dfm.sheet_tab_width` (WARNING): a tab/neck of a cut sheet outline narrower than `tab_k` x thickness (hard sheet 0.75x) —
widen it or remove it. `dfm.undeclared_tolerance` (WARNING): a shaft/pin runs in a printed bore where neither the
connection nor either part declares `clearance_mm`/`interference_mm` — FDM holes come out 0.1-0.3 mm small, so declare
the fit. Parts without a mesh or a valid `print_orientation` are NOT CHECKED, never a pass.

## What spins, and what draws current (check revision 63)

- **Rotor**: every number of a spinning weapon (tip speed, energy, balance, gyro, battery gap, floor margin) is that of the whole
  spinning assembly: the weapon, its `rotates_with` group, what hangs on it without a joint, what is bolted or fused to it
  (`robot/checks/rotor.py`). Give the discs, hub, shaft and bell of one weapon the same `rotates_with`; a spacer that stands still says
  `"rotates_with": "fixed"`. With two weapons `weapon_energy_j`, `weapon_rpm` ... are the stronger one's; `weapon_energy_j.<part>` has each.
- **Servo** (`electrical.servo_supply`): a servo without a wire, or on more volts than it takes (`max_v`, else 1.25 x `nominal_v`), blocks.
  A `signal` wire from a board without a regulator (Malenki Nano) carries pulses only: warning until a `power` wire says what feeds it.
- **ESC channels**: motors wired to one port (`esc.m1`) add up, at the pack's voltage. Over the burst rating is a warning, over twice it a
  blocker (1.5 times on a weapon ESC). A Malenki Nano gives 1.8 A a channel at most, on 2S at most.
- **Walls that lean, sealed voids, floors, arms**: a knife edge on a print is `mfg.sharp_edge` (warning); a closed void in a turned, milled or
  sheet part is a `process.geometry` blocker; `ground_z` above a wheel's lowest point is `ground.wheel_below` (blocker); a spinner on a moving arm
  is swept at every angle of the arm.
- A phase lead may run beside its own motor's bell for its last 15 mm, as long as it does not touch it. Everywhere else, and
  for every other wire, 2 mm to the swept volume of the whole rotor holds.
- `mfg.thin_wall` blocks when at least 5 mm² under 70 % of the minimum lies in one place (or 0.1 % of the part's surface in
  all). A smaller spot is a warning.

## Thermal and brownout (`thermal.*`, group `thermal`)

Rule: **the pack must hold voltage at peak current.** Loaded voltage is `nominal_v - I_peak * R_pack`
(`internal_resistance_mohm` from the catalogue battery; `I_peak` from the power group's `peak_current_a` metric, else the
sum of the motors' rated max current - stated as a lower bound in the finding). `thermal.brownout` (BLOCKER): loaded
voltage under what the receiver needs: the catalogue's `min_supply_v` plus 0.5 V (Malenki Nano 3.6 V), or without that figure 2.75 V per cell (5.5 V on 2S, where the 5 V regulator gives out; 3.3 V on 1S) - the receiver resets mid-fight and it looks like a radio failure. `thermal.sag` (WARNING):
under 3.5 V/cell - margin is thin, a fresher charge or a higher-C pack helps. `thermal.ok` (pass): loaded voltage with
the numbers stated. The load on each ESC is judged by `electrical.esc_*_current`. A spec without a
catalogue battery, or missing cells / internal resistance / any current number, is NOT CHECKED, never a pass.

`wire.gauge_current`: a power wire that only feeds a drive ESC carries the peak of that ESC's motors; one that feeds more, or whose load is
unknown, carries the robot's peak. `connector.rating`: 3 times the plug's continuous rating, or the catalogue battery's `connector_burst_a`
when the maker rates pack and fitted plug together. Never put a figure in the catalogue without its source.

## Hit reaction and gyroscopic wheel-lift (`impact.*`, group `impact`)

Rule: **the weapon must not throw the robot around.** From the power group's weapon energy and rpm (inertia
`I = 2E / omega^2`): `impact.gyro_lift` (BLOCKER): turning at a hard pivot (15 rad/s) demands more than 0.75x the
gyroscopic lift threshold `Omega_lift = m g (track/2) / (I omega)` - the inside wheels lift in a turn; widen the track,
slow the turn, or store less energy. For a declared vertical spinner (`weapon_orientation: vspin`) the same finding is a
WARNING instead: a horizontal spin axis couples every turn into roll, so no usable vertical weapon sits under the block
(the reference vert itself is ~8x over) - stutter turns are the accepted trade-off, the check reports the margin.
`impact.gyro_lift_margin` (WARNING): over 0.5x of the threshold. `impact.hop`
(WARNING): about `0.5%` of the weapon energy throws the robot more than 30 mm off the floor - wheels lose drive and
steering mid-exchange. `impact.yaw` (WARNING): a horizontal hit yaws the robot over 720 deg/s from equal-and-opposite
momentum (`I_w omega / I_yaw`, `I_yaw ~ m (footprint/2)^2`). `impact.ok` (pass) when every judged margin is fine. No
weapon energy + rpm + mass, no measurable track, or no footprint for a horizontal weapon: NOT CHECKED.

## Dead pose (`rest.*`, group `rest`)

Rule: **the weapon must clear the floor at every rest angle.** When power is cut the weapon coasts to an unknowable
angle, so the check sweeps each weapon body's full rotation about its spin axis (exact: every vertex traces a circle,
and the circle's lowest point is known in closed form). `rest.weapon_drag` (BLOCKER): some rotation reaches the floor
plane - the dead robot props itself on its own blade, the wheels lift and the tip digs into a seam; raise the weapon
or its spin axis. `rest.weapon_graze` (WARNING): some rotation comes within the profile's `min_ground_clearance_mm`
of the floor - parked on a bump, the dead weapon scrapes. `rest.ok` (pass): lowest swept point with the number stated.
A spec with no weapon body carrying a spin axis: NOT CHECKED, never a pass.

## Clearance at rest (`clearance.*`, group `clearance`)

Rule: **the robot must clear the floor with the tyres squashed and the wedge bent.** Tyre squash is 8 % of the wheel
radius for elastomer tyres (TPU/silicone/rubber), 2 % for rigid wheels - override per wheel with `tire_squash_mm` on
the part, or globally with `rest.tire_squash_mm` in the spec. `clearance.squash` (WARNING): the lowest body point has
less than `min_ground_clearance_mm` left once the tyres carry the weight - it rides the floor at rest; raise the
chassis, use bigger or firmer wheels. A wedge carrying part of the weight (the ground group's `wedge_load_frac`)
bends down as a cantilever `d = f W L^3 / (3 E I)` with the root section from the wedge's own geometry.
`clearance.wedge_deflection` (WARNING): the bent tip goes below the floor - it ploughs and the drive wheels lift;
thicken or shorten the wedge, move its support forward, or move mass back off the tip. No wheels, no total mass, no
wedge or no wedge load: that half is NOT CHECKED, never a pass.

## Between-fight service (`service.*`, group `service`)

Rule: **the battery, the weapon and the wheels must each come out along one straight line.** Rays from the part's own
surface along the 6 axis directions and the 8 space diagonals must reach open air without hitting any other solid
(screws included - a screw through the strap blocks the pull). `service.battery_pull`, `service.weapon_pull`,
`service.wheel_pull` (WARNING): no straight extraction path exists, so the swap needs other parts removed first and
costs match time; give the part an open hatch or slot on one face. `service.ok` (pass): every service part has at
least one unobstructed direction. A spec with no battery, weapon or wheel parts built: NOT CHECKED, never a pass.

## Named fits (`robot/fits.py`)

Printed holes come out 0.1-0.3 mm small, so a bore modelled at nominal will not take its part. A feature declares a
named fit and `fits.cad_diameter(name, nominal, hole_process)` gives the CAD diameter: `bearing_press` (+0.10 mm FDM),
`bearing_slip` (+0.20), `shaft_running` (+0.25), `shaft_press` (+0.05), `screw_clear_tight/_loose` (+0.20/+0.45),
`self_tap_plastic` (-0.35 pilot), `heatset_m2/m2.5/m3` (-0.10 insert bore), `axle_dflat_n20` (+0.20), `pocket_snug`
(+0.15), `pocket_loose` (+0.40). Processes scale the compensation: FDM 1.0x, SLA 0.5x, cast 0.75x, CNC 0. `fits.check`
returns whether a measured diameter is inside the kind's band (press 0.06, thread 0.08, running 0.10, clearance 0.12).

## Slice-based mass & print-time estimate (`robot/slice_est.py`)

A mesh's volume says what a solid part weighs; a slicer says what a printed one weighs. `slice_est.estimate(mesh)`
slices an oriented mesh at layer height and sums the extrusion: `walls` perimeter passes at the bead section (nozzle x
layer, nozzle from the printer profile), a solid skin (0.6 mm) at the top and bottom, and `infill_pct` of the section
area elsewhere. Extruded volume gives `mass_g` (volume x spool density), `filament_m` (volume / 1.75 mm filament cross
section) and `time_min` (volume / (bead section x speed) + 2 s per layer + 60 s heat-up). `slice_est.write(parts, out)`
takes the same `(id, mesh, print_orientation)` tuples as `plate.write` and writes `slice_est.json` / `slice_est.csv`.
`mesh_mass_g` is reported alongside for comparison; a slice that fails falls back to the mean section, never a crash.

## DXF sheet/turned-part order pack (`robot/dxf_order.py`)

Not every part is printed. `dxf_order.rows(spec, meshes=None)` classifies made parts by canonical process: sheet parts
(`laser`, `waterjet`, `sheet`, `bent_sheet`) become cut blanks - thickness snapped up to the material's real stock sizes
(`catalog.SHEET_STOCK_MM`), blank size = profile outline + 3 mm clamping margin, a DXF on layer `CUT` when a mesh is
given; turned parts become bar orders - stock diameter snapped up to `catalog.ROD_STOCK_MM`, length + 1 mm facing
allowance per end. A thickness or stock size that is not real is flagged in the row's `note`, never silently rounded.
`dxf_order.write(spec, out, meshes)` writes `dxf/<id>.dxf`, `order_sheet.csv`, `order_turned.csv` and `dxf_order.json`.

## Requirements block (`requirements.*`, group `requirements`)

A spec may declare a top-level `requirements` object - the design's intent as numbers. Each supported key is compared
with the metric an earlier group measured: `weapon_energy_j` (min), `weapon_tip_speed_mps` (min/max, converted from the
power group's mph), `peak_current_a` (max), `runtime_min` (min), `mass_max_g` (max), `mass_margin_g` (min: limit minus
worst-case mass), `footprint_max_mm` (max), `budget_gbp` (max against the BOM cost). A requirement that misses is a
BLOCKER with expected/actual; `requirements.unknown_key` (BLOCKER) is a requirement the verifier cannot judge (silently
ignoring intent is worse). Keys that have no metric yet (top_speed_mps, push_force_n, must_survive, invertible) and
metrics that were not computed this run are NOT CHECKED, never a pass.

## Fastener engagement vs the clamped stack (`engagement.*`, group `engagement`)

Rule: **a screw must be longer than the parts it clamps, and its thread must bite the host.** The clamped stack is
the summed thickness of the `through` parts along the screw axis. `engagement.clamp_short` (BLOCKER): the usable
shank is not longer than the stack - the head bottoms out on the first part and nothing is clamped. `engagement.pct_low`
(WARNING): thread engagement under `review.engagement.plastic_x_d` (default 2) x the thread diameter in a PRINTED
host (`fastener.engagement` blocks under 1.5 d everywhere; plastic wants 2 d). The design's minimum engagement,
as a percent of one thread diameter, is reported in the metrics (`fastener_engagement_min_pct`). A designation the
catalogue cannot parse is NOT CHECKED, never a pass.

## Tool access for every fastener (`tool_access.*`, group `tool_access`)

Rule: **every screw needs its driver, every nut needs its wrench.** `fastener.access` proves the driver path only for
screws that declare a `tool`. `tool_access.blocked` (BLOCKER): a screw with NO declared tool (its catalogue hex key
is assumed) whose straight driver path out of the head is blocked by another part. `tool_access.nut_blocked`
(BLOCKER): the wrench ring around a nut (its width across flats + `profile.driver_access_radius_mm` clearance) is
occupied by a part that is not in the joint being tightened - the nut cannot be held or torqued. Fix: open a wrench
pocket, use a retained/slot nut, or design the joint so only the screw turns.

## Wire chafe, bend radius, strain relief (`wire_care.*`, group `wire_care`)

Rule: **the harness must survive vibration and hits, not just fit.** Judged from the declared harness (ports + `via`
waypoints), no router needed. `wire_care.bend` (WARNING): a via corner tighter than `review.wire_care.bend_x_od`
(default 2) x the wire's outer diameter work-hardens the strands. `wire_care.chafe` (WARNING): the wire passes
through a thin wall of a part it does not terminate on (through a hole: in and out inside `wall_max_mm`, default 6,
never inside the solid) - the hole edge saws the insulation; opt out with `grommet: true` on the wire once it is
lined or deburred. `wire_care.strain_relief` (WARNING): a wire ending on a vibrating part (motor, weapon_motor,
servo) has no via anchor within `relief_dist_mm` (default 12) of that end, no `slack_mm` and no `strain_relief`
note - vibration works the crimp until it fails. A wire whose ports do not resolve is NOT CHECKED, never a pass.
## RF placement (`rf.*`, group `rf`)

Rule: **the receiver must hear the transmitter.** `rf.noise_proximity` (WARNING): a receiver sits under 20 mm from a
motor or ESC (severe) or under 30 mm (thin margin) - brushed motors and ESCs are PWM switching noise sources that swamp
2.4 GHz at that range; move the receiver to the far corner or twist/shield the motor wires. `rf.antenna_blocked`
(WARNING): conductive material (metal, carbon-fibre or carbon-filled plate, a motor can, a cell pouch, any fastener
body) sits over the receiver's top face within 15 mm - the antenna exits from the top and 2.4 GHz does not pass through
conductors; cut a window, use plastic there, or stand the antenna out through a tube. `rf.ok` (pass): nearest noise
source and the clear exit stated. A spec with no receiver is NOT CHECKED, never a pass.

## COM over the drive contact patch (`traction.*`, group `traction`)

Rule: **the weight must sit on the driven wheels, with margin.** The driven wheels' floor contacts (vertices within
2 mm of the floor, wheels not marked `driven: false` in their part extras) form a convex patch; the centre of mass from
the mass group must project inside it. `traction.com_outside_patch` (WARNING): the COM projects outside the patch - the
weight rests on the skid or wedge instead of the driven wheels, so they grip only with the load they have left and the
robot pivots under a hard push; move mass over the wheels or lift the skid. `traction.patch_margin` (WARNING): the COM is inside but within max(5 mm, 10% of the patch's
smaller half-extent) of an edge - the first hard push unloads the wheels. `traction.ok` (pass): margin stated. No COM
from the mass group, no driven wheel touching the floor, or contacts that do not form a patch: NOT CHECKED, never a pass.
Metrics: `drive_patch_margin_mm`, `com_in_drive_patch`.

## Builder profile (`builder.*`, group `builder`)

Rule: **a design is only as buildable as the bench it is built on.** A spec may declare a top-level `builder` key: a
preset id from `robot/builders/*.json` (`novice_ender3`, `club_member`, `expert`) or the object itself (`printer` - a
`robot/mfg_profiles.py` printer id, `materials` - catalog material ids on the shelf, `processes`, `tools`, `budget_gbp`,
`skill` - novice | intermediate | expert). `builder.bed_fit` (WARNING): a printed part, in its declared
`print_orientation`, is bigger than the printer's bed or Z - split it, section it, or change machine.
`builder.material_unavailable` (WARNING): a part's material is not on the shelf. `builder.process_unavailable` (WARNING):
a part needs a process the builder cannot run. `builder.tool_missing` (WARNING): heat-set inserts with no soldering iron
on the bench. `builder.skill` (WARNING): heat-set inserts need intermediate skill, machined parts (cnc / turned /
waterjet) need expert. `builder.budget` (WARNING): the purchasable BOM cost (robot/bom_out, also published as the
`bom_cost_gbp` metric) exceeds `budget_gbp`. `builder.unknown` (WARNING): the preset id or printer is not known.
`builder.ok` (pass) when the whole design fits the bench. No `builder` key: NOT CHECKED, the report is unchanged.

## Photo details that keep the outline (`robot plate`, `robot colors`)

The photo review (`robot diff-photo`, Haiku notes) most often reports details, not the outline: "photo has separate deck
plates screwed on, model is one slab", "photo shows screw heads, model has none", "white plates on a yellow frame,
model is all grey". Fix them with these tools instead of reshaping, then re-run `robot likeness` (it must not drop) and
`robot verify`:
- **Separate plates:** `robot plate spec.json --face +z --id top_plate --screws 4 [--material pc]`
  splits the skin of the chassis's largest flat face off as its own part (a lid over the tub's pockets; kind
  `structure`, because the wire router only routes inside the structure parts' box),
  a shade lighter than the chassis so its outline reads. The
  union is unchanged, so the silhouette is too. It refuses splits that would break a part into two solids or add
  tiny edges, and splits whose skin is mostly pocket. `--screws N` also fixes the plate on with N flush M2 button
  screws (`robot screws`, so the photo's screw heads come with it). It places them where the chassis has 8.5 mm of
  material under the plate. Where it doesn't (a thin-walled tub), it fuses a 6 mm boss to the wall inside the closed cavity, keeping
  only bosses that touch nothing else and add no tiny edge. The thickness (default: the first of 2, 2.5, 3 and 1.5 mm
  that fits) must not leave a skin under 0.9 mm on the chassis, so the plate is usually the whole deck. A metal or carbon plate weighs
  2-3 times as much as a printed one, so check `mass` first. Use `--face +y` for a front plate.
- **Colours:** `robot colors spec.json [--dry] [--force] [--debug renders/]` samples each large made part's colour
  from the reference photos at the camera `likeness` picks. It replaces only placeholder colours (none, or the
  generators' plain mid grey) and only with a clearly different colour. No geometry changes. It skips photos whose
  silhouette IoU is under 0.6, and skips bought parts and wheels, because a model that still differs from the photo
  puts them on the wrong pixels. Clear or shiny parts sample as whatever is behind them, so check the `--debug`
  sheet (photo with the model's part outlines in red) before using `--force`.

## Fixing collisions without hand maths (jiggle)

- Read `ROOT CAUSES` first: one collision = one item; its consequences (fit, assembly.blocked, sweeps) go with it.
- Overlap blockers state measured fixes ("move `switch` +y 0.62 mm"). Do not recompute geometry by hand.
- Link placements to masters: spec `"params": {"P": "src/x/params.py"}` and `"at": [0, "P.switch_y()", "P.SWITCH_Z"]`.
  Pockets, holes, slots and the part then all derive from the same master.
- Solve over masters: `python3 -m robot jiggle spec.json --param src/x/params.py:SWITCH_BAY=4:14:0.1 --write-params`
  (or list `"levers": [{"param": "src/x/params.py:SWITCH_BAY", "lo": 4, "hi": 14, "step": 0.1}]` in the spec).
  It rebuilds with overridden masters (every relation re-derives), uses a finite-difference Jacobian + damped least
  squares, and writes the new literal into params.py. Then run `robot verify`.


## Look it up, don't guess
- Spec field spelling/shape: `robot field NAME` (examples from verified specs + which checks read it).
- Part does not fit: `robot probe --place PART` for the free box, then `robot catalog --kind KIND --fits LxWxH`.
- Overlap of a few tenths of a mm: the `fit.interference` message gives the measured move; apply it, don't guess.
- Generate spec.json from the CAD masters (`make_spec.py`); never hand-patch coordinates that a master drives.
  Build its `made`/`cots`/`join`/`wire`/`insert` helpers from `robot/specgen.py` (settings, not copied code);
  `python tools/specgen_check.py ROBOT` shows whether the generator still writes the committed spec.json byte for byte.
  `write_spec(..., holes=True)` also measures the screws' `hole` records, so `robot fasteners --fill` is not a second step (and
  regenerating does not lose them); call it under `if __name__ == "__main__":`, because it builds the parts in worker processes.

- Two-wheel robot: add a part of kind `skid` or `caster` (ball caster) on the centre-of-mass side; `ground.pitch_rest` tells you the max height so it lands before the weapon.


## Small-LLM playbook (from Haiku runs, 2026-11-17)
1. Commit after every fix step (small commits; never `git stash` a shared tree).
2. Run `verify`, `probe --place`, `render` in the background and wait on the output file; never `sleep` loops.
3. Inner tier `proxy.*` lines are approximations: confirm with the full group (`--only wiring,assembly`) before redesigning.
4. Look things up, don't guess: `robot field NAME` (examples + keys used inside a block, e.g. wire `via`),
   `robot catalog --kind battery|bearing --fits LxWxH`, `robot probe`.
5. Use known part kinds (`craft.unknown_kind` lists them): `motor` for drive gearmotors, `weapon_motor`, `caster`, `skid`, `hub`.
   A wrong kind silently turns checks off.
6. Read masses and sizes from the catalogue in your params; never copy them as literals (they go stale).
7. Rotor parts share one `rotates_with` label (a label, not a part id); a part bolted to the rotor is part of it.
8. Things under a horizontal spinner: the bar sweeps a full disc; only parts on the axis (hub, centre caster on a bearing) can sit inside it.
9. Spin-up kick: declare `weapon.esc_ramp_s` when the ESC ramps the throttle.
10. Fix lines carry numbers (mAh needed, mm to move, skid height): apply them literally first.
11. Do not stop to report a plan: implement it, commit, verify, repeat until 0 blockers or truly stuck.
12. Fast loop: `robot verify SPEC --failing --llm` re-runs only the groups that blocked last time (plus the groups those read);
    `--except visual` runs everything else. With nothing left to repeat, `--failing` runs the whole tier. Only a full run ends in ok=True.
13. `--llm` ends with OPT-OUTS: every exposed/waive/assembly_ok/... in the spec. Adding one to clear a blocker is cheating;
    fix the geometry instead.

## Copying a real robot (`reference_copy`)
A copy must look and work like the original, so our own combat-effectiveness taste must not force it to change. Add
`"reference_copy": {"robot": "Baphomet", "source": "AWS wiki photos aws74-77"}` to the spec: `spinner.reach` (rim must reach the
floor, weapon must lead), `spinner.mass_share`, `shape.weapon_leads`, `archetype.blade_lead`, `archetype.wedgelets_flank` and the
`combat`/`coverage` groups then drop from BLOCKER to WARNING and are listed under `copy_mode` in the report. Buildability
(interference, assembly, mass, fit, fasteners, wiring) is never relaxed. Our own robots (no `reference_copy`) keep every rule.
With a `source`, a weapon axis leaning up to 20 deg from the one its robot type implies (`kin.weapon_axis_orientation`) is a
warning too: model the real lean, never straighten it.
A printed nose over 5 mm thick that yields under the 300 N tip load is a warning when a photo of the real robot shows that part
printed in that shape. Name the photo (a file in `reference/`) and what it shows, per part, in `reference_copy`:
`"printed_front": {"nose": {"photo": "ref.png", "shows": "layer lines run across the whole orange nose"}}`. Never claim it without
seeing it; a part you cannot see, or added yourself, must be strong enough.
Code: `robot/checks/copymode.py`.

## Photo pose (`robot pose-photo SPEC`)
Monocular depth (Depth Anything V2 small, ONNX CPU, auto-downloaded) + silhouette fit of the CAD through a pinhole camera.
Writes `<robot>/pose/<photo>.pose.json` (camera az/el/roll, distance, fx/fy/cx/cy, robot-in-camera 4x4, scores, runner-ups,
`confidence`), `.depth.png` and a side-by-side `.overlay.png`. `view_string` ("az,el!") feeds `robot render --view`.
Evidence is photo mask + depth only; the declared REFERENCE.json view is reported, not used. Robot assumed flat on floor.
REFERENCE.json `crop`, `pose` and `build` count as in the likeness check; intrinsics are always in full-photo pixels.
`confidence` is "low" under IoU 0.85, "ambiguous" when another viewpoint fits nearly as well, else "high".
`robot part-pose SPEC [SEGDIR]`: per partseg part, median metric depth, 3D centroid / normal / extent in the robot frame and
pairwise offsets (`part_pose.json` in the segments folder). Needs pose-photo + partseg export; trust only if `calibration.r` is high.
