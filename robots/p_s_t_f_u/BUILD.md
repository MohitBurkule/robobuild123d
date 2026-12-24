# P.S.T.F.U.: how this model is built

`python3 robots/p_s_t_f_u/make_spec.py` writes `spec.json`; all dimensions are in `src/pstfu/params.py`. Tub and black cover come from the
chassis generator (`robot/cad/chassis`, `CHASSIS` in `parts.py`): motor, battery and radio are catalogue ids at the top of `params.py`. Wheels,
screw holes, wedge plate and spec records come from `robot/cad/four_wheel.py`; the solid nose and the bridges to the rails are the robot's own.

- Shape: 25 landmarks marked in the AWS 69 photo, one camera solve, scaled to the 101.6 mm cube of its day. Outline overlap with the
  photo 0.93.
- Read off the photo: white deck sheet with tabs between the wheels and seven screws, yellow side rails and body, black wheels, folded metal
  wedge with three screws and a wing at each side.
- Not visible, chosen here: four N10 gearmotors, 2S 180 mAh pack, Malenki Nano, switch in a slot of the belly, ABS as the plastic.
- Differs from the photo: the front deck screws sit about 6 mm further back, because the motors lie where the photo has them. The deck is one
  sheet where the real one is patched from torn pieces, and its two openings show a black cover instead of the open electronics.
