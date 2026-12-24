# Recurring struggles (photo builds) and what fixes them

Each entry: what kept going wrong, and the shared fix (tool or hint). Add yours; keep it short.

## Ref PRs 148-175, batch 1 (flippant, p_s_t_f_u, stagnant, speed_demon, ...)
- Dev's per-photo camera check turned old passes into `likeness.view` blockers: labels like `front` on a 3/4 photo.
  Fix: read the photo (handedness rule in robot/docs/FACTS.md), relabel with a `view_source` reason.
- Mass 150-170 g from 2.5 mm hollowing walls on unibody prints. Fix: `python3 -m robot.tools.shell_wall spec 1.5`.
- `robot likeness` overlays in `renders/` failed wire.render_wires. Fix: the check now skips `likeness_*` / `diff_*`.
- integrity.volume blocker after an intended plate change gave no way out. Fix: its hint now names `volume_mm3`.
- Armour panels with 0 screws (connection.cover_fasteners): bolt them (2x M2 tapped, `robot fasteners --fill`) or,
  when the plate is truly one print with the chassis (`fused_with`), it is a wedge, not a panel.
- Even at 1.5 mm shell walls the round-4 chassis kept 2.5 mm solid blocks round every pocket (speed_demon still 154 g).
  Fix: `shell_wall ... --pocket-shrink 1.0`.
- Clusterbots (goobers 89/38 g, termite_cluster 108/50 g, tip_and_pit 89/75 g) were built with full-size parts
  (N20, 2S 180 mAh, Malenki): no wall trick fixes that. Pick N10 drive + 1S cell from the start for bots under 80 g.

## Ref PRs 176-206 (corsac, alpha, ...)
- White/light robots on a white backdrop: the default `robot mask` drops the bright top (orion lost its lid,
  liftoff its rear), so likeness sat at 0.65-0.74 whatever the shape. Compare the mask with the photo; re-cut with
  `robot mask photo out --thr 10` and record `mask_thr` {photo: 10} in REFERENCE.json (orion 0.74 -> pass,
  liftoff 0.65 -> 0.79).
- Hinged flippers/lifters with no servo (`power.weapon_motor`): add `servo_cs07` in a pocket, name it in
  `weapon.motor`, wire `el_esc.wpn` -> `servo.signal`; clear the sweep by cutting the arm's poses (1.67, 3.33, ...
  every 4 deg, no offset) from the chassis; offset copies of a big arm OOM or empty the boolean.
- `integrity.solids` open shell on round-4 hollow chassis: the +-x/y/z cavity copies leave zero wall at the inside
  corners of wheel wells (non-manifold edge). Fix: `robot.tools.shell_wall spec.json keep --corners`.

## Ref PRs 148-175, batch 3 (what blocked the drafts)
- Round-4 hinged weapons (lifters, axes, claws) often rest 0.6-1.6 mm inside the chassis or a cross bar
  (`proxy.sweep ... at 0.0`), and mirrored arms get one servo only (`power.weapon_motor` on the twin). Check
  `robot probe spec.json --joint ARM` first; cut a slot (box over the arm's x band) instead of guessing; give each
  arm its own actuator or join the twins with `fused_with`/`parent` so one servo drives both.
- An axe declared 0..80 about +x swung BACKWARDS into the floor (dantomthor). Check the sweep direction: a point
  at +z goes to -y under a positive turn about +x; an axe leaning back needs axis [-1, 0, 0].
- A moving part's head/tool built as a separate part with no `parent` stays behind when the arm moves; give it
  `parent` (+ `fused_with` if it is one print).
- Photos the camera grid cannot represent (elevation 70, close wide-angle shots, two robots overlapping, two
  photos of different front setups) leave likeness 0.6-0.75 however the model is shaped. Say so in the PR rather
  than distorting the model or relabelling against the camera audit.

## Ref PRs 108-147, batch 1 (stronghold, ant_ratchet, delta_v, ice_breaker_junior, ...)
- Wheeled robots declared `locomotion: "wheels"` / `"walker"` and were judged against 225 g (delta_v 412 g looked
  "a bit heavy"). Fix: `mass.is_roller`: wheel/track words, unknown words and a walker with `wheel` parts are rollers
  (150 g); only a real walker/shuffler keeps 225 g.
- Every build failed `likeness.silhouette`, partly because the user-picked photo cameras sit at elevation 35 and the
  gate only had 25 / 45 rings (stronghold aws72: 0.73 at 25 vs 0.78 at 35, same model). Fix: a 35 deg ring; the
  stock-template bar uses the same cameras, so the threshold is unchanged.
- Kit-draft chassis are solid prisms with pockets cut in (ant_ratchet chassis 188 g, "fills 74% of its box");
  `shell_wall` only thins existing round-4 cavities. Fix: `robot hollow spec.json [--part P] [--wall 1.5]` makes the
  cavity (cores shrunk analytically, wall-thick keep boxes round every part/screw inside): 188 g -> 45 g.
- Panels printed in one piece with the chassis (`fused_with`) still failed `connection.cover_fasteners`. Fix: fused
  panels are exempt (the join is checked by `connection.fused_mismatch`).
- `proxy.wiring` replays the full router's routes with a stricter clearance, so a route the router just found can be
  "blocked" (ant_ratchet `w_sw_esc` skimming the battery top). Fix in the spec: give the wire `via` points through
  free space (`probe --at=x,y,z` each), re-run `--only wiring --json w.json`, then inner with `--baseline w.json`.
