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
SIBLING_WPN_Z = vbs.chassis("vls_as_built").WPN_Z


def wires():
    """The sibling's routes; the phase leads climb to the higher motor."""
    rise = V.WPN_Z - SIBLING_WPN_Z
    out = M.wires()
    phases = next(w for w in out if w["id"] == "w_wesc_wm")
    if rise:
        x, y, z = phases["via"][-1]
        phases["via"].append([x, y, round(z + rise, 4)])
    return out


def build(tub, weapon, teeth, photos, motor_base=M.ANODISED):
    s = M.build(tub, photos)
    s.update(name="verty big secret", proven_design=SOURCE, reference_copy=SOURCE, wires=wires())
    s["reference"] = [{"image": f"reference/{p}.webp", "mask": f"reference/{p}_mask.png", "view": "iso", "approximate": True}
                      for p in (f"verty_big_secret.aws{n}" for n in photos)]
    for p in s["parts"]:
        sh = p.get("shape", {})
        if sh.get("type") == "model":
            part = sh["params"]["part"]
            sh.update(file="vbs.py", params={"part": part})
        if p["id"] == "weapon":
            p["shape"]["params"]["part"] = weapon
            p["weapon"]["teeth"] = teeth
        if p["id"] == "weapon_motor_stator":
            p["color"] = motor_base
        if p["id"] in ("drive_r", "drive_l"):
            p.update(exposed=True, exposed_reason="only the output shaft stands outside the tub wall, inside its wheel, as on the real robot")
    return s


if __name__ == "__main__":
    for name, args in (("spec.json", ("tub_aws72", "fin", 3, (74, 76), M.BLACK)), ("spec_aws74.json", ("tub", "saw", 5, (74, 76)))):
        write_spec(HERE, build(*args), name, end="\n")
