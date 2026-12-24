# Alsoran: what the photos show and how the model follows it

All sizes in mm, from `fit/camera_fit.py` (18 landmarks in AWS 69, 17 in AWS 68). The model drawn through those two cameras misses the
landmarks by 0.9 mm (AWS 69) and 1.1 mm (AWS 68) on average, 3.2 mm at worst. The scale is an assumption: 20 mm wheels, as on Defiant.
The rear wall stands 2.6 mm further back than the fit says, to clear the N10 gearboxes.
This replaces the first estimates in section B of `robots/termite_cluster/DESCRIPTION.md`.

| Feature | Photos | Model |
|---|---|---|
| Size | 112 long, 93 wide, 19 high at the walls, 31.5 at the tab | the same |
| Tub | narrow back (70 wide) between the wheels, wide wedge in front; the step is 17 to 22 in front of the axle | one print |
| Side walls | lean in 0.33 mm per mm of height, level to y = 53, then fall to the nose | the same |
| Top plate | tapered (69 to 81 wide), cut rear corners, 22.5 degrees, stands proud of the walls at the rear | 1.5 mm print, six M2 screws |
| Label | "Termite Cluster / Alsoran", two lines | 0.1 mm film |
| Beams | two side beams and a centre beam carry the plate and run open into the bay | the same |
| Tie rod | thin dark rod across the bay in front of the motors, through beams and yoke | 2 mm steel rod |
| Tab | upright, curled, on the centre post | part of the tub |
| Lip | grey tape over the nose, then clear sheet to the floor | 0.1 mm tape, 0.5 mm polycarbonate in a slot with two pins |
| Drive | two N10 gearmotors across the open bay, segmented blue tyres on white hubs | BBB N10 1000 rpm, face screws hidden by the wheels |
| Electronics | green board in the right half of the bay (AWS 68), red pack in the left half (AWS 65) | Malenki Nano, 2S 180 mAh |

Not settled by the photos: the belly, how the lip and the motors are held, the job of the tab (a link or a switch handle), the battery's
size, and where the power switch sits. The model puts a slide switch under the plate, reached through a slot in the belly.
