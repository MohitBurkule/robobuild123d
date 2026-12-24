# SurpriseFutherMucker: what the photo shows and what is a guess

One photo exists (`reference/surprisefuthermucker.aws63.webp`, AWS 63). The camera was solved from about 45 hand-marked
landmarks: azimuth 56, elevation 37 degrees, seen from the robot's **right** front. An earlier version of this file called
that side the left. The weapon is at the front; the robot's right side, with the weapon motor's mount, faces the camera.
Lengths are scaled by the 9 mm M2 bolt circle of the weapon motor.

Frame: +x robot right, +y forward, +z up, z = 0 at the axles. All numbers live in `src/sfm/params.py`.

## Read from the photo
- Orange printed H: two pods, 24 mm wide and about 69 mm long, joined by a spine with three blind holes in a row.
- Clear lid in each pod, three black M2 button heads per lid, an orange rim in front of it.
- Outer pod walls bulge between the wheels, with a sloped top edge.
- Two orange arms rising from the spine to the front. The right one carries four countersunk screws in a diamond.
- Blue outrunner between the arms, and a rotor of four grey laminations: a long six-sided ring with two windows.
- Four wheels, about 25 mm: orange hubs with three slots, black ribbed tyres between two orange discs.
- Red slide switch in a window of the right lid.

## Chosen here, not visible
- Inside: 2S 350 mAh pack in the left pod; receiver with the weapon controller on top, and the switch, in the right pod.
- The left arm holds a small bearing for the rotor's outer end. The photo hides that face.
- The arms are separate prints, screwed on from below, so their layers lie in the plane of the weapon's hits.
- The switch has no screws of its own: its ears lie in slots and the lid holds them down.
- The motor leads leave at 45 degrees and run in a groove inside the right arm. On the real robot a blue lead sleeve comes
  out through the arm's outer face; the groove keeps the leads covered.

## Small moves away from the photo
- Outer lid screws sit 0.9 mm further in, for wall round the inserts; the inner rear ones 0.7 mm further back.
- Rear axles sit 0.8 mm forward, so the motors clear the rear wall.
