"""Part name -> builder. Everything but the wheels is in world coordinates at rest."""
import build123d as bd

from . import drive, lift, screws, tub


def left(shape):
    return bd.mirror(shape, bd.Plane.YZ).solids()[0]


PARTS = {
    "tub": tub.tub, "lid": lift.lid, "flipper": lift.flipper, "bracket": lift.bracket, "link": lift.link, "arm": lift.arm,
    "tray": lift.tray, "tyre": drive.tyre,
    "hub_rear_r": lambda: drive.hub(True), "hub_rear_l": lambda: left(drive.hub(True, side=-1)),
    "hub_front_r": lambda: drive.hub(False), "hub_front_l": lambda: left(drive.hub(False)),
    "pivot_lid": lambda: screws.pivot("lid"), "pivot_link": lambda: screws.pivot("link"), "pivot_arm": lambda: screws.pivot("arm"),
    "belt_r": lambda: drive.belt(1), "belt_l": lambda: drive.belt(-1), "axle_r": lambda: drive.axle(1), "axle_l": lambda: drive.axle(-1),
}
