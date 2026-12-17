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
