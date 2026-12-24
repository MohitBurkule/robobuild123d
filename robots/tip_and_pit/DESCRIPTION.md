# Tip & Pit: full rebuild description from reference photos

**Photo coverage note**: the two photos are small, low-resolution pit shots (790 × 342 and 429 × 355 px), so this description is **shorter than usual (about 3500 words)**. Much of the interior and underside is not visible, and many details are inferred. Inferred items are marked **(guess)**.

Source photos (files are named `tip_pit.*`):
- `robots/tip_and_pit/reference/tip_pit.aws62.webp` (790 × 342 px). AWS 62. Both robots on a light wooden table, seen from the **front, about 30° down**. **Left: "TIP"** with a **clear plastic wedge sheet**. **Right: "PIT"** with an **aluminium wedge sheet**. Another robot (purple, not part of this entry) is in the foreground.
- `robots/tip_and_pit/reference/tip_pit.aws63.webp` (429 × 355 px). AWS 63. Both robots lying in a clear plastic storage box, seen from above, about 60° down. One robot's **bent aluminium wedge** stands up steeply, showing that the wedge is a **flap**. One wheel shows a **dark multi-spoke hub** inside its white tyre.

This is a **two-robot cluster**. The two robots are **mirror images in decoration** ("TIP" and "PIT", with the black jagged pattern on opposite ends) and nearly identical mechanically. The only clear difference is the wedge material.

Scale anchors: AWS 150 g class (each robot about 75 g **(guess)**); the small Phillips screws on the lid corners (M2, head Ø ≈ 3.5 mm); the general proportions. Reference length **L = body length between the wheels ≈ 60 mm**.


> **Corrections, 2026-12-23** (camera solve on both photos; they replace the text below where it differs; dimensions are in `src/tip_and_pit/params.py`):
> - AWS63 shows Pit from **behind**, not from the front: P-I-T is upside down, the black end is on the image left and the flap stands up on the far side.
> - The wheel axle is at the **rear** of the body, not under its middle. The back of the body is a round barrel about the axle that stands above the lid; the flat lid ends at a step in front of it.
> - Body 72 x 41 x 18 mm, wheels 29 x 8 mm, with the lid screws taken as M2 countersunk for scale.
> - 2026-12-24: Tip is modelled in `robots/tip_and_pit_tip`; this folder's CAD is Pit. The wheels have a white recessed face, not a dark spoked hub: only a thin ring and a small three-armed mark are dark.

---

## 0. Coordinate system and naming

- **Origin O**: on the floor (z = 0) under the centre of one robot's body.
- **+X** = robot's right (along the axle: the wheels are at the ±X ends), **+Y** = forward (toward the wedge), **+Z** = up; mm.
- Envelope of one robot: x ∈ [−42, +42], y ∈ [−16, +44], z ∈ [0, 30].

| ID | Part |
|---|---|
| BD | white body box (sandwich of plates) |
| LD | top plate / lid with hand-drawn decoration |
| FR | frame layers (the stacked middle plates) |
| BP | bottom plate |
| S-LD | 4 small silver screws at the lid corners |
| DEC | black jagged pattern and letters (marker pen) |
| WH-L / WH-R | two large white drum wheels at the ends |
| HB | wheel hubs (dark spoked hub seen in AWS63) |
| WG-T | Tip's clear plastic wedge flap |
| WG-P | Pit's aluminium wedge flap |
| HG | wedge hinge (tape) |
| M-L / M-R | drive motors (hidden, guess N20) |
| MM | plastic motor mounts (hidden) |
| SW | power switch (not visible) |
| BAT, ESC, RX | electronics (hidden) |

---

## 1. Overall description in one paragraph

