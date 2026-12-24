"""Writes spec.json (AWS 72 build) from vbs72.py: `python3 robots/verty_big_secret_aws72/make_spec.py`.

Everything but the weapon, the forks and the direction of the fork bolts comes from ../verty_big_secret/make_spec.py.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vbs72  # noqa: E402
sys.path.append(str(HERE.parents[1]))
from robot.specgen import write_spec  # noqa: E402

sys.modules["vbs"] = vbs72.B            # the shared spec writer reads this build's masters
S = vbs72.private("vbs72_shared_spec", vbs72.SHARED / "make_spec.py")
V, M = vbs72.V, S.M
SWAP = {"fork": "fork72"}


def build():
    s = S.build("tub_aws72", "spiral", 2, (72,))
    for p in s["parts"]:
        sh = p.get("shape", {})
        if sh.get("type") == "model":
            part = sh["params"]["part"]
            sh.update(file="vbs72.py", params={"part": SWAP.get(part, part)})
        if p["id"].startswith("nut_fork_"):
            p["at"][1] = round(V.Y_IN - M.NUT_M3_T / 2, 4)
        if p["id"] == "lock_pin":
            p["label"] = "Locking pin at the lower end of the rear window"
    for f in s["fasteners"]:
        if f["id"].startswith("fs_fork_"):
            side = f["id"][-2]
            f["at"][1], f["dir"], f["through"] = V.Y_NOSE, [0, -1, 0], [f"fork_{side}", "tub"]
            f["access_before"] = [f"lid_{side}"]
            f["reason"] = "fork bolt with its head on the nose and the nut inside the pod, as in the AWS 72 photo"
    return s


if __name__ == "__main__":
    write_spec(HERE, build(), end="\n")
