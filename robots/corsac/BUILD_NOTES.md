# Corsac build notes

Run `python robots/corsac/make_spec.py` to write both specs; don't edit them by hand. Dimensions: `src/corsac/params.py`.

- `spec.json`: AWS 74 and 76, face with saw teeth along the chin.
- `spec_plain.json`: AWS 72, plain face. Same robot, but the arm rests 3 degrees lower, chin on the floor.

## Seen in the photos

All sizes marked PHOTO come from one pinhole solve over the three photos (`reference/cameras.json`, 4.4 px rms).

- It is a **lifter**, not a fixed wedge. The fox face sits on an arm (two legs, two rails, a notched cross plate). Against the body the arm is about 6 degrees lower in AWS 72 than in AWS 74 and 76, so it turns, and its legs run down to the tail. A servo horn, leads and a wire link show under it.
- The robot stands nose down: the deck slopes 11.8 degrees to the front.
- The six chin teeth all lean to the robot's right.
- Kept from the photos: paws with four claws, one tooth on each side of the front wall, white blocks over the gearboxes, clear side guards with a spare third hole, rod out of the right leg.

## Guesses

- Scale: set so that two N10 motors and a 9 g servo fit side by side between the wheels. The photos give no scale.
- The servo turns the arm directly at the hinge. The real one uses a wire link.
- The rod is a prop that keeps the robot from resting on its side.
- Battery, ESC, switch and everything under the deck.

## Differs from the real robot

- A rib under the face and a trough in the deck for it. A plain 3 mm plate would bend at 88 MPa under the 300 N tip load; with the rib it is 21 MPa (printed polycarbonate: 30). Both are hidden by the face.
- `spec.json` holds the face with one screw per ear, as AWS 74 shows; `spec_plain.json` has two per ear, as AWS 72 shows. AWS 76 (toothed face, paper torn) has two again. The real screws are black; the viewer draws every screw silver.
- The rear guard screw sits about 1.2 mm further from the plate's edge, for a 2 mm web.
- Servo and motors stay open from above, as in all three photos (`exposed`, `proven_design`).
- No fox print on the face.

## Taking it apart

Lift the arm, take out three lid screws, raise the lid 9 mm and slide it forward. Then the arm with its servo, the white blocks and the motors with their wheels lift out.
