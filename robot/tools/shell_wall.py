"""Change the shell wall of hollowed printed parts (the round-4 build script's cavities) in a spec.

usage: python3 -m robot.tools.shell_wall spec.json WALL [part ...]
The round-4 builds hollow big prints as `subtract(part, intersect(part shifted +-w along x, y and z))`, w = 2.5 mm.
That wall is heavy on a 100 x 95 mm unibody (flippant 77 g chassis); 1.5 mm saves 10-15 g per robot. This rewrites
every such `intersect` (all items `place` of one identical shape, each shifted by the same w along one axis) to the
new w. Sloped faces end up thinner than WALL (w x the face normal's largest component): keep WALL >= 1.5 mm.
Re-run `robot verify` (mass, printability) after it.
"""
import json
import sys


def is_cavity(n):
    if not (isinstance(n, dict) and n.get("type") == "intersect"):
        return None
    its = n.get("items", [])
    if len(its) < 4:
        return None
    w = None
    inner = None
    for it in its:
        if it.get("type") != "place" or any(abs(r) > 1e-9 for r in it.get("rot", [0, 0, 0])):
            return None
        nz = [abs(v) for v in it["at"] if abs(v) > 1e-9]
        if len(nz) != 1:
            return None
        if w is None:
            w = nz[0]
        elif abs(w - nz[0]) > 1e-6:
            return None
        s = json.dumps(it["shape"], sort_keys=True)
        if inner is None:
            inner = s
        elif s != inner:
            return None
    return w


def walk(n, wall, found):
    if isinstance(n, dict):
        w = is_cavity(n)
        if w is not None:
            found.append(w)
            for it in n["items"]:
                it["at"] = [(wall if v > 0 else -wall) if abs(v) > 1e-9 else 0.0 for v in it["at"]]
            return
        for v in n.values():
            walk(v, wall, found)
    elif isinstance(n, list):
        for v in n:
            walk(v, wall, found)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    path, wall = sys.argv[1], float(sys.argv[2])
    only = set(sys.argv[3:])
    s = json.load(open(path))
    for p in s["parts"]:
        if "shape" not in p or (only and p["id"] not in only):
            continue
        found = []
        walk(p["shape"], wall, found)
        if found:
            print(f"{p['id']}: {len(found)} cavity(ies), wall {found} -> {wall}")
    json.dump(s, open(path, "w"), indent=1)


if __name__ == "__main__":
    main()
