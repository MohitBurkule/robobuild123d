# Undertow (4WD invertible wedge / control bot)

![Undertow (4WD invertible wedge / control bot)](renders/iso.png)

Verifier (`aws2025`): passes. 0 blockers, 268 warnings, 375 checks passed. 57 items NOT CHECKED (see REPORT.md).

Switch note: the archetype prefers a side-reachable switch; Undertow's switch is reachable from the top
(sky hole in both plates) only, so `switch_access` stays a warning, not a blocker.

Mass 147.6 g (range 137.2 to 158.1 g).

| Top | Exploded | Section |
|---|---|---|
| ![top](renders/top.png) | ![exploded](renders/exploded.png) | ![section](renders/section_z.png) |

## Files

- `spec.json`: the full editable design. Load it back with the robot tools to change and re-verify.
- `report.json`, `REPORT.md`: verifier output (REPORT.md ends with what was NOT CHECKED).
- `stl/`: one STL per part (mm, start pose, so they assemble when imported together; wires included).
- `step/`: exact B-rep STEP per part in the start pose, plus `assembly.step` with every part.
- `renders/`: iso, top, back, exploded and section views.

Regenerate: `python3 -m robot export spec.json undertow <dir>`
