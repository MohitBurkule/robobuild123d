# Stack Overflow: how the numbers were found

`src/stackover/params.py` holds the dimensions, `make_spec.py` writes `spec.json` (don't edit that by hand). `renders/compare_photos.png` shows both photos next to the model, drawn from the solved cameras.

**Cameras.** AWS 66 and AWS 67 show the same robot, so one pinhole camera per photo and the robot's landmarks (box corners, screws, rear plate, wedge folds, wheels, pivot) were fitted together with left / right symmetry. Landmarks land within about 3 px. Azimuth 0 = robot's right, 90 = front.

| photo | azimuth | elevation | note |
|---|---|---|---|
| aws67 | 69.6 | 34 | front, turned about 20 degrees to the robot's right |
| aws66 | -46 | 55 | rear right |

AWS 66 was labelled `front`. The aluminium rear plate and both wheels are nearest the camera and the wedge points away, so it is a rear view. The green board sits in the bay on the image left in aws67 (seen from the front: the robot's right) and in the near bay of aws66, so that near side is the right one. The label is now `rear_right_iso`. It is not a scored photo: the background is cluttered and there is no mask in the repo.

**Scale (assumed).** The clear box is taken as 98 mm wide. That puts the heads of the screws on the green plates near 101.6 mm, the 4 inch cube of the AWS rules of that event.

**Read from the photos:** box outline and leaning front, the lid pieces and their cut-outs, rear plate with its worn notch and four screws, wheels (between the rear plate and the sides, not outside them), folded wedge with side facets and ears, three wedge screws, arm with bend, sleeve and three screws, pivot, towers, both barrels, coarse gear, bare motor ends, board under the right lid, switch under the left lid. The arm is 7.3 degrees higher in aws67 than in aws66 (`pose`). The green FR4 sides are only on the AWS 67 robot.

**Not visible, chosen here:** gear tooth counts (15 and 9), all motor types, the battery and its place under the board, the printed shelf for the board, wiring routes, the hollow inside of the frame, floor tabs in the side sheets, two extra wedge screws on the side the arm hides, the pinion's outer bearing pin.

**Left out:** the two short screws on the flat fronts of the towers, the white connector, the black rubber block behind the gear.
