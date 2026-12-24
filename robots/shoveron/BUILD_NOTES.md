# Shoveron (AWS71, orange build)

A lifter: a bent aluminium shovel hinged at the rear, four wheels, two orange pods, two forks.
`make_spec.py` writes `spec.json`; do not edit the spec by hand. All sizes live in `src/shoveron/params.py`.

## How sizes were found
One photo shows this build. `tools/photo_cal.py` solves the camera from left/right pairs of points and the wheels
(azimuth 122.5, elevation 35.1, 5.6 px rms on a 1789 px photo). Scale comes from the rear wheel, taken as 28 mm.
The AWS72 photo is a different, red robot without a shovel. It is not modelled.

## Read from the photo
Shovel outline and bend, cheeks and rear hinge, pod outline with its round holes, rear wheels on white hubs,
small front wheels on red spacers, the forks, the wavy guard round the rear wheels.
The front wheels are driven by O-rings from the rear wheels. An older description in this folder called them
coreless motors, which was wrong, so it is gone.

## Guesses (hidden in the photo)
- Servo, motors, ESC, receiver, battery and the wiring layout.
- Servo arm and pocket under the shovel arm; hinge height; lift angle.
- Chassis floor, rear bracket, screws and inserts.
- Power switch: a slide switch glued in the right wall.

## Different from the photo
- A small flat was cut round the front corner hole so its rim is not a knife edge.
- Print marks, stray wires, the cheeks' small holes and the grille detail are left out.
