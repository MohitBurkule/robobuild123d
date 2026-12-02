# SolidWorks VBA macro guide (for future agents)

Status: SW runs STOPPED by user (2026-10-22). Use existing data first. Do NOT send new macro packs unless user asks.
Shared folder only (names proprietary parts). Not for GitHub.
Legend: [C] confirmed from files/logs, [I] inferred.

## 0. Big picture [C]
- We never ran SolidWorks. The USER ran macros in desktop SOLIDWORKS 2025 on their Windows PC (xDesign web has no macros; .sldxml has no history). We write VBA text, user pastes + F5, zips outputs, we parse.
- User is new to SolidWorks: give click-by-click steps. Never ask for SW exe/binaries (license). Never commit SW models/STEP/dumps to GitHub (reference images only).
- Source parts: user's "RVRN V2.0\revdev" folder (Windows path default in macros: `C:\Users\<user>\Downloads\Ant\Public RVRN V2.0\revdev\`).

## 1. Macro inventory (research/sldprt/deliver/*.txt; also macro/DumpFeatures.swp.bas)
| Macro | Input | Output | Use |
|---|---|---|---|
| DumpFeatures (v1/v2) | folder of .SLDPRT | `<part>.dump.txt` | feature tree, DIMs, parents, sketches (PT/SEG/REL/CONTOUR), extrude/fillet params, v2 adds FACE lines per feature. Read-only (OpenDoc6 silent+readonly). |
| DumpAssembly | open .SLDASM (active doc) | `<asm>.asmdump.txt` | COMP + XFORM, MASS/COM, MATE (+ENT geometry), INTERFERENCES |
| DumpV3 | revdev folder | `<part>.refs.txt` + tiny test parts T00..T09 | faces/edges geometry, persistent refs, fillet/chamfer edge lists (fixes empty EDGE lines in v2) |
| DumpEdges (v3, crash-safe) | folder | `<part>.edges.txt` | face+edge geometry, spline points, bcurve samples, BLEND_EDGE items |
| ABTests | EMPTY output folder | ~377 `AB_*.SLDPRT` + dump/refs + manifest.csv + make_log.txt | A/B parts (base + ONE change) to decode the binary SLDPRT format |
| PatternTests | folder | pattern test parts | pattern semantics |
| rebuild_macros/batch_rebuild.txt + ops/ | ops folder + NEW empty out folder | `*_rebuilt.SLDPRT`, `*_rebuild_log.txt`, batch_summary.txt | rebuild each part from its dump via API (oracle for our generator) |
| `<part>_rebuild.txt`, RV01_rebuild_macro.txt | out folder | same | single-part macro, data built in |
Generator: `research/sldprt/rebuild_dump/sw_gen/` (`python3 -m sw_gen --all`) writes ops + macros. Older single-file generator: `gen_sw_macro.py`, `sw_macro_template.bas`.
Output formats: `research/sldprt/dumps/FORMAT.md` (units SI: m, rad, m3). Parsers: `robot/checks/sldprt_dump.py`, `asm_dump.py`.
Data dirs: dumps/ (v1), dumps_v2/ (+faces, `rvrn 2.0.asmdump.txt`), dumps_v3, dumps_v4_edges, dumps_ab, rebuild_dump/sw_runs/batch1,batch2.

## 2. How the user runs a macro (beginner steps) [C, from RUN_ME / AB_README]
1. Close all documents in SW (unless macro needs one open: DumpAssembly needs the .SLDASM open).
2. (Optional, fewer crashes) Tools > Add-Ins: untick all, OK. Re-enable after.
3. Tools > Macro > New... name it (e.g. `ABTests.swp`), Save. VBA editor opens.
4. Open the .txt in Notepad, Ctrl+A, Ctrl+C. Click in VBA code window, Ctrl+A, Ctrl+V (replaces stub).
5. Click in code, F5. If asked which macro, pick `main`.
6. InputBox / folder dialog asks for folder. Paste path.
7. Wait; parts open/close on screen. Don't click in SW. MsgBox "Done" at end.
8. Zip outputs (right-click > Send to > Compressed folder), send.
Stop early (ABTests): create empty `STOP.txt` in output folder.
Resume after crash: restart SW, repeat 3-7 with SAME folder. Finished parts are skipped.
Compile error: ask for screenshot of highlighted line.

## 3. Conventions that made macros work [C unless noted]
- Late-bound everything (`As Object`, `Application.SldWorks`); no references to add. Works in SW2025 VBA7.
- `Option Explicit`, but wrap API calls in `On Error Resume Next` + log `Err.Number/Description` after each. Most SW calls fail silently by returning Nothing.
- `OpenDoc6(path, 1, 1+2, "", errs, warns)`: part, silent + read-only. Never saves user parts. Close with `swApp.CloseDoc doc.GetTitle`.
- All API lengths are metres, angles rad. Dumps keep SI.
- Crash-safe logging: append one line then `Close #h` every time (open/append/close helper `W`). After a hard SW crash the last line shows where it died. Mark finished files with final `DONE` line; rerun skips DONE files, redoes PARTIAL ones. Count `ATTEMPT n` lines; attempt>=1 => SAFE mode (risky sections off).
- Switches at top (DO_SPLINES, DO_SPLINE_CTRL=False, DO_BCURVE_SAMPLES, DO_BLEND_ITEMS, DO_BODY_EDGES) to disable a section for a part that keeps crashing.
- `DoEvents` in loops so SW stays responsive.
- batch_rebuild: a part that crashed SW is skipped on rerun and listed in batch_summary.txt; to retry delete its `_rebuild_log.txt`.

