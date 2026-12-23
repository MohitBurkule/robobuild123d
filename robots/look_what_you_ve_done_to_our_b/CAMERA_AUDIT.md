# Camera audit

Camera labels in REFERENCE.json corrected from the photo itself (which face is nearest, which side the front is on, how much top is visible), not from which camera scores best. Azimuth convention (robot/checks/likeness.py): 0 = robot right, 90 = front, 180 = left; a front-right camera puts the front on the image right.

| robot | photo | before | after | visual reasoning |
|---|---|---|---|---|
| look_what_you_ve_done_to_our_b | look_what_you_ve_done_to_our_breakfast.aws74.webp | front_left_iso, el 25 | front_left_iso, el 45 | View is right (wedge at lower left, wheels on the right). But the top plate fills most of the image and the screws on it are seen nearly face-on; a 25 deg camera would compress the top to a thin band. High view, about 45. |

## Correction, 2026-12-23: aws74 is neither 45 nor 35, it is 27

Both numbers above and the later 35 were read by eye. A pinhole camera solved together with the robot's corner positions, from the points in `pose/aws74_landmarks.json`, gives azimuth 139, elevation 27.0 at 3 px rms. A second solve without assuming the robot is symmetric gives 27.4, and the likeness check's own search lands on 26. The top looks large because the camera is close and the robot is long and low, not because the view is high.

`elevation` is therefore no longer declared for aws74. The view name (front_left_iso) was right and is unchanged. Solved the same way, aws71 is at azimuth 46, elevation 25 (7 px rms).