Tip and Pit are two **tiny "rolling-pin" robots**: each is a **flat white rectangular box**, about **60 mm long, 32 mm deep and 22 mm tall**, with a **large white drum wheel at each end** (axle along the box's long axis). The wheels are taller than the box (about Ø 30 mm), so each robot can drive either way up. The body is built as a **sandwich of flat white plates** (a lid, two or three frame layers and a base), held by **four small screws in the lid corners**. The lid is decorated by hand with a **black marker**: one half is coloured solid black with a **jagged, saw-tooth (flame / shark-tooth) border** and the other half is white with the robot's name in black letters, written **T, I, P** or **P, I, T** in a loose scrawl. On the front of each body hangs a **thin wedge flap** reaching down to the floor: **clear plastic** on Tip, **aluminium** on Pit. The flap is fixed along the body's front edge with **clear tape**, acting as a hinge, so it drops to the floor whichever way up the robot lands.

---

## 2. Part-by-part description

### 2.1 Body (BD): lid (LD), frame layers (FR), bottom plate (BP)
- **Shape**: a rectangular box, **60 mm long (X) × 32 mm deep (Y) × 22 mm tall (Z)**, z ∈ [4, 26] **(guess for the ground clearance)**. The corners are square, with small radii (r ≈ 1 mm).
- **Layering** (AWS62, front faces): the front face shows **4–5 horizontal bands**: the **lid (about 3 mm)** on top, then **two or three white frame layers (about 5 mm each)** with visible seams, and a **bottom plate (about 3 mm)**. The edges of the layers are slightly misaligned (each layer's edge is offset by up to 0.5 mm), which is typical of **stacked laser-cut or printed plates**. The layers are white; the lid's top face is white plastic.
- **Lid LD**: a flat plate **60 × 32 × 3 mm**, with a **raised rim about 1 mm wide** round its edge (AWS62 shows a lighter border line round the black area, suggesting the decoration sits in a shallow recess or the lid has a chamfered edge).
- **Screws S-LD**: **4 small silver Phillips pan/countersunk screws**, head Ø ≈ **3–3.5 mm** (M2), one in each lid corner, about **4 mm** in from each edge. They pass through the lid and frame layers into the bottom plate (or into nuts), clamping the whole sandwich **(guess)**.
- **Material**: **white PLA/PETG prints** or **white HDPE/acrylic sheet** **(guess: printed, given the slightly rounded edges)**.

### 2.2 Decoration (DEC)
- **Tip** (left in AWS62): the **left 55 %** of the lid is coloured **solid black** (marker, with visible streaks). Its border with the white right part is a **zigzag of 3 large saw teeth** pointing right, each about **8 mm tall (Y) × 10 mm deep (X)**. On the white right part, in black marker: a **"T"** near the rear, an **"I"** written as a slanted stroke, and a **"P"** (written like a reversed "?" in the photo). The letters are about **8–10 mm tall**.
- **Pit** (right in AWS62): mirrored: the **right 50 %** is black with a **zigzag of 4–5 teeth** pointing left; the left white part reads **"P", "I", "T"**.
- **Sides**: AWS63 shows the black colouring **wrapping over the body's ends and sides** under the wheel (the black area continues down the side faces next to one wheel).

### 2.3 Wheels (WH-L, WH-R) and hubs (HB)
- **Shape**: **thick drums, Ø ≈ 30 mm × 12 mm wide**, at each end of the body, axle along **X** through the body's centre at **y ≈ 0, z ≈ 15**.
- **Tyre**: **white**, **smooth**, slightly **matt and soft-looking** (white TPU print, or white foam/rubber). The outer face shows a **recessed centre**: a flat ring about **6 mm wide** round a **dark hollow Ø ≈ 16 mm** (AWS62 left wheel of Tip). AWS63 shows a **dark grey multi-spoke hub (5–6 spokes)** inside one wheel's tyre.
- **Height**: the wheels stick out about **4 mm above the lid** (z 30 vs 26) and about **4 mm below the body** (body bottom at z ≈ 4). So the robots are **fully invertible**.
- **Position**: inner faces about **1 mm** from the body ends. Outer faces at x = ±43.
- **Guards**: **none**. The wheels **are** the robot's ends; their faces and treads take any side hits.

### 2.4 Wedge flaps (WG-T, WG-P) and hinge (HG)
- **WG-T (Tip)**: a **clear, slightly frosted plastic sheet** (polycarbonate or PET, about **0.8–1 mm**), about **54 mm wide (X) × 30 mm long (Y)**, a little narrower than the body. It leaves the body's **bottom front edge** and runs **forward and down at about 20°** to the floor, with its front edge on the table. Near the body the sheet **curls up in a tight bend** (r ≈ 3 mm) where it is fixed to the body's front face. The corners are square.
- **WG-P (Pit)**: a **thin aluminium sheet** (about **0.5–0.8 mm**, bright, slightly wrinkled), about **62 mm wide × 34 mm long**, i.e. **slightly wider than the body** (it extends about 2 mm past the left body end, under the wheel). Its rear edge is fixed to the body's **lower front edge** with **clear tape** (a shiny strip of tape about 10 mm wide along the joint). It runs down at about **22°** to the floor. Its front edge is straight; the corners are square with slight bends.
- **AWS63**: one robot's aluminium flap is **bent in a "Z"**: a short **vertical flange** (about 8 mm) against the body front, then the wedge part. In that photo the flap stands **steeply up (about 60°)** because the robot is lying on its side or inverted in the box. This shows the flap is **hinged** (tape hinge or flexible metal) so it can **fall to the floor on either side**.
- **HG**: a **clear tape hinge** along the full width of the body's lower front edge **(medium)**. The aluminium flap may also be fixed by **2 small screws** through its vertical flange (AWS63 shows 2 screw heads at the flange's upper corners) **(low)**.

### 2.5 Motors (M-L, M-R) and plastic motor mounts (MM), hidden
- **Guess**: **2 × N20 gearmotors**, one per wheel, lying **coaxially along X** inside the body, gearbox ends toward the wheels and cans meeting near the centre. Each is about **12 × 10 × 25 mm**; two of them fill **50 mm** of the 60 mm body length, which fits **(medium)**.
- **Mounts**: the **frame layers (FR)** are probably cut with **motor-shaped pockets** (12 × 10 mm rectangular holes) so the stacked plates clamp the motors when the 4 corner screws are tightened **(guess, medium)**.

### 2.6 Electronics and switch (hidden)
- **Guess**: a **1S LiPo** (about 120–150 mAh, 25 × 15 × 6 mm) and a **combined receiver + dual ESC board** (about 20 × 15 mm) in the front or rear of the body beside the motors. The **switch** is not visible; probably a **micro slide switch on the rear face** or a **link** in the lid **(low)**.

---

## 3. Per-view descriptions

### 3.1 Top view
- A white rectangle (60 × 32) with half of it black with a jagged edge, letters in the white half, and 4 screw dots in the corners. Two white rectangles (12 × 30) at the ends (the wheels). In front, a thin rectangle (54–62 × 30–34) for the wedge flap. Overall about **86 mm wide (X) × 60 mm deep (Y)**.

### 3.2 Front view
- A white box (60 × 22) with stacked layer lines, between two big white discs (Ø 30) that stand 4 mm proud above and below. A thin flap angles down from the bottom front edge to the floor ahead.

### 3.3 Side (end) view
- A white disc (Ø 30) with a dark hollow centre (or spoked hub). Behind it, the body's end peeks out only at the top and bottom… actually the body (22 tall) is fully hidden behind the 30 mm wheel. The flap sticks out ahead at floor level as a thin line, 30 mm long.

### 3.4 Rear view (not photographed; inferred)
- Like the front without the flap. Possibly a switch.

---

## 4. Part table

| ID | Shape | Size (mm, est.) | Ratio to L = 60 | Colour / material | Fastening | Qty per robot |
|---|---|---|---|---|---|---|
| BD | box (sandwich) | 60 × 32 × 22 | 1 × 0.53 × 0.37 | white | 4 × M2 through | 1 |
| LD | plate | 60 × 32 × 3 | — | white + black marker | 4 × M2 | 1 |
| FR | frame plates | 60 × 32 × 5 each | — | white | clamped | 2–3 |
| BP | plate | 60 × 32 × 3 | — | white | clamped | 1 |
| S-LD | Phillips | M2, head Ø 3.5 | — | silver | through the stack | 4 |
| WH | drum wheel | Ø 30 × 12 | 0.5 × 0.2 | white TPU/foam, dark hub | motor shaft | 2 |
| WG-T | flat sheet | 54 × 30 × 0.9 | 0.9 × 0.5 | clear PC/PET | tape hinge | 1 (Tip) |
| WG-P | bent sheet | 62 × 34 × 0.6 (+8 flange) | 1.03 × 0.57 | aluminium | tape (+ 2 screws?) | 1 (Pit) |
| M | N20 gearmotor | 12 × 10 × 25 | — | — | clamped in FR | 2 (hidden) |

---

## 5. Contact / gap matrix (est. mm; 0 = touching/fastened)

| A ↔ B | Relation | Gap |
|---|---|---|
| LD ↔ FR ↔ BP | stacked, screwed | 0 |
| WH inner face ↔ BD end | near | ~1 |
| WH top ↔ LD top | wheel proud | +4 |
| WH bottom ↔ floor | touching | 0 |
| BD bottom ↔ floor | above | ~4 |
| WG front edge ↔ floor | touching | 0 |
| WG rear edge ↔ BD lower front edge | taped hinge | 0 |
| WG-P side ↔ WH-L inner face | under/beside the wheel | ~0–1 (overlaps the wheel line by 1–2) |
| WG-T sides ↔ BD ends | inside | ~3 each side |
| M ↔ FR pockets | clamped | 0 |

---

## 6. Mechanism
- **Drive**: 2WD **in line with the body's long axis**: the two wheels are at the ends, so each robot is a **two-wheel "rolling pin"** that drives in the ±Y direction and steers by differential speed. With no third contact point, the body would rock about the axle. The **wedge flap resting on the floor** is the third contact and stops the body rotating: when the motors drive, the reaction torque presses the flap down (or lifts it), so it is also a **skid**.
- **Weapon**: none; a pure wedge pusher. The cluster works as a pair.
- **Invertibility**: the wheels are taller than the body both ways and the flap is hinged, so when flipped the flap swings over to touch the floor on the new underside.

---

## 7. Assembly order (suggested rebuild)
1. Print/cut the **bottom plate**, **2–3 frame plates** (with motor, battery and electronics pockets) and the **lid**.
2. Lay the **two N20 motors** coaxially in the frame pockets, shafts out through the end walls.
3. Add the battery, the ESC/RX board and the switch in the remaining pockets; wire them.
4. Stack the plates and fix with **4 × M2 screws** through the corners.
5. Press the **drum wheels** onto the motor shafts.
6. Tape the **wedge flap** along the body's lower front edge.
7. Decorate the lid with the black marker (jagged half and letters).

---

## 8. Hidden / uncertain list
- The flap hinge details and whether Pit's flange has screws.
- Motors, battery, switch.
- Exact plate count.
- Wheel material (TPU vs foam).
- All dims ±20 % (low-resolution photos).

## 9. Coordinate frame (restated)
Origin on the floor under the body centre; +X along the axle to the right; +Y forward (flap side); +Z up; mm. Body x ∈ [−30, 30], y ∈ [−16, 16], z ∈ [4, 26]. Wheels: axis y = 0, z = 15, x ∈ ±[31, 43].

## 10. Profiles as math

**10.1 Body.** Box |x| ≤ 30, |y| ≤ 16, 4 ≤ z ≤ 26, with plate seams at z = 7, 12, 17, 23 (bands 3 / 5 / 5 / 6 / 3).

**10.2 Wheel.** Cylinder (y² + (z − 15)² ≤ 15²) for 31 ≤ |x| ≤ 43; outer-face recess: y² + (z − 15)² ≤ 8² to a depth of 4 mm from |x| = 43.

**10.3 Tip's flap (YZ section).** Hinge point H = (y 16, z 4). Bend: arc centre (19, 4), r = 3, from θ = 180° to 250°. Flat part: line from (18, 1.2) to (y 44, z 0)… rebuild as: z = 4 − tan(20°)·(y − 16) clamped at ≥ 0 → reaches the floor at y = 27; continue flat on the floor to y = 46. (The photo shows a long flat-lying sheet; a 20° slope over the first 11 mm then lying flat matches better.)

**10.4 Pit's flap (YZ section).** Vertical flange y = 16, z ∈ [4, 12]; bend at (16, 4); slope z = 4 − tan(22°)·(y − 16) to the floor at y ≈ 26; then flat to y = 50. Width |x| ≤ 31 (offset +1 to the left in AWS62).

**10.5 Decoration boundary (plan, Tip).** The black region is x ≤ g(y), where g is a sawtooth: g(y) = 4 + 10·frac((y + 16)/10.7), for y ∈ [−16, 16] (3 teeth); Pit uses x ≥ −g(y) with 4–5 teeth.

## 11. Pixel-based measurements (AWS62 native 790 × 342; ±4 px)
- Tip body top: x ≈ 60–345 (285 px) along X; lid depth ≈ 75 px (foreshortened).
- Tip left wheel: x ≈ 20–80, y ≈ 25–155 (130 px tall).
- Tip flap: x ≈ 100–380 at its front edge, y ≈ 195–270.
- Pit body top: x ≈ 425–715 (290 px). Pit right wheel: x ≈ 700–745 (face), y ≈ 70–190.
- Pit flap: x ≈ 385–665 at its front edge (280 px).
- Lid screws: ≈ 8–10 px.

## 12. Several independent estimates

| Quantity | Method A (L = 60) | Method B (screw head 3.5 mm) | Method C (class proportions) | Reconciled |
|---|---|---|---|---|
| px/mm at the lid | 285 / 60 = 4.75 | 9 / 3.5 = 2.6 (screw heads too small to measure well) | — | **4.75** |
| Wheel Ø | 130 px / 4.75 ≈ 27 (vertical, slightly foreshortened → ×1.1) = 30 | — | 2 × N20 wheel class 25–32 | **30** |
| Body height | front face ≈ 95 px / 4.75 / ~0.9 ≈ 22 | — | wheel − 8 | **22** |
| Flap width (Pit) | 280 / 4.75 = 59 (nearer camera → −5 %) | — | — | **≈ 60** |
| Robot mass | — | — | cluster 150 g / 2 = 75 | **≤ 75 g** |

## 13. Consistency check
1. **Wheel vs body**: Ø 30 against a 22 mm body leaves 4 mm proud each way: **consistent** with both robots driving inverted (and with the hinged flap).
2. **Motors fit**: 2 × 25 mm N20 in a 60 mm body leaves 10 mm in the middle plus 32 mm depth for electronics beside them. **Consistent.**
3. **Flap length**: AWS62 shows the flaps reaching about one body-depth (30–34 mm) ahead. **Consistent** with §10.3/10.4.
4. **Mass**: body plates ≈ 18 g, 2 N20 ≈ 20 g, wheels ≈ 8 g, battery ≈ 5 g, ESC/RX ≈ 4 g, flap ≈ 3 g, screws ≈ 1 g; ≈ 59 g per robot. Two robots ≈ 120 g < 150 g. **Consistent.**

---

## 14. Why the designer did it (per part; adversarial lens first)

- **Two small robots instead of one**: a cluster is hard to pin down. While one is under attack, the other can push the opponent. An opponent's weapon can only hit one at a time, and each robot is a small target.
- **Rolling-pin layout (wheels at the ends)**
  - Adversarial: the wheels are the biggest parts and form the robot's ends, so side hits land on soft tyres that absorb energy and roll the robot away rather than breaking the body. Being taller than the body, the wheels make the robot fully invertible: flipping it achieves nothing.
  - Getting under: the low body plus a floor-touching flap gets under opponents from the front.
  - Construction: two coaxial motors, the simplest drive possible.
- **Sandwich body with 4 corner screws**: plates are quick to make and replace; the stack clamps the motors without separate brackets; 4 screws give full access in seconds.
- **Hinged wedge flap (tape hinge)**
  - Getting under: a thin flexible sheet on the floor gets under opponents' edges. Hinged, it **always** lies on the floor, whichever way up the robot is, and it also follows bumps in the arena floor.
  - Adversarial: a spinner hitting the flap just folds it back; little energy goes into the body. Clear polycarbonate (Tip) is nearly unbreakable; aluminium (Pit) is stiffer and has a sharper edge.
  - It also acts as the third contact that stops the body spinning about the axle.
- **Big soft white drum wheels**: grip, shock absorption, invertibility. No guards are needed because the wheels are the outer shell.
- **Marker decoration**: quick, cheap identity; the two robots are visually paired (TIP / PIT, mirrored patterns), which helps the driver tell them apart in the arena.

---

## 15. Unseen / inner parts (guesses with confidence)

| Part | Guess | Size (mm) | Position (per robot) | Confidence |
|---|---|---|---|---|
| Drive motors | 2 × N20 (6 V, 300–600 rpm), coaxial along X | 12 × 10 × 25 | (±17, 0, 15) | medium |
| Motor pockets | rectangular cut-outs in 2 frame plates | 12 × 10 | at the motor positions | medium |
| Battery | 1S LiPo 120–150 mAh | 25 × 15 × 6 | (0, +8, 10) | medium |
| ESC + RX | combined micro board (dual brushed ESC + 2.4 GHz rx) | 20 × 15 × 5 | (0, −8, 12) | medium |
| Switch | micro slide switch in the rear face, or a removable link through the lid | 8 × 4 × 4 | (0, −16, 15) | low |
| Wheel hub | printed spoked hub, D-bore press fit on the N20 shaft | Ø 18 | in each wheel | medium |
| Screw nuts | 4 × M2 nuts captured in the bottom plate | — | lid corners | low |
| Wiring | battery → switch → board → 2 motors; all inside the stack | — | — | medium |