## 4. Pitfalls and fixes (the important part)
1. **v1 spline bug**: `GetPoints2` returns SketchPoint OBJECTS; concatenating them into a string raised a type error swallowed by `On Error Resume Next` inside a one-line If/For, so `pts=` stayed empty. Fix: read `.X/.Y/.Z` per object (v3 DumpSplines). Lesson: never put `On Error Resume Next` over one-liner loops without a log of Err.
2. **v2 EDGE / UPTO_REF lines empty** => chamfer/fillet edges unknown. Fix: v3 refs/edges dumps (BLEND_EDGE, persistent refs); also recover from FACE lines. v1 edge samples have no spline control points (DO_SPLINE_CTRL off: `GetSplineParams3` risky).
3. **SW crashes/hangs** on heavy parts (esp. spline/bcurve calls, tessellation). Fixes: flush-per-line logs, DONE marker, SAFE mode, bcurve sampled with `Curve.Evaluate2` at fixed params (no tessellation), add-ins off, close all docs first.
4. **Empty/ignored dialogs**: InputBox default path is the user's Downloads path; user must paste real one. Folder must end with `\` (macro appends).
5. **Rebuild failures (batch2: RV01 78 OK / 12 FAIL)** [C, logs]:
   - `ERR SketchContour select: 13 Type mismatch` -> region/contour pick via `SelectByID2` at a point missed ("WARN region pick missed at x,y,z"). Cause: picking by coordinates in wrong frame / profile not a closed region. Fixes tried: pick outline + axis, region by cells, frame check ("frame ... SAME/AXES, off-plane=0").
   - `FeatureFillet: 450 Wrong number of arguments` -> `FeatureFillet` signature is version-specific; use `FeatureFillet3` (as in ABTests) with full arg list.
   - "fillet/chamfer: no edges selected / edge pick missed at x,y,z" -> picking edges by midpoint fails after earlier features changed topology; use edge lists from edges dump, match by line/circle geometry (v3).
   - "API returned Nothing" for boss/cut with end1=4 (up-to-surface) / offset-from-surface: needs a real reference face; we converted to blind depths (inexact; causes geometry drift). Mirror of failed feature => "mirror source missing" cascade.
   - Chamfer5 fails in SW even with 11/11 edges (still open).
   - `CreateLine failed`: arcs with wrong direction; fixed in v3 (arc dir, outline-profile arcs for fork 5/6, RV04, RV06, blade; revolve profile = outline + axis for RV19, FS5).
   - Thread features (SweepThread) have no definition in dump: SKIP.
   - Replay volume vs SW volume mismatch of ~3% flags first wrong step.
6. **Volume match != parity** [C, Jordan review 2026-10-21]: rebuilt RV01 had right volume (0.2%) but wrong hole dia / missing fillets. Always run face-by-face audit (`rebuild_dump/face_audit.py`) vs dump FACE lines.
7. **Duplicate faces in dumps**: each face appears under every feature that touched it; SW splits cylinders into halves. Dedupe/merge patches before counting.
8. **Instance numbering** differs STEP vs SW (RV21_Rear_Wheel_2.stl = "RV21 Rear Wheel-3"): match by mass centre (`asm_dump.part_map`).
9. Pattern/mirror lists copies; fillet pattern repeats r faces.
10. Fillet radius == pocket depth fails in OCC (not SW): emit from dump edge set in SW; use face-blend in OCC.
11. [I] Mixed-case/spaces in filenames are fine (VBA `Dir`), but zip names with `#` (e.g. "Brushless ESC#") worked in batch.
12. [I] Windows CRLF in macro text files: paste via Notepad is fine; don't send as .bas with LF-only if importing the file instead of pasting.

## 5. Checklist for a future run (only if user asks)
- [ ] Confirm user wants a run; check data not already in dumps_v2/v3/v4/AB dirs.
- [ ] Choose smallest macro; dry-read its source for API calls changed in SW2025.
- [ ] Give user the 8 steps from section 2 verbatim; single paste, single F5.
- [ ] Output folder empty (or same folder to resume). STOP.txt to abort.
- [ ] Ask only for zip of outputs; never SW binaries/models for GitHub.
- [ ] Parse with sldprt_dump.py/asm_dump.py; face-audit any rebuild; log STRUGGLES.
- [ ] Save results in shared folder (not GitHub).

## 6. Not found / unknown
- Exact SW 2025 build number, user's Windows version, licensing details: not in files.
- Early thread transcripts (SLDPRT feature tree extraction, Audit user's CAD folder, Revron deconstruction) not re-read; this doc is from files + project memory only. [I]
- Repo branches (fix-sw2b, claude/project-thread-e601gz) hold decoder/replay code (`robot/cad/sw2b123d.py`, `research/sldprt_decoder/`), not macros.
