"""Change the shell wall of hollowed printed parts (the round-4 build script's cavities) in a spec.

usage: python3 -m robot.tools.shell_wall spec.json WALL|keep [--pocket-shrink D] [--corners] [part ...]
The round-4 builds hollow big prints as `subtract(part, intersect(part shifted +-w along x, y and z))`, w = 2.5 mm.
That wall is heavy on a 100 x 95 mm unibody (flippant 77 g chassis); 1.5 mm saves 10-15 g per robot. This rewrites
every such `intersect` (all items `place` of one identical shape, each shifted by the same w along one axis) to the
new w. Sloped faces end up thinner than WALL (w x the face normal's largest component): keep WALL >= 1.5 mm.
--pocket-shrink D also shrinks the solid blocks kept round pockets and wheel wells (the boxes cut from the cavity)
by D mm per side, e.g. 1.0 turns their 2.5 mm walls into 1.5 mm.
--corners also intersects copies shifted along the xy diagonals (+-w, +-w, 0). Shifts along x, y and z alone leave
zero wall at every inside vertical corner of the outline (a wheel well or side notch): the cavity touches the corner
edge, the mesh is not manifold there and `integrity.solids` reports an open/invalid shell. WALL `keep` keeps w.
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
        if len(nz) not in (1, 2) or (len(nz) == 2 and abs(nz[0] - nz[1]) > 1e-6):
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


def shrink_keeps(n, d, found):
    """Boxes cut from a cavity (solid kept round pockets): shrink by d per side."""
    if isinstance(n, dict):
        if n.get("type") == "subtract" and is_cavity(n.get("base")) is not None:
            for c in n.get("cut", []):
                if c.get("type") == "place" and c["shape"].get("type") == "box":
                    c["shape"]["size"] = [max(0.5, v - 2 * d) for v in c["shape"]["size"]]
                    found.append(1)
            return
        for v in n.values():
            shrink_keeps(v, d, found)
    elif isinstance(n, list):
        for v in n:
            shrink_keeps(v, d, found)


def walk(n, wall, found, corners=False):
    if isinstance(n, dict):
        w = is_cavity(n)
        if w is not None:
            found.append(w)
            ww = w if wall is None else wall
            for it in n["items"]:
                it["at"] = [(ww if v > 0 else -ww) if abs(v) > 1e-9 else 0.0 for v in it["at"]]
            if corners:
                have = {tuple(1 if v > 0 else -1 if v < 0 else 0 for v in it["at"]) for it in n["items"]}
                for sx in (1, -1):
                    for sy in (1, -1):
                        if (sx, sy, 0) not in have:
                            n["items"].append({"type": "place", "shape": n["items"][0]["shape"],
                                               "at": [sx * ww, sy * ww, 0.0], "rot": [0, 0, 0]})
            return
        for v in n.values():
            walk(v, wall, found, corners)
    elif isinstance(n, list):
        for v in n:
            walk(v, wall, found, corners)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    args = sys.argv[1:]
    shrink = 0.0
    if "--pocket-shrink" in args:
        i = args.index("--pocket-shrink")
        shrink = float(args[i + 1])
        del args[i:i + 2]
    corners = "--corners" in args
    if corners:
        args.remove("--corners")
    path, wall = args[0], (None if args[1] == "keep" else float(args[1]))
    only = set(args[2:])
    s = json.load(open(path))
    for p in s["parts"]:
        if "shape" not in p or (only and p["id"] not in only):
            continue
        found = []
        walk(p["shape"], wall, found, corners)
        if found:
            print(f"{p['id']}: {len(found)} cavity(ies), wall {found} -> {'kept' if wall is None else wall}"
                  + (" (+ xy corner copies)" if corners else ""))
        if shrink:
            kept = []
            shrink_keeps(p["shape"], shrink, kept)
            if kept:
                print(f"{p['id']}: {len(kept)} pocket block(s) shrunk {shrink} mm per side")
    json.dump(s, open(path, "w"), indent=1)


if __name__ == "__main__":
    main()
