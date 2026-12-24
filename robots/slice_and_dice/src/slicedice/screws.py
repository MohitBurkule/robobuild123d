"""One screw record cuts the holes in every part it crosses and writes the spec entry."""
from robot.cad.holes import hole_tool

HEX = {"button": "hex1.3", "cap": "hex1.5"}


def screw(sid, size, at, axis, through, into, grip, cbore=0.0, head="button", **extra):
    return dict(head=head, id=sid, size=size, at=at, axis=axis, through=through, into=into, grip=grip, cbore=cbore, extra=extra)


def _tool(s):
    return hole_tool(s["at"], s["axis"], s["size"], head=s["head"], into="tapped", grip=s["grip"], cbore=s["cbore"])


def _thread(s):
    """The threaded half alone, from the joint face down."""
    rec = _tool(s)[1]
    face = [p + a * s["grip"] for p, a in zip(s["at"], s["axis"])]
    engage = s["cbore"] + rec.hole["length"] - s["grip"]
    return hole_tool(face, s["axis"], s["size"], head=s["head"], into="tapped", side="thread", engage=engage)


def drill(screws, part, solid):
    """Cut every hole that crosses `part`."""
    for s in screws:
        if part in s["through"]:
            solid = solid - _tool(s)[0]
        elif part == s["into"]:
            solid = solid - _thread(s)[0]
    return solid


def spec_entries(screws):
    return [_tool(s)[1].to_spec(s["id"], through=s["through"], threads_into=s["into"], tool=HEX[s["head"]], removable=True, **s["extra"])
            for s in screws]
