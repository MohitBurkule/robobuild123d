"""Every made part by its spec id."""
from . import body, rotor
from .geo import for_side

PARTS = {
    "body": body.body, "lid": body.lid, "arm_r": lambda: body.arm(1, "arm_r"), "arm_l": lambda: body.arm(-1, "arm_l"),
    "rotor": rotor.rotor, "axle": rotor.on_side(rotor.axle), "collar": rotor.on_side(rotor.collar),
    "washer": rotor.on_side(rotor.washer), "bearing": rotor.on_side(rotor.bearing),
    "hub_r": body.hub, "hub_l": lambda: for_side(-1, body.hub()), "wheel_r": body.tyre, "wheel_l": lambda: for_side(-1, body.tyre()),
}
