# Stewie (Steve)

UK 150 g servo flipper, copied from the AWS wiki photo (`reference/stewie.png`).

![iso](renders/iso.png)

- **Weapon:** a printed arm in a slot in the arched top plate, lifting an aluminium scoop with folded side wings (0 to 45 deg).
- **Drive:** two N10 gearmotors, one wheel per side behind a green guard on two brackets.
- **Edit:** dimensions in `src/steve/params.py`, shapes in `src/steve/parts.py`, then `python robots/steve/make_spec.py`.
- **Tub and top plate** come from `robot/cad/chassis`: motor, battery, servo, receiver and switch are catalogue ids and `BODY_W` is the body
  width, all at the top of `params.py`. Try a change with `python -m robot.cad.chassis.variant robots/steve BODY_W=74 --tier full`.

## Read off the photo
Camera and corner positions: `reference/cameras.json`. Plate width, arch, slot, arm width, scoop outline, wings, wheel size and place,
guard outline, and every visible screw position follow it. One photo leaves the scale free; it is set so the guards are 100 mm apart.

## Guessed (hidden in the photo)
- Everything inside: servo beside the arm with its output as the hinge, battery on the left, Malenki Nano under the servo.
- The nose under the scoop.

## Known differences from the photo
- The side wings are green plates tied to the scoop with wire in the photo. Here they are folded from the scoop sheet, so they are silver.
- The scoop screws are button heads without the big washers.
- The devil sticker is a simple flat drawing in four colours.
