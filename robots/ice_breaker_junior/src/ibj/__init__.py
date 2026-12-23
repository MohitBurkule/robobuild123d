"""Ice Breaker Junior parts: build(part) returns one solid in the body frame."""
from . import body, params, screws, weapon, wheels

PARTS = {"tub": body.tub, "core": weapon.core, "cover": weapon.cover, "strap": weapon.strap, "weapon": weapon.disc,
         "wshaft": weapon.wshaft, "wbearing": weapon.wbearing}
for _s, _n in ((1, "r"), (-1, "l")):
    for _name, _fn in (("lid", body.lid), ("fork", body.fork), ("guard", body.guard), ("arm", weapon.arm),
                       ("horn", weapon.horn), ("whub", wheels.hub), ("wheel", wheels.tyre)):
        PARTS[f"{_name}_{_n}"] = lambda f=_fn, s=_s: f(s)


def build(part):
    return PARTS[part]()
