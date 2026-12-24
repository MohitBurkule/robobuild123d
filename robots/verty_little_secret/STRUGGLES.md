# Verty Little Secret: rough build struggles (Haiku run)

## What was built
- Started from `robot template wedge_2wd` (2WD wedge, nylon chassis, two N10 motors, wedge front). Only renamed it
  "Verty Little Secret (rough)" and filled hole records. Did NOT yet model the photos' features (see below).
- Photos show: two separated pods with a central BE1806 outrunner motor and curved claw/blade pieces between them,
  gear-toothed wheels at the outer ends, tapered forked skids at the front and rear, and a top switch. The template has
  none of the central motor/claw weapon, and no pod split. Shape/size/weapon were NOT moved toward the photos.

## Setup problems
- `git merge FETCH_HEAD` from `origin dev` failed: "refusing to merge unrelated histories" (shallow clones). Needed
  `--allow-unrelated-histories`. That then gave add/add conflicts in robot/cli.py, robot/render.py, robot/GUIDE.md,
  robot/checks/support.py, robot/checks/fastener_record.py, robot/templates/wedge_2wd.json. Resolved by taking the dev
  side for all of them (guess: dev is the toolchain of record). Merge commit 9063991 on the ref branch.
- First `pip install -e '.[robot]'` failed with an OSError uninstalling the old editable build123d .pth. Re-running it
  worked. Hint for the docs: pip uninstall first, or retry.

## Verify / tooling
- `verify --tier inner --llm` was clean on the raw template (0 blockers, ~10 s). Good.
- `fasteners --fill` wrote 8 hole records but only for the grip/head/clearance fields. It did NOT write
  `insert_d` / `insert_len` for `into: insert` holes, and it wrote `cbore_depth: 0.0` for counterbored screws.
- Full tier crashed the `fastener_seat` check: `TypeError: unsupported operand type(s) for +: 'float' and 'NoneType'`.
  The message only says "Report this". Traceback location: robot/cad/seat.py line ~112 (`g0 + il`), where `il` came
  from `insert_len`. The fix that worked was to fill `insert_d` / `insert_len` from `robot.cad.fastener_catalog.insert(2.0)`
  = (3.2, 4.0). The fill tool should do this itself (holes.py line ~150 computes it).
- After that, full verify reported 14 root causes (not fixed, see below):
  - 8 x `fastener_seat.insert_bore` (heat-set bore 75-100% open or wall 50% present). Likely the insert modelled as
    a bare hole in the spec, or the 3.2 mm bore not matching the insert part.
  - 4 x `fastener_seat.cbore_depth` (floor 2.20 mm below the surface, recorded 0.00). Fill writes cbore_depth 0.0 for
    counterbored screws, which is the wrong value for the seat check.
  - `mfg.sharp_internal_corner` on both chassis halves, skipped per instructions for rough builds.
- Full verify takes about 4 min; `ROBOT_JOBS=1` was not needed.

## Guesses and gaps
- Cannot tell from the template or docs how to model the central outrunner/claw weapon. No spinner/claw template exists
  in `robot templates` (only revron, revron_ant, wedge_2wd). A new template or a weapon-kind example would help.
- No mask was made for `reference:` (needs a traced silhouette PNG), so the silhouette check is not run.
- `template` output has no `reference` block, and `field reference` examples were not read.

## Final blocker count
- Full tier: 14 root causes (12 printed by verify: 8 fastener_seat.insert_bore, 4 fastener_seat.cbore_depth, plus
  2 sharp-corner and/or insert-related lines not individually shown). Mass 114.5 / 150 g.
- Shape, size and weapon do NOT match the photos. This is a template with fastener fixes only.

## Likeness pass (second Haiku run, branch ref/verty_little_secret)
- Setup: `pip install -e '.[robot]'` failed once with the same OSError as before; second run worked. Running `python3 -m robot`
  from `/tmp` picked up a different package (`/tmp/work_pantherk/robot`), so always run from the repo root.
- Masks: `python3 -m robot mask <photo> <out.png>` worked for all 3 webp photos (`reference/*_mask.png`). Outputs look clean.
  NOTE: the mask command's usage line is not in the error list when run from the robot folder; run from repo root.
- Spec: overwrote spec.json with a copy of `robot/templates/vspin_drisk.json` plus name and 3 `reference` entries (iso, approximate).
  I did NOT reshape anything yet, so this is still a template copy.
- `verify --only likeness` took ~280 s cold (8 cache misses). That is slow for a loop; `--tier inner` would be better to document.
- Likeness result (blockers, 3 root causes):
  1. `likeness.template_copy`: made parts overlap `vspin_drisk` at voxel IoU 1.00 (limit 0.80).
  2. `likeness.silhouette` aws72: best IoU 0.56 (need 0.70 and >= template 0.62).
  3. `likeness.silhouette` aws76: best IoU 0.61 (need 0.70 and >= template 0.66).
