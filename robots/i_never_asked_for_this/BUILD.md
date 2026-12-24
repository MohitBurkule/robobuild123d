# I Never Asked For This: how this model is built

`python3 robots/i_never_asked_for_this/make_spec.py` writes `spec.json`; all dimensions are in `src/never_asked/params.py`, the inside
(cradles, wheels, screw holes, wedge plate, spec records) comes from `robot/cad/four_wheel.py`.

- Shape: 26 landmarks marked in the AWS 71 photo, one camera solve, scaled to the 101.6 mm cube of its day. Outline overlap with the
  photo 0.96.
- Read off the photo: flat lid, overlay strips with four round screw lobes, bridges between the wheels, hanging side guards, ribbed grey
  tyres, folded metal wedge with four screws and a wing at each side.
- Colour: the photo has a green cast, the plastic is modelled as black.
- Not visible, chosen here: four N10 gearmotors, 2S 180 mAh pack, Malenki Nano, switch in a slot of the belly, ABS as the plastic.
- Differs from the photo: the lid screws sit about 6 mm further forward, because the motors lie where the photo has them.
- The radio reaches under the slope of the nose. With lid and pack out it is pulled back, lifted over the battery fence and taken out.
