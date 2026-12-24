"""Writes the specs from vbs.py: `python3 robots/verty_big_secret/make_spec.py`.

    spec.json         AWS 76: tall uprights, fin weapon, no wheel guards
    spec_aws74.json   AWS 74: tall uprights, saw weapon, wheel guards

Electronics, screws and joints are the sibling robot's (verty_little_secret/make_spec.py), read through this robot's masters.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vbs  # noqa: E402
sys.path.append(str(HERE.parents[1]))
from robot.specgen import write_spec  # noqa: E402

V = vbs.V


def sibling():
    """verty_little_secret/make_spec.py with this robot's `V` in place of `vls`."""
    held = sys.modules.get("vls")
    sys.modules["vls"] = V
    try:
        spec = importlib.util.spec_from_file_location("vbs_sibling_spec", vbs.VLS.with_name("make_spec.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    finally:
        sys.modules.pop("vls")
        if held:
            sys.modules["vls"] = held
    return m


M = sibling()
SOURCE = {"robot": "Verty Big Secret", "source": "AWS 74 and 76 event photos in reference/"}
PART_OF = {"clamp": "cover"}            # sibling's part -> ours
END_X = 20.1                            # the stretch in front of the pack ends here
SIBLING_WPN_Z = vbs.chassis("vls_as_built").WPN_Z


def wires():
    """The sibling's routes; the stretch in front of the pack runs lower, the phase leads climb to the higher motor."""
    rise = V.WPN_Z - SIBLING_WPN_Z
    y_gap = V.BAY_Y1 - V.WALL - vbs.LEAD_GAP / 2
    out = M.wires()
    for w in out:
        if w["id"] in vbs.LEAD_Z:
            in_gap = [p for p in w["via"] if abs(p[1] - y_gap) < vbs.LEAD_GAP / 2 and abs(p[0]) <= END_X]
            for p in in_gap:
                p[1:] = [y_gap, M.Z(vbs.LEAD_Z[w["id"]])]
            if len(in_gap) == 2:                       # crosses the whole bay: hold it down in the middle too
                w["via"].insert(w["via"].index(in_gap[1]), [0.0, *in_gap[0][1:]])
    phases = next(w for w in out if w["id"] == "w_wesc_wm")
    if rise:
        x, y, z = phases["via"][-1]
        phases["via"].append([x, y, round(z + rise, 4)])
    return out


def build(tub, weapon, teeth, photos):
    s = M.build(tub, photos)
    s.update(name="verty big secret", proven_design=SOURCE, reference_copy=SOURCE, wires=wires())
    s["reference"] = [{"image": f"reference/{p}.webp", "mask": f"reference/{p}_mask.png", "view": "iso", "approximate": True}
                      for p in (f"verty_big_secret.aws{n}" for n in photos)]
    for p in s["parts"]:
        sh = p.get("shape", {})
        if sh.get("type") == "model":
            part = sh["params"]["part"]
            sh.update(file="vbs.py", params={"part": PART_OF.get(part, part)})
        if p["id"] == "weapon":
            p["shape"]["params"]["part"] = weapon
            p["weapon"]["teeth"] = teeth
        if p["id"] in ("drive_r", "drive_l"):
            p.update(exposed=True, exposed_reason="only the output shaft stands outside the tub wall, inside its wheel, as on the real robot")
        if p["id"] == "battery_clamp":
            p["label"] = "Battery cover: a plate between the uprights on two ribs, their ends trapped under the lids"
    return s


if __name__ == "__main__":
    for name, args in (("spec.json", ("tub_aws72", "fin", 3)), ("spec_aws74.json", ("tub", "saw", 5))):
        write_spec(HERE, build(*args, (74, 76)), name, end="\n")
