"""Move the servo arm, the link and the plate together through the real four-bar path and measure what they come near.

The spec sweeps one hinge at a time, which breaks the loop, so its `allow_overlap` pairs hide these parts from each other.
This check closes that hole: `python3 robots/brisk/check_linkage.py` exits 1 when anything touches that should not.
"""
import math
import os
import sys

import build123d as bd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))

from brisk import params as P, parts  # noqa: E402

STEPS = 10
NEED = 0.2                      # mm of air between parts that pass each other
PINNED = {("arm", "pivot_arm"), ("link", "pivot_link"), ("link", "pivot_lid")}      # these turn on each other: only overlap counts
PLATE = ("flipper", "bracket", "pivot_link", "pivot_arm")
FIXED = ("tub", "lid", "tray", "servo", "battery", "pivot_lid")


def turned(shape, about, deg, to=None):
    """Turn a shape about the X line through `about` (y, z), then carry that line to `to`."""
    to = to or about
    return bd.Pos(0, *to) * bd.Rot(deg, 0, 0) * bd.Pos(0, -about[0], -about[1]) * shape


def pose(solids, arm_deg):
    plate, d, b = P.solve(arm_deg)
    link = math.degrees(math.atan2(b[1] - P.A[1], b[0] - P.A[0]) - math.atan2(P.B[1] - P.A[1], P.B[0] - P.A[0]))
    return {"arm": turned(solids["arm"], P.C, arm_deg), "link": turned(solids["link"], P.A, link),
            **{k: turned(solids[k], P.D, plate, d) for k in PLATE}}


def bought():
    battery, servo = P.BATTERY_SIZE, (P.SERVO_H, P.SERVO_L, P.SERVO_WID)
    return {"battery": bd.Pos(*P.BATTERY_AT) * bd.Box(*battery), "servo": bd.Pos(P.SERVO_X, P.SERVO_Y, P.C[1]) * bd.Box(*servo)}


def main():
    solids = {k: parts.PARTS[k]() for k in ("arm", "link", *PLATE, "tub", "lid", "tray", "pivot_lid")} | bought()
    worst = {}
    for i in range(STEPS + 1):
        deg = P.ARM_RANGE * i / STEPS
        now = pose(solids, deg)
        pairs = [(a, b) for a in now for b in FIXED] + [("arm", "link")] + [(a, b) for a in ("arm", "link") for b in PLATE]
        for a, b in pairs:
            if (a, b) == ("arm", "servo"):
                continue                                          # the hub sits on the servo's own spline
            other = now.get(b) or solids[b]
            gap = now[a].distance_to(other)
            if gap < worst.get((a, b), (math.inf,))[0]:
                common = now[a] & other if gap <= 0 else None
                worst[a, b] = (gap, deg, common.volume if common else 0.0)
    bad = 0
    for (a, b), (gap, deg, volume) in sorted(worst.items(), key=lambda kv: kv[1][0]):
        fine = volume < 1e-3 if (a, b) in PINNED else gap >= NEED
        bad += not fine
        if gap < 1 or not fine:
            print(f"{'ok  ' if fine else 'FAIL'} {a:10s} {b:10s} {gap:5.2f} mm at arm {deg:4.1f} deg" + (f", {volume:.2f} mm3 shared" if volume else ""))
    lift = P.moved((P.PLATE_FRONT, P.LIP), P.ARM_RANGE)[1] - P.LIP
    print(f"front edge lifts {lift:.1f} mm, plate tilts {P.plate_turn():.1f} deg over {P.ARM_RANGE:.0f} deg of servo arm; {bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