- Photo facts that the reshape needs: two separate pods (not one chassis), a central BE1806 outrunner with a vertical
  curved-blade disc between the pods, two gear-toothed wheels on the outer ends, tapered forked skids at front and rear,
  two upright blades above the pods, a top rocker switch. The template has a single continuous chassis.
- Where I got stuck: the time cap ran out before the reshape. The chassis is one union of lofts and boxes (chassis_bottom,
  chassis_top), so splitting it into pods means editing many nested `place`/`box` entries. A helper that splits a chassis
  into two pods, or a `robot gen` hypothesis for a central-motor spinner, would make this much quicker.
- Gap: no template or hypothesis for a central-motor vertical disc between two pods. The `robot gen` route was not tried.
- Final state: likeness FAILS (1 template_copy + 2 silhouette blockers). Inner verify blocker count beyond likeness not
  measured in this pass. Renders not produced for this state.

## Sonnet 5.5 baseline run (generator route, intent.json + tools/assemble.py)
- Route: `gen build` vspin_drisk (only buildable vspin hypothesis; `mount` is front-only, so a centre-mounted disc is not
  buildable: "no assembler for vspin_disc-centre"). A custom outline with a central notch -> "no wireable layout"; a plain wide
  outline -> "no legal position for power_switch". So the intent only supplied the electronics/wheels/weapon part records; the
  two-pod body, centre weapon, wheels, forks and weapon sleeve are rebuilt in `tools/assemble.py` (post-process of the generated
  spec). That is the hand-edit the generator could not express.
- Likeness: weapon check now PASSES (disc, axis x, middle, width 25% via a rotor sleeve + two 3-hook plates, 3 teeth).
  Silhouette still FAILS: aws72 0.70, aws74 0.59, aws76 0.68 (need 0.80). Overlays show the iso photos are perspective with tall
  thin hook blades, big gear wheels and chunky forks; I could not close the gap in the time cap. Likeness: FAIL (3 silhouette blockers).
- Inner verify: 57 blockers in 54 root causes, mass 185.9 / 150 g (pods too heavy, no fasteners/inserts/pockets, weapon not one
  2D profile for `laser`, wires across the gap). Not a buildable robot yet.
- Confusing: reference `mask`/`image` paths are relative to the spec, not the repo root (FileNotFoundError doubled the path).
  `weapon.position` uses the length incl. forks, so long forks push a "middle" weapon to "rear".
- Missing generator tools/hints a smaller model needs: (1) `mount: centre` + `pods: 2` (split chassis with a central slot and
  motor between uprights); (2) outline notch support in layout; (3) a `weapon: {width_mm, hooks, radius, centre_z}` intent key that
  builds a sleeve+twin-plate weapon so width_frac passes; (4) wheel_dia / wheel position (rear-outer) intent keys; (5) fork
  length/width/thickness keys; (6) an auto-fit command that searches intent parameters against the likeness IoU; (7) tell users the
  silhouette floor with perspective photos is hard: per-view camera elevation hints would help.

## Rebuild from solved cameras (Opus 5.6)
- The kit / generator model was dropped. `vls.py` (parts) and `make_spec.py` (spec) replace it.
- Solving the three cameras jointly with the unknown points, scaled on the motor bolt pattern, gave every main size in one go.
  Guessing sizes by eye had put the width at 100 mm; it is 142 mm.
- Likeness with fitted photo cameras: 0.91 / 0.93 / 0.91 (aws72 / 74 / 76). AWS 72 is another build (no guards, wedge corners), so it
  has its own spec, `spec_aws72.json`.
- The robot stands about 4 degrees nose-down on its fork tips. `arch.com_support` now judges it in that pose (#291).
- `modules` + `teardown` in the spec are what let the weapon, both uprights and the drive units come out as units.
- Watch: the 180 mAh 2S pack drops to about 2.85 V per cell at the estimated 17 A peak (warning `thermal.sag`). The next pack that holds
  up better (27 g) puts the robot over 150 g.

## Weapon plate from flattened photos (2026-12-24)
- The first plate was a symmetric two-claw disc guessed from the edges. Projecting each photo onto the plate's plane with its solved
  camera (y, z about the axle) shows one shape in all three photos, only turned: 4 teeth and a tail. AWS 74 sees the plate almost square on.
- The tail sweeps 58 mm, so the battery bay had to move behind it. Verty Big Secret already had that bay; it now lives in `vls.py`
  (`derive()` recomputes what follows from the masters) and both robots use it.
- The half hidden windows behind the teeth are sized for balance; the photos do not settle them. AWS 72 and 76 poses are in
  REFERENCE.json (`pose`).
- The wire router keeps leads out of the padded box round the weapon, and the lowest tooth brings that box down to 8 mm above the floor.
  The leads in front of the pack are therefore stacked low, with the thin signal lead beside the thick ones (`LEAD_Z`, `LEAD_DY`), in a
  gap 0.4 mm wider than Verty Big Secret's. The cover's front lip hides them.
