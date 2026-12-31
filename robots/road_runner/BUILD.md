# Road Runner: how this model is built

`python3 robots/road_runner/make_spec.py` writes `spec.json`; all dimensions are in `src/road_runner/params.py`, motor, battery and
radio are named there by catalogue id. Tub and lid (rooms, posts, motor seats, fences, presses) come from the generator `robot/cad/chassis/`;
wheels, switch, screw holes and spec records from `robot/cad/four_wheel.py`.

- Shape: 45 landmarks marked in the AWS 67 and AWS 63 photos, one camera solve, scaled to the 101.6 mm cube of its day. Outline overlap
  with the AWS 67 photo 0.98.
- Read off the photos: blue tub with leaning sides and four open wheel wells, purple cross-shaped lid with nine screws, square switch hole and
  round hole, hexagonal front plate with two horns and four screws, sticker outline.
- Not visible, chosen here: four N10 gearmotors, 2S 180 mAh pack, Malenki Nano, switch under the square hole, ABS as the plastic. AWS 63 has no
  round hole in the lid; AWS 67 is the build that is modelled.
- The taped scraper flap in the front plate is drawn as a groove along its edge, not as a part of its own.
